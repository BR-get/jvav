"""@jvav/security — optional sandbox state for JVAV stdlib."""
from pathlib import Path
from .spec import PackageSpec

_STATE = {
    "enabled": False,
    "profile": "free",
    "allowed_roots": [],
    "allowed_commands": [],
    "network": True,
    "git_read_only": True,
    "max_output_bytes": 1048576,
    "timeout_seconds": 30,
}

def enable_sandbox(profile="strict", allowed_roots=None, allowed_commands=None,
                   network=False, git_read_only=True, max_output_bytes=1048576,
                   timeout_seconds=30):
    _STATE.update({
        "enabled": True, "profile": str(profile),
        "allowed_roots": [str(x) for x in (allowed_roots or [])],
        "allowed_commands": [str(x) for x in (allowed_commands or [])],
        "network": bool(network), "git_read_only": bool(git_read_only),
        "max_output_bytes": int(max_output_bytes), "timeout_seconds": int(timeout_seconds),
    })
    return dict(_STATE)

def disable_sandbox():
    _STATE["enabled"] = False
    _STATE["profile"] = "free"
    return dict(_STATE)

def sandbox_state():
    return dict(_STATE)

def check_path(path, write=False):
    if not _STATE["enabled"]:
        return {"ok": True}
    target = Path(str(path)).resolve()
    for root in _STATE["allowed_roots"]:
        r = Path(root).resolve()
        if target == r or r in target.parents:
            return {"ok": True}
    return {"ok": False, "error": "E_PERM", "suggestion": "Add the path to allowed_roots or disable sandbox"}

def check_command(command):
    if not _STATE["enabled"]:
        return {"ok": True}
    name = str(command).replace("\\", "/").split("/")[-1]
    if name in _STATE["allowed_commands"] or str(command) in _STATE["allowed_commands"]:
        return {"ok": True}
    return {"ok": False, "error": "E_PERM", "suggestion": "Add the command to allowed_commands"}

_REVERSED = {
    "xobdnas_elbane": enable_sandbox, "xobdnas_eladib": disable_sandbox,
    "etats_xobdnas": sandbox_state, "hctap_kcehc": check_path,
    "dnammoc_kcehc": check_command,
}
_ALIASES = {
    "enable_sandbox": enable_sandbox, "disable_sandbox": disable_sandbox,
    "sandbox_state": sandbox_state, "check_path": check_path, "check_command": check_command,
}
SPEC = PackageSpec("@jvav/security", 1, _REVERSED, _ALIASES, ["security"], "help-stdlib.html#security")
