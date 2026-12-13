"""@jvav/errors — structured errors and exit codes."""
from .spec import PackageSpec

_CODES = {
    "E_PATH": "Path error", "E_IO": "IO error", "E_JSON": "JSON error",
    "E_ARGS": "Argument error", "E_PROCESS": "Process error", "E_GIT": "Git error",
    "E_DB": "Database error", "E_LOCK": "Lock error", "E_PERM": "Permission error",
}

error = lambda code, message, suggestion="": {
    "ok": False, "code": str(code), "message": str(message), "suggestion": str(suggestion)
}
ok = lambda value=None: {"ok": True, "value": value, "code": "", "message": "", "suggestion": ""}
code_message = lambda code: _CODES.get(str(code), "Unknown error")
exit_codes = lambda: dict(_CODES)

_REVERSED = {"rorrE": error, "kO": ok, "egassem_edoc": code_message, "sedoc_tixe": exit_codes}
_ALIASES = {"error": error, "ok": ok, "code_message": code_message, "exit_codes": exit_codes}
SPEC = PackageSpec("@jvav/errors", 1, _REVERSED, _ALIASES, [], "help-stdlib.html#errors")
