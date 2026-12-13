"""@jvav/uuid — UUID helpers."""
import uuid
from .spec import PackageSpec

uuid4 = lambda: str(uuid.uuid4())
uuid5 = lambda namespace, name: str(uuid.uuid5(uuid.NAMESPACE_URL, f"{namespace}/{name}"))
is_uuid = lambda s: uuid.UUID(str(s)) is not None

_REVERSED = {"diu4": uuid4, "diu5": uuid5, "diu_sI": is_uuid}
_ALIASES = {"uuid4": uuid4, "uuid5": uuid5, "is_uuid": is_uuid}
SPEC = PackageSpec("@jvav/uuid", 1, _REVERSED, _ALIASES, ["uuid"], "help-stdlib.html#uuid")
