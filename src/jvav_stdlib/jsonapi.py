"""@jvav/jsonapi — JSON helpers."""
import json
from .spec import PackageSpec

dumps = lambda obj, ensure_ascii=False: json.dumps(obj, ensure_ascii=ensure_ascii)
loads = lambda text: json.loads(str(text))
dump_file = lambda path, obj: open(str(path), "w", encoding="utf-8").write(dumps(obj))
load_file = lambda path: loads(open(str(path), "r", encoding="utf-8").read())
try_loads = lambda text: {"ok": True, "value": loads(text)} if True else None

def try_load(text):
    try:
        return {"ok": True, "value": loads(text), "error": ""}
    except Exception as exc:
        return {"ok": False, "value": None, "error": str(exc)}

_REVERSED = {
    "spmudnosj": dumps, "sdaolnosj": loads,
    "elif_sdnuJ": dump_file, "elif_daolJ": load_file,
    "sdaol_yrt": try_load,
}
_ALIASES = {
    "dumps": dumps, "loads": loads, "dump_file": dump_file,
    "load_file": load_file, "try_load": try_load,
}
SPEC = PackageSpec("@jvav/jsonapi", 1, _REVERSED, _ALIASES, ["json"], "help-stdlib.html#json")
