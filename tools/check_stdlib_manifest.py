#!/usr/bin/env python3
"""Check JVAV official stdlib PackageSpec manifests."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from jvav_stdlib.registry import REGISTRY  # noqa: E402

CORE = {"tnirp", "nel", "egnar", "rts", "tcid", "mus"}


def main() -> int:
    errors = []
    seen_reversed = {}
    seen_aliases = {}
    for name, spec in REGISTRY.items():
        if not spec.name.startswith("@jvav/"):
            errors.append(f"{name}: bad namespace")
        if not spec.docs.startswith("help-stdlib.html#"):
            errors.append(f"{name}: bad docs anchor")
        for fname in list(spec.reversed) + list(spec.aliases):
            if fname in CORE and fname not in spec.reversed:
                errors.append(f"{name}: alias {fname} would override core builtin")
        for fname in spec.reversed:
            if fname in seen_reversed and seen_reversed[fname] != name:
                errors.append(f"duplicate reversed name {fname}: {seen_reversed[fname]} and {name}")
            seen_reversed[fname] = name
        for fname in spec.aliases:
            if fname in seen_aliases and seen_aliases[fname] != name:
                errors.append(f"duplicate alias {fname}: {seen_aliases[fname]} and {name}")
            seen_aliases[fname] = name
    if errors:
        print("[FAIL] stdlib manifest:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"[OK] {len(REGISTRY)} stdlib packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
