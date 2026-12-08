#!/usr/bin/env python3
"""Test all known Coop API endpoints to find member info endpoints."""

import asyncio
import os
import sys

import aiohttp

# Known base URLs from coop-api (full URLs for some)
BASE_URLS = {
    "loyalty": "https://external.api.coop.se/loyalty",
    "token": "https://www.coop.se/api/spa/token",
    "shopping": "https://proxy.api.coop.se/digital/shoppinglist",
    "personal_offers": "https://external.api.coop.se/digital/personaloffers",
    "store": "https://proxy.api.coop.se/external/store",
    "offers": "https://external.api.coop.se/dke/offers",
    "recipe_search": "https://external.api.coop.se/personalization/search/recipes",
    "recipe_detail": "https://proxy.api.coop.se/external/recipe",
}

# Endpoints to test — all from coop-api/client_async.py
ENDPOINTS = [
    # Loyalty endpoints
    ("loyalty", "/account/points/balance", "v3"),
    ("loyalty", "/account/points/summary/yearly", "v4"),
    ("loyalty", "/account/points/timeline", "v4"),
    ("loyalty", "/account/points/purchasehistory/2024/12", "v3"),

    # Try potential profile/account endpoints
    ("loyalty", "/account/profile", "v3"),
    ("loyalty", "/account/info", "v3"),
    ("loyalty", "/account/me", "v3"),
    ("loyalty", "/member/profile", "v3"),
    ("loyalty", "/member/info", "v3"),
    ("loyalty", "/profile", "v3"),
    ("loyalty", "/account", "v3"),
    ("loyalty", "/account/loyalty", "v3"),
    ("loyalty", "/account/member", "v3"),
    ("loyalty", "/me", "v3"),
    ("loyalty", "/user/profile", "v3"),
    ("loyalty", "/user/info", "v3"),

    # Store & Deals
    ("store", "/favorite-stores/me", "v1"),
    ("store", "/stores/me", "v1"),
    ("store", "/stores/nearby", "v1"),
    ("store", "/stores/{}", "v3"),  # store info by ledger (will fail without ID)
    ("offers", "/sorting-groups/{}", "v3"),  # store deals (will fail without ID)

    # Personal offers
    ("personal_offers", "/offers", "v2"),

    # Recipe search
    ("recipe_search", "/search/recipes", "v1"),
]

async def get_token(session, cookie):
    """Get access token from session cookie."""
    headers = {
        "Cookie": f".AspNetCore.Cookies={cookie}",
        "Accept": "application/json",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    }
    try:
        async with session.get(BASE_URLS["token"], headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("token") or data.get("access_token")
            else:
                print(f"  Token error {resp.status}: {await resp.text()}")
    except aiohttp.ClientError as e:
        print(f"  Token exception: {e}")
    return None

async def test_endpoint(session, token, base, path, version):
    """Test a single endpoint."""
    # Skip endpoints that need placeholders
    if "{}" in path:
        return {"skipped": True, "reason": "needs ID"}

    # Special handling for recipe search (POST)
    method = "GET"
    json_body = None
    if base == "recipe_search" and path == "/search/recipes":
        method = "POST"
        json_body = {
            "session": {},
            "user": {
                "dyid": None,
                "active_consent_accepted": True,
                "dyid_server": None,
            },
            "resultsOptions": {
                "facets": [{"attributeName": "categories", "type": "distinct"}]
            },
        }

    # Determine subscription key
    sub_key = "3becf0ce306f41a1ae94077c16798187"
    if base == "shopping":
        sub_key = "1859ada0cc7f4a60b6b9a60a60adc75d"
    elif base == "store":
        sub_key = "f3f6b13120404943b4258d17a9cdf45a"
    elif base == "offers":
        sub_key = "3becf0ce306f41a1ae94077c16798187"

    url = f"{BASE_URLS[base]}{path}?api-version={version}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Ocp-Apim-Subscription-Key": sub_key,
        "Accept": "application/json",
    }
    if json_body:
        headers["Content-Type"] = "application/json"

    try:
        if method == "GET":
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                text = await resp.text()
                if resp.status == 200:
                    try:
                        import json
                        data = json.loads(text)
                        return {"status": resp.status, "data": data, "keys": list(data.keys()) if isinstance(data, dict) else "list"}
                    except json.JSONDecodeError:
                        return {"status": resp.status, "raw": text[:200]}
                else:
                    return {"status": resp.status, "error": text[:200]}
        else:
            async with session.post(url, headers=headers, json=json_body, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                text = await resp.text()
                if resp.status == 200:
                    try:
                        import json
                        data = json.loads(text)
                        return {"status": resp.status, "data": data, "keys": list(data.keys()) if isinstance(data, dict) else "list"}
                    except json.JSONDecodeError:
                        return {"status": resp.status, "raw": text[:200]}
                else:
                    return {"status": resp.status, "error": text[:200]}
    except aiohttp.ClientError as e:
        return {"error": str(e)}

async def main():
    cookie = os.environ.get("COOP_COOKIE")
    if not cookie:
        print("Set COOP_COOKIE environment variable")
        sys.exit(1)

    print(f"Using cookie: {cookie[:30]}...")

    async with aiohttp.ClientSession() as session:
        # Get token
        print("\n1. Getting access token...")
        token = await get_token(session, cookie)
        if not token:
            print("Failed to get token")
            sys.exit(1)
        print(f"   Got token: {token[:30]}...")

        # Test all endpoints
        print("\n2. Testing endpoints...")
        for base, path, version in ENDPOINTS:
            result = await test_endpoint(session, token, base, path, version)
            status = result.get("status", "ERR")
            if status == 200:
                keys = result.get("keys", "")
                print(f"  ✅ {base}{path}?api-version={version} -> {status} | keys: {keys}")
                # Check for member-related fields
                data = result.get("data", {})
                if isinstance(data, dict):
                    for key in ["memberId", "memberNumber", "member_id", "member_number", "accountInfo", "profile", "lastLoginDate", "lastLogin"]:
                        if key in str(data):
                            print(f"      ⭐ Found '{key}' in response!")
            else:
                print(f"  ❌ {base}{path}?api-version={version} -> {status}")

if __name__ == "__main__":
    asyncio.run(main())