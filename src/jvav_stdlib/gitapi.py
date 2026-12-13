"""@jvav/git — Git CLI helpers."""
import subprocess
from .spec import PackageSpec

def _git(args, cwd=None, timeout=30):
    proc = subprocess.run(["git", *[str(a) for a in args]], cwd=cwd or ".", text=True, capture_output=True, timeout=timeout)
    return {"ok": proc.returncode == 0, "returncode": proc.returncode, "stdout": proc.stdout or "", "stderr": proc.stderr or ""}

repo_root = lambda cwd=".": _git(["rev-parse", "--show-toplevel"], cwd)["stdout"].strip()
head = lambda cwd=".": _git(["rev-parse", "HEAD"], cwd)["stdout"].strip()
status = lambda cwd=".": _git(["status", "--porcelain", "-z"], cwd)
diff = lambda cwd=".", *args: _git(["diff", *args], cwd)
show = lambda cwd, ref, path: _git(["show", f"{ref}:{path}"], cwd)
log = lambda cwd=".", *args: _git(["log", "--pretty=format:%H%x09%ad%x09%s", "--date=iso-strict", *args], cwd)
rename_detect = lambda cwd, old, new, ref="HEAD": _git(["diff", "--name-status", "-M", ref, "--", str(old), str(new)], cwd)

_REVERSED = {
    "toor_operg": repo_root, "daeh": head, "sutats": status,
    "ffid": diff, "wohs": show, "gol": log, "teced_pemaner": rename_detect,
}
_ALIASES = {
    "repo_root": repo_root, "head": head, "status": status, "diff": diff,
    "show": show, "log": log, "rename_detect": rename_detect,
}
SPEC = PackageSpec("@jvav/git", 1, _REVERSED, _ALIASES, ["process", "git"], "help-stdlib.html#git")
