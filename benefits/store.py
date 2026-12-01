"""What we keep for each browser: screener answers and the applications tracker.

No names, no logins, no documents or letter photos. Each browser gets a random
ID in a cookie; "Delete my data" removes every row for that ID.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def db_path() -> Path:
    return Path(os.environ.get("BENEFITS_DB_PATH", ROOT / "data" / "benefits.db"))


def new_user_id() -> str:
    return uuid.uuid4().hex


def _connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS answers (user_id TEXT PRIMARY KEY, answers_json TEXT, updated TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS applications (user_id TEXT, program_id TEXT, status TEXT,"
                 " next_date TEXT, note TEXT, updated TEXT, PRIMARY KEY (user_id, program_id))")
    conn.execute("CREATE TABLE IF NOT EXISTS ai_usage (user_id TEXT, day TEXT, n INTEGER, PRIMARY KEY (user_id, day))")
    return conn


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def valid_id(user_id: str) -> bool:
    return len(user_id) == 32 and all(c in "0123456789abcdef" for c in user_id)


# ---------- answers ----------

def save_answers(user_id: str, answers: dict) -> None:
    with _connect() as c:
        c.execute("INSERT OR REPLACE INTO answers VALUES (?, ?, ?)", (user_id, json.dumps(answers), _now()))


def load_answers(user_id: str) -> dict | None:
    with _connect() as c:
        row = c.execute("SELECT answers_json FROM answers WHERE user_id = ?", (user_id,)).fetchone()
    return json.loads(row[0]) if row else None


# ---------- applications tracker ----------

def set_application(user_id: str, program_id: str, status: str, next_date: str = "", note: str = "") -> None:
    with _connect() as c:
        c.execute("INSERT OR REPLACE INTO applications VALUES (?, ?, ?, ?, ?, ?)",
                  (user_id, program_id, status, next_date, note, _now()))


def update_application(user_id: str, program_id: str, **fields: str) -> None:
    current = {a["program_id"]: a for a in load_applications(user_id)}.get(program_id)
    base = current or {"status": "not_started", "next_date": "", "note": ""}
    merged = {k: fields.get(k, base[k]) for k in ("status", "next_date", "note")}
    set_application(user_id, program_id, **merged)


def load_applications(user_id: str) -> list[dict]:
    with _connect() as c:
        rows = c.execute("SELECT program_id, status, next_date, note, updated FROM applications"
                         " WHERE user_id = ? ORDER BY updated DESC", (user_id,)).fetchall()
    return [dict(zip(("program_id", "status", "next_date", "note", "updated"), r)) for r in rows]


def remove_application(user_id: str, program_id: str) -> None:
    with _connect() as c:
        c.execute("DELETE FROM applications WHERE user_id = ? AND program_id = ?", (user_id, program_id))


# ---------- AI allowance (shared free Gemini key) ----------

AI_DAILY_LIMIT = 10


def use_ai(user_id: str, day: str | None = None, limit: int = AI_DAILY_LIMIT) -> bool:
    day = day or dt.date.today().isoformat()
    with _connect() as c:
        row = c.execute("SELECT n FROM ai_usage WHERE user_id = ? AND day = ?", (user_id, day)).fetchone()
        used = row[0] if row else 0
        if used >= limit:
            return False
        c.execute("INSERT OR REPLACE INTO ai_usage VALUES (?, ?, ?)", (user_id, day, used + 1))
    return True


# ---------- delete ----------

def delete_user(user_id: str) -> None:
    with _connect() as c:
        for table in ("answers", "applications", "ai_usage"):
            c.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
