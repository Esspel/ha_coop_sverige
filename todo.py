"""Todo platform for Coop Sverige shopping lists.

Coop assigns placement/category server-side; it cannot be set from here.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import VALID_UNITS
from .coordinator import CoopCoordinator

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Coop shopping lists as Todo entities."""
    coordinator: CoopCoordinator = entry.runtime_data
    existing_list_ids: set[str] = set()
    entities_by_id: dict[str, CoopTodoListEntity] = {}

    def _get_raw_lists() -> list[dict[str, Any]]:
        if not coordinator.data:
            return []
        raw = coordinator.data.get("shopping_lists") or []
        if isinstance(raw, dict):
            return (
                raw.get("shoppingLists") or raw.get("lists") or raw.get("items") or []
            )
        if isinstance(raw, list):
            return raw
        return []

    raw_lists = _get_raw_lists()
    initial_entities: list[CoopTodoListEntity] = []

    if not raw_lists:
        fallback_id = "default_fallback"
        if fallback_id not in existing_list_ids:
            existing_list_ids.add(fallback_id)
            entity = CoopTodoListEntity(coordinator, entry.entry_id, fallback_id)
            entities_by_id[fallback_id] = entity
            initial_entities.append(entity)
    else:
        for s_list in raw_lists:
            if not isinstance(s_list, dict):
                continue
            lid = str(
                s_list.get("ID")
                or s_list.get("id")
                or s_list.get("shoppingListID")
                or s_list.get("shoppingListId")
                or s_list.get("listId")
                or ""
            ).strip()
            if lid and lid not in existing_list_ids:
                existing_list_ids.add(lid)
                entity = CoopTodoListEntity(coordinator, entry.entry_id, lid)
                entities_by_id[lid] = entity
                initial_entities.append(entity)

    coordinator.provided_unique_ids.update(e.unique_id for e in initial_entities)
    async_add_entities(initial_entities)

    @callback
    def _sync_lists() -> None:
        current_lists = _get_raw_lists()
        current_ids = set()

        if current_lists:
            for s_list in current_lists:
                if not isinstance(s_list, dict):
                    continue
                lid = str(
                    s_list.get("ID")
                    or s_list.get("id")
                    or s_list.get("shoppingListID")
                    or s_list.get("shoppingListId")
                    or s_list.get("listId")
                    or ""
                ).strip()
                if not lid:
                    continue
                current_ids.add(lid)
                if lid not in existing_list_ids:
                    existing_list_ids.add(lid)
                    entity = CoopTodoListEntity(coordinator, entry.entry_id, lid)
                    coordinator.provided_unique_ids.add(entity.unique_id)
                    entities_by_id[lid] = entity
                    async_add_entities([entity])
        else:
            # No lists from API - may use fallback; ensure we don't remove entities
            pass

        # Remove entities for lists that no longer exist; once real
        # lists appear the fallback placeholder goes away too.
        to_remove = []
        for lid in list(existing_list_ids):
            if lid == "default_fallback":
                if current_ids:
                    to_remove.append(lid)
                continue
            if lid not in current_ids and current_lists:
                to_remove.append(lid)
        for lid in to_remove:
            entity = entities_by_id.get(lid)
            if entity:
                coordinator.provided_unique_ids.discard(entity.unique_id)
                hass.async_create_task(entity.async_remove())
            existing_list_ids.discard(lid)
            entities_by_id.pop(lid, None)

    entry.async_on_unload(coordinator.async_add_listener(_sync_lists))


