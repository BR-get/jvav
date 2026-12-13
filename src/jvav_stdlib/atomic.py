"""@jvav/atomic — atomic writes and file locks."""
import os
import tempfile
from pathlib import Path
from .spec import PackageSpec

def atomic_write(path, content, encoding="utf-8"):
    target = Path(str(path))
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=target.name + ".", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding) as f:
            f.write(str(content))
        os.replace(tmp, target)
        return str(target)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def file_lock(path):
    p = Path(str(path))
    p.parent.mkdir(parents=True, exist_ok=True)
    handle = p.open("a+")
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
    else:
        import fcntl
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    return handle

def unlock(handle):
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()

_REVERSED = {"etirW_citoma": atomic_write, "kcol_elif": file_lock, "kcolnu": unlock}
_ALIASES = {"atomic_write": atomic_write, "file_lock": file_lock, "unlock": unlock}
SPEC = PackageSpec("@jvav/atomic", 1, _REVERSED, _ALIASES, ["fs"], "help-stdlib.html#atomic")
