import sqlite3
from pathlib import Path

from .models import Job

SCHEMA = """
CREATE TABLE IF NOT EXISTS seen_jobs (
    key        TEXT PRIMARY KEY,
    title      TEXT,
    company    TEXT,
    location   TEXT,
    url        TEXT,
    source     TEXT,
    posted_at  TEXT,
    found_at   TEXT
);
"""


class JobDB:
    def __init__(self, path: str | Path = "jobs.sqlite3"):
        self.conn = sqlite3.connect(path)
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def filter_new(self, jobs: list[Job]) -> list[Job]:
        """Return only jobs never seen before, and mark them as seen."""
        new: list[Job] = []
        for job in jobs:
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO seen_jobs "
                "(key, title, company, location, url, source, posted_at, found_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (job.key, job.title, job.company, job.location, job.url,
                 job.source, job.posted_at, job.found_at),
            )
            if cur.rowcount:
                new.append(job)
        self.conn.commit()
        return new

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM seen_jobs").fetchone()[0]
