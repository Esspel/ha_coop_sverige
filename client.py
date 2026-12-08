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

    # --- Loyalty / Bonus API ---

    async def get_loyalty_balance(self) -> dict[str, Any]:
        """Fetch loyalty points balance as dict for backwards compatibility."""
        balance: LoyaltyBalance = await self._client.get_loyalty_balance()
        return balance.raw


    async def get_loyalty_summary_yearly(self) -> dict[str, Any]:
        """Fetch yearly loyalty summary as dict for backwards compatibility."""
        summary: LoyaltySummary = await self._client.get_loyalty_summary_yearly()
        return summary.raw


    async def get_loyalty_timeline(self) -> list[dict[str, Any]]:
        """Fetch loyalty timeline as list of dicts for backwards compatibility."""
        timeline: LoyaltyTimeline = await self._client.get_loyalty_timeline()
        return [item.raw for item in timeline]

    # --- Shopping Lists ---

    async def get_shopping_lists(self) -> list[dict[str, Any]]:
        """Fetch shopping lists."""
        lists: list[ShoppingList] = await self._client.get_shopping_lists()
        return [lst.raw for lst in lists]

    async def create_shopping_list(self, name: str) -> dict[str, Any]:
        """Create a new shopping list."""
        lst: ShoppingList = await self._client.create_shopping_list(name)
        return lst.raw

    async def delete_shopping_list(self, shopping_list_id: str | int) -> dict[str, Any]:
        """Delete an entire shopping list."""
        return await self._client.delete_shopping_list(shopping_list_id)

    async def execute_shopping_list_actions(self, actions: list[dict[str, Any]]) -> Any:
        """Execute action batch on shopping lists."""
        return await self._client.execute_shopping_list_actions(actions)

    async def add_item_to_shopping_list(
        self,
        shopping_list_id: str | int,
        name: str,
        quantity: str | float | None = None,
        unit: str | None = None,
        placement: str | None = None,
    ) -> Any:
        """Add a new item to a shopping list."""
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
        """Update an existing item in a shopping list."""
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
        self,
        shopping_list_id: str | int,
        product_id: str | int,
    ) -> Any:
        """Delete an item from a shopping list."""
        return await self._client.delete_item_from_shopping_list(
            shopping_list_id=shopping_list_id,
            product_id=product_id,
        )

    async def add_offer_to_shopping_list(
        self,
        shopping_list_id: str | int,
        offer: dict[str, Any],
    ) -> Any:
        """Add a personal offer to a shopping list."""
        # Convert dict to PersonalOffer for the new API
        from coop_api.models import PersonalOffer as PersonalOfferModel
        offer_obj = PersonalOfferModel.from_dict(offer)
        return await self._client.add_offer_to_shopping_list(shopping_list_id, offer_obj)

    # --- Store & Deals API ---

    async def get_favorite_stores(self) -> list[dict[str, Any]]:
        """Fetch the member's favorite stores."""
        stores: list[Store] = await self._client.get_favorite_stores()
        return [store.raw for store in stores]

    async def get_stores_by_coordinates(self, lat: float, lon: float) -> list[dict[str, Any]]:
        """Fetch stores near coordinates (public endpoint, no auth required)."""
        stores: list[Store] = await self._client.get_stores_by_coordinates(lat, lon)
        return [store.raw for store in stores]

    async def get_store_info(self, ledger_account_number: str | int) -> dict[str, Any]:
        """Fetch store info by ledger account number (public endpoint, no auth required)."""
        store_info: StoreInfo = await self._client.get_store_info(ledger_account_number)
        return store_info.raw

    async def get_sorting_groups(self, store_id: str) -> list[dict[str, Any]]:
        """Fetch sorting groups for a store."""
        groups = await self._client.get_sorting_groups(store_id)
        return groups

    # --- Personal Offers ---

    async def get_personal_offers(self, limit: int = 50) -> list[dict[str, Any]]:
        """Fetch personal offers."""
        offers: list[PersonalOffer] = await self._client.get_personal_offers(limit=limit)
        return [offer.raw for offer in offers]

    async def activate_offer(self, identifier: str) -> dict[str, Any]:
        """Activate a personal offer."""
        return await self._client.activate_offer(identifier)

    async def deactivate_offer(self, identifier: str) -> dict[str, Any]:
        """Deactivate a personal offer."""
        return await self._client.deactivate_offer(identifier)

    # --- Recipes (public endpoints, no session cookie required) ---
    async def search_recipes(self, query: str = "", categories: list[str] | None = None, limit: int = 20) -> dict[str, Any]:
        """Search recipes using public endpoint."""
        result: RecipeSearchResult = await self._client.search_recipes(
            query=query,
            categories=categories,
            limit=limit,
        )
        return result.raw

    async def get_recipe_by_id(self, recipe_id: int | str) -> dict[str, Any]:
        """Get recipe detail by external ID using public endpoint."""
        from coop_api.models import RecipeDetail
        detail: RecipeDetail = await self._client.get_recipe_by_id(recipe_id)
        return detail.raw

    async def get_recipes_by_external_ids(self, external_ids: list[int | str]) -> list[dict[str, Any]]:
        """Get multiple recipes by external IDs using public endpoint."""
        from coop_api.models import RecipeDetail
        details: list[RecipeDetail] = await self._client.get_recipes_by_external_ids(external_ids)
        return [d.raw for d in details]

    # --- Purchase History ---
    async def get_purchase_history(self, year: int, month: int) -> list[dict[str, Any]]:
        """Fetch purchase history."""
        history: list[PurchaseHistory] = await self._client.get_purchase_history(year, month)
        return [item.raw for item in history]

    # --- Store Offers ---
    async def get_store_offers(self) -> list[dict[str, Any]]:
        """Fetch store offers."""
        offers = await self._client.get_store_offers()
        return offers

    async def close(self) -> None:
        """Close the underlying client."""
        await self._client.close()