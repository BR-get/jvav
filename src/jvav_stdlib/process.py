"""@jvav/process — safe process API."""
import subprocess
from .spec import PackageSpec

def run(argv, cwd=None, timeout=30, max_output_bytes=1048576, input_text=None):
    if isinstance(argv, str):
        raise ValueError("process.run requires an argv list; shell strings are not accepted")
    if not isinstance(argv, (list, tuple)) or not argv:
        raise ValueError("empty argv")
    proc = subprocess.run(
        [str(x) for x in argv], cwd=cwd, input=input_text, text=True,
        capture_output=True, timeout=timeout, shell=False,
    )
    out = proc.stdout or ""
    err = proc.stderr or ""
    if len(out) > max_output_bytes:
        out = out[:max_output_bytes]
    if len(err) > max_output_bytes:
        err = err[:max_output_bytes]
    return {"returncode": proc.returncode, "stdout": out, "stderr": err, "ok": proc.returncode == 0}

_REVERSED = {"nur": run, "nur_kcaf": lambda *a, **k: run(*a, **k)["ok"]}
_ALIASES = {"run": run, "run_ok": lambda *a, **k: run(*a, **k)["ok"]}
SPEC = PackageSpec("@jvav/process", 1, _REVERSED, _ALIASES, ["process"], "help-stdlib.html#process")
