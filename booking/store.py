"""SQLite 存储：房间、预约。只做读写，不含任何业务判断。"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    floor      TEXT,
    seats      INTEGER DEFAULT 1,
    cooldown   INTEGER DEFAULT 30,
    sort       INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS bookings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id    TEXT NOT NULL,
    day        TEXT NOT NULL,
    start_iso  TEXT NOT NULL,
    end_iso    TEXT NOT NULL,
    owner      TEXT NOT NULL,
    note       TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bookings_day ON bookings(day, room_id);
"""

SEED_ROOMS = [
    ("r-101", "101 房间", "1F", 1, 30, 1),
    ("r-102", "102 房间", "1F", 1, 30, 2),
    ("r-201", "201 房间", "2F", 2, 15, 3),
    ("r-202", "202 房间", "2F", 2, 30, 4),
]


def connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def seed(conn, reset=False):
    with conn:
        if reset:
            conn.execute("DELETE FROM bookings")
            conn.execute("DELETE FROM rooms")
        count = conn.execute("SELECT COUNT(*) c FROM rooms").fetchone()["c"]
        if count == 0:
            conn.executemany(
                "INSERT INTO rooms(id,name,floor,seats,cooldown,sort) VALUES(?,?,?,?,?,?)",
                SEED_ROOMS,
            )


def rooms(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM rooms ORDER BY sort")]


def room(conn, room_id):
    row = conn.execute("SELECT * FROM rooms WHERE id=?", (room_id,)).fetchone()
    return dict(row) if row else None


def busy(conn, room_id, day):
    """当天该房间已有的占用，按开始时间排序。"""
    rows = conn.execute(
        "SELECT start_iso, end_iso, owner FROM bookings WHERE room_id=? AND day=? ORDER BY start_iso",
        (room_id, day),
    ).fetchall()
    return [(r["start_iso"], r["end_iso"], r["owner"]) for r in rows]


def day_board(conn, day):
    """整块看板：房间 × 当天占用，前端据此画时间条。"""
    data = {"day": day, "rooms": []}
    for rm in rooms(conn):
        data["rooms"].append({**rm, "busy": busy(conn, rm["id"], day)})
    return data


def create(conn, room_id, day, start_iso, end_iso, owner, note=""):
    with conn:
        cur = conn.execute(
            "INSERT INTO bookings(room_id,day,start_iso,end_iso,owner,note,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (room_id, day, start_iso, end_iso, owner, note, datetime.now().isoformat(timespec="seconds")),
        )
        return cur.lastrowid


def stats(conn, day):
    total = conn.execute("SELECT COUNT(*) c FROM bookings WHERE day=?", (day,)).fetchone()["c"]
    rooms_n = conn.execute("SELECT COUNT(*) c FROM rooms").fetchone()["c"]
    return {"bookings": total, "rooms": rooms_n}


def demo_fill(conn, day, force=False):
    """造一点当天的示例占用，方便第一次打开就有东西可看。"""
    existing = conn.execute("SELECT COUNT(*) c FROM bookings WHERE day=?", (day,)).fetchone()["c"]
    if existing and not force:
        return 0
    samples = [
        ("r-101", "09:00", "10:00", "alice"),
        ("r-101", "11:00", "12:00", "bob"),
        ("r-201", "10:30", "12:00", "carol"),
        ("r-202", "14:00", "15:30", "dave"),
    ]
    n = 0
    for room_id, s, e, who in samples:
        start_iso = f"{day}T{s}:00"
        end_iso = f"{day}T{e}:00"
        create(conn, room_id, day, start_iso, end_iso, who, "")
        n += 1
    return n
