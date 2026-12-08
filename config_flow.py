import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import selector

from .const import (
    CONF_EMAIL,
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CONF_SESSION_COOKIE,
    CONF_STORE_LEDGER_ACCOUNT,
    CONF_SUB_KEY,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SUB_KEY,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _get_user_schema(
    default_cookie: str = "",
    default_store: str = "",
    default_interval: int = DEFAULT_SCAN_INTERVAL,
) -> vol.Schema:
    """Schema for initial setup."""
    return vol.Schema(
        {
            vol.Required(CONF_SESSION_COOKIE, default=default_cookie): selector(
                {"text": {"type": "password"}}
            ),
            vol.Optional(CONF_STORE_LEDGER_ACCOUNT, default=default_store): selector(
                {"text": {"type": "text"}}
            ),
            vol.Optional(CONF_SCAN_INTERVAL, default=default_interval): selector(
                {
                    "number": {
                        "min": 10,
                        "max": 120,
                        "step": 5,
                        "unit_of_measurement": "minuter",
                    }
                }
            ),
        }
    )


def _get_options_schema(
    default_cookie: str = "",
    default_store: str = "",
    default_interval: int = DEFAULT_SCAN_INTERVAL,
) -> vol.Schema:
    """Schema for options flow."""
    return vol.Schema(
        {
            vol.Required(CONF_SESSION_COOKIE, default=default_cookie): selector(
                {"text": {"type": "password"}}
            ),
            vol.Optional(CONF_STORE_LEDGER_ACCOUNT, default=default_store): selector(
                {"text": {"type": "text"}}
            ),
            vol.Optional(CONF_SCAN_INTERVAL, default=default_interval): selector(
                {
                    "number": {
                        "min": 10,
                        "max": 120,
                        "step": 5,
                        "unit_of_measurement": "minuter",
                    }
                }
            ),
        }
    )


async def _validate_cookie(hass, session_cookie: str) -> dict[str, Any]:
    """Validate session cookie against Coop token endpoint using coop-api library."""
    from coop_api import CoopAsyncClient
    from coop_api.exceptions import CoopAuthError

    session = async_get_clientsession(hass)
    client = CoopAsyncClient(
        session=session,
        session_cookie=session_cookie,
        subscription_key=None,  # Use default
    )
    try:
        # Try to refresh token - this will validate the cookie
        await client._async_refresh_token()
        # If successful, return the token info
        return {"email": "validated"}
    except CoopAuthError:
        raise ValueError("invalid_cookie")
    except Exception as e:
        _LOGGER.error("Cookie validation failed: %s", e)
        raise
    finally:
        await client.close()


class CoopConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Coop Sverige."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            session_cookie = user_input[CONF_SESSION_COOKIE].strip()
            store_ledger = user_input.get(CONF_STORE_LEDGER_ACCOUNT, "").strip()
            scan_interval = user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

            try:
                result = await _validate_cookie(self.hass, session_cookie)
                email = result.get("email", "Okänd")
                name = f"Coop Sverige ({email})"
            except ValueError:
                errors["base"] = "invalid_cookie"
            except Exception as e:  # noqa: BLE001
                _LOGGER.error("Validation failed: %s", e)
                errors["base"] = "cannot_connect"

            if not errors:
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_SESSION_COOKIE: session_cookie,
                        CONF_STORE_LEDGER_ACCOUNT: store_ledger,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_get_user_schema(),
            errors=errors,
        )

    async def async_step_reauth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Dialog to enter new session cookie during reauth."""
        errors: dict[str, str] = {}
        conf_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])

        if user_input is not None:
            session_cookie = user_input[CONF_SESSION_COOKIE].strip()

            try:
                result = await _validate_cookie(self.hass, session_cookie)
                result.get("email", "")
            except ValueError:
                errors["base"] = "invalid_cookie"
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"

            if not errors and conf_entry:
                return self.async_update_reload_and_abort(
                    conf_entry,
                    data_updates={CONF_SESSION_COOKIE: session_cookie},
                )

        cookie = conf_entry.data.get(CONF_SESSION_COOKIE, "") if conf_entry else ""
        return self.async_show_form(
            step_id="reauth",
            data_schema=_get_user_schema(default_cookie=cookie),
            errors=errors,
        )

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm reauth."""
        errors: dict[str, str] = {}
        conf_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])

        if user_input is not None:
            session_cookie = user_input[CONF_SESSION_COOKIE].strip()

            try:
                result = await _validate_cookie(self.hass, session_cookie)
                result.get("email", "")
            except ValueError:
                errors["base"] = "invalid_cookie"
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"

            if not errors and conf_entry:
                return self.async_update_reload_and_abort(
                    conf_entry,
                    data_updates={CONF_SESSION_COOKIE: session_cookie},
                )

        cookie = conf_entry.data.get(CONF_SESSION_COOKIE, "") if conf_entry else ""
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_get_user_schema(default_cookie=cookie),
            errors=errors,
        )


class CoopOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for Coop Sverige."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            session_cookie = user_input[CONF_SESSION_COOKIE].strip()
            store_ledger = user_input.get(CONF_STORE_LEDGER_ACCOUNT, "").strip()
            scan_interval = user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

            try:
                result = await _validate_cookie(self.hass, session_cookie)
                result.get("email", "")
            except ValueError:
                errors["base"] = "invalid_cookie"
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"

            if not errors:
                return self.async_create_entry(
                    data={
                        CONF_SESSION_COOKIE: session_cookie,
                        CONF_STORE_LEDGER_ACCOUNT: store_ledger,
                        CONF_SCAN_INTERVAL: scan_interval,
                    }
                )

        cookie = self.config_entry.options.get(
            CONF_SESSION_COOKIE
        ) or self.config_entry.data.get(CONF_SESSION_COOKIE, "")
        store_ledger = self.config_entry.options.get(
            CONF_STORE_LEDGER_ACCOUNT
        ) or self.config_entry.data.get(CONF_STORE_LEDGER_ACCOUNT, "")
        scan_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL
        ) or self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

        return self.async_show_form(
            step_id="init",
            data_schema=_get_options_schema(
                default_cookie=cookie,
                default_store=store_ledger,
                default_interval=int(scan_interval),
            ),
            errors=errors,
        )


CoopBonusConfigFlow = CoopConfigFlow
CoopBonusOptionsFlowHandler = CoopOptionsFlowHandler