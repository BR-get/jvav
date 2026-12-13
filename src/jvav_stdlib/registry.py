"""Registry for JVAV official standard library packages."""

from typing import Dict, Optional

from .spec import PackageSpec

MODULES = [
    "path", "fs", "text", "jsonapi", "cli", "process",
    "sqliteapi", "hashapi", "uuidapi", "datetimeapi", "atomic",
    "regexapi", "gitapi", "errors", "loggingapi", "testing",
    "platformapi", "programmatic", "security",
]

SPECS = []
for _name in MODULES:
    _module = __import__(f"{__package__}.{_name}", fromlist=["SPEC"])
    SPECS.append(_module.SPEC)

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
