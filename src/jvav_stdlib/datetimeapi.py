"""@jvav/datetime — UTC and ISO 8601 helpers."""
from datetime import datetime, timezone
from .spec import PackageSpec

utc_now = lambda: datetime.now(timezone.utc).isoformat()
parse_iso = lambda s: datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc).isoformat()
format_iso = lambda dt: datetime.fromisoformat(str(dt).replace("Z", "+00:00")).astimezone(timezone.utc).isoformat()
unix_now = lambda: datetime.now(timezone.utc).timestamp()

_REVERSED = {"won_tcU": utc_now, "osi_esrap": parse_iso, "osi_tamroF": format_iso, "won_xinu": unix_now}
_ALIASES = {"utc_now": utc_now, "parse_iso": parse_iso, "format_iso": format_iso, "unix_now": unix_now}
SPEC = PackageSpec("@jvav/datetime", 1, _REVERSED, _ALIASES, ["datetime"], "help-stdlib.html#datetime")
