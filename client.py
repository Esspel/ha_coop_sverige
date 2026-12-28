"""API-client for Coop Sverige - thin wrapper around coop-api library."""

import logging
from typing import Any

import aiohttp
from coop_api import (
    ArticleSustainability,
    Associations,
    AutocompleteResult,
    BonusTransactions,
    CampaignPage,
    ConnectedCard,
    Consumption,
    CoopAsyncClient,
    CurrentUser,
    CustomerData,
    Deal,
    ExpiringPoints,
    FavoriteProduct,
    GroupedRecommendations,
    HealthSummary,
    Household,
    IngredientSuggestion,
    LoyaltySummary,
    LoyaltySummaryPrevious,
    LoyaltyTimeline,
    LoyaltyTransaction,
    MonthlyEarnings,
    PersonalOffer,
    PointsMatrix,
    PurchaseHistory,
    RecipeComment,
    RecipeDetail,
    RecipeRating,
    RecommendationResult,
    SearchEntity,
    SearchResultsPage,
    ShoppingList,
    SmartShoppingListData,
    Store,
    StoreInfo,
    StoreSubPage,
    SuggestedList,
    TimelineSummary,
    UserProfile,
    VoucherDetails,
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
    ) -> dict[str, Any]:
        """Search recipes using public endpoint (no auth required)."""
        result = await self._client.search_recipes(query=query, categories=categories)
        raw = getattr(result, "raw", result)
        return raw if isinstance(raw, dict) else {}

    # --- Loyalty/Bonus ---
    async def get_loyalty_summary_yearly(self) -> LoyaltySummary:
        """Get yearly loyalty summary (requires session cookie)."""
        return await self._client.get_loyalty_summary_yearly()

    async def get_loyalty_timeline(self) -> LoyaltyTimeline:
        """Get loyalty timeline (requires session cookie)."""
        return await self._client.get_loyalty_timeline()

    async def get_household(self) -> Household:
        """Get household (requires session cookie)."""
        return await self._client.get_household()

    async def get_associations(self) -> Associations:
        """Get membership associations (requires session cookie)."""
        return await self._client.get_associations()

    async def get_eligible_for_points(self) -> bool:
        """Check points eligibility (requires session cookie)."""
        return await self._client.get_eligible_for_points()

    async def get_points_matrix(self, levels: int = 5) -> PointsMatrix:
        """Get points matrix (requires session cookie)."""
        return await self._client.get_points_matrix(levels=levels)

    async def get_expiring_points(self, year: int) -> list[ExpiringPoints]:
        """Get expiring points for a year (requires session cookie)."""
        return await self._client.get_expiring_points(year)

    async def get_monthly_earnings(self, year: int, month: int) -> MonthlyEarnings:
        """Get monthly earnings (requires session cookie)."""
        return await self._client.get_monthly_earnings(year, month)

    async def get_previous_summary(self) -> LoyaltySummaryPrevious:
        """Get previous loyalty summary (requires session cookie)."""
        return await self._client.get_previous_summary()

    async def get_timeline_summary(self) -> TimelineSummary:
        """Get timeline summary (requires session cookie)."""
        return await self._client.get_timeline_summary()

    async def get_consumption(self) -> Consumption:
        """Get consumption summary (requires session cookie)."""
        return await self._client.get_consumption()

    async def get_consumption_peer(self) -> Consumption:
        """Get peer consumption (requires session cookie)."""
        return await self._client.get_consumption_peer()

    async def get_health_summary(self) -> HealthSummary:
        """Get health summary (requires session cookie)."""
        return await self._client.get_health_summary()

    async def get_voucher_details(self, code: str) -> VoucherDetails:
        """Get voucher details (requires session cookie)."""
        return await self._client.get_voucher_details(code)

    async def get_point_transactions(
        self, *, from_date: str | None = None, to_date: str | None = None,
        year: int | None = None, month: int | None = None, page: int = 0, size: int = 5,
    ) -> list[LoyaltyTransaction]:
        """Get point transactions (requires session cookie)."""
        return await self._client.get_point_transactions(
            from_date=from_date, to_date=to_date, year=year, month=month, page=page, size=size
        )

    async def get_point_withdrawals(
        self, *, from_date: str | None = None, to_date: str | None = None,
        year: int | None = None, month: int | None = None, page: int = 0, size: int = 5,
    ) -> list[LoyaltyTransaction]:
        """Get point withdrawals (requires session cookie)."""
        return await self._client.get_point_withdrawals(
            from_date=from_date, to_date=to_date, year=year, month=month, page=page, size=size
        )

    async def get_bonus_transactions(
        self, *, from_date: str | None = None, to_date: str | None = None,
        year: int | None = None, month: int | None = None, page: int = 0, size: int = 5,
    ) -> BonusTransactions:
        """Get bonus transactions; use year/month (date range 404s live). Requires session cookie."""
        return await self._client.get_bonus_transactions(
            from_date=from_date, to_date=to_date, year=year, month=month, page=page, size=size
        )

    async def purchase_offer(self, offer_id: str | int, payload: dict[str, Any] | None = None) -> Any:
        """Purchase a voucher/offer with points (requires session cookie)."""
        return await self._client.purchase_offer(offer_id, payload)

    async def add_household_member(self, social_security_number: str) -> Any:
        """Add household member by personnummer (requires session cookie)."""
        return await self._client.add_household_member(social_security_number)

    async def get_connected_cards(self) -> list[ConnectedCard]:
        """List connected cards (requires session cookie)."""
        return await self._client.get_connected_cards()

    async def add_connected_card(self, payload: dict[str, Any]) -> Any:
        """Connect a card (requires session cookie)."""
        return await self._client.add_connected_card(payload)

    async def delete_connected_card(self, card_id: str | int) -> Any:
        """Remove a connected card (requires session cookie)."""
        return await self._client.delete_connected_card(card_id)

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

    # --- Personal Offers ---
    async def get_personal_offers(
        self, store_ledger: str | int | None = None
    ) -> list[PersonalOffer]:
        """Get personal offers (requires session cookie)."""
        return await self._client.get_personal_offers(store_ledger=store_ledger)

    async def activate_offer(self, identifier: str) -> dict[str, Any]:
        """Activate an offer (requires session cookie)."""
        return await self._client.activate_offer(identifier)

    async def add_offer_to_shopping_list(
        self,
        shopping_list_id: str | int,
        offer: Any,
    ) -> Any:
        """Add an offer to a shopping list as a product row."""
        if isinstance(offer, Deal):
            return await self._client.add_deal_to_shopping_list(shopping_list_id, offer)
        if isinstance(offer, dict):
            # Callers pass coordinator model_dump() dicts; library expects a
            # PersonalOffer (dereferences .offer_data / .identifier).
            offer_data = (
                offer.get("offer_data")
                or offer.get("offer")
                or (offer.get("raw") or {}).get("offer")
                or {}
            )
            inner_title = offer_data.get("title") or offer_data.get("name")
            raw = offer.get("raw") if isinstance(offer.get("raw"), dict) else offer
            offer = PersonalOffer(
                identifier=str(
                    offer.get("identifier") or offer.get("id") or offer_data.get("identifier") or ""
                ),
                title=str(offer.get("title") or inner_title or ""),
                description=str(offer.get("description") or offer_data.get("description") or ""),
                status=offer.get("status"),
                offer_data=offer_data if isinstance(offer_data, dict) else {},
                raw=raw,
                offer_type=str(offer.get("offer_type") or offer.get("offerType") or "ADOBE"),
            )
        return await self._client.add_offer_to_shopping_list(shopping_list_id, offer)

    # --- Favorite Stores ---
    async def get_favorite_stores(self) -> list[Store]:
        """Get favorite stores (requires session cookie)."""
        return await self._client.get_favorite_stores()

    async def add_favorite_store(self, ledger_id: str | int) -> Any:
        """Add a favorite store (requires session cookie)."""
        return await self._client.add_favorite_store(ledger_id)

    async def remove_favorite_store(self, ledger_id: str | int) -> Any:
        """Remove a favorite store (requires session cookie)."""
        return await self._client.remove_favorite_store(ledger_id)

    async def get_stores_by_ids(self, store_ids: list[str | int]) -> list[Store]:
        """Get stores by ids."""
        return await self._client.get_stores_by_ids(store_ids)

    async def get_store_sub_pages(self, ledger_id: str | int) -> list[StoreSubPage]:
        """Get store sub-pages."""
        return await self._client.get_store_sub_pages(ledger_id)

    async def get_store_campaign_page(self, name: str) -> CampaignPage | None:
        """Get a store campaign page by name (None when missing)."""
        return await self._client.get_store_campaign_page(name)

    # --- Store ---
    async def get_stores_by_coordinates(
        self, latitude: float, longitude: float
    ) -> list[Store]:
        """Get stores by coordinates."""
        return await self._client.get_stores_by_coordinates(latitude, longitude)

    async def get_store_info(
        self, ledger_account_number: str | int, *, include_flyers: bool = False
    ) -> StoreInfo:
        """Get store info."""
        return await self._client.get_store_info(ledger_account_number, include_flyers=include_flyers)

    async def get_sorting_groups(
        self, store_ledger_account_number: str | int
    ) -> list[dict[str, Any]]:
        """Get sorting groups for a store."""
        return await self._client.get_sorting_groups(store_ledger_account_number)

    # --- Purchase History ---
    async def get_purchase_history(self, year: int, month: int) -> list[dict[str, Any]]:
        """Fetch purchase history."""
        history: PurchaseHistory = await self._client.get_purchase_history(year, month)
        # PurchaseHistory has entries which are PurchaseHistoryEntry objects
        return [entry.raw for entry in history.entries]

    # --- Profile (requires session cookie) ---
    async def get_profile(self) -> UserProfile | None:
        """Get profile (None when no profile exists)."""
        return await self._client.get_profile()

    async def create_default_profile(self) -> UserProfile:
        """Create the default profile."""
        return await self._client.create_default_profile()

    async def update_profile(self, payload: dict[str, Any]) -> UserProfile:
        """Update the profile with a raw payload."""
        return await self._client.update_profile(payload)

    async def get_favorite_products(self) -> list[FavoriteProduct]:
        """List favorite products."""
        return await self._client.get_favorite_products()

    async def add_favorite_product(self, product_id: str | int) -> Any:
        """Add a favorite product."""
        return await self._client.add_favorite_product(product_id)

    async def remove_favorite_product(self, product_id: str | int) -> Any:
        """Remove a favorite product."""
        return await self._client.remove_favorite_product(product_id)

    async def get_current_user(self) -> CurrentUser:
        """Get the current user."""
        return await self._client.get_current_user()

    async def get_customer_data(self) -> CustomerData:
        """Get own customer record (addresses, membership engagement).

        Serialized output redacts socialSecurityNumber (coop-api model).
        """
        return await self._client.get_customer_data()

    # --- Smart Shopping Lists (requires session cookie) ---
    async def get_smart_shopping_lists(self) -> SmartShoppingListData:
        """Get smart shopping list data."""
        return await self._client.get_smart_shopping_lists()

    async def get_smart_shopping_list(self, list_id: str | int) -> Any:
        """Get one smart shopping list."""
        return await self._client.get_smart_shopping_list(list_id)

    async def get_suggested_list(self) -> SuggestedList:
        """Get the suggested list."""
        return await self._client.get_suggested_list()

    async def save_suggested_list(self, name: str, products: list[dict[str, Any]]) -> Any:
        """Save a suggested list."""
        return await self._client.save_suggested_list(name, products)

    async def search_ingredients(self, name: str) -> list[IngredientSuggestion]:
        """Search ingredient suggestions."""
        return await self._client.search_ingredients(name)

    async def get_grouped_recommendations(self, amount: int = 150) -> GroupedRecommendations:
        """Get grouped recommendations."""
        return await self._client.get_grouped_recommendations(amount=amount)

    async def rename_smart_shopping_list(self, list_id: str | int, name: str) -> Any:
        """Rename a smart shopping list."""
        return await self._client.rename_smart_shopping_list(list_id, name)

    async def add_recipe_to_smart_list(
        self, list_id: str | int, recipe_id: str | int, ingredients: Any = None
    ) -> Any:
        """Add a recipe to a smart shopping list."""
        return await self._client.add_recipe_to_smart_list(list_id, recipe_id, ingredients)

    async def add_recipe_to_shopping_list(
        self, shopping_list_id: str | int, recipe_id: str | int, ingredients: Any = None
    ) -> Any:
        """Add a recipe to a regular shopping list (requires session cookie)."""
        return await self._client.add_recipe_to_shopping_list(shopping_list_id, recipe_id, ingredients)

    async def remove_recipe_from_smart_list(self, list_id: str | int, recipe_id: str | int) -> Any:
        """Remove a recipe from a smart shopping list."""
        return await self._client.remove_recipe_from_smart_list(list_id, recipe_id)

    # --- Personalization search (public unless noted) ---
    async def search_products(
        self, query: str, *, store_id: str | int | None = None,
        page: int = 0, take: int = 20, quick_search: bool = False,
    ) -> SearchResultsPage:
        """Search products."""
        return await self._client.search_products_loop(
            query, store_id=store_id, page=page, take=take, quick_search=quick_search
        )

    async def search_stores_query(self, query: str, *, take: int = 4) -> SearchResultsPage:
        """Search stores by query."""
        return await self._client.search_stores_loop(query, take=take)

    async def search_entities(self, query: str, *, store_id: str | int | None = None, take: int = 20, page: int = 0) -> SearchResultsPage:
        """Search entities."""
        return await self._client.search_entities(query, store_id=store_id, take=take, page=page)

    async def search_entities_by_attribute(
        self, body: dict[str, Any], *, store_id: str | int | None = None
    ) -> SearchResultsPage:
        """Search entities by attribute body."""
        return await self._client.search_entities_by_attribute(body, store_id=store_id)

    async def search_entities_by_id(
        self, ids: list[str | int], *, store_id: str | int | None = None
    ) -> list[SearchEntity]:
        """Look up entities by ids."""
        return await self._client.search_entities_by_id(ids, store_id=store_id)

    async def search_pointshop_by_id(self, ids: list[str | int], *, store_id: str | int | None = None) -> list[SearchEntity]:
        """Look up pointshop entities by ids (store params required upstream)."""
        try:
            return await self._client.search_pointshop_by_id(ids, store_id=store_id)
        except TypeError:
            return await self._client.search_pointshop_by_id(ids)

    async def search_pointshop(self, query: str = "", *, take: int = 20, page: int = 0) -> SearchResultsPage:
        """Search the pointshop."""
        return await self._client.search_pointshop(query, take=take, page=page)

    async def autocomplete(self, query: str, *, take: int = 5) -> AutocompleteResult:
        """Get autocomplete suggestions."""
        return await self._client.autocomplete(query, take=take)

    async def get_related_products(
        self, product_id: str | int, *, take: int = 10, store_id: str | int | None = None
    ) -> RecommendationResult:
        """Get related products."""
        return await self._client.get_related_products(product_id, take=take, store_id=store_id)

    async def get_related_products_multiple(
        self, product_ids: list[str | int], *, take: int = 10, store_id: str | int | None = None
    ) -> RecommendationResult:
        """Get related products for multiple ids."""
        return await self._client.get_related_products_multiple(product_ids, take=take, store_id=store_id)

    async def get_product_promotions(
        self, body: dict[str, Any], *, store_id: str | int | None = None
    ) -> SearchResultsPage:
        """Get product promotions."""
        return await self._client.get_product_promotions(body, store_id=store_id)

    async def get_popular_recommendations(
        self, *, store_id: str | int | None = None, take: int = 20
    ) -> RecommendationResult:
        """Get popular recommendations."""
        return await self._client.get_popular_recommendations(store_id=store_id, take=take)

    async def get_basket_recommendations(
        self, body: dict[str, Any], *, store_id: str | int | None = None
    ) -> RecommendationResult:
        """Get basket recommendations."""
        return await self._client.get_basket_recommendations(body, store_id=store_id)

    async def get_complementary_recommendations(
        self, body: dict[str, Any], *, store_id: str | int | None = None
    ) -> RecommendationResult:
        """Get complementary recommendations."""
        return await self._client.get_complementary_recommendations(body, store_id=store_id)

    async def get_recent_recommendations(
        self, *, behavior_type: str | None = None, page: int = 0, take: int = 20, store_id: str | int | None = None
    ) -> RecommendationResult:
        """Get recent product recommendations (requires session cookie)."""
        return await self._client.get_recent_recommendations(
            behavior_type=behavior_type, page=page, take=take, store_id=store_id
        )

    async def get_recent_recipe_recommendations(
        self, *, take: int = 20, page: int = 0, behavior_type: str | None = None
    ) -> RecommendationResult:
        """Get recent recipe recommendations (requires session cookie)."""
        return await self._client.get_recent_recipe_recommendations(
            take=take, page=page, behavior_type=behavior_type
        )

    async def get_article_sustainability(self, article_id: str | int) -> ArticleSustainability:
        """Get article sustainability data."""
        return await self._client.get_article_sustainability(article_id)

    # --- Recipe extras ---
    async def get_recipe_rating(self, recipe_id: str | int) -> RecipeRating:
        """Get public recipe rating."""
        return await self._client.get_recipe_rating(recipe_id)

    async def get_my_recipe_rating(self, recipe_id: str | int) -> RecipeRating:
        """Get own recipe rating (requires session cookie)."""
        return await self._client.get_my_recipe_rating(recipe_id)

    async def rate_recipe(self, recipe_id: str | int, rating: int) -> Any:
        """Rate a recipe (requires session cookie)."""
        return await self._client.rate_recipe(recipe_id, rating)

    async def get_recipe_comments(self, recipe_id: str | int) -> list[RecipeComment]:
        """Get recipe comments."""
        return await self._client.get_recipe_comments(recipe_id)

    async def save_recipe_comment(self, recipe_id: str | int, author_name: str, comment: str) -> Any:
        """Save a recipe comment (requires session cookie)."""
        return await self._client.save_recipe_comment(recipe_id, author_name, comment)

    async def get_favorite_recipes(self) -> list[RecipeDetail]:
        """Get favorite recipes (requires session cookie)."""
        return await self._client.get_favorite_recipes()

    async def save_favorite_recipe(self, recipe_id: str | int) -> bool:
        """Favorite a recipe (requires session cookie)."""
        return await self._client.save_favorite_recipe(recipe_id)

    async def remove_favorite_recipe(self, recipe_id: str | int) -> bool:
        """Remove a favorite recipe (requires session cookie)."""
        return await self._client.remove_favorite_recipe(recipe_id)

    async def get_recipe_category_list(self) -> Any:
        """List categories from the category endpoint."""
        return await self._client.get_recipe_categories()

    async def get_recipe_categories_by_id(self, recipe_id: str | int) -> Any:
        """Get categories of one recipe."""
        return await self._client.get_recipe_categories_by_id(recipe_id)

    async def search_recipes_by_ean(self, eans: Any) -> Any:
        """Search recipes by EAN (requires session cookie)."""
        return await self._client.search_recipes_by_ean(eans)

    async def close(self) -> None:
        """Close the underlying client."""
        await self._client.close()


# Re-export exceptions for backward compatibility
__all__ = [
    "CoopAPIClient",
    "CoopAPIError",
    "CoopAuthError",
]