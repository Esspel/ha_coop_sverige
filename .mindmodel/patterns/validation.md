# Patterns – Validation

- **Category**: Patterns
- **Constraint ID**: PAT-VAL-01
- **Title**: Validate service arguments and normalize data
- **Description**: Service call arguments are validated with `vol.Schema` (voluptuous) using `cv.string`, `cv.boolean`, etc. Unit strings are normalized against `VALID_UNITS` from `coop_api.config`. Helper functions for extracting IDs and parsing floats tolerate missing keys and different key variants.
- **Rationale**: Ensures service calls receive well‑formed data and that API variations do not crash the integration.
- **Severity**: Medium
- **Layer**: Code
- **References**: services.py (schemas, normalize_unit, _extract_list_id), coordinator.py (_to_float)

## Rules
- Service call arguments are validated with `vol.Schema` (voluptuous) using `cv.string`, `cv.boolean`, etc.
- Unit strings are normalized against `VALID_UNITS` from `coop_api.config`.
- Helper functions for extracting IDs and parsing floats tolerate missing keys and different key variants.

## Examples

### Example 1 – voluptuous schema for add_item
```python
SCHEMA_ADD_ITEM = vol.Schema({
    vol.Required(ATTR_NAME): cv.string,
    vol.Optional(ATTR_LIST_ID): cv.string,
    vol.Optional(ATTR_QUANTITY, default="1"): cv.string,
    vol.Optional(ATTR_UNIT, default=""): cv.string,
    vol.Optional(ATTR_PLACEMENT, default=""): cv.string,
    vol.Optional(ATTR_ENTRY_ID): cv.string,
})
```
*Source: services.py (lines 235‑244)*

### Example 2 – unit normalization
```python
def normalize_unit(unit: str | None) -> str:
    if not unit:
        return ""
    cleaned = unit.strip().lower()
    for valid in VALID_UNITS:
        if cleaned == valid.lower():
            return valid
    return unit.strip()
```
*Source: services.py (lines 167‑175)*

### Example 3 – tolerant float parsing
```python
def _to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).replace("\xa0", "").replace(" ", "").replace(",", "."))
        except (TypeError, ValueError):
            return default
```
*Source: coordinator.py (lines 25‑34)*

## Anti-patterns

### What NOT to do – no schema for service calls
```python
hass.services.async_register(DOMAIN, SERVICE_ADD_ITEM, handler)
# handler receives arbitrary data
```
**BAD**: Service calls can crash the integration with malformed data.

### What NOT to do – strict key assumptions
```python
data["shoppingListID"]  # KeyError if missing
```
**BAD**: Crashes on API variations.
