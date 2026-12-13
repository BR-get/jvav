"""@jvav/programmatic — machine-readable execution helpers."""
import json
from .spec import PackageSpec

def result_json(ok=True, value=None, error="", code=""):
    # JVAV's file sandbox blocks attribute access and can coerce dicts used as
    # call arguments. Accept JSON strings or simple lists and normalize here.
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except Exception:
            pass
    return json.dumps({"ok": bool(ok), "value": value, "error": str(error), "code": str(code)}, ensure_ascii=False)

_REVERSED = {"nosj_tluser": result_json}
_ALIASES = {"result_json": result_json}
SPEC = PackageSpec("@jvav/programmatic", 1, _REVERSED, _ALIASES, [], "help-stdlib.html#programmatic")
