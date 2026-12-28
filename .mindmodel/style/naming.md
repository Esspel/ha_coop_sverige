# Style – Naming

- **Category**: Style
- **Constraint ID**: PAT-NAM-01
- **Title**: Use UPPER_SNAKE_CASE for constants
- **Description**: Constants are UPPER_SNAKE_CASE: `DOMAIN`, `SERVICE_ADD_ITEM`, `ATTR_NAME`. Configuration option keys are defined in `const.py` (e.g., `CONF_SESSION_COOKIE = "session_cookie"`). Entity unique IDs are derived from translation keys (Swedish) and prefixed with the config entry ID.
- **Rationale**: Consistent naming makes constants discoverable and avoids collisions.
- **Severity**: Medium
- **Layer**: Code
- **References**: const.py (lines 15‑39), __init__.py (unique ID construction)

## Rules
- Constants are UPPER_SNAKE_CASE: `DOMAIN`, `SERVICE_ADD_ITEM`, `ATTR_NAME`.
- Configuration option keys are defined in `const.py` (e.g., `CONF_SESSION_COOKIE = "session_cookie"`).
- Entity unique IDs are derived from translation keys (Swedish) and prefixed with the config entry ID.

## Examples

### Example 1 – constant definitions
```python
DOMAIN = "ha_coop_sverige"
SERVICE_ADD_ITEM = "add_item"
ATTR_NAME = "name"
```
*Source: const.py (lines 15‑39)*

### Example 2 – config option constants
```python
CONF_SESSION_COOKIE = "session_cookie"
CONF_SUB_KEY = "ocp_apim_subscription_key"
CONF_STORE_LEDGER_ACCOUNT = "store_ledger_account"
CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 30
```
*Source: const.py (lines 17‑21)*

### Example 3 – entity unique ID pattern
```python
old_unique_id = f"{entry_id}_{old_suffix}"
new_unique_id = f"{entry_id}_{new_suffix}"
```
*Source: __init__.py (lines 111‑126)*

## Anti-patterns

### What NOT to do – camelCase constants
```python
serviceAddItem = "add_item"
```
**BAD**: Breaks the codebase convention and makes grep harder.

### What NOT to do – hardcoding entity unique IDs
```python
entity_reg.async_update_entity(old_entity_id, new_unique_id="sensor.coop_total_kr")
```
**BAD**: Duplicates the migration logic and breaks when the entry ID changes.
