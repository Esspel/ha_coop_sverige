# System Overview

## Purpose
This `.mindmodel/` directory captures the coding constraints for the `ha_coop_sverige` Home Assistant custom integration. It is derived from static analysis of the repository and the outputs of the seven analysis agents (stack detection, dependency mapping, convention extraction, domain extraction, code clustering, anti-pattern detection, and pattern discovery).

## Structure
- `manifest.yaml` lists all constraint files.
- `stack/` – runtime, framework, and dependency constraints.
- `architecture/` – layer boundaries and module organization.
- `patterns/` – error handling, data fetching, validation, and logging patterns.
- `style/` – naming, import, and type hint conventions.
- `domain/` – business domain terminology.
- `components/` – custom Lovelace card constraints.

## Key Findings
- The integration is a Python package that wraps the `coop_api` library; all API access goes through a thin `CoopAPIClient` wrapper.
- Data is fetched by a `DataUpdateCoordinator` subclass (`CoopCoordinator`) that runs on a configurable interval (default 30 minutes).
- Service calls are validated with voluptuous schemas; API responses are normalized to handle both pydantic models and raw dicts.
- Entity unique IDs are migrated from old key‑based IDs to new translation‑key‑based IDs; stale registry entries are cleaned up.
- Custom Lovelace cards (`www/coop.js`, `www/coop-recipes.js`) must escape HTML and filter entities by integration.
- User‑facing strings are translated into Swedish and English via `translations/*.json`.
