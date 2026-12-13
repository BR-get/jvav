"""JVAV official standard library packages (@jvav/<domain>).

Every module exports a PackageSpec with reversed JVAV names and standard aliases.
`plugin load <short-name>` is the recommended entry point; `import` stays equivalent.
"""

from .registry import (
    PackageSpec,
    REGISTRY,
    SHORT_NAMES,
    get_package,
    resolve_name,
)

__all__ = ["PackageSpec", "REGISTRY", "SHORT_NAMES", "get_package", "resolve_name"]
