"""@jvav/sqlite — functional SQLite helpers."""
import sqlite3
from .spec import PackageSpec

def connect(path):
    return {"path": str(path), "closed": False}

def query(conn, sql, params=None):
    db = sqlite3.connect(conn["path"])
    try:
        rows = db.execute(str(sql), tuple(params or [])).fetchall()
        return {"ok": True, "rows": [list(r) for r in rows]}
    finally:
        db.close()

def execute(conn, sql, params=None):
    db = sqlite3.connect(conn["path"])
    try:
        db.execute(str(sql), tuple(params or []))
        db.commit()
        return {"ok": True, "rowcount": 0}
    finally:
        db.close()

def transaction(conn, statements):
    db = sqlite3.connect(conn["path"])
    try:
        db.execute("BEGIN")
        for sql, params in statements:
            db.execute(str(sql), tuple(params or []))
        db.commit()
        return {"ok": True}
    except Exception as exc:
        db.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        db.close()

def close(conn):
    path = conn.get("path") if isinstance(conn, dict) else None
    if not path:
        return {"ok": True}
    import gc
    gc.collect()
    return {"ok": True, "path": path}

_REVERSED = {
    "tcecnoc": connect, "yreuq": query, "etucexE": execute,
    "noitcartsnart": transaction, "esolc": close,
}
_ALIASES = {"connect": connect, "query": query, "execute": execute, "transaction": transaction, "close": close}
SPEC = PackageSpec("@jvav/sqlite", 1, _REVERSED, _ALIASES, ["sqlite"], "help-stdlib.html#sqlite")
