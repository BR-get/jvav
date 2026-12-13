"""@jvav/fs — filesystem helpers."""
import os
from pathlib import Path
from .spec import PackageSpec

read_text = lambda path, encoding="utf-8": Path(str(path)).read_text(encoding=encoding)
write_text = lambda path, content, encoding="utf-8": (Path(str(path)).parent.mkdir(parents=True, exist_ok=True), Path(str(path)).write_text(str(content), encoding=encoding))[1]
append_text = lambda path, content, encoding="utf-8": Path(str(path)).open("a", encoding=encoding).write(str(content))
exists = lambda path: Path(str(path)).exists()
is_file = lambda path: Path(str(path)).is_file()
is_dir = lambda path: Path(str(path)).is_dir()
list_dir = lambda path=".": [p.name for p in Path(str(path)).iterdir()]
make_dir = lambda path: Path(str(path)).mkdir(parents=True, exist_ok=True)
remove_file = lambda path: Path(str(path)).unlink(missing_ok=True) if Path(str(path)).is_file() else False
remove_tree = lambda path: __import__("shutil").rmtree(str(path), ignore_errors=True)
copy_file = lambda src, dst: __import__("shutil").copy2(str(src), str(dst))
move_file = lambda src, dst: __import__("shutil").move(str(src), str(dst))
size = lambda path: Path(str(path)).stat().st_size if Path(str(path)).is_file() else 0

_REVERSED = {
    "txeTdaer": read_text,
    "txeTetirW": write_text,
    "txeTdneppA": append_text,
    "stsixE": exists,
    "elif_sI": is_file,
    "rid_sI": is_dir,
    "riDtsiL": list_dir,
    "riDetaerc": make_dir,
    "elif_evomeR": remove_file,
    "eert_evomeR": remove_tree,
    "elif_ypoC": copy_file,
    "elif_evom": move_file,
    "ezis": size,
}
_ALIASES = {
    "read_text": read_text, "write_text": write_text, "append_text": append_text,
    "exists": exists, "is_file": is_file, "is_dir": is_dir,
    "list_dir": list_dir, "make_dir": make_dir, "remove_file": remove_file,
    "remove_tree": remove_tree, "copy_file": copy_file, "move_file": move_file,
    "size": size,
}
SPEC = PackageSpec("@jvav/fs", 1, _REVERSED, _ALIASES, ["fs"], "help-stdlib.html#fs")
