# Patterns – Data Fetching

- **Category**: Patterns
- **Constraint ID**: PAT-FETCH-01
- **Title**: Centralize API access and normalize responses
- **Description**: All API access goes through the `CoopAPIClient` wrapper, which delegates to `CoopAsyncClient` from `coop_api`. Use `asyncio.gather` for independent concurrent fetches. Normalize API responses: accept both pydantic models and raw dicts; use `model_dump()` when available, otherwise treat as dict.
- **Rationale**: Centralizing access ensures consistent error handling and reduces coupling to the underlying library; normalization makes the rest of the code robust to API shape changes.
- **Severity**: High
- **Layer**: Code
- **References**: client.py (wrapper), coordinator.py (gather and normalization), services.py (extraction helpers)

## Rules
- All API access goes through the `CoopAPIClient` wrapper, which delegates to `CoopAsyncClient` from `coop_api`.
- Use `asyncio.gather` for independent concurrent fetches (e.g., loyalty summary and timeline).
- Normalize API responses: accept both pydantic models and raw dicts; use `model_dump()` when available, otherwise treat as dict.

## Examples

### Example 1 – concurrent fetch
```python
yearly, timeline = await asyncio.gather(
    self.api_client.get_loyalty_summary_yearly(),
    self.api_client.get_loyalty_timeline(),
)
```
*Source: coordinator.py (lines 74‑77)*

### Example 2 – response normalization
```python
if isinstance(raw_lists, list):
    shopping_lists = [item.model_dump() if hasattr(item, "model_dump") else item for item in raw_lists]
elif isinstance(raw_lists, dict):
    shopping_lists = raw_lists.get("shoppingLists") or raw_lists.get("lists") or []
```
*Source: coordinator.py (lines 89‑98)*

### Example 3 – tolerant extraction of nested data
```python
def _extract_list_id(data: dict[str, Any]) -> str:
    return str(data.get("id") or data.get("shoppingListID") or data.get("shoppingListId") or data.get("listId") or data.get("ID") or "")
```
*Source: services.py (lines 179‑188)*

## Anti-patterns

### What NOT to do – assuming a single response shape
```python
data = await client.get_something()
# Assume data is always a dict with key "items"
items = data["items"]
```
**BAD**: Crashes when the API returns a list or a different key.

### What NOT to do – ignoring concurrent fetch errors
```python
yearly, timeline = await asyncio.gather(...)
# No try/except around gather
```
**BAD**: One failing call cancels the other and raises unhandled.
