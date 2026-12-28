# Architecture – Layers

- **Category**: Architecture
- **Constraint ID**: PAT-ARC-01
- **Title**: Enforce layer boundaries
- **Description**: All data fetching must go through `CoopCoordinator` (subclass of `DataUpdateCoordinator`). Do not fetch data directly in entity platforms.
- **Rationale**: Centralizes API access, error handling, and update scheduling; prevents redundant API calls and inconsistent data.
- **Severity**: High
- **Layer**: Architecture
- **References**: coordinator.py (lines 70‑84), __init__.py (platform setup)

## Rules
- All data fetching must go through `CoopCoordinator` (subclass of `DataUpdateCoordinator`). Do not fetch data directly in entity platforms.
- The coordinator runs on the configured `update_interval` (default 30 minutes). Do not perform long‑running work inside the update method that blocks the event loop.
- Platforms (`sensor`, `todo`) receive pre‑processed data from the coordinator via `hass.data[DOMAIN]`. Do not re‑implement API calls in platform setups.

## Examples

### Example 1 – coordinator fetch logic
```python
async def _async_update_data(self) -> dict[str, Any]:
    """Fetch data from Coop APIs."""
    try:
        yearly, timeline = await asyncio.gather(
            self.api_client.get_loyalty_summary_yearly(),
            self.api_client.get_loyalty_timeline(),
        )
    except CoopAuthError as e:
        raise ConfigEntryAuthFailed(f"Authentication failed: {e}") from e
    except (TimeoutError, aiohttp.ClientError) as e:
        raise UpdateFailed(f"Network error fetching loyalty: {e}") from e
```
*Source: coordinator.py (lines 70‑84)*

### Example 2 – sensor platform using coordinator data
```python
async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CoopSensor(coordinator)])
```
*Source: __init__.py sensor setup (pattern)*

### Example 3 – todo platform using coordinator data
```python
async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([CoopTodo(coordinator)])
```
*Source: __init__.py todo setup (pattern)*

## Anti-patterns

### What NOT to do – direct API call in sensor setup
```python
async def async_setup_entry(hass, entry, async_add_entities):
    client = CoopAPIClient(...)
    data = await client.get_loyalty_summary_yearly()   # ❌
    async_add_entities([CoopSensor(data)])            # ❌
```
**BAD**: Bypasses the coordinator’s caching, error handling, and update‑interval logic; leads to redundant API calls and stale data.

### What NOT to do – blocking I/O in coordinator
```python
await asyncio.sleep(10)   # simulate heavy work
# ... actual fetch ...
```
**BAD**: Blocks the event loop for 10 seconds, degrading Home Assistant performance and possibly causing time‑outs.
