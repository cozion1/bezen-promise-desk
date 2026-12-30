"""SQLite storage: messages, the log of every step, and the promises made to customers."""
import json
import os
import sqlite3
import threading
from datetime import datetime, timedelta

DB = os.environ.get("DESK_DB", os.path.join(os.path.dirname(__file__), "..", "data", "desk.db"))
_lock = threading.Lock()
_offset = timedelta()


def now() -> datetime:
    """The desk's clock. The demo can move it forward; the page says so when it does."""
    return (datetime.now() + _offset).replace(microsecond=0)


def move_clock(hours: int) -> None:
    global _offset
    _offset = timedelta() if hours == 0 else _offset + timedelta(hours=hours)


def clock_moved() -> bool:
    return bool(_offset)


def _c() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(DB)), exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init() -> None:
    with _lock, _c() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, at TEXT, customer TEXT, text TEXT,
          order_json TEXT, status TEXT, reading TEXT, draft TEXT, reason TEXT, sent TEXT, sent_by TEXT);
        CREATE TABLE IF NOT EXISTS steps (id INTEGER PRIMARY KEY, message_id INTEGER, at TEXT, who TEXT, detail TEXT);
        CREATE TABLE IF NOT EXISTS promises (id INTEGER PRIMARY KEY, message_id INTEGER, customer TEXT, promise TEXT,
          team TEXT, made_at TEXT, due_at TEXT, kept_at TEXT);""")


def add(customer: str, text: str, order: dict) -> int:
    with _lock, _c() as c:
        mid = c.execute("INSERT INTO messages (at, customer, text, order_json, status) VALUES (?,?,?,?,'new')",
                        (now().isoformat(), customer, text, json.dumps(order))).lastrowid
    log(mid, "Customer", f"{customer} wrote to the shop.")
    return mid


def log(mid: int, who: str, detail: str) -> None:
    with _lock, _c() as c:
        c.execute("INSERT INTO steps (message_id, at, who, detail) VALUES (?,?,?,?)", (mid, now().isoformat(), who, detail))


def update(mid: int, **f) -> None:
    if isinstance(f.get("reading"), dict):
        f["reading"] = json.dumps(f["reading"])
    with _lock, _c() as c:
        c.execute(f"UPDATE messages SET {', '.join(k + '=?' for k in f)} WHERE id=?", (*f.values(), mid))


def _row(r) -> dict:
    d = dict(r)
    d["order"] = json.loads(d.pop("order_json") or "{}")
    d["reading"] = json.loads(d["reading"]) if d["reading"] else None
    return d


def get(mid: int) -> dict | None:
    with _c() as c:
        r = c.execute("SELECT * FROM messages WHERE id=?", (mid,)).fetchone()
        if not r:
            return None
        return {**_row(r), "steps": [dict(s) for s in c.execute("SELECT * FROM steps WHERE message_id=? ORDER BY id", (mid,))]}


def messages() -> list[dict]:
    with _c() as c:
        return [_row(r) for r in c.execute("SELECT * FROM messages ORDER BY id DESC")]


def promise(mid: int, customer: str, text: str, team: str, due_at: datetime) -> int:
    with _lock, _c() as c:
        return c.execute("INSERT INTO promises (message_id, customer, promise, team, made_at, due_at) VALUES (?,?,?,?,?,?)",
                         (mid, customer, text, team, now().isoformat(), due_at.isoformat())).lastrowid


def promises(customer: str | None = None) -> list[dict]:
    with _c() as c:
        rows = c.execute("SELECT * FROM promises WHERE ? IS NULL OR customer=? ORDER BY due_at", (customer, customer)).fetchall()
    out = []
    for r in map(dict, rows):
        r["state"] = "kept" if r["kept_at"] else "late" if r["due_at"] < now().isoformat() else "open"
        out.append(r)
    return out


def keep(pid: int) -> None:
    with _lock, _c() as c:
        c.execute("UPDATE promises SET kept_at=? WHERE id=? AND kept_at IS NULL", (now().isoformat(), pid))


def clear() -> None:
    with _lock, _c() as c:
        c.executescript("DELETE FROM messages; DELETE FROM steps; DELETE FROM promises;")
    move_clock(0)
