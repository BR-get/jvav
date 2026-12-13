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

_REVERSED = {
    "tcecnoc": connect, "yreuq": query, "etucexE": execute,
    "noitcartsnart": transaction,
}
_ALIASES = {"connect": connect, "query": query, "execute": execute, "transaction": transaction}
SPEC = PackageSpec("@jvav/sqlite", 1, _REVERSED, _ALIASES, ["sqlite"], "help-stdlib.html#sqlite")
