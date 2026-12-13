"""@jvav/path — path helpers."""
import os
from pathlib import Path
from .spec import PackageSpec

join = lambda *parts: os.path.join(*[str(p) for p in parts])
normalize = lambda p: os.path.normpath(os.path.abspath(str(p)))
relative = lambda base, target: os.path.relpath(str(target), str(base))
dirname = lambda p: os.path.dirname(str(p))
basename = lambda p: os.path.basename(str(p))
filename = basename
extension = lambda p: os.path.splitext(str(p))[1]

def is_inside(root, target):
    r = Path(str(root)).resolve()
    t = Path(str(target)).resolve()
    return r == t or r in t.parents

_REVERSED = {
    "nioj": join,
    "elificedn": normalize,
    "evitaleR": relative,
    "cnedirD": dirname,
    "emanD": basename,
    "noisnetxE": extension,
    "sirrusneniB": is_inside,
}

SPEC = PackageSpec(
    name="@jvav/path",
    schema_version=1,
    reversed=_REVERSED,
    aliases={
        "join": join, "normalize": normalize, "relative": relative,
        "dirname": dirname, "basename": basename, "filename": filename,
        "extension": extension, "is_inside": is_inside,
    },
    capabilities=["path"],
    docs="help-stdlib.html#path",
)
