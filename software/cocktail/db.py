"""SQLite persistence: order queue, pump/bottle state, key-value settings."""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
import time
from typing import Any, Iterable

# queued -> waiting_glass (at station A) -> in_progress (on the turntable; `station` says where)
#        -> ready (finished, riding to / waiting at A) -> done (picked up)
# side exits: cancelled, missed (no glass in time), failed (e-stop / fault)
ACTIVE = ("queued", "waiting_glass", "in_progress", "ready")
IN_FLIGHT = ("waiting_glass", "in_progress", "ready")
FINAL = ("done", "failed", "cancelled", "missed")

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL,
    guest TEXT NOT NULL,
    drink_id TEXT NOT NULL,
    drink_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    progress REAL NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT '',
    expected_ml REAL NOT NULL DEFAULT 0,
    measured_g REAL,
    station TEXT NOT NULL DEFAULT '',
    slot INTEGER,
    ice_g REAL,
    wait_s REAL NOT NULL DEFAULT 0,
    created REAL NOT NULL,
    started REAL,
    finished REAL
);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status, id);
CREATE TABLE IF NOT EXISTS pumps (
    id INTEGER PRIMARY KEY,
    gpio INTEGER NOT NULL DEFAULT 0,   -- v22 pin; v25 outputs come from config pumps[].out
    ingredient TEXT,
    ml_per_sec REAL NOT NULL DEFAULT 1.5,
    capacity_ml REAL NOT NULL DEFAULT 750,
    level_ml REAL NOT NULL DEFAULT 750,
    enabled INTEGER NOT NULL DEFAULT 1,
    total_ml REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

PUMP_FIELDS = {"gpio", "ingredient", "ml_per_sec", "capacity_ml", "level_ml", "enabled", "total_ml"}


class Store:
    def __init__(self, path: str):
        self.path = path
        self.trace = None                           # optional callback(order_id, fields, previous_row) for debug logging
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        with self.lock:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.executescript(SCHEMA)
            cols = {r[1] for r in self.conn.execute("PRAGMA table_info(orders)")}
            for col, ddl in (("station", "TEXT NOT NULL DEFAULT ''"), ("slot", "INTEGER"), ("ice_g", "REAL"),
                             ("wait_s", "REAL NOT NULL DEFAULT 0"),
                             ("client", "TEXT NOT NULL DEFAULT ''"),
                             ("ice", "INTEGER NOT NULL DEFAULT 0"),            # guest's cup comes with ice
                             ("vol_factor", "REAL NOT NULL DEFAULT 1")):       # liquid scaling applied for the ice
                if col not in cols:  # migrate a v1 database in place
                    self.conn.execute(f"ALTER TABLE orders ADD COLUMN {col} {ddl}")
            # after a restart the turntable position is unknown: glasses already on it can't be trusted
            now = time.time()
            self.conn.execute("UPDATE orders SET status='queued', progress=0, message='restarted', station='', slot=NULL "
                              "WHERE status IN ('waiting_glass','pouring')")
            self.conn.execute("UPDATE orders SET status='failed', message='machine restarted - see the host', "
                              "finished=? WHERE status='in_progress'", (now,))
            self.conn.execute("UPDATE orders SET status='done', message='collected (machine restarted)', "
                              "finished=? WHERE status='ready'", (now,))

    # ------------------------------------------------------------------ utils
    def _q(self, sql: str, args: Iterable[Any] = ()) -> list[dict[str, Any]]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, tuple(args)).fetchall()]

    def _x(self, sql: str, args: Iterable[Any] = ()) -> sqlite3.Cursor:
        with self.lock:
            return self.conn.execute(sql, tuple(args))

    def close(self) -> None:
        with self.lock:
            self.conn.close()

    # --------------------------------------------------------------- settings
    def get_setting(self, key: str, default: Any = None) -> Any:
        rows = self._q("SELECT value FROM settings WHERE key=?", (key,))
        return json.loads(rows[0]["value"]) if rows else default

    def set_setting(self, key: str, value: Any) -> None:
        self._x("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value)))

    def del_setting(self, key: str) -> None:
        self._x("DELETE FROM settings WHERE key=?", (key,))

    # ------------------------------------------------------------------ pumps
    def seed_pumps(self, pumps: list[dict[str, Any]], force: bool = False) -> None:
        with self.lock:
            n = self.conn.execute("SELECT COUNT(*) FROM pumps").fetchone()[0]
            if n and not force:
                return
            self.conn.execute("DELETE FROM pumps")
            for p in pumps:
                self.conn.execute(
                    "INSERT INTO pumps(id,gpio,ingredient,ml_per_sec,capacity_ml,level_ml,enabled) VALUES(?,?,?,?,?,?,?)",
                    (int(p["id"]), int(p.get("gpio", 0) or 0), p.get("ingredient"), float(p.get("ml_per_sec", 1.5)),
                     float(p.get("capacity_ml", 750)), float(p.get("level_ml", p.get("capacity_ml", 750))),
                     1 if p.get("enabled", True) else 0),
                )

    def list_pumps(self) -> list[dict[str, Any]]:
        rows = self._q("SELECT * FROM pumps ORDER BY id")
        for r in rows:
            r["enabled"] = bool(r["enabled"])
        return rows

    def get_pump(self, pump_id: int) -> dict[str, Any] | None:
        rows = [p for p in self.list_pumps() if p["id"] == pump_id]
        return rows[0] if rows else None

    def update_pump(self, pump_id: int, **fields: Any) -> dict[str, Any]:
        fields = {k: v for k, v in fields.items() if k in PUMP_FIELDS and (v is not None or k == "ingredient")}
        if "enabled" in fields:
            fields["enabled"] = 1 if fields["enabled"] else 0
        if fields:
            cols = ", ".join(f"{k}=?" for k in fields)
            self._x(f"UPDATE pumps SET {cols} WHERE id=?", (*fields.values(), pump_id))
        pump = self.get_pump(pump_id)
        if pump is None:
            raise KeyError(pump_id)
        return pump

    def consume(self, pump_id: int, ml: float) -> None:
        self._x("UPDATE pumps SET level_ml=MAX(0, level_ml-?), total_ml=total_ml+? WHERE id=?", (ml, ml, pump_id))

    # ----------------------------------------------------------------- orders
    def add_order(self, guest: str, drink_id: str, drink_name: str, expected_ml: float,
                  client: str = "", ice: bool = False, vol_factor: float = 1.0,
                  ice_g: float | None = None) -> dict[str, Any]:
        token = secrets.token_urlsafe(16)
        cur = self._x(
            "INSERT INTO orders(token,guest,drink_id,drink_name,expected_ml,created,client,ice,vol_factor,ice_g) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (token, guest, drink_id, drink_name, expected_ml, time.time(), client or "", 1 if ice else 0,
             float(vol_factor), ice_g),
        )
        return self.get_order(cur.lastrowid)  # type: ignore[arg-type]

    def get_order(self, order_id: int) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM orders WHERE id=?", (order_id,))
        return rows[0] if rows else None

    def update_order(self, order_id: int, **fields: Any) -> None:
        if not fields:
            return
        if self.trace is not None:
            try:
                self.trace(order_id, fields, self.get_order(order_id))
            except Exception:                       # tracing must never break an order update
                pass
        cols = ", ".join(f"{k}=?" for k in fields)
        self._x(f"UPDATE orders SET {cols} WHERE id=?", (*fields.values(), order_id))

    def next_queued(self) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM orders WHERE status='queued' ORDER BY id LIMIT 1")
        return rows[0] if rows else None

    def active_orders(self) -> list[dict[str, Any]]:
        # on the machine first (ready, in progress, loading), then the FIFO queue
        return self._q(
            "SELECT * FROM orders WHERE status IN ('ready','in_progress','waiting_glass','queued') "
            "ORDER BY CASE status WHEN 'ready' THEN 0 WHEN 'in_progress' THEN 1 WHEN 'waiting_glass' THEN 2 ELSE 3 END, id"
        )

    def orders_with_status(self, *statuses: str) -> list[dict[str, Any]]:
        q = ",".join("?" * len(statuses))
        return self._q(f"SELECT * FROM orders WHERE status IN ({q}) ORDER BY id", statuses)

    def recent_orders(self, limit: int = 10) -> list[dict[str, Any]]:
        return self._q(
            "SELECT * FROM orders WHERE status IN ('done','failed','cancelled','missed') "
            "ORDER BY finished DESC, id DESC LIMIT ?",
            (limit,),
        )

    def count_active(self, guest: str | None = None, client: str = "") -> int:
        """Active orders overall, or for one guest: same name (case-insensitive) OR same device id."""
        st = "('queued','waiting_glass','in_progress')"
        if guest is None and not client:
            return self._q(f"SELECT COUNT(*) n FROM orders WHERE status IN {st}")[0]["n"]
        return self._q(f"SELECT COUNT(*) n FROM orders WHERE status IN {st} AND "
                       f"(lower(guest)=lower(?) OR (?<>'' AND client=?))", (guest or "", client, client))[0]["n"]

    def cancel(self, order_id: int, reason: str = "cancelled") -> bool:
        cur = self._x(
            "UPDATE orders SET status='cancelled', message=?, finished=? "
            "WHERE id=? AND status IN ('queued','waiting_glass')",
            (reason, time.time(), order_id),
        )
        return cur.rowcount > 0

    def clear_queue(self) -> int:
        cur = self._x("UPDATE orders SET status='cancelled', message='cleared by admin', finished=? WHERE status='queued'",
                      (time.time(),))
        return cur.rowcount

    def stats(self) -> dict[str, Any]:
        rows = self._q("SELECT drink_name, COUNT(*) n FROM orders WHERE status IN ('done','ready') "
                       "GROUP BY drink_name ORDER BY n DESC")
        total = sum(r["n"] for r in rows)
        return {"served": total, "by_drink": rows}
