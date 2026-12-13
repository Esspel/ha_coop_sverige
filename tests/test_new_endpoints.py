"""Delegation tests for the extended coop-api client wrappers (HEAD 3046280)."""

import asyncio
import importlib
import os
import sys
import types
from unittest.mock import AsyncMock, MagicMock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conftest  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pkg = types.ModuleType("ha_coop_sverige")
pkg.__path__ = [ROOT]
sys.modules.setdefault("ha_coop_sverige", pkg)

client_mod = importlib.import_module("ha_coop_sverige.client")


def _make_client(upstream):
    obj = client_mod.CoopAPIClient.__new__(client_mod.CoopAPIClient)
    obj._client = upstream
    obj.api_client = upstream
    return obj


def test_delegates_loyalty_and_profile():
    upstream = MagicMock()
    upstream.get_expiring_points = AsyncMock(return_value=["row"])
    upstream.get_profile = AsyncMock(return_value={"name": "N"})
    c = _make_client(upstream)
    assert asyncio.run(c.get_expiring_points(2026)) == ["row"]
    assert asyncio.run(c.get_profile()) == {"name": "N"}
    upstream.get_expiring_points.assert_awaited_once_with(2026)


def test_renamed_delegations():
    upstream = MagicMock()
    upstream.search_products_loop = AsyncMock(return_value="page")
    upstream.search_stores_loop = AsyncMock(return_value="page2")
    upstream.get_recipe_categories = AsyncMock(return_value=["cat"])
    c = _make_client(upstream)

    assert asyncio.run(c.search_products("mjölk", store_id="253000")) == "page"
    upstream.search_products_loop.assert_awaited_once()
    assert asyncio.run(c.search_stores_query("coop")) == "page2"
    upstream.search_stores_loop.assert_awaited_once()
    assert asyncio.run(c.get_recipe_category_list()) == ["cat"]
    upstream.get_recipe_categories.assert_awaited_once()


def test_get_store_info_forwards_flyers():
    upstream = MagicMock()
    upstream.get_store_info = AsyncMock(return_value="info")
    c = _make_client(upstream)
    assert asyncio.run(c.get_store_info("012345", include_flyers=True)) == "info"
    upstream.get_store_info.assert_awaited_once_with("012345", include_flyers=True)
