import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import selector

from .const import (
    CONF_SCAN_INTERVAL,
    CONF_SESSION_COOKIE,
    CONF_STORE_LEDGER_ACCOUNT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _get_schema(
    default_cookie: str = "",
    default_store: str = "",
    default_interval: int = DEFAULT_SCAN_INTERVAL,
) -> vol.Schema:
    """Schema for user, reauth and options flows."""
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


async def _validate_cookie(hass, session_cookie: str) -> None:
    """Validate session cookie via a public coop-api call."""
    from coop_api import CoopAsyncClient
    from coop_api.exceptions import CoopAuthError

    session = async_get_clientsession(hass)
    client = CoopAsyncClient(
        session=session,
        session_cookie=session_cookie,
        subscription_key=None,  # Use default
    )
    try:
        await client.get_loyalty_balance()
    except CoopAuthError as err:
        raise ValueError("invalid_cookie") from err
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
                await _validate_cookie(self.hass, session_cookie)
            except ValueError:
                errors["base"] = "invalid_cookie"
            except Exception as e:  # noqa: BLE001
                _LOGGER.error("Validation failed: %s", e)
                errors["base"] = "cannot_connect"

            if not errors:
                return self.async_create_entry(
                    title="Coop Sverige",
                    data={
                        CONF_SESSION_COOKIE: session_cookie,
                        CONF_STORE_LEDGER_ACCOUNT: store_ledger,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_get_schema(),
            errors=errors,
        )

    async def _async_reauth(
        self, step_id: str, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        conf_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])

        if user_input is not None:
            session_cookie = user_input[CONF_SESSION_COOKIE].strip()
            try:
                await _validate_cookie(self.hass, session_cookie)
            except ValueError:
                errors["base"] = "invalid_cookie"
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"

            if not errors and conf_entry:
                # Options cookie would shadow data on next setup
                # (__init__ prefers options), so drop it there too.
                new_options = {
                    k: v
                    for k, v in conf_entry.options.items()
                    if k != CONF_SESSION_COOKIE
                }
                self.hass.config_entries.async_update_entry(
                    conf_entry, options=new_options
                )
                return self.async_update_reload_and_abort(
                    conf_entry,
                    data_updates={CONF_SESSION_COOKIE: session_cookie},
                )

        cookie = conf_entry.data.get(CONF_SESSION_COOKIE, "") if conf_entry else ""
        return self.async_show_form(
            step_id=step_id,
            data_schema=_get_schema(default_cookie=cookie),
            errors=errors,
        )

    async def async_step_reauth(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Dialog to enter new session cookie during reauth."""
        return await self._async_reauth("reauth", user_input)

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm reauth."""
        return await self._async_reauth("reauth_confirm", user_input)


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
                await _validate_cookie(self.hass, session_cookie)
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
            data_schema=_get_schema(
                default_cookie=cookie,
                default_store=store_ledger,
                default_interval=int(scan_interval),
            ),
            errors=errors,
        )
