"""Constants for the Coop Sverige integration."""

from coop_api.config import (
    API_BASE,
    API_V1,
    API_V2,
    API_V3,
    API_V4,
    DEFAULT_SUB_KEY,
    OFFERS_BASE,
    PERSONAL_OFFERS_BASE,
    RECEIPT_SUB_KEY,
    SHOPPING_LIST_BASE,
    STORE_BASE,
    STORE_SUB_KEY,
    TOKEN_URL,
    VALID_PLACEMENTS,
    VALID_UNITS,
)

DOMAIN = "ha_coop_sverige"

CONF_SESSION_COOKIE = "session_cookie"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_EMAIL = "email"
CONF_NAME = "name"
CONF_SUB_KEY = "ocp_apim_subscription_key"
CONF_STORE_LEDGER_ACCOUNT = "store_ledger_account"
CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 30

CLIENT_ID = "coopse_prod"

# Supported Home Assistant platforms
PLATFORMS = ["sensor", "todo"]

# Services
SERVICE_ADD_ITEM = "add_item"
SERVICE_UPDATE_ITEM = "update_item"
SERVICE_DELETE_ITEM = "delete_item"
SERVICE_CLEAR_COMPLETED = "clear_completed"
SERVICE_CREATE_SHOPPING_LIST = "create_shopping_list"
SERVICE_DELETE_SHOPPING_LIST = "delete_shopping_list"
SERVICE_GET_STORE_INFO = "get_store_info"
SERVICE_GET_STORE_OFFERS = "get_store_offers"
SERVICE_GET_PERSONAL_OFFERS = "get_personal_offers"
SERVICE_ACTIVATE_OFFER = "activate_offer"
SERVICE_ADD_OFFER_TO_SHOPPING_LIST = "add_offer_to_shopping_list"
SERVICE_SEARCH_RECIPES = "search_recipes"
SERVICE_GET_SHOPPING_LISTS = "get_shopping_lists"
SERVICE_GET_PURCHASE_HISTORY = "get_purchase_history"

# Attributes
ATTR_ENTRY_ID = "entry_id"
ATTR_NAME = "name"
ATTR_QUANTITY = "quantity"
ATTR_UNIT = "unit"
ATTR_PLACEMENT = "placement"
ATTR_IS_CHECKED = "is_checked"
ATTR_STORE_ID = "store_id"
ATTR_OFFER_IDENTIFIER = "offer_identifier"