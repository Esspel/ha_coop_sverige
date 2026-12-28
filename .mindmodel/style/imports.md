# Style – Imports

- **Category**: Style
- **Constraint ID**: PAT-IMP-01
- **Title**: Enforce import ordering and relative imports
- **Description**: Standard library imports first, then third‑party, then local imports (Home Assistant, coop_api, relative). Use relative imports for intra‑package modules (e.g., `from .client import CoopAPIClient`). Optional imports (e.g., `SupportsResponse`) are wrapped in try/except with a fallback.
- **Rationale**: Consistent import order improves readability and static analysis; relative imports keep the package self‑contained.
- **Severity**: Medium
- **Layer**: Code
- **References**: coordinator.py (import block), __init__.py (relative imports), services.py (optional import)

## Rules
- Standard library imports first, then third‑party, then local imports (Home Assistant, coop_api, relative).
- Use relative imports for intra‑package modules (e.g., `from .client import CoopAPIClient`).
- Optional imports (e.g., `SupportsResponse`) are wrapped in try/except with a fallback.

## Examples

### Example 1 – import order in coordinator.py
```python
import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import CoopAPIClient, CoopAPIError, CoopAuthError
from .const import (...)
```
*Source: coordinator.py (lines 1‑20)*

### Example 2 – relative import in __init__.py
```python
from .client import CoopAPIClient
from .const import ...
from .coordinator import CoopCoordinator
from .services import async_setup_services
```
*Source: __init__.py (lines 12‑15)*

### Example 3 – optional import fallback
```python
try:
    from homeassistant.core import SupportsResponse
    OPTIONAL_RESPONSE = SupportsResponse.OPTIONAL
except ImportError:
    OPTIONAL_RESPONSE = None
```
*Source: services.py (lines 11‑16)*

## Anti-patterns

### What NOT to do – mixing import orders
```python
import aiohttp
import logging
from .client import ...
```
**BAD**: Makes static analysis and linting harder.

### What NOT to do – absolute imports for intra‑package
```python
from ha_coop_sverige.client import CoopAPIClient
```
**BAD**: Breaks if the package is renamed or installed differently.
