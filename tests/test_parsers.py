"""Pure-logic tests: unit normalization, ID extraction, float parsing, todo qty regex."""

import re
import sys

sys.path.insert(0, "tests")  # noqa: E402  (conftest stubbing if run standalone)
import conftest  # noqa: E402,F401

# Import integration as top-level package modules via a shim package.
import importlib
import os
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pkg = types.ModuleType("ha_coop_sverige")
pkg.__path__ = [ROOT]
sys.modules.setdefault("ha_coop_sverige", pkg)

services = importlib.import_module("ha_coop_sverige.services")
coordinator = importlib.import_module("ha_coop_sverige.coordinator")
const = importlib.import_module("ha_coop_sverige.const")


def test_normalize_unit():
    assert services.normalize_unit(None) == ""
    assert services.normalize_unit("") == ""
    assert services.normalize_unit(" ST ") == "st"
    assert services.normalize_unit("Kg") == "kg"
    assert services.normalize_unit("unknown") == "unknown"


def test_extract_ids():
    assert services._extract_list_id({"shoppingListId": 42}) == "42"
    assert services._extract_list_id({"id": "x"}) == "x"
    assert services._extract_product_id({"productId": 7}) == "7"
    assert services._extract_list_id({}) == ""
    assert services._to_dict({"a": 1}) == {"a": 1}


def test_extract_lists_container():
    assert services._extract_lists_container({"shoppingLists": [{"id": 1}]}) == [{"id": 1}]
    assert services._extract_lists_container([{"id": 2}, "bad"]) == [{"id": 2}]
    assert services._extract_lists_container(None) == []


def test_to_float():
    f = coordinator._to_float
    assert f(None) == 0.0
    assert f("") == 0.0
    assert f("abc") == 0.0
    assert f("1 234,5") == 1234.5
    assert f(12) == 12.0


def test_todo_quantity_regex():
    # Mirrors todo.py _parse logic patterns (kept in sync manually).
    sorted_units = sorted(const.VALID_UNITS, key=len, reverse=True)
    units_pattern = "|".join(re.escape(u) for u in sorted_units)
    m = re.match(rf"^(\d+(?:[.,]\d+)?)\s*({units_pattern})\s+(.+)$", "2 st Mjölk", re.IGNORECASE)
    assert m and m.group(1) == "2" and m.group(2).lower() == "st" and m.group(3) == "Mjölk"
    m2 = re.match(rf"^(\d+(?:[.,]\d+)?)\s*({units_pattern})\s+(.+)$", "1,5 kg Köttfärs", re.IGNORECASE)
    assert m2 and m2.group(1).replace(",", ".") == "1.5"
    assert re.match(r"^(\d+(?:[.,]\d+)?)\s+(.+)$", "3 Ägg")
