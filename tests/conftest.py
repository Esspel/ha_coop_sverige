"""Stub minimal homeassistant modules so pure helpers can be imported/tests locally.

HA is not installed in dev env. We stub only names used at import time by
services/coordinator/todo/const/client. Real asserts live in test_parsers.py.
"""

import sys
import types


def _mod(name):
    m = types.ModuleType(name)
    sys.modules[name] = m
    return m


def _make(name, **attrs):
    m = _mod(name)
    for k, v in attrs.items():
        setattr(m, k, v)
    return m


class _Dummy:
    def __init__(self, *a, **kw):
        pass

    def __call__(self, *a, **kw):
        return _Dummy()


def _enum(name, members):
    return types.SimpleNamespace(**{m: m.lower() for m in members})


# homeassistant package tree
for n in [
    "homeassistant",
    "homeassistant.components",
    "homeassistant.components.sensor",
    "homeassistant.core",
    "homeassistant.config_entries",
    "homeassistant.exceptions",
    "homeassistant.helpers",
    "homeassistant.helpers.entity_platform",
    "homeassistant.helpers.update_coordinator",
    "homeassistant.helpers.device_registry",
    "homeassistant.helpers.entity",
    "homeassistant.components.todo",
]:
    _mod(n)

_make(
    "homeassistant.exceptions",
    HomeAssistantError=type("HomeAssistantError", (Exception,), {}),
    ConfigEntryAuthFailed=type("ConfigEntryAuthFailed", (Exception,), {}),
)
_make(
    "homeassistant.core",
    HomeAssistant=_Dummy,
    ServiceCall=_Dummy,
    ServiceResponse=dict,
    callback=lambda f: f,
)
_make(
    "homeassistant.helpers.config_validation",
    string=str,
    boolean=bool,
    ensure_list=lambda v: v if isinstance(v, list) else [v],
)
_make("homeassistant.config_entries", ConfigEntry=_Dummy)


class _CoordinatorEntity:
    def __init__(self, *a, **kw):
        self.coordinator = a[0] if a else None


class _SensorEntity:
    _attr_has_entity_name = False


class _DataUpdateCoordinator:
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, *a, **kw):
        self.data = None
        self.config_entry = kw.get("config_entry") or (a[2] if len(a) > 2 else None)


_make(
    "homeassistant.helpers.update_coordinator",
    CoordinatorEntity=_CoordinatorEntity,
    DataUpdateCoordinator=_DataUpdateCoordinator,
    UpdateFailed=type("UpdateFailed", (Exception,), {}),
)
_make(
    "homeassistant.components.sensor",
    SensorEntity=_SensorEntity,
    SensorDeviceClass=_enum("SensorDeviceClass", ["MONETARY"]),
    SensorStateClass=_enum(
        "SensorStateClass", ["TOTAL", "TOTAL_INCREASING", "MEASUREMENT"]
    ),
)
_make("homeassistant.helpers.device_registry", DeviceInfo=dict)
_make("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
_make("homeassistant.helpers.entity", Entity=_Dummy)
_make(
    "homeassistant.components.todo",
    TodoListEntity=_Dummy,
    TodoListEntityFeature=_enum(
        "TodoListEntityFeature", ["CREATE_TODO_ITEM", "UPDATE_TODO_ITEM", "DELETE_TODO_ITEM"]
    ),
    TodoItem=_Dummy,
)
