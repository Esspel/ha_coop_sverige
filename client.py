"""API-client for Coop Sverige - thin wrapper around coop-api library."""

import logging
from typing import Any

import aiohttp
from coop_api import (
    CoopAsyncClient,
    LoyaltyBalance,
    LoyaltySummary,
    LoyaltyTimeline,
    PersonalOffer,
    PurchaseHistory,
    RecipeSearchResult,
    ShoppingList,
    Store,
    StoreInfo,
)
from coop_api.exceptions import CoopAPIError, CoopAuthError

_LOGGER = logging.getLogger(__name__)


class CoopAPIClient:
    """Thin wrapper around coop_api.CoopAsyncClient for Home Assistant compatibility.

    This wrapper delegates all API calls to the coop-api library.
    Authentication, token handling, and endpoint logic are centralized in coop-api.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        session_cookie: str = "",
        sub_key: str | None = None,
    ) -> None:
        """Initialize the API client.

        Args:
            session: aiohttp ClientSession
            session_cookie: Session cookie for member features (optional, not needed for recipes)
            sub_key: Subscription key override (optional, uses default from coop-api if not provided)
        """
        self._client = CoopAsyncClient(
            session=session,
            session_cookie=session_cookie,
            subscription_key=sub_key,
        )
        # Expose the underlying client for direct access if needed
        self.api_client = self._client

    # --- Recipes ---
    async def search_recipes(
        self, query: str = "", categories: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Search recipes using public endpoint (no auth required)."""
        result = await self._client.search_recipes(query=query, categories=categories)
        raw = getattr(result, "raw", result)
        if isinstance(raw, dict):
            return raw.get("results", {}).get("items", [])
        return []

    async def get_recipe_by_id(self, recipe_id: int | str) -> dict[str, Any]:
        """Get recipe by ID using public endpoint."""
        result = await self._client.get_recipe_by_id(recipe_id)
        if isinstance(result, dict):
            return result
        # If it's a RecipeDetail object, convert to dict
        return result.model_dump() if hasattr(result, "model_dump") else {}

    async def get_recipes_by_external_ids(
        self, external_ids: list[int | str]
    ) -> list[dict[str, Any]]:
        """Get multiple recipes by external IDs using public endpoint."""
        result = await self._client.get_recipes_by_external_ids(external_ids)
        if isinstance(result, list):
            return [
                r.model_dump() if hasattr(r, "model_dump") else (r if isinstance(r, dict) else {})
                for r in result
            ]
        return []

    # --- Category and filter metadata ---
    async def get_all_categories(self) -> list[str]:
        """Get all categories."""
        result = await self._client.search_recipes(query="")
        raw = getattr(result, "raw", result)
        facets_dict: dict[str, list[dict[str, Any]]] = {}
        if isinstance(raw, dict):
            facets = raw.get("results", {}).get("facets", [])
            for facet in facets:
                name = facet.get("name")
                if name:
                    facets_dict[name] = facet.get("values", [])
        return [
            c.get("value", "") for c in facets_dict.get("category", []) if c.get("value")
        ]

    async def get_filter_metadata(self) -> dict[str, list[str]]:
        """Get filter metadata (categories, meal types, difficulties, special diets)."""
        result = await self._client.search_recipes(query="")
        raw = getattr(result, "raw", result)
        facets_dict: dict[str, list[dict[str, Any]]] = {}
        if isinstance(raw, dict):
            facets = raw.get("results", {}).get("facets", [])
            for facet in facets:
                name = facet.get("name")
                if name:
                    facets_dict[name] = facet.get("values", [])
        return {
            "categories": [
                c.get("value", "") for c in facets_dict.get("category", []) if c.get("value")
            ],
            "meal_types": [
                c.get("value", "") for c in facets_dict.get("meal_type", []) if c.get("value")
            ],
            "difficulties": [
                c.get("value", "") for c in facets_dict.get("difficulty", []) if c.get("value")
            ],
            "special_diets": [
                c.get("value", "") for c in facets_dict.get("special_diet", []) if c.get("value")
            ],
        }

    # --- Loyalty/Bonus ---
    async def get_loyalty_balance(self) -> LoyaltyBalance:
        """Get loyalty points balance (requires session cookie)."""
        return await self._client.get_loyalty_balance()

    async def get_loyalty_summary_yearly(self) -> LoyaltySummary:
        """Get yearly loyalty summary (requires session cookie)."""
        return await self._client.get_loyalty_summary_yearly()

    async def get_loyalty_timeline(self) -> LoyaltyTimeline:
        """Get loyalty timeline (requires session cookie)."""
        return await self._client.get_loyalty_timeline()

    # --- Shopping Lists ---
    async def get_shopping_lists(self) -> list[ShoppingList]:
        """Get shopping lists (requires session cookie)."""
        return await self._client.get_shopping_lists()

    async def create_shopping_list(self, name: str) -> ShoppingList:
        """Create shopping list (requires session cookie)."""
        return await self._client.create_shopping_list(name)

    async def delete_shopping_list(self, shopping_list_id: str | int) -> dict[str, Any]:
        """Delete shopping list (requires session cookie)."""
        return await self._client.delete_shopping_list(shopping_list_id)

    async def add_item_to_shopping_list(
        self,
        shopping_list_id: str | int,
        name: str,
        quantity: str | float | None = None,
        unit: str | None = None,
        placement: str | None = None,
    ) -> Any:
        """Add item to shopping list (requires session cookie)."""
        return await self._client.add_item_to_shopping_list(
            shopping_list_id=shopping_list_id,
            name=name,
            quantity=quantity,
            unit=unit,
            placement=placement,
        )

    async def update_item_in_shopping_list(
        self,
        shopping_list_id: str | int,
        product_id: str | int,
        name: str | None = None,
        quantity: str | float | None = None,
        unit: str | None = None,
        placement: str | None = None,
        is_checked: bool | None = None,
        external_ingredient_id: str | int | None = None,
    ) -> Any:
        """Update shopping list item (requires session cookie)."""
        return await self._client.update_item_in_shopping_list(
            shopping_list_id=shopping_list_id,
            product_id=product_id,
            name=name,
            quantity=quantity,
            unit=unit,
            placement=placement,
            is_checked=is_checked,
            external_ingredient_id=external_ingredient_id,
        )

    async def delete_item_from_shopping_list(
        self, shopping_list_id: str | int, product_id: str | int | list[str | int]
    ) -> Any:
        """Delete shopping list item (requires session cookie)."""
        return await self._client.delete_item_from_shopping_list(
            shopping_list_id=shopping_list_id,
            product_id=product_id,
        )

    async def execute_shopping_list_actions(self, actions: list[dict[str, Any]]) -> Any:
        """Execute action batch on shopping lists (requires session cookie)."""
        return await self._client.execute_shopping_list_actions(actions)

    # --- Personal Offers ---
    async def get_personal_offers(
        self, store_ledger: str | int | None = None
    ) -> list[PersonalOffer]:
        """Get personal offers (requires session cookie)."""
        return await self._client.get_personal_offers(store_ledger=store_ledger)

    async def activate_offer(self, identifier: str) -> dict[str, Any]:
        """Activate an offer (requires session cookie)."""
        return await self._client.activate_offer(identifier)

    async def deactivate_offer(self, identifier: str) -> dict[str, Any]:
        """Deactivate an offer (requires session cookie)."""
        # Same endpoint toggles the offer
        return await self._client.activate_offer(identifier)

    async def add_offer_to_shopping_list(
        self,
        shopping_list_id: str | int,
        offer: Any,
    ) -> Any:
        """Add an offer to a shopping list as a product row."""
        return await self._client.add_offer_to_shopping_list(shopping_list_id, offer)

    # --- Favorite Stores ---
    async def get_favorite_stores(self) -> list[Store]:
        """Get favorite stores (requires session cookie)."""
        return await self._client.get_favorite_stores()

    # --- Store ---
    async def get_stores_by_coordinates(
        self, latitude: float, longitude: float
    ) -> list[Store]:
        """Get stores by coordinates."""
        return await self._client.get_stores_by_coordinates(latitude, longitude)

    async def get_store_info(self, ledger_account_number: str | int) -> StoreInfo:
        """Get store info."""
        return await self._client.get_store_info(ledger_account_number)

    async def get_sorting_groups(
        self, store_ledger_account_number: str | int
    ) -> list[dict[str, Any]]:
        """Get sorting groups for a store."""
        return await self._client.get_sorting_groups(store_ledger_account_number)

    # --- Store Offers ---
    async def get_store_offers(self) -> list[dict[str, Any]]:
        """Fetch store offers. This method needs store context in the new API."""
        # The new API requires store ledger account number for offers
        # This is a placeholder - actual implementation depends on use case
        return []

    # --- Purchase History ---
    async def get_purchase_history(self, year: int, month: int) -> list[dict[str, Any]]:
        """Fetch purchase history."""
        history: PurchaseHistory = await self._client.get_purchase_history(year, month)
        # PurchaseHistory has entries which are PurchaseHistoryEntry objects
        return [entry.raw for entry in history.entries]

    async def close(self) -> None:
        """Close the underlying client."""
        await self._client.close()


# Re-export exceptions for backward compatibility
__all__ = [
    "CoopAPIClient",
    "CoopAPIError",
    "CoopAuthError",
]