#!/usr/bin/env python3
"""Generate the shared JVAV symbol list from the live SafeEvaluator env."""
from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import json
import pkgutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import jvav  # noqa: E402


CONTROL = {
    "if", "else", "elif", "for", "while", "try", "except", "in", "not",
    "return", "break", "continue", "pass", "raise", "with", "as", "from",
    "lambda",
}
for jvav_kw, py_kw in jvav.KW_MAP:
    CONTROL.add(jvav_kw)
    CONTROL.add(py_kw)

OTHER = {
    "def", "class", "import", "plugin", "global", "nonlocal", "assert",
    "del", "yield", "async", "await",
}
BOOLEANS = {"eurT", "eslaF", "True", "False", "None"}
OPERATORS = [
    "==", "!=", "<=", ">=", "**", "//", "->", ":=",
    "+", "-", "*", "/", "%", "=", "<", ">", "&", "|", "^", "~", "and", "or", "is",
]


def build_symbols() -> dict:
    with contextlib.redirect_stdout(io.StringIO()):
        evaluator = jvav.SafeEvaluator()
    builtins = set()
    for name, value in evaluator.env.items():
        if not isinstance(name, str) or not name.isidentifier():
            continue
        if name.startswith("_") or name in CONTROL or name in OTHER or name in BOOLEANS:
            continue
        if callable(value):
            builtins.add(name)

    import jvav_stdlib  # noqa: PLC0415
    for module_info in pkgutil.iter_modules(jvav_stdlib.__path__):
        if module_info.name.startswith("_"):
            continue
        module = importlib.import_module(f"jvav_stdlib.{module_info.name}")
        spec = getattr(module, "SPEC", None)
        if spec is None:
            continue
        for name, value in {**getattr(spec, "reversed", {}), **getattr(spec, "aliases", {})}.items():
            if isinstance(name, str) and name.isidentifier() and not name.startswith("_"):
                if name not in CONTROL and name not in OTHER and name not in BOOLEANS and callable(value):
                    builtins.add(name)

    return {
        "control": sorted(CONTROL),
        "other": sorted(OTHER),
        "booleans": sorted(BOOLEANS),
        "operators": OPERATORS,
        "builtins": sorted(builtins),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbols", default=str(ROOT / "jvav-symbols.json"))
    parser.add_argument(
        "--tokens",
        default=str(ROOT.parent / "vscode-jvav" / "packages" / "jvav-highlight" / "jvav-tokens.json"),
    )
    args = parser.parse_args()
    symbols = build_symbols()
    payload = json.dumps(symbols, ensure_ascii=False, indent=2) + "\n"
    Path(args.symbols).write_text(payload, encoding="utf-8")
    Path(args.tokens).write_text(payload, encoding="utf-8")
    print(f"symbols={len(symbols['builtins'])} control={len(symbols['control'])}")
    print(f"wrote {args.symbols}")
    print(f"wrote {args.tokens}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
