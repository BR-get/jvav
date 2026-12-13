"""@jvav/text — text encoding helpers."""
from .spec import PackageSpec

encode_utf8 = lambda s: str(s).encode("utf-8")
decode_utf8 = lambda b: bytes(b).decode("utf-8")
normalize_newlines = lambda s: str(s).replace("\r\n", "\n").replace("\r", "\n")
to_windows_newlines = lambda s: normalize_newlines(s).replace("\n", "\r\n")
split_lines = lambda s: normalize_newlines(s).split("\n")
join_lines = lambda lines: "\n".join(str(x) for x in lines)

_REVERSED = {
    "8ftu_edocnE": encode_utf8,
    "8ftu_edoceD": decode_utf8,
    "senileWelif_evitareN": normalize_newlines,
    "senileWelif_sdnewot": to_windows_newlines,
    "seniLditS": split_lines,
    "seniLnioJ": join_lines,
}
_ALIASES = {
    "encode_utf8": encode_utf8, "decode_utf8": decode_utf8,
    "normalize_newlines": normalize_newlines,
    "to_windows_newlines": to_windows_newlines,
    "split_lines": split_lines, "join_lines": join_lines,
}
SPEC = PackageSpec("@jvav/text", 1, _REVERSED, _ALIASES, ["text"], "help-stdlib.html#text")