class CoopTodoListEntity(CoordinatorEntity[CoopCoordinator], TodoListEntity):
    """Representation of a Coop Shopping List as a Home Assistant Todo List."""

    _attr_has_entity_name = True
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    def __init__(
        self,
        coordinator: CoopCoordinator,
        entry_id: str,
        list_id: str,
    ) -> None:
        """Initialize the Todo list entity."""
        super().__init__(coordinator)
        self._list_id = str(list_id)
        self._entry_id = entry_id
        self._attr_unique_id = f"{entry_id}_todo_{list_id}"
        self._attr_icon = "mdi:cart-outline"

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()

    @property
    def name(self) -> str | None:
        """Return the name of the todo list."""
        list_data = self._get_list_data()
        if list_data and isinstance(list_data, dict):
            name = list_data.get("Name") or list_data.get("name") or list_data.get("title")
            if name:
                return str(name)
        if self._list_id == "default_fallback":
            return "Inköpslista"
        return f"Inköpslista {self._list_id}"

    async def _ensure_real_list_id(self) -> str:
        """Ensure a real shopping list exists on Coop if currently using fallback."""
        if self._list_id != "default_fallback":
            return self._list_id

        try:
            res = await self.coordinator.api_client.create_shopping_list("Inköpslista")
            if hasattr(res, "model_dump"):
                res = res.model_dump()
            if isinstance(res, dict):
                new_id = str(
                    res.get("ID")
                    or res.get("id")
                    or res.get("shoppingListID")
                    or res.get("shoppingListId")
                    or res.get("listId")
                    or ""
                )
                if new_id:
                    self._list_id = new_id
                    return new_id

            await self.coordinator.async_request_refresh()
            raw = self.coordinator.data.get("shopping_lists") or []
            if isinstance(raw, list) and raw:
                first = raw[0]
                new_id = str(
                    first.get("ID")
                    or first.get("id")
                    or first.get("shoppingListID")
                    or first.get("shoppingListId")
                    or ""
                )
                if new_id:
                    self._list_id = new_id
                    return new_id
        except Exception as e:  # noqa: BLE001
            _LOGGER.error("Could not create fallback shopping list on Coop: %s", e)

        return ""

    def _get_list_data(self) -> dict[str, Any] | None:
        """Find matching list data."""
        if not self.coordinator.data:
            return {"ID": self._list_id, "Name": "Inköpslista", "Products": []}

        raw = self.coordinator.data.get("shopping_lists") or []
        shopping_lists = []
        if isinstance(raw, dict):
            shopping_lists = (
                raw.get("shoppingLists") or raw.get("lists") or raw.get("items") or []
            )
        elif isinstance(raw, list):
            shopping_lists = raw

        for s_list in shopping_lists:
            if not isinstance(s_list, dict):
                continue
            lid = str(
                s_list.get("ID")
                or s_list.get("id")
                or s_list.get("shoppingListID")
                or s_list.get("shoppingListId")
                or s_list.get("listId")
                or ""
            ).strip()
            if lid == self._list_id:
                return s_list

        if self._list_id == "default_fallback" and shopping_lists:
            return shopping_lists[0]

        return {"ID": self._list_id, "Name": "Inköpslista", "Products": []}

    def _get_raw_products(self) -> list[dict[str, Any]]:
        """Return the raw product dicts for this list."""
        list_data = self._get_list_data()
        if not list_data:
            return []
        products = list_data.get("products") or list_data.get("Products") or list_data.get("items") or []
        return products if isinstance(products, list) else []

    @property
    def todo_items(self) -> list[TodoItem] | None:
        """Return current items."""
        items: list[TodoItem] = []

        for p in self._get_raw_products():
            if not isinstance(p, dict):
                continue
            p_id = str(p.get("ID") or p.get("id") or p.get("productId") or "")
            name = p.get("Name") or p.get("name") or p.get("text") or "Vara"
            is_checked = bool(p.get("Checked") or p.get("isChecked") or p.get("checked", False))
            placement = p.get("Placement") or p.get("placement") or "Övrigt"

            desc_parts: list[str] = [f"Avdelning: {placement}"]
            qty = p.get("Quantity") or p.get("quantity")
            unit = p.get("Unit") or p.get("unit")
            if qty:
                desc_parts.insert(0, f"{qty} {unit or ''}".strip())

            description = " | ".join(desc_parts)

            items.append(
                TodoItem(
                    summary=name,
                    uid=p_id,
                    status=TodoItemStatus.COMPLETED
                    if is_checked
                    else TodoItemStatus.NEEDS_ACTION,
                    description=description,
                )
            )

        return items

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra attributes including list ID and items for card compatibility."""
        attrs: dict[str, Any] = {
            "id": self._list_id,
            "shopping_list_id": self._list_id,
            "list_id": self._list_id,
            "integration": "ha_coop_sverige",
        }
        try:
            items = []
            for p in self._get_raw_products():
                if not isinstance(p, dict):
                    continue
                p_id = str(p.get("ID") or p.get("id") or p.get("productId") or "")
                name = p.get("Name") or p.get("name") or p.get("text") or "Vara"
                is_checked = bool(p.get("Checked") or p.get("isChecked") or p.get("checked", False))
                placement = p.get("Placement") or p.get("placement") or "Övrigt"
                qty = p.get("Quantity") or p.get("quantity")
                unit = p.get("Unit") or p.get("unit")
                items.append(
                    {
                        "id": p_id,
                        "summary": name,
                        "name": name,
                        "status": "completed" if is_checked else "needs_action",
                        "description": f"{str(qty) if qty not in (None, '') else ''} {unit or ''} | Avdelning: {placement}".strip(" |"),
                        "quantity": str(qty) if qty not in (None, "") else "",
                        "unit": str(unit) if unit not in (None, "") else "",
                        "placement": str(placement),
                        "category": str(placement),
                        "external_id": str(
                            p.get("ExternalIngredientID")
                            or p.get("externalIngredientID")
                            or p.get("external_id")
                            or p.get("offerIdentifier")
                            or ""
                        ),
                    }
                )
            attrs["items"] = items
        except Exception:  # noqa: BLE001
            attrs["items"] = []
        return attrs

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create item on Coop list (placement is assigned server-side)."""
        target_list_id = await self._ensure_real_list_id()
        if not target_list_id:
            _LOGGER.error("Cannot create item: No valid shopping list ID available")
            return

        raw_text = item.summary.strip()
        quantity = "1"
        unit = ""
        name = raw_text

        # Parsa mängd och enhet om det skrivs in (t.ex. "2 st mjölk")
        sorted_units = sorted(VALID_UNITS, key=len, reverse=True)
        units_pattern = "|".join(re.escape(u) for u in sorted_units)
        match = re.match(
            rf"^(\d+(?:[.,]\d+)?)\s*({units_pattern})\s+(.+)$", raw_text, re.IGNORECASE
        )
        if match:
            quantity = match.group(1).replace(",", ".")
            unit = match.group(2).lower()
            name = match.group(3).strip()
        else:
            num_match = re.match(r"^(\d+(?:[.,]\d+)?)\s+(.+)$", raw_text)
            if num_match:
                quantity = num_match.group(1).replace(",", ".")
                name = num_match.group(2).strip()

        try:
            await self.coordinator.api_client.add_item_to_shopping_list(
                shopping_list_id=target_list_id,
                name=name,
                quantity=quantity,
                unit=unit,
            )
        except Exception as err:
            raise HomeAssistantError(f"Failed to add item to Coop list: {err}") from err
        await self.coordinator.async_request_refresh()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Update item state or text (placement is server-assigned)."""
        if not item.uid:
            return

        target_list_id = await self._ensure_real_list_id()
        if not target_list_id:
            return

        list_data = self._get_list_data()
        existing_product = {}
        if list_data:
            for p in (list_data.get("products") or list_data.get("Products") or []):
                if str(p.get("ID") or p.get("id") or p.get("productId") or "") == str(item.uid):
                    existing_product = p
                    break

        is_checked = (
            (item.status == TodoItemStatus.COMPLETED)
            if item.status is not None
            else None
        )
        product_name = (
            item.summary if item.summary else existing_product.get("Name") or existing_product.get("name", "Vara")
        )

        try:
            await self.coordinator.api_client.update_item_in_shopping_list(
                shopping_list_id=target_list_id,
                product_id=item.uid,
                name=product_name,
                unit=existing_product.get("Unit") or existing_product.get("unit"),
                quantity=existing_product.get("Quantity") or existing_product.get("quantity"),
                external_ingredient_id=existing_product.get("ExternalIngredientID") or existing_product.get("externalIngredientID"),
                is_checked=is_checked,
            )
        except Exception as err:
            raise HomeAssistantError(f"Failed to update item on Coop list: {err}") from err
        await self.coordinator.async_request_refresh()

    async def async_delete_todo_item(self, uid: str) -> None:
        """Remove a single item from list."""
        await self.async_delete_todo_items([uid])

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Remove multiple items from list."""
        if not uids:
            return

        target_list_id = await self._ensure_real_list_id()
        if not target_list_id:
            return

        try:
            await self.coordinator.api_client.delete_item_from_shopping_list(
                shopping_list_id=target_list_id,
                product_id=uids,
            )
        except Exception as err:
            raise HomeAssistantError(f"Failed to delete item from Coop list: {err}") from err
        await self.coordinator.async_request_refresh()