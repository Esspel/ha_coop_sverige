"""DataUpdateCoordinator for Coop Sverige."""

import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import CoopAPIClient, CoopAPIError, CoopAuthError
from .const import (
    CONF_SCAN_INTERVAL,
    CONF_STORE_LEDGER_ACCOUNT,
    DEFAULT_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


def _to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).replace("\xa0", "").replace(" ", "").replace(",", "."))
        except (TypeError, ValueError):
            return default


class CoopCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """DataUpdateCoordinator for Coop Sverige."""

    def __init__(
        self,
        hass: HomeAssistant,
        api_client: CoopAPIClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the coordinator."""
        self.config_entry = entry
        # Använd den redan konfigurerade api_clienten från __init__.py
        # för att undvika flera klientinstanser som delar samma refresh-token
        self.api_client = api_client
        # Unique_ids för entiteter som nuvarande version faktiskt skapar
        # (fylls i av sensor-/todo-plattformarna vid setup). Används vid
        # uppstart för att rensa gamla registry-entities/devices från
        # tidigare versioner — se __init__._cleanup_stale_registry_entries.
        self.provided_unique_ids: set[str] = set()

        interval_mins = (
            entry.options.get(CONF_SCAN_INTERVAL)
            or entry.data.get(CONF_SCAN_INTERVAL)
            or DEFAULT_SCAN_INTERVAL
        )

        super().__init__(
            hass,
            _LOGGER,
            name="Coop Sverige",
            update_interval=timedelta(minutes=int(interval_mins)),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from Coop APIs."""
        # 1. Fetch core loyalty data
        try:
            yearly, timeline = await asyncio.gather(
                self.api_client.get_loyalty_summary_yearly(),
                self.api_client.get_loyalty_timeline(),
            )
        except CoopAuthError as e:
            _LOGGER.error("Coop authentication failed (cookie expired): %s", e)
            raise ConfigEntryAuthFailed(f"Authentication failed: {e}") from e
        except CoopAPIError as e:
            raise UpdateFailed(f"Failed to fetch loyalty data: {e}") from e
        except (TimeoutError, aiohttp.ClientError) as e:
            raise UpdateFailed(f"Network error fetching loyalty: {e}") from e

        # 2. Fetch shopping lists
        shopping_lists: list[dict[str, Any]] = []
        try:
            raw_lists = await self.api_client.get_shopping_lists()
            if isinstance(raw_lists, list):
                shopping_lists = [item.model_dump() if hasattr(item, "model_dump") else item for item in raw_lists]  # type: ignore[assignment,misc]
            elif isinstance(raw_lists, dict):
                shopping_lists = (
                    raw_lists.get("shoppingLists")
                    or raw_lists.get("lists")
                    or raw_lists.get("items")
                    or []
                )
        except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as e:
            _LOGGER.warning("Failed to fetch shopping lists: %s", e)

        # 3. Fetch personal member offers (skipped when a manual store
        # ledger is known - the store-scoped refetch below covers it)
        personal_offers: list[dict[str, Any]] = []
        store_ledger: str | int | None = None
        manual_ledger = self.config_entry.options.get(
            CONF_STORE_LEDGER_ACCOUNT
        ) or self.config_entry.data.get(CONF_STORE_LEDGER_ACCOUNT)
        if manual_ledger:
            store_ledger = str(manual_ledger).strip()
        if not manual_ledger:
            try:
                raw_offers = await self.api_client.get_personal_offers()
                if isinstance(raw_offers, list):
                    personal_offers = [item.model_dump() if hasattr(item, "model_dump") else item for item in raw_offers]  # type: ignore[assignment,misc]
                elif isinstance(raw_offers, dict):
                    personal_offers = (
                        raw_offers.get("offerPropositions")
                        or raw_offers.get("offers")
                        or raw_offers.get("personalOffers")
                        or raw_offers.get("items")
                        or []
                    )
            except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as e:
                _LOGGER.warning("Failed to fetch personal offers: %s", e)

        # 4. Fetch favorite stores or manually configured store ledger account
        favorite_stores: list[dict[str, Any]] = []
        primary_store_info: dict[str, Any] = {}
        primary_store_offers: list[dict[str, Any]] = []

        try:
            if manual_ledger:
                manual_ledger_str = str(manual_ledger).strip()
                store_ledger = manual_ledger_str
                try:
                    primary_store_info = await self.api_client.get_store_info(
                        manual_ledger_str
                    )
                    if hasattr(primary_store_info, "model_dump"):
                        primary_store_info = primary_store_info.model_dump()  # type: ignore[assignment]
                    elif not isinstance(primary_store_info, dict):
                        primary_store_info = {}
                except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as err:
                    _LOGGER.warning(
                        "Failed to fetch store info for manual ledger %s: %s",
                        manual_ledger_str,
                        err,
                    )
                    primary_store_info = {
                        "ledgerAccountNumber": manual_ledger_str,
                        "name": f"Coop Butik ({manual_ledger_str})",
                    }

                try:
                    offers_list = await self.api_client.get_sorting_groups(manual_ledger_str)
                    if isinstance(offers_list, list):
                        primary_store_offers = [item.model_dump() if hasattr(item, "model_dump") else item for item in offers_list]  # type: ignore[misc]
                    elif isinstance(offers_list, dict):
                        primary_store_offers = offers_list.get("sortingGroups") or offers_list.get("offers") or []
                except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as err:
                    _LOGGER.warning(
                        "Failed to fetch sorting groups for manual ledger %s: %s",
                        manual_ledger_str,
                        err,
                    )

                store_name = (
                    primary_store_info.get("name")
                    or f"Coop Butik ({manual_ledger_str})"
                )
                favorite_stores = [
                    {"ledgerAccountNumber": manual_ledger_str, "name": store_name}
                ]
            else:
                raw_stores = await self.api_client.get_favorite_stores()
                if isinstance(raw_stores, list):
                    favorite_stores = [item.model_dump() if hasattr(item, "model_dump") else item for item in raw_stores]  # type: ignore[assignment,misc]
                elif isinstance(raw_stores, dict):
                    favorite_stores = (
                        raw_stores.get("stores")
                        or raw_stores.get("favoriteStores")
                        or []
                    )

                # Fallback till position om ingen favoritbutik finns vald
                if (
                    not favorite_stores
                    and hasattr(self.hass.config, "latitude")
                    and self.hass.config.latitude
                ):
                    try:
                        nearby = await self.api_client.get_stores_by_coordinates(
                            self.hass.config.latitude, self.hass.config.longitude
                        )
                        if isinstance(nearby, list) and nearby:
                            favorite_stores = [item.model_dump() if hasattr(item, "model_dump") else item for item in nearby]  # type: ignore[assignment,misc]
                        elif isinstance(nearby, dict):
                            favorite_stores = (
                                nearby.get("stores") or nearby.get("items") or []
                            )
                    except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as err:
                        _LOGGER.debug("Could not fetch nearby stores: %s", err)

                if favorite_stores:
                    first_store = favorite_stores[0]
                    ledger = (
                        first_store.get("ledgerAccountNumber")
                        or first_store.get("storeId")
                        or first_store.get("id")
                        or first_store.get("reskontranummer")
                    )
                    if ledger:
                        store_ledger = ledger
                        try:
                            primary_store_info = await self.api_client.get_store_info(
                                ledger
                            )
                            if hasattr(primary_store_info, "model_dump"):
                                primary_store_info = primary_store_info.model_dump()  # type: ignore[assignment]
                        except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as err:
                            _LOGGER.warning(
                                "Failed to fetch store info for %s: %s", ledger, err
                            )

                        try:
                            offers_list = await self.api_client.get_sorting_groups(ledger)
                            if isinstance(offers_list, list):
                                primary_store_offers = [item.model_dump() if hasattr(item, "model_dump") else item for item in offers_list]  # type: ignore[misc]
                            elif isinstance(offers_list, dict):
                                primary_store_offers = offers_list.get("sortingGroups") or offers_list.get("offers") or []
                        except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as err:
                            _LOGGER.warning(
                                "Failed to fetch sorting groups for store %s: %s",
                                ledger,
                                err,
                            )
        except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as e:
            _LOGGER.warning("Failed to fetch stores: %s", e)

        # Refetch personal offers scoped to the store when the ledger
        # is known (falls back silently if the store was not found).
        if store_ledger is not None:
            try:
                raw_offers = await self.api_client.get_personal_offers(store_ledger)
                if isinstance(raw_offers, list):
                    personal_offers = [item.model_dump() if hasattr(item, "model_dump") else item for item in raw_offers]  # type: ignore[assignment,misc]
                elif isinstance(raw_offers, dict):
                    personal_offers = (
                        raw_offers.get("offerPropositions")
                        or raw_offers.get("offers")
                        or raw_offers.get("personalOffers")
                        or raw_offers.get("items")
                        or []
                    )
            except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as e:
                _LOGGER.debug(
                    "Could not refetch personal offers with storeList: %s", e
                )

        # Robust hantering av svarstyper
        yearly = yearly if isinstance(yearly, dict) else (yearly.model_dump() if hasattr(yearly, "model_dump") else {})
        shopping_lists = shopping_lists if isinstance(shopping_lists, list) else []
        personal_offers = personal_offers if isinstance(personal_offers, list) else []
        favorite_stores = favorite_stores if isinstance(favorite_stores, list) else []

        point_groupings = yearly.get("point_groupings") or []
        point_groups: dict[Any, dict[str, Any]] = {}
        for group in point_groupings:
            if isinstance(group, dict):
                gid = group.get("id")
                point_groups[gid] = {
                    "label": group.get("label", ""),
                    "points": group.get("points", 0),
                    "monetary": group.get("monetary", 0),
                    "type": group.get("type", ""),
                }

        # Robust parsing av timeline och poängtrappa
        timeline = timeline if isinstance(timeline, dict) else (timeline.model_dump() if hasattr(timeline, "model_dump") else {})
        bonus_info: dict[str, Any] = {
            "next_level_kr": 0.0,
            "bonus_timeline": timeline,
        }

        # Extrahera kronor till nästa nivå direkt från den aktiva nivån i trappan
        levels = timeline.get("levels") or []
        active_level = next(
            (lvl for lvl in levels if isinstance(lvl, dict) and lvl.get("current")),
            None,
        )
        if active_level:
            bonus_info["next_level_kr"] = _to_float(active_level.get("amount_remaining"))
        else:
            progress_monetary_str = timeline.get("bonus_progress_monetary") or ""
            if isinstance(progress_monetary_str, str):
                kr_match = re.search(
                    r"(\d+(?:[\.,]\d+)?)\s*kr", progress_monetary_str, re.IGNORECASE
                )
                if kr_match:
                    try:
                        bonus_info["next_level_kr"] = float(
                            kr_match.group(1).replace(".", "").replace(",", ".")
                        )
                    except ValueError:
                        pass

        # --- Add bonus_info fields expected by sensors ---
        # bonus_earned_last_12_months (monetary from yearly summary)
        bonus_info["bonus_earned_last_12_months"] = yearly.get("monetary_earnings", 0)

        # points_earned_last_12_months (sum of points from point_groupings)
        bonus_info["points_earned_last_12_months"] = sum(
            g.get("points", 0) for g in point_groupings if isinstance(g, dict)
        )

        # current_bonus_level (from active level in timeline)
        current_level = None
        if active_level:
            current_level = {
                "label": active_level.get("label"),
                "amount_required": _to_float(active_level.get("amount_required")),
                "amount_to": _to_float(active_level.get("amount_to")),
                "amount_completed": _to_float(active_level.get("amount_completed")),
                "amount_remaining": _to_float(active_level.get("amount_remaining")),
                "percentage": _to_float(active_level.get("percentage")),
                "monetary_earnings": _to_float(active_level.get("monetary_earnings")),
            }
        bonus_info["current_bonus_level"] = current_level

        # next_bonus_level (find the next level with a higher amount_required than the current level)
        next_level = None
        current_amount_required = 0.0
        if active_level:
            current_amount_required = _to_float(active_level.get("amount_required"))
        # Levels must be compared in ladder order, not payload order.
        for lvl in sorted(
            (l for l in levels if isinstance(l, dict)),
            key=lambda l: _to_float(l.get("amount_required")),
        ):
            if not isinstance(lvl, dict) or lvl.get("current"):
                continue
            lvl_amount_required = _to_float(lvl.get("amount_required"))
            if lvl.get("amount_required") in (None, ""):
                continue
            if lvl_amount_required > current_amount_required:
                next_level = {
                    "label": lvl.get("label"),
                    "amount_required": lvl_amount_required,
                    "amount_remaining": _to_float(lvl.get("amount_remaining")),
                    "percentage": _to_float(lvl.get("percentage")),
                    "monetary_earnings": _to_float(lvl.get("monetary_earnings")),
                }
                break
        bonus_info["next_bonus_level"] = next_level

        # points_expiring_soon from cooper-API get_expiring_points(current year);
        # best-effort (warn only) so a flaky loyalty sub-endpoint never fails the poll.
        points_expiring_soon: int | None = None
        try:
            expiring = await self.api_client.get_expiring_points(datetime.now().year)
            total = 0
            for row in expiring or []:
                amount = row.amount if hasattr(row, "amount") else (
                    row.get("amount") if isinstance(row, dict) else None
                )
                if isinstance(amount, (int, float)):
                    total += int(amount)
            points_expiring_soon = total
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Failed to fetch expiring points: %s", err)
        bonus_info["points_expiring_soon"] = points_expiring_soon

        # progress_to_next_bonus_level: completion of the CURRENT level
        # (amount_completed / amount_to); the next level's own percentage
        # describes that level, not progress toward it.
        progress = 0.0
        if active_level:
            amount_to = _to_float(active_level.get("amount_to"))
            amount_completed = _to_float(active_level.get("amount_completed"))
            if amount_to > 0 and amount_completed > 0:
                progress = amount_completed / amount_to * 100.0
            else:
                progress = _to_float(active_level.get("percentage"))
        bonus_info["progress_to_next_bonus_level"] = round(progress, 1) if progress else 0

        # total_savings_last_12_months (same as bonus_earned_last_12_months)
        bonus_info["total_savings_last_12_months"] = yearly.get("monetary_earnings", 0)

        # member_price_savings_last_12_months (from point_groupings type 3 - member prices)
        bonus_info["member_price_savings_last_12_months"] = point_groups.get(3, {}).get("monetary", 0)

        # Räkna aktiva personliga erbjudanden
        active_offers = []
        inactive_offers = []
        for offer in personal_offers:
            if not isinstance(offer, dict):
                continue
            status = offer.get("status")
            if status in (1, "1", 3, "3", "Active", "active") or status is None:
                active_offers.append(offer)
            else:
                # Status "4" (and anything else) is an offer that is
                # not yet activated; activate it explicitly if needed.
                inactive_offers.append(offer)

        # Beräkna antal varor i alla inköpslistor
        total_items_count = 0
        unchecked_items_count = 0
        for s_list in shopping_lists:
            if isinstance(s_list, dict):
                Products = (s_list.get("Products")or s_list.get("products")or s_list.get("items")or [])
                if isinstance(Products, list):
                    total_items_count += len(Products)
                    unchecked_items_count += sum(
                        1
                        for p in Products
                        if isinstance(p, dict)
                        and not (p.get("isChecked") or p.get("checked"))
                    )

        data = {
            "total_kr": yearly.get("monetary_earnings", 0),
            "total_points": sum(
                g.get("points", 0) for g in point_groupings if isinstance(g, dict)
            ),
            "monthly_bonus_kr": point_groups.get(1, {}).get("monetary", 0),
            "monthly_bonus_points": point_groups.get(1, {}).get("points", 0),
            "member_prices_kr": point_groups.get(3, {}).get("monetary", 0),
            "member_prices_points": point_groups.get(3, {}).get("points", 0),
            "extra_bonus_kr": point_groups.get(2, {}).get("monetary", 0),
            "extra_bonus_points": point_groups.get(2, {}).get("points", 0),
            "shopping_lists": shopping_lists,
            "total_shopping_items": total_items_count,
            "unchecked_shopping_items": unchecked_items_count,
            "personal_offers": personal_offers,
            "active_personal_offers": active_offers,
            "inactive_personal_offers": inactive_offers,
            "favorite_stores": favorite_stores,
            "primary_store_info": primary_store_info,
            "primary_store_offers": primary_store_offers,
            **bonus_info,
        }

        return data
