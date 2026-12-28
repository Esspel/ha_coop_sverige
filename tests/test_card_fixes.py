"""Regression tests for the custom-card offer/recipe bugs.

Covers:
- personal offer names surviving sensor normalization (model_dump shape)
- dict -> PersonalOffer conversion before the library sees it
- store deals added as plain items (never activate_offer)
- recipe handler accepting `title`-named items and string ratings
"""

import asyncio
import importlib
import os
import sys
import types
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conftest  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pkg = types.ModuleType("ha_coop_sverige")
pkg.__path__ = [ROOT]
sys.modules.setdefault("ha_coop_sverige", pkg)

client_mod = importlib.import_module("ha_coop_sverige.client")
sensor_mod = importlib.import_module("ha_coop_sverige.sensor")
services_mod = importlib.import_module("ha_coop_sverige.services")
const_mod = importlib.import_module("ha_coop_sverige.const")

PERSONAL_DUMP = {
    "identifier": "01a2584fbd2267fe5855f55a8d2c992e",
    "title": "Billigare mjölk",
    "description": "Rabatt på mjölk",
    "status": "1",
    "offer_data": {"identifier": "01a2584fbd2267fe5855f55a8d2c992e", "name": "Billigare mjölk"},
    "raw": {"offer": {"identifier": "01a2584fbd2267fe5855f55a8d2c992e", "name": "Billigare mjölk"}},
}

STORE_RAW = [
    {
        "campaigns": [
            {
                "id": "1452-47032-1136639",
                "campaignId": "1452-47032-1136639",
                "heading": "Arla Mjölk 1L",
                "content": {"title": "Arla Mjölk 1L", "brand": "Arla"},
            }
        ]
    }
]


def _make_client(upstream):
    obj = client_mod.CoopAPIClient.__new__(client_mod.CoopAPIClient)
    obj._client = upstream
    obj.api_client = upstream
    return obj


def _capture_handlers(coordinator):
    handlers = {}

    class FakeServices:
        def async_register(self, domain, service, handler, **kwargs):
            handlers[service] = handler

    hass = SimpleNamespace(
        services=FakeServices(),
        data={const_mod.DOMAIN: {"entry1": coordinator}},
    )
    asyncio.run(services_mod.async_setup_services(hass))
    return handlers


class _Coord:
    def __init__(self, data, api_client):
        self.data = data
        self.api_client = api_client

    async def async_request_refresh(self):
        pass


def test_normalize_offers_keeps_name_from_dump():
    out = sensor_mod._normalize_offers([PERSONAL_DUMP])
    assert out[0]["identifier"] == "01a2584fbd2267fe5855f55a8d2c992e"
    assert out[0].get("name") or out[0].get("title")
    assert "Billigare mjölk" in (out[0].get("name"), out[0].get("title"))


def test_client_converts_dict_offer_to_personal_offer():
    upstream = MagicMock()
    upstream.add_offer_to_shopping_list = AsyncMock(return_value="ok")
    c = _make_client(upstream)
    result = asyncio.run(
        c.add_offer_to_shopping_list(shopping_list_id="3114703", offer=dict(PERSONAL_DUMP))
    )
    assert result == "ok"
    passed = upstream.add_offer_to_shopping_list.await_args.args[1]
    assert passed.identifier == "01a2584fbd2267fe5855f55a8d2c992e"
    assert passed.offer_data  # library dereferences this; a dict used to crash here


def test_add_recipe_to_shopping_list_service():
    upstream = MagicMock()
    upstream.get_shopping_lists = AsyncMock(return_value=[{"ID": "3134989", "Name": "Test"}])
    upstream.add_recipe_to_shopping_list = AsyncMock(
        return_value={
            "result": {},
            "recipe_id": "4628368",
            "internal_recipe_id": "12833",
            "ingredient_count": 10,
        }
    )
    api = _make_client(upstream)
    coord = _Coord({}, api)
    handlers = _capture_handlers(coord)

    result = asyncio.run(
        handlers["add_recipe_to_shopping_list"](
            SimpleNamespace(data={"list_id": "3134989", "recipe_id": "4628368"})
        )
    )
    assert result == {
        "success": True,
        "list_id": "3134989",
        "recipe_id": "4628368",
        "ingredient_count": 10,
        "internal_recipe_id": "12833",
    }
    upstream.add_recipe_to_shopping_list.assert_awaited_once_with("3134989", "4628368", None)


def test_add_personal_offer_via_service():
    upstream = MagicMock()
    upstream.add_offer_to_shopping_list = AsyncMock(return_value="ok")
    upstream.add_item_to_shopping_list = AsyncMock(return_value="ok")
    upstream.activate_offer = AsyncMock(return_value="ok")
    upstream.get_shopping_lists = AsyncMock(return_value=[{"id": "3114703", "name": "Lista"}])
    api = _make_client(upstream)
    coord = _Coord({"personal_offers": [PERSONAL_DUMP]}, api)
    handlers = _capture_handlers(coord)

    result = asyncio.run(
        handlers["add_offer_to_shopping_list"](
            SimpleNamespace(
                data={
                    "offer_identifier": "01a2584fbd2267fe5855f55a8d2c992e",
                    "list_id": "3114703",
                }
            )
        )
    )
    assert result["success"] is True
    upstream.add_offer_to_shopping_list.assert_awaited_once()
    upstream.activate_offer.assert_not_awaited()


def test_add_store_offer_via_offer_endpoint_never_activates():
    upstream = MagicMock()
    upstream.add_offer_to_shopping_list = AsyncMock(return_value="ok")
    upstream.add_deal_to_shopping_list = AsyncMock(return_value="ok-deal")
    upstream.add_item_to_shopping_list = AsyncMock(return_value="ok")
    upstream.activate_offer = AsyncMock(return_value="ok")
    upstream.get_shopping_lists = AsyncMock(return_value=[{"id": "3114703", "name": "Lista"}])
    api = _make_client(upstream)
    coord = _Coord({"personal_offers": [], "primary_store_offers": STORE_RAW}, api)
    handlers = _capture_handlers(coord)

    result = asyncio.run(
        handlers["add_offer_to_shopping_list"](
            SimpleNamespace(
                data={"offer_identifier": "1452-47032-1136639", "list_id": "3114703"}
            )
        )
    )
    assert result["success"] is True
    upstream.activate_offer.assert_not_awaited()
    upstream.add_item_to_shopping_list.assert_not_awaited()
    upstream.add_offer_to_shopping_list.assert_not_awaited()
    upstream.add_deal_to_shopping_list.assert_awaited_once()
    passed = upstream.add_deal_to_shopping_list.await_args.args[1]
    assert passed.campaign_id == "1452-47032-1136639"
    assert passed.offer_type == "DKE"
    assert "Mjölk" in passed.title


def test_search_recipes_accepts_title_items_and_string_rating():
    payload = {
        "results": {
            "count": 1,
            "items": [
                {
                    "id": 123,
                    "title": "Test Recipe",
                    "average_rating": "4.5",
                    "categories": ["Middag"],
                }
            ],
            "facets": [{"values": [{"name": "Middag"}]}],
        }
    }
    api = SimpleNamespace(search_recipes=AsyncMock(return_value=payload))
    coord = _Coord({}, api)
    handlers = _capture_handlers(coord)

    result = asyncio.run(
        handlers["search_recipes"](SimpleNamespace(data={"query": "pasta"}))
    )
    items = result["results"]["items"]
    assert len(items) == 1
    assert items[0]["name"] == "Test Recipe"
    assert items[0]["rating"] == 4.5
