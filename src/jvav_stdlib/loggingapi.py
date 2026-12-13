"""@jvav/logging — JSON Lines logging."""
import json
import os
from datetime import datetime, timezone
from .spec import PackageSpec

def log_event(level, message, path=None, **fields):
    event = {"ts": datetime.now(timezone.utc).isoformat(), "level": str(level), "message": str(message)}
    event.update(fields)
    line = json.dumps(event, ensure_ascii=False)
    target = path or os.environ.get("JVAV_LOG_FILE", "")
    if target:
        with open(str(target), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    return line

_REVERSED = {"tneve_gol": log_event}
_ALIASES = {"log_event": log_event}
SPEC = PackageSpec("@jvav/logging", 1, _REVERSED, _ALIASES, ["log"], "help-stdlib.html#logging")
