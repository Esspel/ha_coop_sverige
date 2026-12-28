"""Services for the Coop Sverige integration."""
import logging
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

try:
    from homeassistant.core import SupportsResponse

    OPTIONAL_RESPONSE = SupportsResponse.OPTIONAL
except ImportError:
    OPTIONAL_RESPONSE = None

from coop_api.parsers import parse_store_deals

from .const import (
    ATTR_AMOUNT,
    ATTR_ARTICLE_ID,
    ATTR_AUTHOR_NAME,
    ATTR_BEHAVIOR_TYPE,
    ATTR_BODY,
    ATTR_CARD_ID,
    ATTR_CODE,
    ATTR_COMMENT,
    ATTR_EANS,
    ATTR_ENTRY_ID,
    ATTR_FROM_DATE,
    ATTR_IDS,
    ATTR_INCLUDE_FLYERS,
    ATTR_INGREDIENTS,
    ATTR_IS_CHECKED,
    ATTR_LEDGER_ID,
    ATTR_LEVELS,
    ATTR_LIST_ID,
    ATTR_MONTH,
    ATTR_NAME,
    ATTR_OFFER_IDENTIFIER,
    ATTR_PAGE,
    ATTR_PAYLOAD,
    ATTR_PLACEMENT,
    ATTR_PRODUCT_ID,
    ATTR_PRODUCT_IDS,
    ATTR_PRODUCTS,
    ATTR_QUANTITY,
    ATTR_QUERY,
    ATTR_QUICK_SEARCH,
    ATTR_RATING,
    ATTR_RECIPE_ID,
    ATTR_SIZE,
    ATTR_SOCIAL_SECURITY_NUMBER,
    ATTR_STORE_ID,
    ATTR_STORE_IDS,
    ATTR_TAKE,
    ATTR_TO_DATE,
    ATTR_UNIT,
    ATTR_YEAR,
    DOMAIN,
    SERVICE_ACTIVATE_OFFER,
    SERVICE_ADD_CONNECTED_CARD,
    SERVICE_ADD_FAVORITE_PRODUCT,
    SERVICE_ADD_FAVORITE_STORE,
    SERVICE_ADD_HOUSEHOLD_MEMBER,
    SERVICE_ADD_ITEM,
    SERVICE_ADD_OFFER_TO_SHOPPING_LIST,
    SERVICE_ADD_RECIPE_TO_SHOPPING_LIST,
    SERVICE_ADD_RECIPE_TO_SMART_LIST,
    SERVICE_AUTOCOMPLETE,
    SERVICE_CLEAR_COMPLETED,
    SERVICE_CREATE_DEFAULT_PROFILE,
    SERVICE_CREATE_SHOPPING_LIST,
    SERVICE_DELETE_CONNECTED_CARD,
    SERVICE_DELETE_ITEM,
    SERVICE_DELETE_SHOPPING_LIST,
    SERVICE_GET_ARTICLE_SUSTAINABILITY,
    SERVICE_GET_ASSOCIATIONS,
    SERVICE_GET_BASKET_RECOMMENDATIONS,
    SERVICE_GET_BONUS_TRANSACTIONS,
    SERVICE_GET_COMPLEMENTARY_RECOMMENDATIONS,
    SERVICE_GET_CONNECTED_CARDS,
    SERVICE_GET_CONSUMPTION,
    SERVICE_GET_CONSUMPTION_PEER,
    SERVICE_GET_CURRENT_USER,
    SERVICE_GET_CUSTOMER_DATA,
    SERVICE_GET_ELIGIBLE_FOR_POINTS,
    SERVICE_GET_EXPIRING_POINTS,
    SERVICE_GET_FAVORITE_PRODUCTS,
    SERVICE_GET_FAVORITE_RECIPES,
    SERVICE_GET_GROUPED_RECOMMENDATIONS,
    SERVICE_GET_HEALTH_SUMMARY,
    SERVICE_GET_HOUSEHOLD,
    SERVICE_GET_MONTHLY_EARNINGS,
    SERVICE_GET_MY_RECIPE_RATING,
    SERVICE_GET_PERSONAL_OFFERS,
    SERVICE_GET_POINT_TRANSACTIONS,
    SERVICE_GET_POINT_WITHDRAWALS,
    SERVICE_GET_POINTS_MATRIX,
    SERVICE_GET_POPULAR_RECOMMENDATIONS,
    SERVICE_GET_PREVIOUS_SUMMARY,
    SERVICE_GET_PRODUCT_PROMOTIONS,
    SERVICE_GET_PROFILE,
    SERVICE_GET_PURCHASE_HISTORY,
    SERVICE_GET_RECENT_RECIPE_RECOMMENDATIONS,
    SERVICE_GET_RECENT_RECOMMENDATIONS,
    SERVICE_GET_RECIPE_CATEGORIES_BY_ID,
    SERVICE_GET_RECIPE_CATEGORY_LIST,
    SERVICE_GET_RECIPE_COMMENTS,
    SERVICE_GET_RECIPE_RATING,
    SERVICE_GET_RELATED_PRODUCTS,
    SERVICE_GET_RELATED_PRODUCTS_MULTIPLE,
    SERVICE_GET_SHOPPING_LISTS,
    SERVICE_GET_SMART_SHOPPING_LIST,
    SERVICE_GET_SMART_SHOPPING_LISTS,
    SERVICE_GET_STORE_CAMPAIGN_PAGE,
    SERVICE_GET_STORE_INFO,
    SERVICE_GET_STORE_OFFERS,
    SERVICE_GET_STORE_SUB_PAGES,
    SERVICE_GET_STORES_BY_IDS,
    SERVICE_GET_SUGGESTED_LIST,
    SERVICE_GET_TIMELINE_SUMMARY,
    SERVICE_GET_VOUCHER_DETAILS,
    SERVICE_PURCHASE_OFFER,
    SERVICE_RATE_RECIPE,
    SERVICE_REMOVE_FAVORITE_PRODUCT,
    SERVICE_REMOVE_FAVORITE_RECIPE,
    SERVICE_REMOVE_FAVORITE_STORE,
    SERVICE_REMOVE_RECIPE_FROM_SMART_LIST,
    SERVICE_RENAME_SMART_SHOPPING_LIST,
    SERVICE_SAVE_FAVORITE_RECIPE,
    SERVICE_SAVE_RECIPE_COMMENT,
    SERVICE_SAVE_SUGGESTED_LIST,
    SERVICE_SEARCH_ENTITIES,
    SERVICE_SEARCH_ENTITIES_BY_ATTRIBUTE,
    SERVICE_SEARCH_ENTITIES_BY_ID,
    SERVICE_SEARCH_INGREDIENTS,
    SERVICE_SEARCH_POINTSHOP,
    SERVICE_SEARCH_POINTSHOP_BY_ID,
    SERVICE_SEARCH_PRODUCTS,
    SERVICE_SEARCH_RECIPES,
    SERVICE_SEARCH_RECIPES_BY_EAN,
    SERVICE_SEARCH_STORES_QUERY,
    SERVICE_UPDATE_ITEM,
    SERVICE_UPDATE_PROFILE,
    VALID_UNITS,
)
from .coordinator import CoopCoordinator

_LOGGER = logging.getLogger(__name__)


