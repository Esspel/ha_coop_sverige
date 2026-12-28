# Architecture – Organization

- **Category**: Architecture
- **Constraint ID**: PAT-ORG-01
- **Title**: Enforce module organization
- **Description**: The integration root is a single Python package with modules: `__init__.py` (setup/unload), `client.py` (thin API wrapper), `coordinator.py` (data update), `services.py` (service definitions), `sensor.py`, `todo.py`, `config_flow.py`, `const.py`.
- **Rationale**: A clear module layout makes the codebase navigable and ensures each concern has a single responsibility.
- **Severity**: Medium
- **Layer**: Architecture
- **References**: __init__.py, client.py, coordinator.py, services.py, sensor.py, todo.py, config_flow.py, const.py

## Rules
- The integration root is a single Python package with modules: `__init__.py` (setup/unload), `client.py` (thin API wrapper), `coordinator.py` (data update), `services.py` (service definitions), `sensor.py`, `todo.py`, `config_flow.py`, `const.py`.
- All public service names and entity unique IDs are defined in `const.py` as constants (`SERVICE_*`, `ATTR_*`, `DOMAIN`). Do not hardcode strings in service registration or entity setup.
- Entity migration and stale registry cleanup are implemented in `__init__.py` (`OLD_SENSOR_MIGRATION`, `_cleanup_stale_registry_entries`). These must be preserved when adding new entities.

## Examples

### Example 1 – const.py constants
```python
DOMAIN = "ha_coop_sverige"
SERVICE_ADD_ITEM = "add_item"
ATTR_NAME = "name"
```
*Source: const.py (lines 15‑39)*

### Example 2 – service registration using constants
```python
async def async_setup_services(hass):
    for service_name in [SERVICE_ADD_ITEM, SERVICE_UPDATE_ITEM, ...]:
        hass.services.async_register(DOMAIN, service_name, ...)
```
*Source: services.py (pattern)*

### Example 3 – entity migration map
```python
OLD_SENSOR_MIGRATION = {
    "total_kr": "intjanad_bonus_12_man",
    "total_points": "intjanad_bonus_poang_12_man",
    ...
}
```
*Source: __init__.py (lines 19‑40)*

## Anti-patterns

### What NOT to do – hardcoding service names
```python
hass.services.async_register("ha_coop_sverige", "add_item", handler)
```
**BAD**: Duplicates the constant and breaks if the service name changes.

### What NOT to do – skipping migration
```python
# No OLD_SENSOR_MIGRATION handling
```
**BAD**: Existing users lose their entity history and automations after upgrade.
