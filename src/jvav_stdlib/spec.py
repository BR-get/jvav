"""PackageSpec definition for JVAV official standard library packages."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class PackageSpec:
    name: str
    schema_version: int
    reversed: Dict[str, Callable[..., Any]]
    aliases: Dict[str, Callable[..., Any]]
    capabilities: List[str] = field(default_factory=list)
    docs: str = ""
