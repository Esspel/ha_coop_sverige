"""Sensors for Coop Sverige."""

from datetime import UTC, datetime
from typing import Any

from coop_api.parsers import parse_store_deals
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CoopCoordinator

MONETARY = SensorDeviceClass.MONETARY


class CoopSensor(CoordinatorEntity, SensorEntity):
    """Generic sensor reading one value out of coordinator.data.

    shortcut: suffix defaults to translation_key; pass suffix explicitly
    when the historic unique_id differs (CoopPrimaryStoreSensor).
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        data_key: str | None = None,
        suffix: str | None = None,
        *,
        device_class: SensorDeviceClass | None = None,
        native_unit_of_measurement: str | None = None,
        state_class: SensorStateClass | None = None,
        cast: Any = None,
        nested_label: bool = False,
    ) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = native_unit_of_measurement
        self._attr_state_class = state_class
        self._suffix = suffix or translation_key
        self._data_key = data_key or translation_key
        self._cast = cast
        self._nested_label = nested_label

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._suffix}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> Any:
        data = self.coordinator.data
        if not data:
            return None
        raw = data.get(self._data_key)
        if self._nested_label:
            return raw.get("label") if isinstance(raw, dict) else None
        if raw is None:
            # int/float sensors historically default to 0 when data exists
            # but the key is missing; plain sensors stay unknown (None).
            return self._cast(0) if self._cast else None
        return self._cast(raw) if self._cast else raw

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if not self._nested_label or not self.coordinator.data:
            return None
        level = self.coordinator.data.get(self._data_key)
        if not isinstance(level, dict):
            return None
        return {
            "amount_required": level.get("amount_required"),
            "amount_remaining": level.get("amount_remaining"),
            "percentage": level.get("percentage"),
            "monetary_earnings": level.get("monetary_earnings"),
        }


class CoopShoppingListsSensor(CoopSensor):
    """Number of shopping lists (0 when no lists)."""

    @property
    def native_value(self) -> int:
        if not self.coordinator.data:
            return 0
        lists = self.coordinator.data.get("shopping_lists") or []
        if isinstance(lists, dict):
            lists = lists.get("shoppingLists") or lists.get("lists") or []
        return len(lists) if isinstance(lists, list) else 0


def _normalize_offers(offers_list: Any) -> list[dict[str, Any]]:
    normalized = []
    for offer in offers_list or []:
        if not isinstance(offer, dict):
            continue
        # Coordinator stores PersonalOffer.model_dump() dicts: inner offer lives
        # under "offer_data" (proposition under "raw"), not "offer".
        offer_data = (
            offer.get("offer_data")
            or offer.get("offer")
            or (offer.get("raw") or {}).get("offer")
            or {}
        )
        normalized.append(
            {
                **offer_data,
                "title": offer.get("title") or offer_data.get("title"),
                "description": offer.get("description") or offer_data.get("description"),
                "identifier": offer.get("identifier")
                or offer.get("id")
                or offer_data.get("identifier")
                or "",
                "status": offer.get("status"),
            }
        )
    return normalized


class CoopActiveOffersSensor(CoopSensor):
    """Number of active personal offers + normalized offer attributes."""

    @property
    def native_value(self) -> int:
        if not self.coordinator.data:
            return 0
        offers = self.coordinator.data.get("active_personal_offers") or []
        return len(offers) if isinstance(offers, list) else 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}
        return {
            "active_offers": _normalize_offers(
                self.coordinator.data.get("active_personal_offers")
            ),
            "inactive_offers": _normalize_offers(
                self.coordinator.data.get("inactive_personal_offers")
            ),
            "all_offers": _normalize_offers(
                self.coordinator.data.get("personal_offers")
            ),
        }


class CoopStoreOffersSensor(CoopSensor):
    """Number of store offers + parsed deals attribute."""

    def _deals(self) -> list:
        if not self.coordinator.data:
            return []
        offers = self.coordinator.data.get("primary_store_offers")
        return parse_store_deals(offers) if offers else []

    @property
    def native_value(self) -> int:
        return len(self._deals())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        deals = self._deals()
        return {"deals": [{k: v for k, v in deal.to_dict().items() if k != "raw"} for deal in deals]} if deals else {}


class CoopPrimaryStoreSensor(CoopSensor):
    """Primary store name + opening hours / holiday warnings."""

    _attr_icon = "mdi:store"

    @property
    def native_value(self) -> str | None:
        if not self.coordinator.data:
            return None
        store_info = self.coordinator.data.get("primary_store_info")
        return store_info.get("name") if store_info else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}
        store_info = self.coordinator.data.get("primary_store_info") or {}

        opening_hours = (
            store_info.get("openingHours")
            or store_info.get("openingHoursRegular")
            or {}
        )
        opening_hours_str = ""
        if opening_hours:
            day_names = {
                "monday": "Måndag",
                "tuesday": "Tisdag",
                "wednesday": "Onsdag",
                "thursday": "Torsdag",
                "friday": "Fredag",
                "saturday": "Lördag",
                "sunday": "Söndag",
            }
            parts = [
                f"{day_names[day]}: {hours}"
                for day in day_names
                if (hours := opening_hours.get(day))
            ]
            opening_hours_str = "; ".join(parts)

        holiday_hours = (
            store_info.get("holidayOpeningHours")
            or store_info.get("specialOpeningHours")
            or []
        )
        upcoming_holiday_warnings = []
        now = datetime.now(UTC)
        for holiday in holiday_hours:
            if not isinstance(holiday, dict):
                continue
            date_str = holiday.get("date") or holiday.get("validFrom")
            if not date_str:
                continue
            try:
                holiday_date = datetime.fromisoformat(date_str)
            except ValueError:
                continue
            # API dates may be naive; comparing naive >= aware raises TypeError.
            if holiday_date.tzinfo is None:
                holiday_date = holiday_date.replace(tzinfo=UTC)
            if holiday_date >= now:
                upcoming_holiday_warnings.append(
                    {
                        "date": date_str,
                        "description": holiday.get("description")
                        or holiday.get("name")
                        or "Avvikande öppettider",
                        "openingHours": holiday.get("openingHours")
                        or holiday.get("hours")
                        or "",
                    }
                )

        return {
            "primary_store_info": store_info,
            "upcoming_holiday_warnings": upcoming_holiday_warnings,
            "store_id": store_info.get("ledgerAccountNumber")
            or store_info.get("id")
            or "",
            "address": store_info.get("address") or store_info.get("street") or "",
            "city": store_info.get("city") or store_info.get("postalCity") or "",
            "postal_code": store_info.get("postalCode")
            or store_info.get("zipCode")
            or "",
            "phone": store_info.get("phone") or store_info.get("telephone") or "",
            "email": store_info.get("email") or "",
            "services": store_info.get("services") or [],
            "amenities": store_info.get("amenities") or [],
            "opening_hours": opening_hours_str,
            "opening_hours_raw": opening_hours,
            "concept": store_info.get("concept")
            or store_info.get("storeConcept")
            or "",
            "store_type": store_info.get("type") or store_info.get("storeType") or "",
        }


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Coop Sverige sensors from a config entry."""
    coordinator: CoopCoordinator = entry.runtime_data
    total = SensorStateClass.TOTAL
    total_inc = SensorStateClass.TOTAL_INCREASING
    measure = SensorStateClass.MEASUREMENT

    sensors: list[SensorEntity] = [
        CoopSensor(coordinator, "intjanad_bonus_12_man", "bonus_earned_last_12_months", device_class=MONETARY, native_unit_of_measurement="SEK", state_class=total),
        CoopSensor(coordinator, "intjanad_bonus_poang_12_man", "points_earned_last_12_months", state_class=total_inc),
        CoopSensor(coordinator, "bonus_niva", "current_bonus_level", nested_label=True),
        CoopSensor(coordinator, "nasta_bonus_niva", "next_bonus_level", nested_label=True),
        CoopSensor(coordinator, "framsteg_till_nasta_niva", "progress_to_next_bonus_level", native_unit_of_measurement="%", state_class=measure),
        CoopSensor(coordinator, "poang_som_snart_utar", "points_expiring_soon", state_class=measure),
        CoopSensor(coordinator, "medlemsrabatter_12_man", "member_price_savings_last_12_months", device_class=MONETARY, native_unit_of_measurement="SEK", state_class=total),
        CoopSensor(coordinator, "total_besparing_12_man", "total_savings_last_12_months", device_class=MONETARY, native_unit_of_measurement="SEK", state_class=total),
        CoopSensor(coordinator, "extrabonus_12_man", "extra_bonus_kr", device_class=MONETARY, native_unit_of_measurement="SEK", state_class=total),
        CoopShoppingListsSensor(coordinator, "inkopslistor", "shopping_lists"),
        CoopActiveOffersSensor(coordinator, "aktiva_personliga_erbjudanden", "active_personal_offers", native_unit_of_measurement="st"),
        CoopStoreOffersSensor(coordinator, "butiks_erbjudanden", "primary_store_offers"),
        CoopPrimaryStoreSensor(coordinator, "coop_butik", "primary_store_info", suffix="primary_store_info"),
        CoopSensor(coordinator, "manadsbonus", "monthly_bonus_kr", device_class=MONETARY, native_unit_of_measurement="SEK", state_class=total, cast=float),
        CoopSensor(coordinator, "manadsbonus_poang", "monthly_bonus_points", state_class=total_inc, cast=int),
        CoopSensor(coordinator, "extrabonus_poang", "extra_bonus_points", state_class=total_inc, cast=int),
        CoopSensor(coordinator, "medlemsrabatter_poang", "member_prices_points", state_class=total_inc, cast=int),
        CoopSensor(coordinator, "totala_inkopsvaror", "total_shopping_items", cast=int),
        CoopSensor(coordinator, "opmarkerade_inkopsvaror", "unchecked_shopping_items", cast=int),
    ]
    coordinator.provided_unique_ids.update(s.unique_id for s in sensors)
    async_add_entities(sensors)
