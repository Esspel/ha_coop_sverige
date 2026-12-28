# Dependencies

- **Category**: Dependencies
- **Constraint ID**: PAT-DEP-01
- **Title**: Use only declared dependencies
- **Description**: All runtime imports must come from dependencies declared in `manifest.json` (Home Assistant core) or `requirements` (coop-api). Do not add new imports without updating the manifest.
- **Rationale**: Prevents import errors in the Home Assistant runtime and keeps the integration installable via HACS.
- **Severity**: High
- **Layer**: Code
- **References**: manifest.json (lines 7‑8), client.py (imports)

## Rules
- Use only declared dependencies from `manifest.json` and `requirements.txt`. Do not add runtime imports without updating the manifest.
- Prefer `coop_api` library over direct HTTP calls to Coop APIs; the library handles authentication, pagination, and response parsing.
- `aiohttp` is used for the underlying async HTTP client; keep session reuse via `CoopAsyncClient` and do not create new `ClientSession` per request.

## Examples

### Example 1 – manifest.json dependencies
```json
{
  "dependencies": ["http", "frontend"],
  "requirements": ["git+https://github.com/Esspel/coop-api@main#egg=coop-api"]
}
```
*Source: manifest.json (lines 7‑8)*

### Example 2 – importing coop_api constants
```python
from coop_api.config import DEFAULT_SUB_KEY, VALID_PLACEMENTS, VALID_UNITS
```
*Source: const.py (lines 3‑7)*

### Example 3 – using aiohttp ClientSession via CoopAsyncClient
```python
self._client = CoopAsyncClient(
    session=session,
    session_cookie=session_cookie,
    subscription_key=sub_key,
)
```
*Source: client.py (lines 74‑78)*

## Anti-patterns

### What NOT to do – direct HTTP calls without coop_api
```python
import aiohttp
async with aiohttp.ClientSession() as session:
    async with session.get("https://coop.se/api/...") as resp:
        # Missing auth, pagination, error handling
        data = await resp.json()
```
**BAD**: Bypasses authentication, rate‑limiting, and the library’s robust parsing; increases risk of breakage when Coop changes its API.

### What NOT to do – creating a new ClientSession per request
```python
session = aiohttp.ClientSession()
# ... use session ...
# Forgetting to close the session leads to resource leaks
```
**BAD**: Each call spawns a new TCP connection and never closes the session, causing connection exhaustion under load.
