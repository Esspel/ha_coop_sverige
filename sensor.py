"""Sensors for Coop Sverige."""

import logging
from typing import Any

from coop_api.parsers import parse_store_deals as _parse_store_deals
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

_LOGGER = logging.getLogger(__name__)


def parse_store_deals(raw_data: Any) -> list[dict[str, Any]]:
    """Parse deals and sorting groups into structured list.

    This is a thin wrapper around coop_api.parsers.parse_store_deals
    to maintain backwards compatibility with existing code.
    """
    # Convert Deal dataclass objects to dicts for backwards compatibility
    deals = _parse_store_deals(raw_data)
    return [deal.to_dict() for deal in deals]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Coop Sverige sensors from a config entry."""
    coordinator: CoopCoordinator = entry.runtime_data

    # Sparat/tjänat senast 12 månaderna (kr) + övriga aktiva
    sensors: list[SensorEntity] = [
        CoopBonusSensor(
            coordinator=coordinator,
            translation_key="bonus_earned_last_12_months",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopBonusPointsSensor(
            coordinator=coordinator,
            translation_key="bonus_points_earned_last_12_months",
            state_class=SensorStateClass.TOTAL_INCREASING,
        ),
        CoopBonusLevelSensor(
            coordinator=coordinator,
            translation_key="bonus_level",
        ),
        CoopNextBonusLevelSensor(
            coordinator=coordinator,
            translation_key="next_bonus_level",
        ),
        CoopProgressToNextLevelSensor(
            coordinator=coordinator,
            translation_key="progress_to_next_bonus_level",
            native_unit_of_measurement="%",
            state_class=SensorStateClass.MEASUREMENT,
        ),
        CoopPointsExpiringSoonSensor(
            coordinator=coordinator,
            translation_key="points_expiring_soon",
            state_class=SensorStateClass.MEASUREMENT,
        ),
        CoopMemberPriceSavingsSensor(
            coordinator=coordinator,
            translation_key="member_price_savings_last_12_months",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopTotalSavingsSensor(
            coordinator=coordinator,
            translation_key="total_savings_last_12_months",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopShoppingListsSensor(
            coordinator=coordinator,
            translation_key="shopping_lists",
        ),
        CoopActiveOffersSensor(
            coordinator=coordinator,
            translation_key="active_personal_offers",
            native_unit_of_measurement="st",
        ),
        CoopStoreOffersSensor(
            coordinator=coordinator,
            translation_key="store_offers",
        ),
    ]

    async_add_entities(sensors)


class CoopBonusSensor(CoordinatorEntity, SensorEntity):
    """Sensor for bonus earned in the last 12 months."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        device_class: SensorDeviceClass | None = None,
        native_unit_of_measurement: str | None = None,
        state_class: SensorStateClass | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = native_unit_of_measurement
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_bonus_earned_12m"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        return bonus_info.get("bonus_earned_last_12_months")


class CoopBonusPointsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for bonus points earned in the last 12 months."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        state_class: SensorStateClass | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_bonus_points_12m"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> int | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        return bonus_info.get("points_earned_last_12_months")


class CoopBonusLevelSensor(CoordinatorEntity, SensorEntity):
    """Sensor for current bonus level."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_bonus_level"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> str | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        current_level = bonus_info.get("current_bonus_level")
        if current_level:
            return current_level.get("label")
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        if not self.coordinator.data:
            return {}
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        current_level = bonus_info.get("current_bonus_level")
        if current_level:
            return {
                "amount_required": current_level.get("amount_required"),
                "amount_remaining": current_level.get("amount_remaining"),
                "percentage": current_level.get("percentage"),
                "monetary_earnings": current_level.get("monetary_earnings"),
            }
        return {}


class CoopNextBonusLevelSensor(CoordinatorEntity, SensorEntity):
    """Sensor for next bonus level."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_next_bonus_level"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> str | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        next_level = bonus_info.get("next_bonus_level")
        if next_level:
            return next_level.get("label")
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        if not self.coordinator.data:
            return {}
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        next_level = bonus_info.get("next_bonus_level")
        if next_level:
            return {
                "amount_required": next_level.get("amount_required"),
                "amount_remaining": next_level.get("amount_remaining"),
                "percentage": next_level.get("percentage"),
                "monetary_earnings": next_level.get("monetary_earnings"),
            }
        return {}


