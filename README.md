# Coop Sverige för Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/default)
[![Validate](https://img.shields.io/badge/HA-Integration-blue.svg)](https://www.home-assistant.io/)

En komplett och kraftfull Home Assistant-integration för **Coop Sverige**. Integrationen ger dig full koll på dina **bonussaldon och medlemsrabatter**, integrerar Coops digitala **inköpslistor** (direkt i Home Assistants Todo-plattform samt via ett eget Lovelace-kort), visar **personliga medlemserbjudanden**, **butikserbjudanden**, **butiksinformation**, samt erbjuder **receptsökning** och **köphistorik**.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Esspel&repository=ha_coop_sverige&category=integration)
---

## 🌟 Funktioner

### 🛒 1. Inköpslistor (Home Assistant Todo-integration & Lovelace-kort)
- **Inbyggd To-do-plattform**: Alla dina Coop-inköpslistor synkroniseras automatiskt som infödda `todo`-entiteter i Home Assistant (t.ex. `todo.coop_inkopslista`).
- **Sammanfattningssensor**: `Coop Inköpslistor` visar antal inköpslistor.
- **Anpassat Lovelace-kort**: `custom:coop-shopping-list-card` ingår via `/ha_coop_sverige_static/coop.js`.
- **Full tvåvägs-interaktivitet**:
  - Lägg till varor direkt i Home Assistant-appen eller via Lovelace Todo-kort.
  - Bocka av och avmarkera varor i butiken eller hemma.
  - Radera varor och rensa klara poster.
  - Röststyrning via **Home Assistant Assist**, Google Assistant eller Alexa: *"Lägg till mjölk på Coop-listan"*.
- **Avancerade åtgärder / tjänster**:
  - `ha_coop_sverige.add_item`: Lägg till vara med kvantitet, enhet och butiksplacering/avdelning.
  - `ha_coop_sverige.update_item`: Ändra namn, mängd, avdelning eller avbockningsstatus på en vara.
  - `ha_coop_sverige.delete_item`: Radera specifik vara.
  - `ha_coop_sverige.clear_completed`: Rensa alla avbockade varor i en lista.
  - `ha_coop_sverige.create_shopping_list`: Skapa en helt ny inköpslista.
  - `ha_coop_sverige.delete_shopping_list`: Ta bort en befintlig lista.
  - `ha_coop_sverige.get_shopping_lists`: Hämta samtliga inköpslistor och deras varor som svarsdata.

---

### 🎁 2. Personliga Medlemserbjudanden (Personal Offers API)
- **Sensor**: `Aktiva personliga erbjudanden` visar hur många aktiva riktade rabatter du har just nu.
- **Attribut** (`personal_offers`, `active_offers`): Komplett lista med bl.a.:
  - Erbjudanderubrik och beskrivning
  - Rabatt (t.ex. 20%, 10 kr rabatt)
  - Giltighetsdatum och begränsningar
  - Aktiverande EAN-streckkoder och giltiga kanaler
- **Åtgärd med svarsdata**: `ha_coop_sverige.get_personal_offers` returnerar samtliga erbjudanden direkt till skript och automationer.

---

### 🏪 3. Butiksinformation & Butikserbjudanden (Store & Offers API)
- **Sensor – Favoritbutik**: `Coop Butik` visar namnet på din valda Coop-butik (antingen manuellt angivet reskontranummer, din sparade favoritbutik eller närmaste butik baserat på Home Assistants position).
- **Sensor – Butikserbjudanden**: `Coop Butikserbjudanden` visar antal aktiva kampanjer i vald butik samt exponerar strukturerade erbjudanden i attributet `deals`.
- **Åtgärder med svarsdata**:
  - `ha_coop_sverige.get_store_info`: Hämta full butiksinformation, ordinarie och avvikande öppettider (helgdagar) samt serviceutbud för valfri Coop-butik baserat på reskontranummer (eller din favoritbutik).
  - `ha_coop_sverige.get_store_offers`: Hämta alla aktuella kampanjer, varugrupper och extrapriser för vald butik.

---

### 💳 4. Coop Bonus, Medlemspoäng & Köphistorik (Loyalty API)
Spåra ditt medlemskap och dina intjänade poäng/kronor:
- **Totalt sparat (12 mån)** (`kr`) – Totalt intjänat/sparat belopp.
- **Intjänad bonus (12 mån)** (`kr`) – Bonus intjänad under perioden.
- **Medlemsrabatter (12 mån)** (`kr`) – Hur mycket du sparat genom medlemspriser.
- **Extrabonus (12 mån)** (`kr`) – Tilläggsbonusar och kampanjbelöningar.
- **Nästa nivå (kr)** – Hur mycket du har kvar att handla för till nästa bonusnivå (med bonusstege i attribut).
- **Poängsensorer** *(avstängda som standard, kan aktiveras i Home Assistant)*: `Total Bonus (poäng)`, `Månadsbonus (poäng)`, `Medlemspriser (poäng)` och `Extrabonus (poäng)`.
- **Åtgärd med svarsdata**: `ha_coop_sverige.get_purchase_history` hämtar månatlig sammanställning över poänggrundande köp och transaktioner.

---

### 🍳 5. Receptsökning (Recipe Search API)
- **Åtgärd med svarsdata**: `ha_coop_sverige.search_recipes` söker efter recept hos Coop med valfri söktext och kategorifilter.

---

## 🚀 Installation

### Alternativ 1: Via HACS (rekommenderas)
1. Öppna **HACS** i Home Assistant.
2. Klicka på de tre prickarna uppe i högra hörnet och välj **Custom repositories** (Anpassade integrationer).
3. Ange URL:en till detta repository och välj kategori **Integration**.
4. Klicka på **Ladda ner** och starta därefter om Home Assistant.

### Alternativ 2: Manuell installation
1. Ladda ner eller klona detta repository.
2. Kopiera mappen `ha_coop_sverige` till din Home Assistant-katalog `<config>/custom_components/`.
3. Starta om Home Assistant.

---

## 🔑 Konfiguration

### Steg 1: Hämta sessionscookie från Coop
1. Logga in på ditt konto på [Coop.se](https://www.coop.se).
2. Öppna webbläsarens **Utvecklarverktyg** (tryck `F12` eller högerklicka och välj *Inspektera*).
3. Gå till fliken **Nätverk** (Network).
4. Ladda om sidan eller klicka runt för att trigga ett anrop (t.ex. mot `coop.se/api/spa/token`).
5. Klicka på ett anrop och titta under fliken **Cookies** eller rubriken **Request Headers** -> `Cookie`.
6. Kopiera värdet för kakan **`.AspNetCore.Cookies`** (en lång textsträng).

### Steg 2: Lägg till i Home Assistant
1. Gå till **Inställningar → Enheter och tjänster → Lägg till integration**.
2. Sök efter **Coop Sverige**.
3. Klistra in din `.AspNetCore.Cookies`-cookie i fältet.
4. *(Valfritt)* Ange ett specifikt **butiksnummer (reskontranummer)** och önskat **uppdateringsintervall** (10–120 minuter, standard 30 minuter), och spara.
5. Dina sensorer och inköpslistor läggs automatiskt till!

---

## 📊 Dashboard-exempel (Lovelace)

### 1. Inköpslista (Anpassat kort)
Standardkort för att enkelt lägga till, bocka av och hantera varor på din Coop-inköpslista. Kortet har även en dropdown för att välja ett personligt erbjudande och lägga till det i listan:
```yaml
type: custom:coop-shopping-list-card
```
*Obs! Lägg till `/ha_coop_sverige_static/coop.js` som JavaScript-modul under **Inställningar → Dashboards → Resurser** i Home Assistant.*

### 2. Receptsökning (Anpassat kort)
Eget kort för att söka recept hos Coop:
```yaml
type: custom:coop-recipe-search-card
```
*Obs! Lägg till `/ha_coop_sverige_static/coop-recipes.js` som JavaScript-modul under **Inställningar → Dashboards → Resurser** i Home Assistant.*

### 2. Aktiva Medlemserbjudanden & Rabattkuponger
Visar dina personliga rabatter och kuponger i en överskådlig grid-lista med hjälp av `auto-entities`:
```yaml
type: custom:auto-entities
card:
  type: grid
  columns: 2
  square: false
card_param: cards
filter:
  template: |
    {% set offers = state_attr('sensor.coop_sverige_aktiva_personliga_erbjudanden', 'active_offers') or [] %}
    {% set ns = namespace(cards=[]) %}
    {% for item in offers %}
      {% set offer = item %}
      {% set title = (offer.get('heading') or offer.get('name') or 'Personligt erbjudande') | trim %}
      {% set desc_header = offer.get('descriptionHeader', '') | trim %}
      {% set description = offer.get('descriptionBody', '') | trim %}
      {% set discount = offer.get('discount', '') | trim %}
      {% set term = offer.get('discountTerm', '') | trim %}
      {% set limitation = offer.get('footerLimitationText', '') | trim %}
      {% set footer_valid = offer.get('footerValidityEndDate', '') | trim %}
      {% set deal_type = offer.get('dealScoringType', '') %}
      {% set raw_img = offer.get('imageUrl') %}
      {% set render_img = raw_img.replace('http://', 'https://').replace('/upload/', '/upload/w_200,h_200,c_fit/').replace('.tiff', '.webp').replace('.tif', '.webp') if raw_img else '' %}

      {% set card_content = "<div style='text-align: center; padding: 4px;'>" %}
      {% if deal_type %}
        {% set card_content = card_content ~ "<div style='text-align: right; margin-bottom: -15px;'><span style='background-color: #72b01d; color: #fff; font-size: 0.6em; font-weight: bold; padding: 2px 6px; border-radius: 8px; text-transform: uppercase;'>" ~ deal_type ~ "</span></div>" %}
      {% endif %}
      {% if render_img %}
        {% set card_content = card_content ~ "<img src='" ~ render_img ~ "' style='max-width: 110px; height: 110px; object-fit: contain; margin: 4px auto; display: block;' />" %}
      {% endif %}
      {% set card_content = card_content ~ "<h3 style='margin: 6px 0 2px 0; font-size: 1.05em;'>" ~ title ~ "</h3>" %}
      {% if description %}
        {% set card_content = card_content ~ "<p style='font-size: 0.8em; opacity: 0.8; margin: 0 0 6px 0;'><b>" ~ desc_header ~ "</b>. " ~ description ~ "</p>" %}
      {% endif %}
      {% if discount %}
        {% set card_content = card_content ~ "<div style='background-color: #ffe600; color: #000; font-weight: bold; padding: 3px 8px; border-radius: 4px; display: inline-block; font-size: 0.85em; margin: 4px 0;'>" ~ discount ~ (" " ~ term if term else "") ~ "</div>" %}
      {% endif %}
      {% if limitation %}
        {% set card_content = card_content ~ "<p style='font-size: 0.7em; color: #d9381e; margin: 4px 0 2px 0;'>Erbj. " ~ limitation ~ "</p>" %}
      {% endif %}
      {% if footer_valid %}
        {% set card_content = card_content ~ "<p style='font-size: 0.7em; opacity: 0.6; margin: 2px 0 0 0;'>" ~ footer_valid ~ "</p>" %}
      {% endif %}
      {% set card_content = card_content ~ "</div>" %}

      {% set ns.cards = ns.cards + [{"type": "markdown", "content": card_content}] %}
    {% endfor %}
    {{ ns.cards | tojson }}
```

### 3. Bonusmätare & Medlemsstatus (Entities Card)
En ren entitetsöversikt över din intjänade bonus, sparade medlemsrabatter och framsteg mot nästa bonusnivå (justera entitets-ID efter dina faktiska entitetsnamn):
```yaml
type: entities
title: "💳 Coop Medlemskap & Bonus"
entities:
  - entity: sensor.totalt_sparat_12_man
    name: "Totalt sparat (12 mån)"
  - entity: sensor.intjanad_bonus_12_man
    name: "Intjänad bonus (12 mån)"
  - entity: sensor.medlemsrabatter_12_man
    name: "Medlemsrabatter (12 mån)"
  - entity: sensor.extrabonus_12_man
    name: "Extrabonus (12 mån)"
  - entity: sensor.nasta_niva_kr
    name: "Kvar till nästa nivå"
```

---

## 🛠️ Tjänster / Åtgärder (Actions)

### Inköpslistor

#### `ha_coop_sverige.add_item`
Lägger till en vara i en inköpslista.
```yaml
action: ha_coop_sverige.add_item
data:
  name: "Havremjölk 1L"
  quantity: "2"
  unit: "st"
```

#### `ha_coop_sverige.update_item`
Uppdaterar status på en vara (t.ex. bocka av eller ändra mängd).
```yaml
action: ha_coop_sverige.update_item
data:
  product_id: "123456"
  is_checked: true
```

#### `ha_coop_sverige.delete_item`
Tar bort en specifik vara från inköpslistan.
```yaml
action: ha_coop_sverige.delete_item
data:
  product_id: "123456"
```

#### `ha_coop_sverige.clear_completed`
Tar bort alla avbockade varor från listan.
```yaml
action: ha_coop_sverige.clear_completed
```

#### `ha_coop_sverige.create_shopping_list`
Skapar en ny inköpslista.
```yaml
action: ha_coop_sverige.create_shopping_list
data:
  name: "Tacos på Fredag"
```

#### `ha_coop_sverige.delete_shopping_list`
Tar bort en befintlig inköpslista.
```yaml
action: ha_coop_sverige.delete_shopping_list
data:
  list_id: "din-list-id"
```

#### `ha_coop_sverige.get_shopping_lists`
Hämtar alla dina inköpslistor och deras innehåll.
```yaml
action: ha_coop_sverige.get_shopping_lists
response_variable: listor
```

### Recept

#### `ha_coop_sverige.search_recipes`
Söker efter recept hos Coop.
```yaml
action: ha_coop_sverige.search_recipes
data:
  query: "pannkakor"
response_variable: recept
```

### 💳 Bonus & Köphistorik

#### `ha_coop_sverige.get_purchase_history`
Hämtar en månatlig sammanställning över poänggrundande köp och transaktioner för angivet år och månad (standard är innevarande månad).
```yaml
action: ha_coop_sverige.get_purchase_history
data:
  year: 2026
  month: 10
response_variable: kophistorik
```

### 🏷️ Giltiga enheter
När du lägger till eller ändrar varor via Home Assistants UI finns fördefinierade val i rullistorna:
- **Enheter (`unit`)**: `st`, `kg`, `g`, `l`, `dl`, `pkt`

*Tips: Skriver du t.ex. `"2 st Mjölk"` eller `"500 g Köttfärs"` i Home Assistants Todo-kort eller via röstassistenten så tolkas kvantitet, enhet och namn automatiskt!*

*Obs: Avdelning/kategori sätts numera automatiskt av Coop på serversidan och kan inte längre väljas eller ändras här. Den avdelning som Coop svarar med visas som läsbar information på varorna.*

---

### Butiker och erbjudanden

#### `ha_coop_sverige.get_store_info`
Hämtar information och helgöppettider för en butik. Om `store_id` utelämnas hämtas din favoritbutik.
```yaml
action: ha_coop_sverige.get_store_info
response_variable: butik
```

#### `ha_coop_sverige.get_store_offers`
Hämtar veckans kampanjer och erbjudanden från din butik.
```yaml
action: ha_coop_sverige.get_store_offers
response_variable: erbjudanden
```

#### `ha_coop_sverige.get_personal_offers`
Hämtar dina personliga rabattkuponger (aktiva och ej aktiverade). Om `store_id` utelämnas hämtas erbjudanden utan butikssyn.
```yaml
action: ha_coop_sverige.get_personal_offers
response_variable: kuponger
```

#### `ha_coop_sverige.activate_offer`
Aktiverar ett icke-aktiverat personligt erbjudande. Erbjudandets `status` ändras från `"4"` till `"3"`.
```yaml
action: ha_coop_sverige.activate_offer
data:
  offer_identifier: "01a22fadc351612665d1f4699c5a76bf"
```

#### `ha_coop_sverige.add_offer_to_shopping_list`
Lägger ett personligt erbjudande som en produkt i en inköpslista. Aktiverar inte erbjudandet automatiskt – anropa `activate_offer` separat vid behov. Om `list_id` utelämnas används första tillgängliga lista.
```yaml
action: ha_coop_sverige.add_offer_to_shopping_list
data:
  offer_identifier: "01a22fadc351612665d1f4699c5a76bf"
  list_id: "3102741"
```

#### `ha_coop_sverige.add_recipe_to_shopping_list`
Lägger ett recepts ingredienser på en vanlig (icke-smart) Coop-inköpslista med v2 API:et. Om `ingredients` utelämnas hämtas receptets detalj (offentlig endpoint) och alla ingredienser läggs till; ange `ingredients` för att lägga till en del eller ändra kvantiteter. `list_id` är valfritt – annars används första listan. Integrationen hämtar inköpslistan efteråt så att todo-sensorn uppdateras.
```yaml
action: ha_coop_sverige.add_recipe_to_shopping_list
data:
  recipe_id: "4628368"
  list_id: "3134989"
```

---

## 📋 Service-namn (full list)

Service-namn: `activate_offer`, `add_connected_card`, `add_favorite_product`, `add_favorite_store`, `add_household_member`, `add_item`, `add_offer_to_shopping_list`, `add_recipe_to_shopping_list`, `add_recipe_to_smart_list`, `autocomplete`, `clear_completed`, `create_default_profile`, `create_list`, `delete_connected_card`, `delete_item`, `delete_list`, `get_article_sustainability`, `get_associations`, `get_basket_recommendations`, `get_bonus_transactions`, `get_complementary_recommendations`, `get_connected_cards`, `get_consumption`, `get_consumption_peer`, `get_current_user`, `get_customer_data`, `get_eligible_for_points`, `get_expiring_points`, `get_favorite_products`, `get_favorite_recipes`, `get_grouped_recommendations`, `get_health_summary`, `get_household`, `get_monthly_earnings`, `get_my_recipe_rating`, `get_personal_offers`, `get_point_transactions`, `get_point_withdrawals`, `get_points_matrix`, `get_popular_recommendations`, `get_previous_summary`, `get_product_promotions`, `get_profile`, `get_purchase_history`, `get_recent_recipe_recommendations`, `get_recent_recommendations`, `get_recipe_categories_by_id`, `get_recipe_category_list`, `get_recipe_comments`, `get_recipe_rating`, `get_related_products`, `get_related_products_multiple`, `get_shopping_lists`, `get_smart_shopping_list`, `get_smart_shopping_lists`, `get_store_campaign_page`, `get_store_info`, `get_store_offers`, `get_store_sub_pages`, `get_stores_by_ids`, `get_suggested_list`, `get_timeline_summary`, `get_voucher_details`, `purchase_offer`, `rate_recipe`, `remove_favorite_product`, `remove_favorite_recipe`, `remove_favorite_store`, `remove_recipe_from_smart_list`, `rename_smart_shopping_list`, `save_favorite_recipe`, `save_recipe_comment`, `save_suggested_list`, `search_entities`, `search_entities_by_attribute`, `search_entities_by_id`, `search_ingredients`, `search_pointshop`, `search_pointshop_by_id`, `search_products`, `search_recipes`, `search_recipes_by_ean`, `search_stores_query`, `update_item`, `update_profile`

---

## 💡 Automations-exempel

### Lägg till receptingredienser på inköpslistan med en knapp
```yaml
alias: "Lägg till ingredienser för Pannkakor"
trigger:
  - platform: state
    entity_id: input_button.handla_pannkakor
action:
  - action: ha_coop_sverige.add_recipe_to_shopping_list
    data:
      recipe_id: "4628368"   # byt mot det aktuella receptets externa ID
      list_id: "3134989"     # byt mot önskad inköpslista
```

---

## 📡 API-Översikt
Integrationen ansluter mot Coops API-tjänster:
- **Autentisering**: `https://www.coop.se/api/spa/token` (Bearer JWT via sessionscookie).
- **Inköpslistor**: `https://proxy.api.coop.se/digital/shoppinglist` (`api-version=v2`).
- **Personliga rabatter**: `https://external.api.coop.se/digital/personaloffers/offers` (`api-version=v2`).
- **Butiker & Öppettider**: `https://proxy.api.coop.se/external/store/stores/{id}` (`api-version=v3`).
- **Favoritbutiker**: `https://proxy.api.coop.se/external/store/favorite-stores/me` (`api-version=v1`).
- **Erbjudanden & Kampanjer**: `https://external.api.coop.se/dke/offers/sorting-groups/{store_id}` (`api-version=v3`).
- **Bonus, Poäng & Köphistorik**: `https://external.api.coop.se/loyalty/account/points/...` (`api-version=v3/v4`).
- **Recept**: `https://external.api.coop.se/personalization/search/recipes` (`api-version=v1`).
