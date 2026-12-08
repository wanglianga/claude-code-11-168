"""SQLite persistence layer.

One stdlib-sqlite connection (WAL) behind a re-entrant lock. The service runs as a
single uvicorn worker, so every state-machine transaction is serialized — this is
what makes "exactly one effective controller" and two-party handover race-free.
"""
import sqlite3
import threading
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "meeting.db"
_lock = threading.RLock()
_conn: sqlite3.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS meetings (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  invite_code TEXT NOT NULL UNIQUE,
  host_id TEXT NOT NULL,
  current_deck_id TEXT,
  shared_page INTEGER NOT NULL DEFAULT 1,
  share_rev INTEGER NOT NULL DEFAULT 0,
  control_kind TEXT NOT NULL DEFAULT 'HOST',
  control_user_id TEXT,
  handover_from TEXT,
  handover_to TEXT,
  host_connected INTEGER NOT NULL DEFAULT 1,
  control_alert INTEGER NOT NULL DEFAULT 0,
  host_paused_until REAL NOT NULL DEFAULT 0,
  pinned_deck_id TEXT,
  pinned_page INTEGER,
  pinned_x REAL,
  pinned_y REAL,
  ended INTEGER NOT NULL DEFAULT 0,
  ended_at REAL,
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  meeting_id TEXT NOT NULL,
  name TEXT NOT NULL,
  role TEXT NOT NULL,
  status TEXT NOT NULL,
  online INTEGER NOT NULL DEFAULT 0,
  last_seen REAL NOT NULL DEFAULT 0,
  joined_at REAL NOT NULL,
  admitted_at REAL,
  removed_at REAL,
  removed_was TEXT
);
CREATE INDEX IF NOT EXISTS idx_users_meeting ON users(meeting_id);

CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  meeting_id TEXT NOT NULL,
  created_at REAL NOT NULL,
  revoked INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_sessions_meeting ON sessions(meeting_id);

CREATE TABLE IF NOT EXISTS decks (
  id TEXT PRIMARY KEY,
  meeting_id TEXT NOT NULL,
  title TEXT NOT NULL,
  status TEXT NOT NULL,
  from_transport INTEGER NOT NULL DEFAULT 0,
  source TEXT NOT NULL,
  uploading_user TEXT,
  created_at REAL NOT NULL,
  activated_at REAL
);

CREATE TABLE IF NOT EXISTS slides (
  id TEXT PRIMARY KEY,
  deck_id TEXT NOT NULL,
  page INTEGER NOT NULL,
  kind TEXT NOT NULL,
  content BLOB NOT NULL,
  mime TEXT NOT NULL,
  width INTEGER NOT NULL,
  height INTEGER NOT NULL,
  title TEXT,
  text TEXT,
  UNIQUE(deck_id, page)
);
CREATE INDEX IF NOT EXISTS idx_slides_deck ON slides(deck_id, page);

CREATE TABLE IF NOT EXISTS markers (
  id TEXT PRIMARY KEY,
  meeting_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  deck_id TEXT NOT NULL,
  page INTEGER NOT NULL,
  note TEXT NOT NULL,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_markers_user ON markers(meeting_id, user_id);

CREATE TABLE IF NOT EXISTS handovers (
  id TEXT PRIMARY KEY,
  meeting_id TEXT NOT NULL,
  from_user_id TEXT NOT NULL,
  to_user_id TEXT NOT NULL,
  status TEXT NOT NULL,
  created_at REAL NOT NULL,
  resolved_at REAL
);

CREATE TABLE IF NOT EXISTS transfers (
  meeting_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  deck_id TEXT NOT NULL,
  mode TEXT NOT NULL,
  loaded_pages TEXT NOT NULL,
  ready INTEGER NOT NULL DEFAULT 0,
  queue TEXT NOT NULL DEFAULT '[]',
  cancelled INTEGER NOT NULL DEFAULT 0,
  paused_until REAL NOT NULL DEFAULT 0,
  updated_at REAL NOT NULL,
  PRIMARY KEY (meeting_id, user_id, deck_id)
);

CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
"""


def connect(path: Path | None = None, reset: bool = False) -> None:
    global _conn, DB_PATH
    if path is not None:
        DB_PATH = Path(path)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    _conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    _conn.row_factory = sqlite3.Row
    _conn.execute("PRAGMA journal_mode=WAL")
    _conn.executescript(SCHEMA)
    if reset:
        for table in ("markers", "handovers", "transfers", "slides", "decks", "sessions",
                      "users", "meetings", "meta"):
            _conn.execute(f"DELETE FROM {table}")
        _conn.commit()


def close() -> None:
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
            _conn = None


def q(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    with _lock:
        cur = _conn.execute(sql, params)  # type: ignore[union-attr]
        rows = cur.fetchall()
        cur.close()
        return rows


def q1(sql: str, params: tuple = ()) -> sqlite3.Row | None:
    rows = q(sql, params)
    return rows[0] if rows else None


def ex(sql: str, params: tuple = ()) -> None:
    with _lock:
        _conn.execute(sql, params)  # type: ignore[union-attr]


def exmany(sql: str, seq: list[tuple]) -> None:
    with _lock:
        _conn.executemany(sql, seq)  # type: ignore[union-attr]


def commit() -> None:
    with _lock:
        _conn.commit()  # type: ignore[union-attr]
