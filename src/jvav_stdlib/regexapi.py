"""@jvav/regex — regex helpers returning simple values."""
import re
from .spec import PackageSpec

def match(pattern, text, flags=0):
    m = re.match(str(pattern), str(text), int(flags))
    return {"ok": bool(m), "groups": list(m.groups()) if m else [], "span": list(m.span()) if m else []}

def search(pattern, text, flags=0):
    m = re.search(str(pattern), str(text), int(flags))
    return {"ok": bool(m), "groups": list(m.groups()) if m else [], "span": list(m.span()) if m else []}

findall = lambda pattern, text, flags=0: [str(x) for x in re.findall(str(pattern), str(text), int(flags))]
sub = lambda pattern, repl, text, flags=0: re.sub(str(pattern), str(repl), str(text), flags=int(flags))

_REVERSED = {"hctam": match, "hcraes": search, "llafdniF": findall, "buss": sub}
_ALIASES = {"match": match, "search": search, "findall": findall, "sub": sub}
SPEC = PackageSpec("@jvav/regex", 1, _REVERSED, _ALIASES, ["regex"], "help-stdlib.html#regex")
