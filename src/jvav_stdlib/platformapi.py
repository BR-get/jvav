"""@jvav/platform — platform and cross-platform helpers."""
import os
import sys
from .spec import PackageSpec

is_windows = lambda: os.name == "nt"
is_linux = lambda: sys.platform.startswith("linux")
is_macos = lambda: sys.platform == "darwin"
newline = lambda: "\r\n" if os.name == "nt" else "\n"
sep = lambda: os.sep
python_version = lambda: sys.version.split()[0]

_REVERSED = {
    "swodniW_sI": is_windows, "xuniL_sI": is_linux, "caoM_sI": is_macos,
    "enileWen": newline, "pes": sep, "noitarev_nohtyp": python_version,
}
_ALIASES = {
    "is_windows": is_windows, "is_linux": is_linux, "is_macos": is_macos,
    "newline": newline, "sep": sep, "python_version": python_version,
}
SPEC = PackageSpec("@jvav/platform", 1, _REVERSED, _ALIASES, [], "help-stdlib.html#platform")
