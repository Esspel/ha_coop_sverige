# Domain – Concepts

- **Category**: Domain
- **Constraint ID**: PAT-DOM-01
- **Title**: Use Swedish for user-facing domain terms
- **Description**: Business terms are Swedish (e.g., `bonus`, `poäng`, `inköpslista`, `butik`, `erbjudande`) in user‑facing strings and translations. API entity names follow the Coop API domain: loyalty, shopping lists, personal offers, stores, recipes, household, cards. Configuration options use English keys (e.g., `session_cookie`, `scan_interval`) but are translated in `translations/*.json`.
- **Rationale**: Provides a consistent, localized user experience and matches the existing documentation and translations.
- **Severity**: Medium
- **Layer**: Documentation
- **References**: translations/sv.json, README.md, const.py (service names)

## Rules
- Business terms are Swedish (e.g., `bonus`, `poäng`, `inköpslista`, `butik`, `erbjudande`) in user‑facing strings and translations.
- API entity names follow the Coop API domain: loyalty, shopping lists, personal offers, stores, recipes, household, cards.
- Configuration options use English keys (e.g., `session_cookie`, `scan_interval`) but are translated in `translations/*.json`.

## Examples

### Example 1 – Swedish sensor names in translations
```json
"intjanad_bonus_12_man": { "name": "Intjänad bonus 12 mån (kr)" }
```
*Source: translations/sv.json (lines 37‑39)*

### Example 2 – service names in const.py
```python
SERVICE_GET_SHOPPING_LISTS = "get_shopping_lists"
SERVICE_GET_PERSONAL_OFFERS = "get_personal_offers"
```
*Source: const.py (lines 35‑36)*

### Example 3 – domain terms in README
```markdown
### 🛒 1. Inköpslistor (Home Assistant Todo-integration & Lovelace-kort)
```
*Source: README.md (lines 13‑14)*

## Anti-patterns

### What NOT to do – English domain names in UI
```json
"total_savings": { "name": "Total Savings" }
```
**BAD**: Breaks the Swedish user experience.

### What NOT to do – mixing domain terms
```python
def get_store_info(store_id: str) -> dict:
    # Use "store" instead of "butik"
```
**BAD**: Inconsistent with the rest of the codebase and documentation.
