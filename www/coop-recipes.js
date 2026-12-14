const _esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

class CoopRecipeSearchCard extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    if (!this.content) {
      this.innerHTML = `
        <ha-card header="Coop Recept">
          <div class="card-content">
            <form id="recipe-search-form" class="search-form">
              <input type="text" id="recipe-query" placeholder="Sök recept..." required class="styled-input">
              <button type="submit" class="styled-btn">Sök</button>
            </form>
            <div id="recipe-results" class="results"></div>
          </div>
        </ha-card>
        <style>
          .card-content { display: flex; flex-direction: column; gap: 12px; }
          .search-form { display: flex; gap: 8px; }
          .styled-input { flex: 1; padding: 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
          .styled-btn { padding: 8px 14px; border: none; border-radius: 6px; background: var(--primary-color); color: var(--text-primary-color, #fff); font-weight: bold; cursor: pointer; }
          .results { display: flex; flex-direction: column; gap: 6px; }
          .recipe-item { padding: 8px 12px; border-radius: 8px; background: var(--secondary-background-color); }
        </style>
      `;
      this.content = true;
      this._bindEvents();
    }
  }

  _bindEvents() {
    const form = this.querySelector('#recipe-search-form');
    if (!form) return;
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      this._search();
    });
  }

  async _search() {
    const queryInput = this.querySelector('#recipe-query');
    const query = queryInput ? queryInput.value.trim() : '';
    if (!query) return;
    const results = this.querySelector('#recipe-results');
    if (!results) return;
    results.textContent = 'Söker...';

    const hass = this._hass;
    if (!hass || !hass.callService) {
      results.textContent = 'Home Assistant oåtkomligt';
      return;
    }

    try {
      // 5th arg returnResponse=true: without it HA resolves {} and the
      // search looks empty ("Inga recept hittades").
      const response = await hass.callService(
        'ha_coop_sverige',
        'search_recipes',
        { query: query },
        {},
        true
      );
      // HA ≥ 2024.7 returns the response object directly; older versions
      // may wrap it in a ServiceCallResponse with .getResponse().
      let data = response;
      if (data && typeof data.getResponse === 'function') {
        data = data.getResponse();
      }
      if (!data || data.success === false) {
        results.innerHTML = `<div class="recipe-item">${_esc(data && data.error ? 'Sökning misslyckades: ' + data.error : 'Sökning startad – vänta och försök igen')}</div>`;
        return;
      }
      // handle_search_recipes returns {"success": true, "results": <api response>}
      // The Coop API returns RecipeSearchResult with items array
      const apiResult = data.results || data;
      let items = [];
      if (Array.isArray(apiResult)) {
        items = apiResult;
      } else if (apiResult && Array.isArray(apiResult.items)) {
        items = apiResult.items;
      } else if (apiResult && Array.isArray(apiResult.results)) {
        items = apiResult.results;
      } else if (apiResult && Array.isArray(apiResult.hits)) {
        items = apiResult.hits;
      }
      if (items.length === 0) {
        results.innerHTML = '<div class="recipe-item">Inga recept hittades</div>';
        return;
      }
      results.innerHTML = items
        .slice(0, 20)
        .map(
          (r) =>
            `<div class="recipe-item"><b>${_esc(r.name || r.title || 'Recept')}</b>${r.description ? '<br><small>' + _esc(r.description) + '</small>' : ''}</div>`
        )
        .join('');
    } catch (err) {
      results.textContent = 'Sökning misslyckades: ' + (err.message || err);
    }
  }

  setConfig(config) {
    this._config = config;
  }

  getCardSize() {
    return 4;
  }
}

customElements.define('coop-recipe-search-card', CoopRecipeSearchCard);
