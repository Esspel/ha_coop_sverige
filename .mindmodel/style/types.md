# Style – Types

- **Category**: Style
- **Constraint ID**: PAT-TYP-01
- **Title**: Use modern type hints
- **Description**: Use modern type hints: `str | None`, `list[str]`, `dict[str, Any]`. Use `Any` for loosely typed API payloads; use pydantic models when available. Public functions have explicit return type annotations.
- **Rationale**: Modern syntax reduces verbosity and improves readability; explicit annotations help static analysis.
- **Severity**: Medium
- **Layer**: Code
- **References**: client.py (type hints), coordinator.py (DataUpdateCoordinator[dict[str, Any]]), services.py (_to_dict)

## Rules
- Use modern type hints: `str | None`, `list[str]`, `dict[str, Any]`.
- Use `Any` for loosely typed API payloads; use pydantic models when available.
- Public functions have explicit return type annotations.

## Examples

### Example 1 – modern union syntax
```python
def add_item_to_shopping_list(
    self,
    shopping_list_id: str | int,
    name: str,
    quantity: str | float | None = None,
    unit: str | None = None,
    placement: str | None = None,
) -> Any:
```
*Source: client.py (lines 208‑215)*

### Example 2 – typed coordinator data
```python
class CoopCoordinator(DataUpdateCoordinator[dict[str, Any]]):
```
*Source: coordinator.py (line 37)*

### Example 3 – helper with Any
```python
def _to_dict(item: Any) -> Any:
    return item.model_dump() if hasattr(item, "model_dump") else item
```
*Source: services.py (lines 201‑203)*

## Anti-patterns

### What NOT to do – old typing syntax
```python
def foo(x=None):
    # No type hints
```
**BAD**: Reduces readability and hinders static analysis.

### What NOT to do – using `Any` for everything
```python
def get_data() -> Any:
    # No structure
```
**BAD**: Loses type safety; prefer pydantic models or TypedDict when possible.
