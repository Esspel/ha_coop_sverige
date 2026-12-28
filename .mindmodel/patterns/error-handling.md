# Patterns – Error Handling

- **Category**: Patterns
- **Constraint ID**: PAT-ERR-01
- **Title**: Catch specific exceptions and map auth errors
- **Description**: Catch specific exceptions (`CoopAPIError`, `CoopAuthError`, `TimeoutError`, `aiohttp.ClientError`) instead of bare `except:`. Map `CoopAuthError` to `ConfigEntryAuthFailed` so Home Assistant can re‑authenticate the config entry.
- **Rationale**: Specific handling allows correct recovery and logging; bare except hides bugs and auth failures.
- **Severity**: High
- **Layer**: Code
- **References**: coordinator.py (lines 78‑84), client.py (exception imports)

## Rules
- Catch specific exceptions (`CoopAPIError`, `CoopAuthError`, `TimeoutError`, `aiohttp.ClientError`) instead of bare `except:`.
- Map `CoopAuthError` to `ConfigEntryAuthFailed` so Home Assistant can re‑authenticate the config entry.
- Wrap network calls in `try/except` and convert to `UpdateFailed` or log warnings; never let exceptions propagate unhandled from the coordinator update.

## Examples

### Example 1 – auth error mapping
```python
except CoopAuthError as e:
    _LOGGER.error("Coop authentication failed (cookie expired): %s", e)
    raise ConfigEntryAuthFailed(f"Authentication failed: {e}") from e
```
*Source: coordinator.py (lines 78‑80)*

### Example 2 – network error handling
```python
except (TimeoutError, aiohttp.ClientError) as e:
    raise UpdateFailed(f"Network error fetching loyalty: {e}") from e
```
*Source: coordinator.py (lines 83‑84)*

### Example 3 – tolerant parsing of API responses
```python
raw = getattr(result, "raw", result)
return raw if isinstance(raw, dict) else {}
```
*Source: client.py (lines 88‑89)*

## Anti-patterns

### What NOT to do – bare except
```python
try:
    data = await client.get_something()
except:
    pass
```
**BAD**: Swallows all exceptions, including programming errors, making debugging impossible.

### What NOT to do – not handling auth errors
```python
try:
    data = await client.get_loyalty_summary_yearly()
except Exception:
    data = {}
```
**BAD**: Silently returns empty data on auth failure, hiding the need to re‑authenticate.
