# Components – UI

- **Category**: Components
- **Constraint ID**: PAT-UI-01
- **Title**: Escape HTML and filter integration entities in cards
- **Description**: Custom Lovelace cards are implemented as custom elements (`class X extends HTMLElement`) in `www/*.js`. Card JavaScript must escape user‑provided strings (e.g., entity names, item names) using an `_esc` helper. Cards must filter Home Assistant states to those belonging to the integration (e.g., check `integration === 'ha_coop_sverige'` or entity ID prefix).
- **Rationale**: Prevents XSS and ensures cards only show the integration’s entities.
- **Severity**: High
- **Layer**: Code
- **References**: www/coop.js (lines 1, 110‑129), www/coop-recipes.js

## Rules
- Custom Lovelace cards are implemented as custom elements (`class X extends HTMLElement`) in `www/*.js`.
- Card JavaScript must escape user‑provided strings (e.g., entity names, item names) using an `_esc` helper.
- Cards must filter Home Assistant states to those belonging to the integration (e.g., check `integration === 'ha_coop_sverige'` or entity ID prefix).

## Examples

### Example 1 – escaping helper
```js
const _esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'"':'&#39;'}[c]));
```
*Source: www/coop.js (line 1)*

### Example 2 – filtering todo entities
```js
const entities = Object.values(this._hass.states).filter((e) => e.entity_id.startsWith('todo.'));
return entities.filter((e) => {
  if (attrs.integration === 'ha_coop_sverige') return true;
  ...
});
```
*Source: www/coop.js (lines 110‑129)*

### Example 3 – Swedish UI labels
```html
<h3 id="list-name" class="list-title">Ingen lista vald</h3>
<button id="create-list-btn" class="styled-btn">+ Ny lista</button>
```
*Source: www/coop.js (lines 16, 13)*

## Anti-patterns

### What NOT to do – injecting raw HTML
```js
container.innerHTML = `<div>${item.name}</div>`;
```
**BAD**: XSS risk and broken rendering if the name contains HTML.

### What NOT to do – no filtering of integration entities
```js
const allTodos = Object.values(this._hass.states).filter((e) => e.entity_id.startsWith('todo.'));
```
**BAD**: Shows todos from other integrations.
