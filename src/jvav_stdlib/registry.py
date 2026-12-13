"""Registry for JVAV official standard library packages."""

from typing import Dict, Optional

from .spec import PackageSpec
# Static imports are required so Nuitka/PyInstaller include every submodule.
from . import (
    atomic, cli, datetimeapi, errors, fs, gitapi, hashapi, jsonapi,
    loggingapi, path, platformapi, process, programmatic, regexapi,
    security, sqliteapi, testing, text, uuidapi, httpserver,
)

MODULES = [
    path, fs, text, jsonapi, cli, process,
    sqliteapi, hashapi, uuidapi, datetimeapi, atomic,
    regexapi, gitapi, errors, loggingapi, testing,
    platformapi, programmatic, security, httpserver,
]

SPECS = [module.SPEC for module in MODULES]

REGISTRY: Dict[str, PackageSpec] = {spec.name: spec for spec in SPECS}
SHORT_NAMES: Dict[str, str] = {spec.name.split("/", 1)[1]: spec.name for spec in SPECS}
SHORT_NAMES.update({
    "json": "@jvav/jsonapi",
    "sqlite": "@jvav/sqlite",
    "hash": "@jvav/hash",
    "uuid": "@jvav/uuid",
    "datetime": "@jvav/datetime",
    "regex": "@jvav/regex",
})


def get_package(name: str) -> Optional[PackageSpec]:
    return REGISTRY.get(name)


def resolve_name(name: str) -> Optional[str]:
    if name in REGISTRY:
        return name
    return SHORT_NAMES.get(name)
