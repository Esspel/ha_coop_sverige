"""API-client for Coop Sverige - thin wrapper around coop-api library."""

import logging
from typing import Any

import aiohttp

from coop_api import (
    CoopAsyncClient,
    CoopAuthError,
    CoopAPIError,
    LoyaltyBalance,
    LoyaltySummary,
    LoyaltyTimeline,
    ShoppingList,
    PersonalOffer,
    Store,
    StoreInfo,
    RecipeSearchResult,
    RecipeDetail,
    PurchaseHistory,
)

from .const import (
    CONF_SUB_KEY,
    DEFAULT_SUB_KEY,
)

_LOGGER = logging.getLogger(__name__)


class CoopAPIClient:
    """Thin wrapper around coop_api.CoopAsyncClient for Home Assistant compatibility."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        session_cookie: str,
        sub_key: str | None = None,
    ) -> None:
        """Initialize the API client."""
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
        """Fetch yearly loyalty points summary as dict for backwards compatibility."""
        summary: LoyaltySummary = await self._client.get_loyalty_summary_yearly()
        return summary.raw

    async def get_loyalty_timeline(self) -> dict[str, Any]:
        """Fetch monthly bonus timeline and loyalty ladder progress as dict."""
        timeline: LoyaltyTimeline = await self._client.get_loyalty_timeline()
        return timeline.raw

    # --- Shopping Lists API ---

    async def get_shopping_lists(self) -> list[dict[str, Any]] | dict[str, Any]:
        """Fetch all shopping lists."""
        lists: list[ShoppingList] = await self._client.get_shopping_lists()
        return [lst.raw for lst in lists]

    async def create_shopping_list(self, name: str) -> dict[str, Any]:
        """Create a new empty shopping list."""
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
        product_id: str | int | list[str | int],
    ) -> Any:
        """Delete one or more items from a shopping list."""
        return await self._client.delete_item_from_shopping_list(
            shopping_list_id=shopping_list_id,
            product_id=product_id,
        )

    # --- Personal Offers API ---

    async def get_personal_offers(
        self, store_ledger: str | int | None = None
    ) -> list[dict[str, Any]]:
        """Fetch targeted personal member offers."""
        offers: list[PersonalOffer] = await self._client.get_personal_offers(store_ledger)
        return [offer.raw for offer in offers]

    async def activate_offer(self, identifier: str) -> dict[str, Any]:
        """Activate a personal offer by its identifier."""
        return await self._client.activate_offer(identifier)

    async def add_offer_to_shopping_list(
        self,
        shopping_list_id: str | int,
        offer: dict[str, Any],
    ) -> Any:
        """Add an offer to a shopping list as a product row."""
        # Convert dict to PersonalOffer for the new API
        from coop_api.models import PersonalOffer as PersonalOfferModel
        offer_obj = PersonalOfferModel.from_dict(offer)
        return await self._client.add_offer_to_shopping_list(shopping_list_id, offer_obj)

    # --- Store & Deals API ---

    async def get_favorite_stores(self) -> list[dict[str, Any]]:
        """Fetch the member's favorite stores."""
        stores: list[Store] = await self._client.get_favorite_stores()
        return [store.raw for store in stores]

    async def get_stores_by_coordinates(
        self, latitude: float, longitude: float
    ) -> list[dict[str, Any]]:
        """Find nearby stores based on geographical coordinates."""
        stores: list[Store] = await self._client.get_stores_by_coordinates(latitude, longitude)
        return [store.raw for store in stores]

    async def get_store_info(self, ledger_account_number: str | int) -> dict[str, Any]:
        """Fetch comprehensive store info, services and opening hours."""
        store_info: StoreInfo = await self._client.get_store_info(ledger_account_number)
        return store_info.raw

    async def get_sorting_groups(
        self, store_ledger_account_number: str | int
    ) -> dict[str, Any]:
        """Fetch campaigns, sorting groups and product deals for a store."""
        return await self._client.get_sorting_groups(store_ledger_account_number)

    # --- Recipe Search API ---

    async def search_recipes(
        self, query: str = "", categories: list[str] | None = None
    ) -> dict[str, Any]:
        """Search recipes with optional text query and category filters."""
        result: RecipeSearchResult = await self._client.search_recipes(query, categories)
        return result.raw

    # --- Purchase History / Köphistorik API ---

    async def get_purchase_history(
        self, year: int | None = None, month: int | None = None
    ) -> list[dict[str, Any]]:
        """Fetch monthly purchase and points history."""
        history: PurchaseHistory = await self._client.get_purchase_history(year, month)
        return history.raw


# Re-export exceptions for backwards compatibility
CoopAuthError = CoopAuthError
CoopAPIError = CoopAPIError