class CoopProgressToNextLevelSensor(CoordinatorEntity, SensorEntity):
    """Sensor for progress to next bonus level."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        native_unit_of_measurement: str | None = None,
        state_class: SensorStateClass | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_native_unit_of_measurement = native_unit_of_measurement
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_progress_to_next_level"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        next_level = bonus_info.get("next_bonus_level")
        if next_level:
            return next_level.get("percentage")
        return None


class CoopPointsExpiringSoonSensor(CoordinatorEntity, SensorEntity):
    """Sensor for points expiring soon."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        state_class: SensorStateClass | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_points_expiring_soon"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> int | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        return bonus_info.get("points_expiring_soon")


class CoopMemberPriceSavingsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for member price savings in the last 12 months."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        device_class: SensorDeviceClass | None = None,
        native_unit_of_measurement: str | None = None,
        state_class: SensorStateClass | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = native_unit_of_measurement
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_member_price_savings_12m"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        return bonus_info.get("member_price_savings_last_12_months")


class CoopTotalSavingsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for total savings in the last 12 months."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        device_class: SensorDeviceClass | None = None,
        native_unit_of_measurement: str | None = None,
        state_class: SensorStateClass | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = native_unit_of_measurement
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_total_savings_12m"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        bonus_info = self.coordinator.data.get("bonus_info") or {}
        return bonus_info.get("total_savings_last_12_months")


class CoopShoppingListsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for number of shopping lists."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_shopping_lists"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> int:
        """Return the number of shopping lists."""
        if not self.coordinator.data:
            return 0
        shopping_lists = self.coordinator.data.get("shopping_lists") or []
        if isinstance(shopping_lists, dict):
            shopping_lists = (
                shopping_lists.get("shoppingLists") or shopping_lists.get("lists") or []
            )
        return len(shopping_lists) if isinstance(shopping_lists, list) else 0


class CoopActiveOffersSensor(CoordinatorEntity, SensorEntity):
    """Sensor for number of active personal offers."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
        native_unit_of_measurement: str | None = None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._attr_native_unit_of_measurement = native_unit_of_measurement

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_active_offers"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> int:
        """Return the number of active personal offers."""
        if not self.coordinator.data:
            return 0
        offers = self.coordinator.data.get("active_personal_offers") or []
        return len(offers) if isinstance(offers, list) else 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes for frontend cards."""
        if not self.coordinator.data:
            return {}
        active_offers = self.coordinator.data.get("active_personal_offers") or []
        inactive_offers = self.coordinator.data.get("inactive_personal_offers") or []
        personal_offers = self.coordinator.data.get("personal_offers") or []

        # Normalize offers for frontend card compatibility
        # Card expects: name, identifier, status (or nested under offer: offer.name, offer.identifier, offer.status)
        def normalize_offers(offers_list):
            normalized = []
            for offer in offers_list:
                if not isinstance(offer, dict):
                    continue
                # Raw API data may have: identifier, status, offer: {title, name, description, Display}
                offer_data = offer.get("offer") or {}
                normalized.append({
                    "identifier": offer.get("identifier") or offer.get("id") or "",
                    "status": offer.get("status"),
                    "offer": {
                        "name": offer_data.get("title") or offer_data.get("name") or "",
                        "title": offer_data.get("title") or offer_data.get("name") or "",
                        "description": offer_data.get("description") or offer_data.get("Display") or "",
                        "identifier": offer_data.get("identifier") or offer.get("identifier") or offer.get("id") or "",
                    }
                })
            return normalized

        return {
            "active_offers": normalize_offers(active_offers),
            "inactive_offers": normalize_offers(inactive_offers),
            "all_offers": normalize_offers(personal_offers),
        }


class CoopStoreOffersSensor(CoordinatorEntity, SensorEntity):
    """Sensor for store offers."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CoopCoordinator,
        translation_key: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_store_offers"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            name="Coop Sverige",
            manufacturer="Coop Sverige",
        )

    @property
    def native_value(self) -> int:
        """Return the number of store offers."""
        if not self.coordinator.data:
            return 0
        offers = self.coordinator.data.get("primary_store_offers")
        if offers:
            deals = parse_store_deals(offers)
            return len(deals)
        return 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes for frontend cards."""
        if not self.coordinator.data:
            return {}
        offers = self.coordinator.data.get("primary_store_offers")
        if offers:
            deals = parse_store_deals(offers)
            return {"deals": deals}
        return {}