import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .client import CoopAPIClient
from .const import CONF_SESSION_COOKIE, CONF_SUB_KEY, DEFAULT_SUB_KEY, DOMAIN, PLATFORMS
from .coordinator import CoopCoordinator
from .services import async_setup_services

# Mapping from old sensor unique_ids to new translation_key-based unique_ids
# This enables entity migration when users upgrade from the old integration version
OLD_SENSOR_MIGRATION = {
    # Old key-based sensors → new translation_key-based sensors
    # The old sensors used entry_id as prefix with the key name
    # The new sensors use entry_id as prefix with translation_key-like names (Swedish)
    "total_kr": "intjanad_bonus_12_man",
    "total_points": "intjanad_bonus_poang_12_man",
    "monthly_bonus_kr": "monthly_bonus_kr",
    "monthly_bonus_points": "monthly_bonus_points",
    "member_prices_kr": "medlemsrabatter_12_man",
    "member_prices_points": "medlemsrabatter_12_man",  # Same data
    "extra_bonus_kr": "extrabonus_12_man",
    "extra_bonus_points": "extra_bonus_points",
    "next_level_kr": "nasta_bonus_niva",
    "last_login": "last_login",
    "member_id": "member_id",
    # Shopping list related
    "shopping_lists_summary": "inkopslistor",
    # Old sensors that had no direct equivalent (will be removed)
    "active_personal_offers": "aktiva_personliga_erbjudanden",
    "favorite_store": "favorite_store",  # No longer a sensor
    "store_deals": "butiks_erbjudanden",
}

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Coop Sverige component."""
    hass.data.setdefault(DOMAIN, {})
    # Exponera mappen 'www' inne i custom_componenten via en egen URL-sökväg
    www_dir = Path(__file__).parent / "www"
    if www_dir.exists():
        await hass.http.async_register_static_paths([
            StaticPathConfig("/ha_coop_sverige_static", str(www_dir), cache_headers=False)
        ])
    await async_setup_services(hass)
    return True



async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Coop Sverige from a config entry."""
    session_cookie = (
        entry.options.get(CONF_SESSION_COOKIE) or entry.data[CONF_SESSION_COOKIE]
    )
    sub_key = (
        entry.options.get(CONF_SUB_KEY)
        or entry.data.get(CONF_SUB_KEY)
        or DEFAULT_SUB_KEY
    )

    client = CoopAPIClient(
        session=async_get_clientsession(hass),
        session_cookie=session_cookie,
        sub_key=sub_key,
    )

    # Skicka med entry=entry för att ställbart intervall och manuellt butiksnummer ska fungera
    coordinator = CoopCoordinator(
        hass=hass,
        api_client=client,
        entry=entry,
    )
        
    # Fetch initial data
    await coordinator.async_config_entry_first_refresh()

    # Store coordinator for access
    hass.data[DOMAIN][entry.entry_id] = coordinator
    entry.runtime_data = coordinator

   # Explicitly register member device in Home Assistant Device Registry
    dev_reg = dr.async_get(hass)
    dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title or "Coop integration",
        manufacturer="Coop Sverige Unofficial",
        model="Unofficial",
        entry_type=dr.DeviceEntryType.SERVICE,
        configuration_url="https://github.com/Esspel/ha_coop_sverige",
    )

    # Forward to platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Migrate old sensor entities to new unique_ids
    await _migrate_old_entities(hass, entry)


async def _migrate_old_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Migrate old sensor entities to new unique_ids."""
    entity_reg = er.async_get(hass)
    entry_id = entry.entry_id

    for old_suffix, new_suffix in OLD_SENSOR_MIGRATION.items():
        old_unique_id = f"{entry_id}_{old_suffix}"
        new_unique_id = f"{entry_id}_{new_suffix}"

        # Check if old entity exists
        old_entity_id = entity_reg.async_get_entity_id("sensor", DOMAIN, old_unique_id)
        if old_entity_id:
            # Check if new entity already exists (avoid conflicts)
            new_entity_id = entity_reg.async_get_entity_id("sensor", DOMAIN, new_unique_id)
            if new_entity_id:
                _LOGGER.debug(
                    "New entity %s already exists, removing old entity %s",
                    new_entity_id,
                    old_entity_id,
                )
                entity_reg.async_remove(old_entity_id)
            elif old_suffix in ("favorite_store", "member_id", "last_login"):
                # These sensors no longer exist in the new version
                # They will be removed from the registry
                _LOGGER.info(
                    "Removing obsolete entity %s (unique_id: %s) - no longer supported",
                    old_entity_id,
                    old_unique_id,
                )
                entity_reg.async_remove(old_entity_id)
            else:
                _LOGGER.info(
                    "Migrating entity %s from unique_id %s to %s",
                    old_entity_id,
                    old_unique_id,
                    new_unique_id,
                )
                entity_reg.async_update_entity(old_entity_id, new_unique_id=new_unique_id)

    # Listen for options updates
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
