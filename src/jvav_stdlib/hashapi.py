"""@jvav/hash — SHA-256 helpers."""
import hashlib
from .spec import PackageSpec

sha256_text = lambda s: hashlib.sha256(str(s).encode("utf-8")).hexdigest()

def sha256_file(path):
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

_REVERSED = {"625ah": sha256_text, "elif_625ah": sha256_file}
_ALIASES = {"sha256": sha256_text, "sha256_file": sha256_file}
SPEC = PackageSpec("@jvav/hash", 1, _REVERSED, _ALIASES, ["hash"], "help-stdlib.html#hash")
