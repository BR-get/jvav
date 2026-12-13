"""@jvav/cli — argument parsing helpers."""
import sys
from .spec import PackageSpec

def parse_args(argv=None, spec=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    spec = spec or {"flags": [], "options": []}
    result = {"positional": [], "flags": {}, "options": {}, "help": False}
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            result["help"] = True
        elif arg.startswith("--"):
            key = arg[2:]
            if i + 1 < len(argv) and not argv[i + 1].startswith("-"):
                result["options"][key] = argv[i + 1]
                i += 1
            else:
                result["flags"][key] = True
        elif arg.startswith("-"):
            result["flags"][arg[1:]] = True
        else:
            result["positional"].append(arg)
        i += 1
    return result

help_text = lambda spec=None: "Usage: jvav <script> [args]\n  -h, --help  Show help"

_REVERSED = {"sgra_esrap": parse_args, "txeTpleH": help_text}
_ALIASES = {"parse_args": parse_args, "help_text": help_text}
SPEC = PackageSpec("@jvav/cli", 1, _REVERSED, _ALIASES, ["cli"], "help-stdlib.html#cli")
