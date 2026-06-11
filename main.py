import argparse
import logging
import time
from pathlib import Path

import yaml

from .db import JobDB
from .filters import apply_filters
from .models import Job
from .notify import notify
from .sources import fetch_adzuna, fetch_arbeitnow, fetch_ats, fetch_jobspy

log = logging.getLogger("job_finder")


def run_once(cfg: dict, db: JobDB) -> list[Job]:
    search, sources = cfg["search"], cfg["sources"]
    jobs: list[Job] = []

    if sources.get("ats"):
        jobs += fetch_ats(sources["ats"])
    if sources.get("arbeitnow", {}).get("enabled"):
        jobs += fetch_arbeitnow(search, sources.get("ats", {}).get("location_keywords"))
    if sources.get("adzuna", {}).get("enabled"):
        jobs += fetch_adzuna(search, sources["adzuna"])
    if sources.get("jobspy", {}).get("enabled"):
        jobs += fetch_jobspy(search, sources["jobspy"])

    jobs = apply_filters(jobs, cfg.get("filters", {}))
    new = db.filter_new(jobs)
    log.info("fetched %d postings → %d new after dedup (%d total seen)",
             len(jobs), len(new), db.count())
    notify(new, cfg.get("notify", {}))
    return new


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-source junior-job watcher")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--db", default="jobs.sqlite3")
    parser.add_argument("--loop", type=int, metavar="MINUTES",
                        help="keep running, polling every N minutes")
    parser.add_argument("--quiet-baseline", action="store_true",
                        help="first run: record everything as seen without notifying "
                             "(use once so you only get alerted about genuinely new posts)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    db = JobDB(args.db)

    if args.quiet_baseline:
        cfg["notify"] = {"console": False}

    while True:
        try:
            run_once(cfg, db)
        except Exception:
            log.exception("run failed; will retry on next cycle")
        if not args.loop:
            break
        log.info("sleeping %d min …", args.loop)
        time.sleep(args.loop * 60)


if __name__ == "__main__":
    main()
