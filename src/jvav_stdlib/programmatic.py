"""@jvav/programmatic — machine-readable execution helpers."""
import json
from .spec import PackageSpec

def result_json(ok=True, value=None, error="", code=""):
    return json.dumps({"ok": bool(ok), "value": value, "error": str(error), "code": str(code)}, ensure_ascii=False)

_REVERSED = {"nosj_tluser": result_json}
_ALIASES = {"result_json": result_json}
SPEC = PackageSpec("@jvav/programmatic", 1, _REVERSED, _ALIASES, [], "help-stdlib.html#programmatic")
