import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def init_db() -> None:
    with closing(connect()) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS episodes(
          episode_id TEXT PRIMARY KEY, season INTEGER NOT NULL, title TEXT NOT NULL,
          summary TEXT NOT NULL, learning_moment TEXT NOT NULL, short_hook TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS jobs(
          job_id TEXT PRIMARY KEY, episode_id TEXT NOT NULL REFERENCES episodes(episode_id),
          status TEXT NOT NULL, stage TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          error TEXT, story_path TEXT, master_path TEXT, vertical_path TEXT, qc_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS publish_events(
          job_id TEXT NOT NULL, platform TEXT NOT NULL, state TEXT NOT NULL, external_id TEXT,
          updated_at TEXT NOT NULL, PRIMARY KEY(job_id, platform)
        );
        """)


def seed_catalogue(episodes: list[dict]) -> None:
    with closing(connect()) as db, db:
        for ep in episodes:
            db.execute(
                """INSERT INTO episodes VALUES(?,?,?,?,?,?)
                   ON CONFLICT(episode_id) DO UPDATE SET
                     season=excluded.season, title=excluded.title, summary=excluded.summary,
                     learning_moment=excluded.learning_moment, short_hook=excluded.short_hook""",
                (ep["episode_id"], ep["season"], ep["title"], ep["summary"],
                 ep["learning_moment"], ep["short_hook"])
            )


def list_episodes() -> list[dict]:
    with closing(connect()) as db:
        rows = db.execute("SELECT * FROM episodes ORDER BY episode_id").fetchall()
    return [dict(r) for r in rows]


def get_episode(episode_id: str) -> dict | None:
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM episodes WHERE episode_id=?", (episode_id,)).fetchone()
    return dict(row) if row else None


def create_job(episode_id: str) -> dict:
    job_id, stamp = str(uuid.uuid4()), now()
    with closing(connect()) as db, db:
        db.execute("INSERT INTO jobs(job_id,episode_id,status,stage,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                   (job_id, episode_id, "queued", "queued", stamp, stamp))
    return get_job(job_id)


def create_batch(episode_ids: list[str]) -> list[dict]:
    jobs = []
    with closing(connect()) as db, db:
        for episode_id in episode_ids:
            job_id, stamp = str(uuid.uuid4()), now()
            db.execute("INSERT INTO jobs(job_id,episode_id,status,stage,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                       (job_id, episode_id, "queued", "queued", stamp, stamp))
            jobs.append(job_id)
    return [get_job(j) for j in jobs]


def get_job(job_id: str) -> dict | None:
    with closing(connect()) as db:
        row = db.execute("""SELECT j.*, e.title AS episode_title, e.season
            FROM jobs j JOIN episodes e ON e.episode_id=j.episode_id WHERE j.job_id=?""",
            (job_id,)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["qc"] = json.loads(item.pop("qc_json") or "{}")
    return item


def list_jobs(limit: int = 30) -> list[dict]:
    with closing(connect()) as db:
        ids = [r[0] for r in db.execute(
            "SELECT job_id FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]
    return [get_job(j) for j in ids]


def claim_job() -> dict | None:
    with closing(connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT job_id FROM jobs WHERE status='queued' ORDER BY created_at LIMIT 1").fetchone()
        if not row:
            db.commit()
            return None
        stamp = now()
        updated = db.execute("UPDATE jobs SET status='scripting',stage='scripting',updated_at=? WHERE job_id=? AND status='queued'",
                             (stamp, row[0])).rowcount
        db.commit()
    return get_job(row[0]) if updated else None


def update_job(job_id: str, **fields: Any) -> None:
    allowed = {"status", "stage", "error", "story_path", "master_path", "vertical_path", "qc"}
    data = {k: v for k, v in fields.items() if k in allowed}
    if not data:
        return
    if "qc" in data:
        data["qc_json"] = json.dumps(data.pop("qc"))
    data["updated_at"] = now()
    assignments = ", ".join(f"{key}=?" for key in data)
    with closing(connect()) as db, db:
        db.execute(f"UPDATE jobs SET {assignments} WHERE job_id=?", (*data.values(), job_id))


def reserve_publish(job_id: str, platform: str) -> bool:
    with closing(connect()) as db, db:
        try:
            db.execute("INSERT INTO publish_events(job_id,platform,state,updated_at) VALUES(?,?,?,?)",
                       (job_id, platform, "publishing", now()))
            return True
        except sqlite3.IntegrityError:
            return False


def complete_publish(job_id: str, platform: str, external_id: str) -> None:
    with closing(connect()) as db, db:
        db.execute("UPDATE publish_events SET state='published',external_id=?,updated_at=? WHERE job_id=? AND platform=?",
                   (external_id, now(), job_id, platform))
