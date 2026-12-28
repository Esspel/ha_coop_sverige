# Patterns – Logging

- **Category**: Patterns
- **Constraint ID**: PAT-LOG-01
- **Title**: Use module logger with lazy formatting
- **Description**: Use a module‑level logger: `_LOGGER = logging.getLogger(__name__)`. Use lazy formatting: `_LOGGER.warning("Failed to fetch stores: %s", e)`. Log at appropriate levels: `error` for auth failures, `warning` for recoverable fetch issues, `debug` for best‑effort fallbacks.
- **Rationale**: Lazy formatting avoids unnecessary string interpolation when the log level is disabled; appropriate levels help filtering and debugging.
- **Severity**: Medium
- **Layer**: Code
- **References**: client.py (line 51), coordinator.py (lines 239, 202‑203)

## Rules
- Use a module‑level logger: `_LOGGER = logging.getLogger(__name__)`.
- Use lazy formatting: `_LOGGER.warning("Failed to fetch stores: %s", e)`.
- Log at appropriate levels: `error` for auth failures, `warning` for recoverable fetch issues, `debug` for best‑effort fallbacks.

## Examples

### Example 1 – module logger
```python
_LOGGER = logging.getLogger(__name__)
```
*Source: client.py (line 51)*

### Example 2 – lazy formatting
```python
_LOGGER.warning("Failed to fetch stores: %s", e)
```
*Source: coordinator.py (line 239)*

### Example 3 – debug for best‑effort
```python
except (TimeoutError, CoopAPIError, CoopAuthError, aiohttp.ClientError) as err:
    _LOGGER.debug("Could not fetch nearby stores: %s", err)
```
*Source: coordinator.py (lines 202‑203)*

## Anti-patterns

### What NOT to do – f‑strings in logging
```python
_LOGGER.warning(f"Failed: {e}")
```
**BAD**: Prevents log‑level filtering and causes string interpolation even when the level is disabled.

### What NOT to do – no logger
```python
print("Failed to fetch stores")
```
**BAD**: Bypasses Home Assistant’s logging system.
