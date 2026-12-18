"""Keeps every internship and its application status in data/jobs.db (SQLite)."""

import sqlite3
from datetime import datetime

from .config import DATA_DIR
from .sources import Job

STATUSES = ["new", "drafted", "applied", "interview", "offer", "rejected", "skipped"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    num         INTEGER PRIMARY KEY AUTOINCREMENT,
    id          TEXT UNIQUE NOT NULL,
    source      TEXT,
    company     TEXT,
    title       TEXT,
    location    TEXT,
    url         TEXT,
    apply_url   TEXT,
    description TEXT,
    score       INTEGER DEFAULT 0,
    matched     TEXT DEFAULT '',
    status      TEXT DEFAULT 'new',
    notes       TEXT DEFAULT '',
    found_at    TEXT,
    updated_at  TEXT
);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DATA_DIR / "jobs.db")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def upsert(conn, job: Job, score: int, matched: list[str]) -> bool:
    """Add a job, or refresh its details if we already have it. Returns True if new."""
    existing = conn.execute("SELECT num FROM jobs WHERE id = ?", (job.id,)).fetchone()
    if existing:
        conn.execute(
            "UPDATE jobs SET title=?, location=?, url=?, apply_url=?, description=?, score=?, matched=? WHERE id=?",
            (job.title, job.location, job.url, job.apply_url, job.description, score, ", ".join(matched), job.id),
        )
        return False
    conn.execute(
        "INSERT INTO jobs (id, source, company, title, location, url, apply_url, description, score, matched,"
        " status, found_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,'new',?,?)",
        (job.id, job.source, job.company, job.title, job.location, job.url, job.apply_url,
         job.description, score, ", ".join(matched), _now(), _now()),
    )
    return True


def get(conn, num: int):
    row = conn.execute("SELECT * FROM jobs WHERE num = ?", (num,)).fetchone()
    if row is None:
        raise SystemExit(f"No internship #{num}. Run `python -m agent list` to see the numbers.")
    return row


def set_status(conn, num: int, status: str, note: str = "") -> None:
    if status not in STATUSES:
        raise SystemExit(f"Status must be one of: {', '.join(STATUSES)}")
    get(conn, num)
    conn.execute(
        "UPDATE jobs SET status=?, updated_at=?, notes=CASE WHEN ?='' THEN notes ELSE ? END WHERE num=?",
        (status, _now(), note, note, num),
    )
    conn.commit()
