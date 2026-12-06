"""Sensors for Coop Sverige."""

import logging
from datetime import datetime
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
            translation_key="intjanad_bonus_12_man",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopBonusPointsSensor(
            coordinator=coordinator,
            translation_key="intjanad_bonus_poang_12_man",
            state_class=SensorStateClass.TOTAL_INCREASING,
        ),
        CoopBonusLevelSensor(
            coordinator=coordinator,
            translation_key="bonus_niva",
        ),
        CoopNextBonusLevelSensor(
            coordinator=coordinator,
            translation_key="nasta_bonus_niva",
        ),
        CoopProgressToNextLevelSensor(
            coordinator=coordinator,
            translation_key="framsteg_till_nasta_niva",
            native_unit_of_measurement="%",
            state_class=SensorStateClass.MEASUREMENT,
        ),
        CoopPointsExpiringSoonSensor(
            coordinator=coordinator,
            translation_key="poang_som_snart_utar",
            state_class=SensorStateClass.MEASUREMENT,
        ),
        CoopMemberPriceSavingsSensor(
            coordinator=coordinator,
            translation_key="medlemsrabatter_12_man",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopTotalSavingsSensor(
            coordinator=coordinator,
            translation_key="total_besparing_12_man",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopExtraBonusSensor(
            coordinator=coordinator,
            translation_key="extrabonus_12_man",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopShoppingListsSensor(
            coordinator=coordinator,
            translation_key="inkopslistor",
        ),
        CoopActiveOffersSensor(
            coordinator=coordinator,
            translation_key="aktiva_personliga_erbjudanden",
            native_unit_of_measurement="st",
        ),
        CoopStoreOffersSensor(
            coordinator=coordinator,
            translation_key="butiks_erbjudanden",
        ),
        CoopPrimaryStoreSensor(
            coordinator=coordinator,
            translation_key="coop_butik",
        ),
        # New sensors from API data
        CoopMonthlyBonusSensor(
            coordinator=coordinator,
            translation_key="manadsbonus",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="SEK",
            state_class=SensorStateClass.TOTAL,
        ),
        CoopMonthlyBonusPointsSensor(
            coordinator=coordinator,
            translation_key="manadsbonus_poang",
            state_class=SensorStateClass.TOTAL_INCREASING,
        ),
        CoopExtraBonusPointsSensor(
            coordinator=coordinator,
            translation_key="extrabonus_poang",
            state_class=SensorStateClass.TOTAL_INCREASING,
        ),
        CoopMemberPricePointsSensor(
            coordinator=coordinator,
            translation_key="medlemsrabatter_poang",
            state_class=SensorStateClass.TOTAL_INCREASING,
        ),
        CoopTotalShoppingItemsSensor(
            coordinator=coordinator,
            translation_key="totala_inkopsvaror",
        ),
        CoopUncheckedShoppingItemsSensor(
            coordinator=coordinator,
            translation_key="opmarkerade_inkopsvaror",
        ),
        CoopLastLoginSensor(
            coordinator=coordinator,
            translation_key="senaste_inloggning",
        ),
        CoopMemberIdSensor(
            coordinator=coordinator,
            translation_key="medlems_id",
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
        return f"{self.coordinator.config_entry.entry_id}_intjanad_bonus_12_man"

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
        return self.coordinator.data.get("bonus_earned_last_12_months")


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
        return f"{self.coordinator.config_entry.entry_id}_intjanad_bonus_poang_12_man"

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
        return self.coordinator.data.get("points_earned_last_12_months")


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
        return f"{self.coordinator.config_entry.entry_id}_bonus_niva"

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
        current_level = self.coordinator.data.get("current_bonus_level")
        if current_level:
            return current_level.get("label")
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        if not self.coordinator.data:
            return {}
        current_level = self.coordinator.data.get("current_bonus_level")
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
        return f"{self.coordinator.config_entry.entry_id}_nasta_bonus_niva"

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
        next_level = self.coordinator.data.get("next_bonus_level")
        if next_level:
            return next_level.get("label")
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        if not self.coordinator.data:
            return {}
        next_level = self.coordinator.data.get("next_bonus_level")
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
        return f"{self.coordinator.config_entry.entry_id}_framsteg_till_nasta_niva"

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
        next_level = self.coordinator.data.get("next_bonus_level")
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
        return f"{self.coordinator.config_entry.entry_id}_poang_som_snart_utar"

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
        return self.coordinator.data.get("points_expiring_soon")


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
        return f"{self.coordinator.config_entry.entry_id}_medlemsrabatter_12_man"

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
        return self.coordinator.data.get("member_price_savings_last_12_months")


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
        return f"{self.coordinator.config_entry.entry_id}_total_besparing_12_man"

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
        return self.coordinator.data.get("total_savings_last_12_months")


class CoopExtraBonusSensor(CoordinatorEntity, SensorEntity):
    """Sensor for extra bonus in the last 12 months."""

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
        return f"{self.coordinator.config_entry.entry_id}_extrabonus_12_man"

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
        return self.coordinator.data.get("extra_bonus_kr")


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
        return f"{self.coordinator.config_entry.entry_id}_inkopslistor"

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
        return f"{self.coordinator.config_entry.entry_id}_aktiva_personliga_erbjudanden"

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
        # Include full offer data so custom cards can access all fields
        # (heading, name, descriptionHeader, descriptionBody, discount, discountTerm,
        #  footerLimitationText, footerValidityEndDate, dealScoringType, imageUrl, etc.)
        def normalize_offers(offers_list):
            normalized = []
            for offer in offers_list:
                if not isinstance(offer, dict):
                    continue
                # Raw API data: identifier, status, offer: {title, name, description, Display, heading, descriptionHeader, descriptionBody, discount, discountTerm, footerLimitationText, footerValidityEndDate, dealScoringType, imageUrl, ...}
                offer_data = offer.get("offer") or {}
                # Pass through ALL offer data plus the top-level identifier/status
                normalized_offer = {**offer_data, "identifier": offer.get("identifier") or offer.get("id") or offer_data.get("identifier") or "", "status": offer.get("status")}
                normalized.append(normalized_offer)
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
        return f"{self.coordinator.config_entry.entry_id}_butiks_erbjudanden"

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


class CoopPrimaryStoreSensor(CoordinatorEntity, SensorEntity):
    """Sensor for primary store info with opening hours and holiday warnings."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:store"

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
        return f"{self.coordinator.config_entry.entry_id}_primary_store_info"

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
        """Return the name of the primary store."""
        if not self.coordinator.data:
            return None
        store_info = self.coordinator.data.get("primary_store_info")
        if store_info:
            return store_info.get("name")
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return store info including opening hours and holiday warnings."""
        if not self.coordinator.data:
            return {}
        store_info = self.coordinator.data.get("primary_store_info") or {}

        # Build opening hours string
        opening_hours = store_info.get("openingHours") or store_info.get("openingHoursRegular") or {}
        opening_hours_str = ""
        if opening_hours:
            days_order = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
            day_names = {
                "monday": "Måndag",
                "tuesday": "Tisdag",
                "wednesday": "Onsdag",
                "thursday": "Torsdag",
                "friday": "Fredag",
                "saturday": "Lördag",
                "sunday": "Söndag",
            }
            parts = []
            for day in days_order:
                hours = opening_hours.get(day)
                if hours:
                    parts.append(f"{day_names[day]}: {hours}")
            opening_hours_str = "; ".join(parts)

        # Build holiday warnings
        holiday_hours = store_info.get("holidayOpeningHours") or store_info.get("specialOpeningHours") or []
        upcoming_holiday_warnings = []
        now = datetime.now()
        for holiday in holiday_hours:
            if not isinstance(holiday, dict):
                continue
            date_str = holiday.get("date") or holiday.get("validFrom")
            if date_str:
                try:
                    holiday_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    if holiday_date >= now:
                        description = holiday.get("description") or holiday.get("name") or "Avvikande öppettider"
                        opening_hours_holiday = holiday.get("openingHours") or holiday.get("hours") or ""
                        upcoming_holiday_warnings.append({
                            "date": date_str,
                            "description": description,
                            "openingHours": opening_hours_holiday,
                        })
                except (ValueError, TypeError):
                    pass

        return {
            "primary_store_info": store_info,
            "upcoming_holiday_warnings": upcoming_holiday_warnings,
            "store_id": store_info.get("ledgerAccountNumber") or store_info.get("id") or "",
            "address": store_info.get("address") or store_info.get("street") or "",
            "city": store_info.get("city") or store_info.get("postalCity") or "",
            "postal_code": store_info.get("postalCode") or store_info.get("zipCode") or "",
            "phone": store_info.get("phone") or store_info.get("telephone") or "",
            "email": store_info.get("email") or "",
            "services": store_info.get("services") or [],
            "amenities": store_info.get("amenities") or [],
            "opening_hours": opening_hours_str,
            "opening_hours_raw": opening_hours,
            "concept": store_info.get("concept") or store_info.get("storeConcept") or "",
            "store_type": store_info.get("type") or store_info.get("storeType") or "",
        }


class CoopMonthlyBonusSensor(CoordinatorEntity, SensorEntity):
    """Sensor for monthly bonus in SEK."""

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
        self._attr_native_unit_of_measurement = native_unit_of_measurement
        self._attr_state_class = state_class

    @property
    def unique_id(self) -> str:
        """Return a unique ID."""
        return f"{self.coordinator.config_entry.entry_id}_manadsbonus"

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
        return float(self.coordinator.data.get("monthly_bonus_kr", 0.0))


class CoopMonthlyBonusPointsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for monthly bonus points."""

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
        return f"{self.coordinator.config_entry.entry_id}_manadsbonus_poang"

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
        return int(self.coordinator.data.get("monthly_bonus_points", 0))


class CoopExtraBonusPointsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for extra bonus points."""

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
        return f"{self.coordinator.config_entry.entry_id}_extrabonus_poang"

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
        return int(self.coordinator.data.get("extra_bonus_points", 0))


class CoopMemberPricePointsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for member price points."""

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
        return f"{self.coordinator.config_entry.entry_id}_medlemsrabatter_poang"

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
        return int(self.coordinator.data.get("member_prices_points", 0))


class CoopTotalShoppingItemsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for total shopping items."""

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
        return f"{self.coordinator.config_entry.entry_id}_totala_inkopsvaror"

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
        return int(self.coordinator.data.get("total_shopping_items", 0))


class CoopUncheckedShoppingItemsSensor(CoordinatorEntity, SensorEntity):
    """Sensor for unchecked shopping items."""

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
        return f"{self.coordinator.config_entry.entry_id}_opmarkerade_inkopsvaror"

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
        return int(self.coordinator.data.get("unchecked_shopping_items", 0))


class CoopLastLoginSensor(CoordinatorEntity, SensorEntity):
    """Sensor for last login."""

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
        return f"{self.coordinator.config_entry.entry_id}_senaste_inloggning"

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
        return self.coordinator.data.get("last_login")


class CoopMemberIdSensor(CoordinatorEntity, SensorEntity):
    """Sensor for member ID."""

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
        return f"{self.coordinator.config_entry.entry_id}_medlems_id"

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
        return self.coordinator.data.get("member_id")