def _recipe_rating(item_data: dict[str, Any]) -> float | None:
    """Parse average rating tolerantly (API may send str or missing key)."""
    raw = (
        item_data.get("average_rating")
        or item_data.get("averageRating")
        or item_data.get("rating")
    )
    try:
        return float(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def normalize_unit(unit: str | None) -> str:
    """Normalize unit string against valid Coop API values."""
    if not unit:
        return ""
    cleaned = unit.strip().lower()
    for valid in VALID_UNITS:
        if cleaned == valid.lower():
            return valid
    return unit.strip()



def _extract_list_id(data: dict[str, Any]) -> str:
    """Extract shopping list ID across known Coop API key variants."""
    return str(
        data.get("id")
        or data.get("shoppingListID")
        or data.get("shoppingListId")
        or data.get("listId")
        or data.get("ID")
        or ""
    )


def _extract_product_id(data: dict[str, Any]) -> str:
    """Extract product ID across known Coop API key variants."""
    return str(
        data.get("id")
        or data.get("productId")
        or data.get("ID")
        or ""
    )


def _to_dict(item: Any) -> Any:
    """Return model_dump() for pydantic models, else the item unchanged."""
    return item.model_dump() if hasattr(item, "model_dump") else item


def _offer_matches(candidate: dict[str, Any], identifier: str) -> bool:
    """Match a personal-offer dict by hex identifier or numeric offer id.

    Coordinator stores PersonalOffer.model_dump() dicts: the numeric id
    lives in offer_data/raw.offer, NOT at top level — top-level-only
    matching missed every id-based lookup.
    """
    offer_data = candidate.get("offer_data") or candidate.get("offer") or {}
    raw_offer = ((candidate.get("raw") or {}).get("offer") if isinstance(candidate.get("raw"), dict) else None) or {}
    ids = [
        candidate.get("identifier"),
        candidate.get("id"),
        offer_data.get("id") if isinstance(offer_data, dict) else None,
        offer_data.get("identifier") if isinstance(offer_data, dict) else None,
        raw_offer.get("id") if isinstance(raw_offer, dict) else None,
    ]
    return any(v is not None and str(v) == str(identifier) for v in ids)


def _extract_lists_container(raw: Any) -> list[dict[str, Any]]:
    """Normalize raw shopping lists payload into a list of dicts."""
    if isinstance(raw, dict):
        items = raw.get("shoppingLists") or raw.get("lists") or raw.get("items") or []
    elif isinstance(raw, list):
        items = raw
    else:
        items = []
    return [d for d in (_to_dict(i) for i in items) if isinstance(d, dict)]

SCHEMA_ADD_ITEM = vol.Schema(
    {
        vol.Required(ATTR_NAME): cv.string,
        vol.Optional(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_QUANTITY, default="1"): cv.string,
        vol.Optional(ATTR_UNIT, default=""): cv.string,
        vol.Optional(ATTR_PLACEMENT, default=""): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_UPDATE_ITEM = vol.Schema(
    {
        vol.Required(ATTR_PRODUCT_ID): cv.string,
        vol.Optional(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_NAME): cv.string,
        vol.Optional(ATTR_QUANTITY): cv.string,
        vol.Optional(ATTR_UNIT): cv.string,
        vol.Optional(ATTR_PLACEMENT): cv.string,
        vol.Optional(ATTR_IS_CHECKED): cv.boolean,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_DELETE_ITEM = vol.Schema(
    {
        vol.Required(ATTR_PRODUCT_ID): cv.string,
        vol.Optional(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_CLEAR_COMPLETED = vol.Schema(
    {
        vol.Optional(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_CREATE_LIST = vol.Schema(
    {
        vol.Required(ATTR_NAME): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_DELETE_LIST = vol.Schema(
    {
        vol.Required(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_GET_SHOPPING_LISTS = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_STORE = vol.Schema(
    {
        vol.Optional(ATTR_STORE_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_STORE_INFO = vol.Schema(
    {
        vol.Optional(ATTR_STORE_ID): cv.string,
        vol.Optional(ATTR_INCLUDE_FLYERS, default=False): cv.boolean,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_PERSONAL_OFFERS = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_SEARCH_RECIPES = vol.Schema(
    {
        vol.Optional("query", default=""): cv.string,
        vol.Optional("categories"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_GET_PURCHASE_HISTORY = vol.Schema(
    {
        vol.Optional("year"): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100)),
        vol.Optional("month"): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_ACTIVATE_OFFER = vol.Schema(
    {
        vol.Required(ATTR_OFFER_IDENTIFIER): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SCHEMA_ADD_OFFER_TO_SHOPPING_LIST = vol.Schema(
    {
        vol.Required(ATTR_OFFER_IDENTIFIER): cv.string,
        vol.Optional(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)


def _entry_schema(extra: dict[Any, Any] | None = None) -> vol.Schema:
    """Schema with optional entry_id plus service-specific fields."""
    fields: dict[Any, Any] = {vol.Optional(ATTR_ENTRY_ID): cv.string}
    if extra:
        fields.update(extra)
    return vol.Schema(fields)


def _result(result: Any, key: str = "result") -> dict[str, Any]:
    """Normalize an API result (model/dict/list/scalar) to a response dict."""
    if hasattr(result, "model_dump"):
        return {key: result.model_dump()}
    if hasattr(result, "to_dict"):
        return {key: result.to_dict()}
    if isinstance(result, list):
        return {key: [_to_dict(item) for item in result]}
    return {key: result}


_SHARED_ENTRY_ONLY = _entry_schema()
SCHEMA_GET_HOUSEHOLD = _SHARED_ENTRY_ONLY
SCHEMA_GET_ASSOCIATIONS = _SHARED_ENTRY_ONLY
SCHEMA_GET_ELIGIBLE_FOR_POINTS = _SHARED_ENTRY_ONLY
SCHEMA_GET_PREVIOUS_SUMMARY = _SHARED_ENTRY_ONLY
SCHEMA_GET_TIMELINE_SUMMARY = _SHARED_ENTRY_ONLY
SCHEMA_GET_CONSUMPTION = _SHARED_ENTRY_ONLY
SCHEMA_GET_CONSUMPTION_PEER = _SHARED_ENTRY_ONLY
SCHEMA_GET_HEALTH_SUMMARY = _SHARED_ENTRY_ONLY
SCHEMA_GET_CONNECTED_CARDS = _SHARED_ENTRY_ONLY
SCHEMA_GET_PROFILE = _SHARED_ENTRY_ONLY
SCHEMA_CREATE_DEFAULT_PROFILE = _SHARED_ENTRY_ONLY
SCHEMA_GET_FAVORITE_PRODUCTS = _SHARED_ENTRY_ONLY
SCHEMA_GET_CURRENT_USER = _SHARED_ENTRY_ONLY
SCHEMA_GET_CUSTOMER_DATA = _SHARED_ENTRY_ONLY
SCHEMA_GET_SMART_SHOPPING_LISTS = _SHARED_ENTRY_ONLY
SCHEMA_GET_SUGGESTED_LIST = _SHARED_ENTRY_ONLY
SCHEMA_GET_GROUPED_RECOMMENDATIONS = _entry_schema(
    {vol.Optional(ATTR_AMOUNT, default=150): vol.All(vol.Coerce(int), vol.Range(min=1, max=10000))}
)
SCHEMA_GET_FAVORITE_RECIPES = _SHARED_ENTRY_ONLY
SCHEMA_GET_RECIPE_CATEGORY_LIST = _SHARED_ENTRY_ONLY

SCHEMA_ADD_HOUSEHOLD_MEMBER = _entry_schema(
    {vol.Required(ATTR_SOCIAL_SECURITY_NUMBER): cv.string}
)
SCHEMA_GET_POINTS_MATRIX = _entry_schema(
    {vol.Optional(ATTR_LEVELS, default=5): vol.All(vol.Coerce(int), vol.Range(min=1, max=50))}
)
SCHEMA_GET_EXPIRING_POINTS = _entry_schema(
    {vol.Required(ATTR_YEAR): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100))}
)
SCHEMA_GET_MONTHLY_EARNINGS = _entry_schema(
    {
        vol.Required(ATTR_YEAR): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100)),
        vol.Required(ATTR_MONTH): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
    }
)
SCHEMA_GET_VOUCHER_DETAILS = _entry_schema({vol.Required(ATTR_CODE): cv.string})
SCHEMA_PURCHASE_OFFER = _entry_schema(
    {
        vol.Required(ATTR_OFFER_IDENTIFIER): cv.string,
        vol.Optional(ATTR_PAYLOAD): dict,
    }
)

_TXN_FIELDS: dict[Any, Any] = {
    vol.Optional(ATTR_FROM_DATE): cv.string,
    vol.Optional(ATTR_TO_DATE): cv.string,
    vol.Optional(ATTR_YEAR): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100)),
    vol.Optional(ATTR_MONTH): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
    vol.Optional(ATTR_PAGE, default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
    vol.Optional(ATTR_SIZE, default=5): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
}
SCHEMA_GET_POINT_TRANSACTIONS = _entry_schema(dict(_TXN_FIELDS))
SCHEMA_GET_POINT_WITHDRAWALS = _entry_schema(dict(_TXN_FIELDS))
SCHEMA_GET_BONUS_TRANSACTIONS = _entry_schema(dict(_TXN_FIELDS))

SCHEMA_ADD_CONNECTED_CARD = _entry_schema({vol.Required(ATTR_PAYLOAD): dict})
SCHEMA_DELETE_CONNECTED_CARD = _entry_schema({vol.Required(ATTR_CARD_ID): cv.string})
SCHEMA_GET_STORES_BY_IDS = _entry_schema(
    {vol.Required(ATTR_STORE_IDS): vol.All(cv.ensure_list, [cv.string])}
)
SCHEMA_ADD_FAVORITE_STORE = _entry_schema({vol.Required(ATTR_LEDGER_ID): cv.string})
SCHEMA_REMOVE_FAVORITE_STORE = _entry_schema({vol.Required(ATTR_LEDGER_ID): cv.string})
SCHEMA_GET_STORE_SUB_PAGES = _entry_schema({vol.Required(ATTR_LEDGER_ID): cv.string})
SCHEMA_GET_STORE_CAMPAIGN_PAGE = _entry_schema({vol.Required(ATTR_NAME): cv.string})
SCHEMA_UPDATE_PROFILE = _entry_schema({vol.Required(ATTR_PAYLOAD): dict})
SCHEMA_ADD_FAVORITE_PRODUCT = _entry_schema({vol.Required(ATTR_PRODUCT_ID): cv.string})
SCHEMA_REMOVE_FAVORITE_PRODUCT = _entry_schema({vol.Required(ATTR_PRODUCT_ID): cv.string})
SCHEMA_GET_SMART_SHOPPING_LIST = _entry_schema({vol.Required(ATTR_LIST_ID): cv.string})
SCHEMA_SAVE_SUGGESTED_LIST = _entry_schema(
    {
        vol.Required(ATTR_NAME): cv.string,
        vol.Required(ATTR_PRODUCTS): vol.All(cv.ensure_list, [dict]),
    }
)
SCHEMA_SEARCH_INGREDIENTS = _entry_schema({vol.Required(ATTR_NAME): cv.string})
SCHEMA_RENAME_SMART_SHOPPING_LIST = _entry_schema(
    {vol.Required(ATTR_LIST_ID): cv.string, vol.Required(ATTR_NAME): cv.string}
)
SCHEMA_ADD_RECIPE_TO_SMART_LIST = _entry_schema(
    {
        vol.Required(ATTR_LIST_ID): cv.string,
        vol.Required(ATTR_RECIPE_ID): cv.string,
        vol.Optional(ATTR_PRODUCTS): vol.Any(list, dict),
    }
)
SCHEMA_ADD_RECIPE_TO_SHOPPING_LIST = _entry_schema(
    {
        vol.Required(ATTR_RECIPE_ID): cv.string,
        vol.Optional(ATTR_LIST_ID): cv.string,
        vol.Optional(ATTR_INGREDIENTS): vol.Any(list, dict),
    }
)
SCHEMA_REMOVE_RECIPE_FROM_SMART_LIST = _entry_schema(
    {vol.Required(ATTR_LIST_ID): cv.string, vol.Required(ATTR_RECIPE_ID): cv.string}
)
SCHEMA_SEARCH_PRODUCTS = _entry_schema(
    {
        vol.Required(ATTR_QUERY): cv.string,
        vol.Optional(ATTR_STORE_ID): cv.string,
        vol.Optional(ATTR_PAGE, default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional(ATTR_TAKE, default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_QUICK_SEARCH, default=False): cv.boolean,
    }
)
SCHEMA_SEARCH_STORES_QUERY = _entry_schema(
    {
        vol.Required(ATTR_QUERY): cv.string,
        vol.Optional(ATTR_TAKE, default=4): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    }
)
SCHEMA_SEARCH_ENTITIES = _entry_schema(
    {
        vol.Required(ATTR_QUERY): cv.string,
        vol.Optional(ATTR_TAKE, default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_PAGE, default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
SCHEMA_SEARCH_ENTITIES_BY_ATTRIBUTE = _entry_schema(
    {
        vol.Required(ATTR_BODY): dict,
        vol.Optional(ATTR_STORE_ID): cv.string,
    }
)
SCHEMA_SEARCH_ENTITIES_BY_ID = _entry_schema(
    {
        vol.Required(ATTR_IDS): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_STORE_ID): cv.string,
    }
)
SCHEMA_SEARCH_POINTSHOP_BY_ID = _entry_schema(
    {vol.Required(ATTR_IDS): vol.All(cv.ensure_list, [cv.string])}
)
SCHEMA_SEARCH_POINTSHOP = _entry_schema(
    {
        vol.Optional(ATTR_QUERY, default=""): cv.string,
        vol.Optional(ATTR_TAKE, default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_PAGE, default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
SCHEMA_AUTOCOMPLETE = _entry_schema(
    {
        vol.Required(ATTR_QUERY): cv.string,
        vol.Optional(ATTR_TAKE, default=5): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    }
)
SCHEMA_GET_RELATED_PRODUCTS = _entry_schema(
    {
        vol.Required(ATTR_PRODUCT_ID): cv.string,
        vol.Optional(ATTR_TAKE, default=10): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_STORE_ID): cv.string,
    }
)
SCHEMA_GET_RELATED_PRODUCTS_MULTIPLE = _entry_schema(
    {
        vol.Required(ATTR_PRODUCT_IDS): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_TAKE, default=10): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_STORE_ID): cv.string,
    }
)
SCHEMA_GET_PRODUCT_PROMOTIONS = _entry_schema(
    {vol.Required(ATTR_BODY): dict, vol.Optional(ATTR_STORE_ID): cv.string}
)
SCHEMA_GET_POPULAR_RECOMMENDATIONS = _entry_schema(
    {
        vol.Optional(ATTR_STORE_ID): cv.string,
        vol.Optional(ATTR_TAKE, default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    }
)
SCHEMA_GET_BASKET_RECOMMENDATIONS = _entry_schema(
    {vol.Required(ATTR_BODY): dict, vol.Optional(ATTR_STORE_ID): cv.string}
)
SCHEMA_GET_COMPLEMENTARY_RECOMMENDATIONS = _entry_schema(
    {vol.Required(ATTR_BODY): dict, vol.Optional(ATTR_STORE_ID): cv.string}
)
SCHEMA_GET_RECENT_RECOMMENDATIONS = _entry_schema(
    {
        vol.Optional(ATTR_BEHAVIOR_TYPE): cv.string,
        vol.Optional(ATTR_PAGE, default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional(ATTR_TAKE, default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_STORE_ID): cv.string,
    }
)
SCHEMA_GET_RECENT_RECIPE_RECOMMENDATIONS = _entry_schema(
    {
        vol.Optional(ATTR_TAKE, default=20): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional(ATTR_PAGE, default=0): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional(ATTR_BEHAVIOR_TYPE): cv.string,
    }
)
SCHEMA_GET_ARTICLE_SUSTAINABILITY = _entry_schema({vol.Required(ATTR_ARTICLE_ID): cv.string})
SCHEMA_GET_RECIPE_RATING = _entry_schema({vol.Required(ATTR_RECIPE_ID): cv.string})
SCHEMA_GET_MY_RECIPE_RATING = _entry_schema({vol.Required(ATTR_RECIPE_ID): cv.string})
SCHEMA_RATE_RECIPE = _entry_schema(
    {
        vol.Required(ATTR_RECIPE_ID): cv.string,
        vol.Required(ATTR_RATING): vol.All(vol.Coerce(int), vol.Range(min=1, max=5)),
    }
)
SCHEMA_GET_RECIPE_COMMENTS = _entry_schema({vol.Required(ATTR_RECIPE_ID): cv.string})
SCHEMA_SAVE_RECIPE_COMMENT = _entry_schema(
    {
        vol.Required(ATTR_RECIPE_ID): cv.string,
        vol.Required(ATTR_AUTHOR_NAME): cv.string,
        vol.Required(ATTR_COMMENT): cv.string,
    }
)
SCHEMA_SAVE_FAVORITE_RECIPE = _entry_schema({vol.Required(ATTR_RECIPE_ID): cv.string})
SCHEMA_REMOVE_FAVORITE_RECIPE = _entry_schema({vol.Required(ATTR_RECIPE_ID): cv.string})
SCHEMA_GET_RECIPE_CATEGORIES_BY_ID = _entry_schema({vol.Required(ATTR_RECIPE_ID): cv.string})
SCHEMA_SEARCH_RECIPES_BY_EAN = _entry_schema({vol.Required(ATTR_EANS): vol.Any(list, str, dict)})


def _get_coordinator(hass: HomeAssistant, entry_id: str | None) -> CoopCoordinator:
    """Helper to get coordinator instance."""
    entries: dict[str, CoopCoordinator] = hass.data.get(DOMAIN, {})
    if not entries:
        raise HomeAssistantError("No Coop integration entries found")
    if entry_id:
        if entry_id in entries:
            return entries[entry_id]
        raise HomeAssistantError(f"Coop config entry not found: {entry_id}")
    return next(iter(entries.values()))


async def _resolve_list_id(
    coordinator: CoopCoordinator, list_id: str | None, product_id: str | None = None
) -> str:
    """Resolve shopping list ID, defaulting to first available or one containing the product."""
    try:
        raw = await coordinator.api_client.get_shopping_lists()
    except Exception:  # noqa: BLE001
        raw = coordinator.data.get("shopping_lists") if coordinator.data else None

    shopping_lists = _extract_lists_container(raw)
    if not shopping_lists and coordinator.data:
        shopping_lists = _extract_lists_container(coordinator.data.get("shopping_lists"))

    if list_id:
        lid_str = str(list_id).strip()
        for s_list in shopping_lists:
            candidate = _extract_list_id(s_list)
            if candidate and candidate == lid_str:
                return candidate

            name_cand = str(s_list.get("name") or s_list.get("Name") or "")
            if candidate and name_cand and lid_str == name_cand:
                return candidate

        # Explicit ID that matches nothing: fail instead of writing to
        # (or deleting from) the wrong list.
        raise HomeAssistantError(f"Shopping list not found: {lid_str}")

    if product_id:
        for s_list in shopping_lists:
            lid = _extract_list_id(s_list)
            products = (
                s_list.get("Products") or s_list.get("products") or s_list.get("items") or []
            )
            for p in products:
                if isinstance(p, dict) and _extract_product_id(p) == str(product_id):
                    return lid

    if shopping_lists:
        first_id = _extract_list_id(shopping_lists[0])
        if first_id:
            return first_id

    raise HomeAssistantError("No shopping lists found in account")


def _resolve_store_id(coordinator: CoopCoordinator, store_id: str | None) -> str:
    """Resolve store ID / ledger number, defaulting to favorite store."""
    if store_id:
        return str(store_id)

    favs = coordinator.data.get("favorite_stores") or []
    if favs and isinstance(favs[0], dict):
        first = favs[0]
        ledger = (
            first.get("ledgerAccountNumber")
            or first.get("storeId")
            or first.get("id")
            or first.get("reskontranummer")
        )
        if ledger:
            return str(ledger)

    raise HomeAssistantError("No store ID provided and no favorite store found")


async def async_setup_services(hass: HomeAssistant) -> None:
    """Set up all Coop Sverige actions/services."""

    async def handle_add_item(call: ServiceCall) -> ServiceResponse:
        """Add item to a shopping list and return status."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        list_id = await _resolve_list_id(coordinator, call.data.get(ATTR_LIST_ID))
        name = call.data[ATTR_NAME]
        quantity = call.data.get(ATTR_QUANTITY, "1")
        unit = normalize_unit(call.data.get(ATTR_UNIT))
        # placement is assigned server-side by Coop; accepted for backwards
        # compatibility but intentionally not sent.

        await coordinator.api_client.add_item_to_shopping_list(
            shopping_list_id=list_id,
            name=name,
            quantity=quantity,
            unit=unit,
        )
        await coordinator.async_request_refresh()
        return {"success": True, "list_id": list_id, "name": name}

    async def handle_update_item(call: ServiceCall) -> ServiceResponse:
        """Update an item in a shopping list and return status."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        product_id = call.data[ATTR_PRODUCT_ID]
        list_id = await _resolve_list_id(
            coordinator, call.data.get(ATTR_LIST_ID), product_id=product_id
        )

        unit_raw = call.data.get(ATTR_UNIT)
        unit = normalize_unit(unit_raw) if unit_raw is not None else None
        # placement ignored: assigned server-side by Coop (see add_item).

        await coordinator.api_client.update_item_in_shopping_list(
            shopping_list_id=list_id,
            product_id=product_id,
            name=call.data.get(ATTR_NAME),
            quantity=call.data.get(ATTR_QUANTITY),
            unit=unit,
            is_checked=call.data.get(ATTR_IS_CHECKED),
        )
        await coordinator.async_request_refresh()
        return {"success": True, "list_id": list_id, "product_id": product_id}

    async def handle_delete_item(call: ServiceCall) -> ServiceResponse:
        """Delete an item from a shopping list and return status."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        product_id = call.data[ATTR_PRODUCT_ID]
        list_id = await _resolve_list_id(
            coordinator, call.data.get(ATTR_LIST_ID), product_id=product_id
        )

        await coordinator.api_client.delete_item_from_shopping_list(
            shopping_list_id=list_id,
            product_id=product_id,
        )
        await coordinator.async_request_refresh()
        return {"success": True, "list_id": list_id, "product_id": product_id}

    async def handle_clear_completed(call: ServiceCall) -> ServiceResponse:
        """Clear all checked items from a shopping list and return count."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        list_id = await _resolve_list_id(coordinator, call.data.get(ATTR_LIST_ID))

        shopping_lists = _extract_lists_container(
            coordinator.data.get("shopping_lists") if coordinator.data else None
        )

        checked_ids: list[str] = []
        for s_list in shopping_lists:
            if _extract_list_id(s_list) == list_id:
                products = (
                    s_list.get("Products")
                    or s_list.get("products")
                    or s_list.get("items")
                    or []
                )
                for p in products:
                    if isinstance(p, dict) and (p.get("isChecked") or p.get("checked")):
                        pid = _extract_product_id(p)
                        if pid:
                            checked_ids.append(pid)
                break

        if checked_ids:
            await coordinator.api_client.delete_item_from_shopping_list(
                shopping_list_id=list_id,
                product_id=checked_ids,
            )
            await coordinator.async_request_refresh()

        return {"success": True, "list_id": list_id, "cleared_count": len(checked_ids)}

    async def handle_create_list(call: ServiceCall) -> ServiceResponse:
        """Create a new shopping list and return its ID."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        name = call.data[ATTR_NAME]

        new_list_id: str | None = None

        try:
            api_response = await coordinator.api_client.create_shopping_list(name)
            _LOGGER.debug("Create shopping list API response: %s", api_response)
            api_response = _to_dict(api_response)
            if isinstance(api_response, dict):
                new_list_id = _extract_list_id(api_response) or None
            elif isinstance(api_response, (str, int)):
                new_list_id = str(api_response)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Failed to create shopping list on Coop: %s", err)

        if not new_list_id:
            try:
                raw_lists = await coordinator.api_client.get_shopping_lists()
                shopping_lists = _extract_lists_container(raw_lists)

                for s in shopping_lists:
                    if str(s.get("name") or s.get("Name") or "").strip().lower() == name.strip().lower():
                        extracted = _extract_list_id(s)
                        if extracted:
                            new_list_id = extracted
                            break
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Could not fetch fresh lists after creation: %s", err)

        await coordinator.async_request_refresh()
        if not new_list_id:
            raise HomeAssistantError(f"Failed to create shopping list: {name}")
        return {"success": True, "list_id": new_list_id, "name": name}

    async def handle_delete_list(call: ServiceCall) -> ServiceResponse:
        """Delete a shopping list and return status."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        list_id = await _resolve_list_id(coordinator, call.data[ATTR_LIST_ID])

        await coordinator.api_client.delete_shopping_list(list_id)
        await coordinator.async_request_refresh()
        return {"success": True, "list_id": list_id}

    async def handle_get_shopping_lists(call: ServiceCall) -> ServiceResponse:
        """Fetch all shopping lists from Coop."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        raw_lists = await coordinator.api_client.get_shopping_lists()
        shopping_lists = _extract_lists_container(raw_lists)

        return {
            "success": True,
            "count": len(shopping_lists),
            "shopping_lists": shopping_lists,
        }

    async def handle_get_store_info(call: ServiceCall) -> ServiceResponse:
        """Get store details, opening hours, services and holiday calendar."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        store_id = _resolve_store_id(coordinator, call.data.get(ATTR_STORE_ID))

        info = await coordinator.api_client.get_store_info(
            store_id, include_flyers=bool(call.data.get(ATTR_INCLUDE_FLYERS, False))
        )
        return {"store": _to_dict(info)}

    async def handle_get_store_offers(call: ServiceCall) -> ServiceResponse:
        """Get campaigns and deals for a specific store."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        store_id = _resolve_store_id(coordinator, call.data.get(ATTR_STORE_ID))

        offers = await coordinator.api_client.get_sorting_groups(store_id)
        deals = parse_store_deals(offers)
        offers_out = [_to_dict(o) for o in offers] if isinstance(offers, list) else _to_dict(offers)
        return {"offers": offers_out, "deals": [deal.to_dict() for deal in deals]}

    async def handle_get_personal_offers(call: ServiceCall) -> ServiceResponse:
        """Get active personal member offers."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        offers = await coordinator.api_client.get_personal_offers()
        offers_out = [_to_dict(o) for o in offers] if isinstance(offers, list) else _to_dict(offers)
        return {"offers": offers_out}

    async def handle_search_recipes(call: ServiceCall) -> ServiceResponse:
        """Search Coop recipes."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        query = call.data.get("query", "")
        categories = call.data.get("categories")

        try:
            # coordinator.api_client.search_recipes returns the raw API response dict
            data = await coordinator.api_client.search_recipes(
                query=query, categories=categories
            )
            # Parse the raw response to extract results
            results = data.get("results") or {}
            items = []
            for item_data in results.get("items") or []:
                if isinstance(item_data, dict):
                    items.append({
                        "id": item_data.get("id"),
                        "external_id": item_data.get("externalId"),
                        "name": str(item_data.get("name") or item_data.get("title") or ""),
                        "description": str(item_data.get("preamble") or item_data.get("description") or item_data.get("alternative_title") or item_data.get("shortDescription") or ""),
                        "url": str(item_data.get("url") or ""),
                        "image": str(item_data.get("image_url") or item_data.get("imageUrl") or item_data.get("image") or ""),
                        "rating": _recipe_rating(item_data),
                        "cooking_time": item_data.get("cooking_time"),
                        "servings": item_data.get("yield_value"),
                        "categories": item_data.get("categories") or [],
                    })

            # Extract category values from facets. Real shape:
            # facets[].items[] = group labels with nested categories[];
            # the legacy values[] walk always yielded [] live.
            categories_list = []

            def _walk_facet(nodes: Any) -> None:
                for node in nodes or []:
                    if not isinstance(node, dict):
                        continue
                    _walk_facet(node.get("categories"))
                    name = node.get("item") or node.get("value") or node.get("name")
                    if isinstance(name, str) and name and name not in categories_list:
                        categories_list.append(name)

            for facet in results.get("facets") or []:
                if not isinstance(facet, dict):
                    continue
                for entry in facet.get("items") or []:
                    if isinstance(entry, dict):
                        _walk_facet(entry.get("categories"))
                _walk_facet(facet.get("values"))

            return {
                "success": True,
                "results": {
                    "total": results.get("count"),
                    "categories": categories_list,
                    "items": items,
                },
            }
        except Exception as err:
            _LOGGER.error("Failed to search recipes: %s", err)
            raise HomeAssistantError(f"Failed to search recipes: {err}") from err

    async def handle_get_purchase_history(call: ServiceCall) -> ServiceResponse:
        """Fetch monthly purchase history."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        today = date.today()
        year = call.data.get("year") or today.year
        month = call.data.get("month") or today.month

        try:
            history = await coordinator.api_client.get_purchase_history(
                year=year, month=month
            )
            return {"success": True, "history": history}
        except Exception as err:
            _LOGGER.error("Failed to fetch purchase history: %s", err)
            raise HomeAssistantError(f"Failed to fetch purchase history: {err}") from err

    async def handle_activate_offer(call: ServiceCall) -> ServiceResponse:
        """Activate a personal offer by its identifier."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        identifier = call.data[ATTR_OFFER_IDENTIFIER]

        try:
            result = await coordinator.api_client.activate_offer(identifier)
        except Exception as err:
            _LOGGER.error("Failed to activate offer %s: %s", identifier, err)
            raise HomeAssistantError(f"Failed to activate offer {identifier}: {err}") from err

        await coordinator.async_request_refresh()
        return {"success": True, "offer_identifier": identifier, "result": _to_dict(result)}

    async def handle_add_offer_to_shopping_list(call: ServiceCall) -> ServiceResponse:
        """Add an offer to a shopping list (does not activate it)."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        identifier = call.data[ATTR_OFFER_IDENTIFIER]

        offer: dict[str, Any] | None = None
        offers = coordinator.data.get("personal_offers", []) if coordinator.data else []
        for candidate in offers:
            if not isinstance(candidate, dict):
                continue
            if _offer_matches(candidate, identifier):
                offer = candidate
                break

        if offer is None:
            inactive = (
                coordinator.data.get("inactive_personal_offers", [])
                if coordinator.data
                else []
            )
            for candidate in inactive:
                if not isinstance(candidate, dict):
                    continue
                if _offer_matches(candidate, identifier):
                    offer = candidate
                    break

        list_id = await _resolve_list_id(coordinator, call.data.get(ATTR_LIST_ID))

        if offer is None:
            # Store offers are campaign deals (DKE), not personal offers (GKE):
            # they are never activated (activate_offer 404s on them). Pass the
            # Deal through so the library sends campaign id + offerType="DKE".
            store_offers = (
                coordinator.data.get("primary_store_offers") if coordinator.data else None
            )
            deal = None
            for candidate in parse_store_deals(store_offers):
                if str(candidate.id) == str(identifier) or str(candidate.campaign_id) == str(identifier):
                    deal = candidate
                    break
            if deal is None:
                raise HomeAssistantError(f"Offer not found: {identifier}")
            offer = deal
            try:
                await coordinator.api_client.add_offer_to_shopping_list(
                    shopping_list_id=list_id,
                    offer=offer,
                )
            except Exception as err:
                _LOGGER.error("Failed to add store offer %s to list %s: %s", identifier, list_id, err)
                raise HomeAssistantError(
                    f"Failed to add offer {identifier} to list {list_id}: {err}"
                ) from err
            await coordinator.async_request_refresh()
            return {
                "success": True,
                "offer_identifier": identifier,
                "list_id": list_id,
            }

        try:
            await coordinator.api_client.add_offer_to_shopping_list(
                shopping_list_id=list_id,
                offer=offer,
            )
        except Exception as err:
            _LOGGER.error("Failed to add offer %s to list %s: %s", identifier, list_id, err)
            raise HomeAssistantError(
                f"Failed to add offer {identifier} to list {list_id}: {err}"
            ) from err

        await coordinator.async_request_refresh()
        return {
            "success": True,
            "offer_identifier": identifier,
            "list_id": list_id,
        }

    # --- Extended loyalty / account ---
    async def handle_get_household(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_household())

    async def handle_get_associations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_associations())

    async def handle_add_household_member(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.add_household_member(
                call.data[ATTR_SOCIAL_SECURITY_NUMBER]
            )
        )

    async def handle_get_eligible_for_points(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return {"eligible_for_points": bool(await coordinator.api_client.get_eligible_for_points())}

    async def handle_get_points_matrix(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_points_matrix(levels=call.data.get(ATTR_LEVELS, 5)))

    async def handle_get_expiring_points(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_expiring_points(call.data[ATTR_YEAR]))

    async def handle_get_monthly_earnings(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_monthly_earnings(
                call.data[ATTR_YEAR], call.data[ATTR_MONTH]
            )
        )

    async def handle_get_previous_summary(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_previous_summary())

    async def handle_get_timeline_summary(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_timeline_summary())

    async def handle_get_consumption(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_consumption())

    async def handle_get_consumption_peer(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_consumption_peer())

    async def handle_get_health_summary(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_health_summary())

    async def handle_get_voucher_details(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_voucher_details(call.data[ATTR_CODE]))

    async def handle_purchase_offer(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.purchase_offer(
            call.data[ATTR_OFFER_IDENTIFIER], call.data.get(ATTR_PAYLOAD)
        )
        await coordinator.async_request_refresh()
        return {"success": True, **_result(result)}

    def _txn_kwargs(call: ServiceCall) -> dict[str, Any]:
        return {
            "from_date": call.data.get(ATTR_FROM_DATE),
            "to_date": call.data.get(ATTR_TO_DATE),
            "year": call.data.get(ATTR_YEAR),
            "month": call.data.get(ATTR_MONTH),
            "page": call.data.get(ATTR_PAGE, 0),
            "size": call.data.get(ATTR_SIZE, 5),
        }

    async def handle_get_point_transactions(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_point_transactions(**_txn_kwargs(call)))

    async def handle_get_point_withdrawals(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_point_withdrawals(**_txn_kwargs(call)))

    async def handle_get_bonus_transactions(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_bonus_transactions(**_txn_kwargs(call)))

    async def handle_get_connected_cards(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_connected_cards(), key="connected_cards")

    async def handle_add_connected_card(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.add_connected_card(call.data[ATTR_PAYLOAD]))

    async def handle_delete_connected_card(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.delete_connected_card(call.data[ATTR_CARD_ID]))

    # --- Stores ---
    async def handle_get_stores_by_ids(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_stores_by_ids(call.data[ATTR_STORE_IDS]), key="stores")

    async def handle_add_favorite_store(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.add_favorite_store(call.data[ATTR_LEDGER_ID])
        await coordinator.async_request_refresh()
        return {"success": True, **_result(result)}

    async def handle_remove_favorite_store(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.remove_favorite_store(call.data[ATTR_LEDGER_ID])
        await coordinator.async_request_refresh()
        return {"success": True, **_result(result)}

    async def handle_get_store_sub_pages(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_store_sub_pages(call.data[ATTR_LEDGER_ID]), key="sub_pages")

    async def handle_get_store_campaign_page(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        page = await coordinator.api_client.get_store_campaign_page(call.data[ATTR_NAME])
        return {"success": True, "campaign_page": _to_dict(page) if page is not None else None}

    # --- Profile ---
    async def handle_get_profile(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        profile = await coordinator.api_client.get_profile()
        return {"profile": _to_dict(profile) if profile is not None else None}

    async def handle_create_default_profile(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.create_default_profile())

    async def handle_update_profile(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.update_profile(call.data[ATTR_PAYLOAD]))

    async def handle_get_favorite_products(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_favorite_products(), key="favorite_products")

    async def handle_add_favorite_product(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.add_favorite_product(call.data[ATTR_PRODUCT_ID]))

    async def handle_remove_favorite_product(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.remove_favorite_product(call.data[ATTR_PRODUCT_ID]))

    async def handle_get_current_user(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_current_user())

    async def handle_get_customer_data(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        # CustomerData.model_dump() redacts socialSecurityNumber.
        return _result(await coordinator.api_client.get_customer_data())

    # --- Smart shopping lists ---
    async def handle_get_smart_shopping_lists(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_smart_shopping_lists())

    async def handle_get_smart_shopping_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.get_smart_shopping_list(call.data[ATTR_LIST_ID])
        if hasattr(result, "model_dump") or hasattr(result, "to_dict"):
            return {"success": True, **_result(result)}
        return {"success": True, "result": result}

    async def handle_get_suggested_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_suggested_list())

    async def handle_save_suggested_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.save_suggested_list(
            call.data[ATTR_NAME], call.data[ATTR_PRODUCTS]
        )
        return {"success": True, **_result(result)}

    async def handle_search_ingredients(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.search_ingredients(call.data[ATTR_NAME]), key="ingredients")

    async def handle_get_grouped_recommendations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_grouped_recommendations(amount=call.data.get(ATTR_AMOUNT, 150)))

    async def handle_rename_smart_shopping_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.rename_smart_shopping_list(
            call.data[ATTR_LIST_ID], call.data[ATTR_NAME]
        )
        return {"success": True, **_result(result)}

    async def handle_add_recipe_to_smart_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.add_recipe_to_smart_list(
            call.data[ATTR_LIST_ID], call.data[ATTR_RECIPE_ID], call.data.get(ATTR_PRODUCTS)
        )
        return {"success": True, **_result(result)}

    async def handle_add_recipe_to_shopping_list(call: ServiceCall) -> ServiceResponse:
        """Add a recipe (and its ingredients) to a regular shopping list."""
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        list_id = await _resolve_list_id(coordinator, call.data.get(ATTR_LIST_ID))
        recipe_id = call.data[ATTR_RECIPE_ID]
        result = await coordinator.api_client.add_recipe_to_shopping_list(
            list_id, recipe_id, call.data.get(ATTR_INGREDIENTS)
        )
        await coordinator.async_request_refresh()
        data = result if isinstance(result, dict) else {}
        return {
            "success": True,
            "list_id": list_id,
            "recipe_id": recipe_id,
            "ingredient_count": data.get("ingredient_count"),
            "internal_recipe_id": data.get("internal_recipe_id"),
        }

    async def handle_remove_recipe_from_smart_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.remove_recipe_from_smart_list(
            call.data[ATTR_LIST_ID], call.data[ATTR_RECIPE_ID]
        )
        return {"success": True, **_result(result)}

    # --- Personalization search ---
    async def handle_search_products(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_products(
                call.data[ATTR_QUERY],
                store_id=call.data.get(ATTR_STORE_ID),
                page=call.data.get(ATTR_PAGE, 0),
                take=call.data.get(ATTR_TAKE, 20),
                quick_search=call.data.get(ATTR_QUICK_SEARCH, False),
            )
        )

    async def handle_search_stores_query(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_stores_query(
                call.data[ATTR_QUERY], take=call.data.get(ATTR_TAKE, 4)
            )
        )

    async def handle_search_entities(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_entities(
                call.data[ATTR_QUERY],
                take=call.data.get(ATTR_TAKE, 20),
                page=call.data.get(ATTR_PAGE, 0),
            )
        )

    async def handle_search_entities_by_attribute(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_entities_by_attribute(
                call.data[ATTR_BODY], store_id=call.data.get(ATTR_STORE_ID)
            )
        )

    async def handle_search_entities_by_id(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_entities_by_id(
                call.data[ATTR_IDS], store_id=call.data.get(ATTR_STORE_ID)
            ),
            key="entities",
        )

    async def handle_search_pointshop_by_id(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_pointshop_by_id(call.data[ATTR_IDS]),
            key="entities",
        )

    async def handle_search_pointshop(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.search_pointshop(
                call.data.get(ATTR_QUERY, ""),
                take=call.data.get(ATTR_TAKE, 20),
                page=call.data.get(ATTR_PAGE, 0),
            )
        )

    async def handle_autocomplete(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.autocomplete(
                call.data[ATTR_QUERY], take=call.data.get(ATTR_TAKE, 5)
            )
        )

    async def handle_get_related_products(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_related_products(
                call.data[ATTR_PRODUCT_ID],
                take=call.data.get(ATTR_TAKE, 10),
                store_id=call.data.get(ATTR_STORE_ID),
            )
        )

    async def handle_get_related_products_multiple(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_related_products_multiple(
                call.data[ATTR_PRODUCT_IDS],
                take=call.data.get(ATTR_TAKE, 10),
                store_id=call.data.get(ATTR_STORE_ID),
            )
        )

    async def handle_get_product_promotions(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_product_promotions(
                call.data[ATTR_BODY], store_id=call.data.get(ATTR_STORE_ID)
            )
        )

    async def handle_get_popular_recommendations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_popular_recommendations(
                store_id=call.data.get(ATTR_STORE_ID), take=call.data.get(ATTR_TAKE, 20)
            )
        )

    async def handle_get_basket_recommendations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_basket_recommendations(
                call.data[ATTR_BODY], store_id=call.data.get(ATTR_STORE_ID)
            )
        )

    async def handle_get_complementary_recommendations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_complementary_recommendations(
                call.data[ATTR_BODY], store_id=call.data.get(ATTR_STORE_ID)
            )
        )

    async def handle_get_recent_recommendations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_recent_recommendations(
                behavior_type=call.data.get(ATTR_BEHAVIOR_TYPE),
                page=call.data.get(ATTR_PAGE, 0),
                take=call.data.get(ATTR_TAKE, 20),
                store_id=call.data.get(ATTR_STORE_ID),
            )
        )

    async def handle_get_recent_recipe_recommendations(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.get_recent_recipe_recommendations(
                take=call.data.get(ATTR_TAKE, 20),
                page=call.data.get(ATTR_PAGE, 0),
                behavior_type=call.data.get(ATTR_BEHAVIOR_TYPE),
            )
        )

    async def handle_get_article_sustainability(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_article_sustainability(call.data[ATTR_ARTICLE_ID]))

    # --- Recipe extras ---
    async def handle_get_recipe_rating(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_recipe_rating(call.data[ATTR_RECIPE_ID]))

    async def handle_get_my_recipe_rating(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_my_recipe_rating(call.data[ATTR_RECIPE_ID]))

    async def handle_rate_recipe(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.rate_recipe(
                call.data[ATTR_RECIPE_ID], call.data[ATTR_RATING]
            )
        )

    async def handle_get_recipe_comments(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_recipe_comments(call.data[ATTR_RECIPE_ID]), key="comments")

    async def handle_save_recipe_comment(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(
            await coordinator.api_client.save_recipe_comment(
                call.data[ATTR_RECIPE_ID],
                call.data[ATTR_AUTHOR_NAME],
                call.data[ATTR_COMMENT],
            )
        )

    async def handle_get_favorite_recipes(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.get_favorite_recipes(), key="recipes")

    async def handle_save_favorite_recipe(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return {
            "success": True,
            "favorite": bool(await coordinator.api_client.save_favorite_recipe(call.data[ATTR_RECIPE_ID])),
        }

    async def handle_remove_favorite_recipe(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        # Upstream's boolean is the operation result, not the new state:
        # after a successful removal the recipe is NOT a favorite.
        await coordinator.api_client.remove_favorite_recipe(call.data[ATTR_RECIPE_ID])
        return {"success": True, "favorite": False}

    async def handle_get_recipe_category_list(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.get_recipe_category_list()
        if isinstance(result, list):
            return {"success": True, "categories": result}
        return {"success": True, **_result(result)}

    async def handle_get_recipe_categories_by_id(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        result = await coordinator.api_client.get_recipe_categories_by_id(call.data[ATTR_RECIPE_ID])
        if isinstance(result, list):
            return {"success": True, "categories": result}
        return {"success": True, **_result(result)}

    async def handle_search_recipes_by_ean(call: ServiceCall) -> ServiceResponse:
        coordinator = _get_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        return _result(await coordinator.api_client.search_recipes_by_ean(call.data[ATTR_EANS]))

    resp_kwargs = (
        {"supports_response": OPTIONAL_RESPONSE}
        if OPTIONAL_RESPONSE is not None
        else {}
    )

    hass.services.async_register(
        DOMAIN, SERVICE_ADD_ITEM, handle_add_item, schema=SCHEMA_ADD_ITEM, **resp_kwargs
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_ITEM,
        handle_update_item,
        schema=SCHEMA_UPDATE_ITEM,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_ITEM,
        handle_delete_item,
        schema=SCHEMA_DELETE_ITEM,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_CLEAR_COMPLETED,
        handle_clear_completed,
        schema=SCHEMA_CLEAR_COMPLETED,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_CREATE_SHOPPING_LIST,
        handle_create_list,
        schema=SCHEMA_CREATE_LIST,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_SHOPPING_LIST,
        handle_delete_list,
        schema=SCHEMA_DELETE_LIST,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_SHOPPING_LISTS,
        handle_get_shopping_lists,
        schema=SCHEMA_GET_SHOPPING_LISTS,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_STORE_INFO,
        handle_get_store_info,
        schema=SCHEMA_STORE_INFO,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_STORE_OFFERS,
        handle_get_store_offers,
        schema=SCHEMA_STORE,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_PERSONAL_OFFERS,
        handle_get_personal_offers,
        schema=SCHEMA_PERSONAL_OFFERS,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEARCH_RECIPES,
        handle_search_recipes,
        schema=SCHEMA_SEARCH_RECIPES,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ACTIVATE_OFFER,
        handle_activate_offer,
        schema=SCHEMA_ACTIVATE_OFFER,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_OFFER_TO_SHOPPING_LIST,
        handle_add_offer_to_shopping_list,
        schema=SCHEMA_ADD_OFFER_TO_SHOPPING_LIST,
        **resp_kwargs,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_PURCHASE_HISTORY,
        handle_get_purchase_history,
        schema=SCHEMA_GET_PURCHASE_HISTORY,
        **resp_kwargs,
    )
    _REG = [
        (SERVICE_GET_HOUSEHOLD, handle_get_household, SCHEMA_GET_HOUSEHOLD),
        (SERVICE_GET_ASSOCIATIONS, handle_get_associations, SCHEMA_GET_ASSOCIATIONS),
        (SERVICE_ADD_HOUSEHOLD_MEMBER, handle_add_household_member, SCHEMA_ADD_HOUSEHOLD_MEMBER),
        (SERVICE_GET_ELIGIBLE_FOR_POINTS, handle_get_eligible_for_points, SCHEMA_GET_ELIGIBLE_FOR_POINTS),
        (SERVICE_GET_POINTS_MATRIX, handle_get_points_matrix, SCHEMA_GET_POINTS_MATRIX),
        (SERVICE_GET_EXPIRING_POINTS, handle_get_expiring_points, SCHEMA_GET_EXPIRING_POINTS),
        (SERVICE_GET_MONTHLY_EARNINGS, handle_get_monthly_earnings, SCHEMA_GET_MONTHLY_EARNINGS),
        (SERVICE_GET_PREVIOUS_SUMMARY, handle_get_previous_summary, SCHEMA_GET_PREVIOUS_SUMMARY),
        (SERVICE_GET_TIMELINE_SUMMARY, handle_get_timeline_summary, SCHEMA_GET_TIMELINE_SUMMARY),
        (SERVICE_GET_CONSUMPTION, handle_get_consumption, SCHEMA_GET_CONSUMPTION),
        (SERVICE_GET_CONSUMPTION_PEER, handle_get_consumption_peer, SCHEMA_GET_CONSUMPTION_PEER),
        (SERVICE_GET_HEALTH_SUMMARY, handle_get_health_summary, SCHEMA_GET_HEALTH_SUMMARY),
        (SERVICE_GET_VOUCHER_DETAILS, handle_get_voucher_details, SCHEMA_GET_VOUCHER_DETAILS),
        (SERVICE_PURCHASE_OFFER, handle_purchase_offer, SCHEMA_PURCHASE_OFFER),
        (SERVICE_GET_POINT_TRANSACTIONS, handle_get_point_transactions, SCHEMA_GET_POINT_TRANSACTIONS),
        (SERVICE_GET_POINT_WITHDRAWALS, handle_get_point_withdrawals, SCHEMA_GET_POINT_WITHDRAWALS),
        (SERVICE_GET_BONUS_TRANSACTIONS, handle_get_bonus_transactions, SCHEMA_GET_BONUS_TRANSACTIONS),
        (SERVICE_GET_CONNECTED_CARDS, handle_get_connected_cards, SCHEMA_GET_CONNECTED_CARDS),
        (SERVICE_ADD_CONNECTED_CARD, handle_add_connected_card, SCHEMA_ADD_CONNECTED_CARD),
        (SERVICE_DELETE_CONNECTED_CARD, handle_delete_connected_card, SCHEMA_DELETE_CONNECTED_CARD),
        (SERVICE_GET_STORES_BY_IDS, handle_get_stores_by_ids, SCHEMA_GET_STORES_BY_IDS),
        (SERVICE_ADD_FAVORITE_STORE, handle_add_favorite_store, SCHEMA_ADD_FAVORITE_STORE),
        (SERVICE_REMOVE_FAVORITE_STORE, handle_remove_favorite_store, SCHEMA_REMOVE_FAVORITE_STORE),
        (SERVICE_GET_STORE_SUB_PAGES, handle_get_store_sub_pages, SCHEMA_GET_STORE_SUB_PAGES),
        (SERVICE_GET_STORE_CAMPAIGN_PAGE, handle_get_store_campaign_page, SCHEMA_GET_STORE_CAMPAIGN_PAGE),
        (SERVICE_GET_PROFILE, handle_get_profile, SCHEMA_GET_PROFILE),
        (SERVICE_CREATE_DEFAULT_PROFILE, handle_create_default_profile, SCHEMA_CREATE_DEFAULT_PROFILE),
        (SERVICE_UPDATE_PROFILE, handle_update_profile, SCHEMA_UPDATE_PROFILE),
        (SERVICE_GET_FAVORITE_PRODUCTS, handle_get_favorite_products, SCHEMA_GET_FAVORITE_PRODUCTS),
        (SERVICE_ADD_FAVORITE_PRODUCT, handle_add_favorite_product, SCHEMA_ADD_FAVORITE_PRODUCT),
        (SERVICE_REMOVE_FAVORITE_PRODUCT, handle_remove_favorite_product, SCHEMA_REMOVE_FAVORITE_PRODUCT),
        (SERVICE_GET_CURRENT_USER, handle_get_current_user, SCHEMA_GET_CURRENT_USER),
        (SERVICE_GET_CUSTOMER_DATA, handle_get_customer_data, SCHEMA_GET_CUSTOMER_DATA),
        (SERVICE_GET_SMART_SHOPPING_LISTS, handle_get_smart_shopping_lists, SCHEMA_GET_SMART_SHOPPING_LISTS),
        (SERVICE_GET_SMART_SHOPPING_LIST, handle_get_smart_shopping_list, SCHEMA_GET_SMART_SHOPPING_LIST),
        (SERVICE_GET_SUGGESTED_LIST, handle_get_suggested_list, SCHEMA_GET_SUGGESTED_LIST),
        (SERVICE_SAVE_SUGGESTED_LIST, handle_save_suggested_list, SCHEMA_SAVE_SUGGESTED_LIST),
        (SERVICE_SEARCH_INGREDIENTS, handle_search_ingredients, SCHEMA_SEARCH_INGREDIENTS),
        (SERVICE_GET_GROUPED_RECOMMENDATIONS, handle_get_grouped_recommendations, SCHEMA_GET_GROUPED_RECOMMENDATIONS),
        (SERVICE_RENAME_SMART_SHOPPING_LIST, handle_rename_smart_shopping_list, SCHEMA_RENAME_SMART_SHOPPING_LIST),
        (SERVICE_ADD_RECIPE_TO_SMART_LIST, handle_add_recipe_to_smart_list, SCHEMA_ADD_RECIPE_TO_SMART_LIST),
        (SERVICE_ADD_RECIPE_TO_SHOPPING_LIST, handle_add_recipe_to_shopping_list, SCHEMA_ADD_RECIPE_TO_SHOPPING_LIST),
        (SERVICE_REMOVE_RECIPE_FROM_SMART_LIST, handle_remove_recipe_from_smart_list, SCHEMA_REMOVE_RECIPE_FROM_SMART_LIST),
        (SERVICE_SEARCH_PRODUCTS, handle_search_products, SCHEMA_SEARCH_PRODUCTS),
        (SERVICE_SEARCH_STORES_QUERY, handle_search_stores_query, SCHEMA_SEARCH_STORES_QUERY),
        (SERVICE_SEARCH_ENTITIES, handle_search_entities, SCHEMA_SEARCH_ENTITIES),
        (SERVICE_SEARCH_ENTITIES_BY_ATTRIBUTE, handle_search_entities_by_attribute, SCHEMA_SEARCH_ENTITIES_BY_ATTRIBUTE),
        (SERVICE_SEARCH_ENTITIES_BY_ID, handle_search_entities_by_id, SCHEMA_SEARCH_ENTITIES_BY_ID),
        (SERVICE_SEARCH_POINTSHOP_BY_ID, handle_search_pointshop_by_id, SCHEMA_SEARCH_POINTSHOP_BY_ID),
        (SERVICE_SEARCH_POINTSHOP, handle_search_pointshop, SCHEMA_SEARCH_POINTSHOP),
        (SERVICE_AUTOCOMPLETE, handle_autocomplete, SCHEMA_AUTOCOMPLETE),
        (SERVICE_GET_RELATED_PRODUCTS, handle_get_related_products, SCHEMA_GET_RELATED_PRODUCTS),
        (SERVICE_GET_RELATED_PRODUCTS_MULTIPLE, handle_get_related_products_multiple, SCHEMA_GET_RELATED_PRODUCTS_MULTIPLE),
        (SERVICE_GET_PRODUCT_PROMOTIONS, handle_get_product_promotions, SCHEMA_GET_PRODUCT_PROMOTIONS),
        (SERVICE_GET_POPULAR_RECOMMENDATIONS, handle_get_popular_recommendations, SCHEMA_GET_POPULAR_RECOMMENDATIONS),
        (SERVICE_GET_BASKET_RECOMMENDATIONS, handle_get_basket_recommendations, SCHEMA_GET_BASKET_RECOMMENDATIONS),
        (SERVICE_GET_COMPLEMENTARY_RECOMMENDATIONS, handle_get_complementary_recommendations, SCHEMA_GET_COMPLEMENTARY_RECOMMENDATIONS),
        (SERVICE_GET_RECENT_RECOMMENDATIONS, handle_get_recent_recommendations, SCHEMA_GET_RECENT_RECOMMENDATIONS),
        (SERVICE_GET_RECENT_RECIPE_RECOMMENDATIONS, handle_get_recent_recipe_recommendations, SCHEMA_GET_RECENT_RECIPE_RECOMMENDATIONS),
        (SERVICE_GET_ARTICLE_SUSTAINABILITY, handle_get_article_sustainability, SCHEMA_GET_ARTICLE_SUSTAINABILITY),
        (SERVICE_GET_RECIPE_RATING, handle_get_recipe_rating, SCHEMA_GET_RECIPE_RATING),
        (SERVICE_GET_MY_RECIPE_RATING, handle_get_my_recipe_rating, SCHEMA_GET_MY_RECIPE_RATING),
        (SERVICE_RATE_RECIPE, handle_rate_recipe, SCHEMA_RATE_RECIPE),
        (SERVICE_GET_RECIPE_COMMENTS, handle_get_recipe_comments, SCHEMA_GET_RECIPE_COMMENTS),
        (SERVICE_SAVE_RECIPE_COMMENT, handle_save_recipe_comment, SCHEMA_SAVE_RECIPE_COMMENT),
        (SERVICE_GET_FAVORITE_RECIPES, handle_get_favorite_recipes, SCHEMA_GET_FAVORITE_RECIPES),
        (SERVICE_SAVE_FAVORITE_RECIPE, handle_save_favorite_recipe, SCHEMA_SAVE_FAVORITE_RECIPE),
        (SERVICE_REMOVE_FAVORITE_RECIPE, handle_remove_favorite_recipe, SCHEMA_REMOVE_FAVORITE_RECIPE),
        (SERVICE_GET_RECIPE_CATEGORY_LIST, handle_get_recipe_category_list, SCHEMA_GET_RECIPE_CATEGORY_LIST),
        (SERVICE_GET_RECIPE_CATEGORIES_BY_ID, handle_get_recipe_categories_by_id, SCHEMA_GET_RECIPE_CATEGORIES_BY_ID),
        (SERVICE_SEARCH_RECIPES_BY_EAN, handle_search_recipes_by_ean, SCHEMA_SEARCH_RECIPES_BY_EAN),
    ]
    for _svc, _handler, _schema in _REG:
        hass.services.async_register(DOMAIN, _svc, _handler, schema=_schema, **resp_kwargs)