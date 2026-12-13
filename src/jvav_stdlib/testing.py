"""@jvav/testing — plain assert helpers and temporary fixtures."""
import os
import shutil
import subprocess
import tempfile
from .spec import PackageSpec

def assert_true(value, message="assertion failed"):
    if not value:
        raise AssertionError(str(message))
    return True

def temp_dir(prefix="jvav-test-"):
    return tempfile.mkdtemp(prefix=prefix)

def cleanup_dir(path):
    shutil.rmtree(str(path), ignore_errors=True)
    return True

def temp_git_repo(prefix="jvav-git-"):
    root = tempfile.mkdtemp(prefix=prefix)
    subprocess.run(["git", "init", "-q", root], check=True)
    subprocess.run(["git", "-C", root, "config", "user.email", "test@jvav.local"], check=True)
    subprocess.run(["git", "-C", root, "config", "user.name", "JVAV Test"], check=True)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write("# test\n")
    subprocess.run(["git", "-C", root, "add", "README.md"], check=True)
    subprocess.run(["git", "-C", root, "commit", "-q", "-m", "init"], check=True)
    return root

_REVERSED = {"eurT_tssa": assert_true, "rid_pmet": temp_dir, "rid_puoleanc": cleanup_dir, "oper_gitt_pmet": temp_git_repo}
_ALIASES = {"assert_true": assert_true, "temp_dir": temp_dir, "cleanup_dir": cleanup_dir, "temp_git_repo": temp_git_repo}
SPEC = PackageSpec("@jvav/testing", 1, _REVERSED, _ALIASES, ["fs", "process"], "help-stdlib.html#testing")
