"""Adzuna API — clean structured data for NL and CH. Free key: developer.adzuna.com"""
import logging

import requests

from ..models import Job

log = logging.getLogger("job_finder.adzuna")


def fetch_adzuna(search_cfg: dict, source_cfg: dict) -> list[Job]:
    app_id, app_key = source_cfg.get("app_id"), source_cfg.get("app_key")
    if not (app_id and app_key):
        log.warning("adzuna enabled but app_id/app_key missing — skipping")
        return []

    max_days = max(1, search_cfg.get("hours_old", 24) // 24)
    jobs: list[Job] = []
    for country in source_cfg.get("countries", ["nl", "ch"]):
        for term in search_cfg["terms"]:
            try:
                r = requests.get(
                    f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                    params={
                        "app_id": app_id, "app_key": app_key,
                        "what": term, "max_days_old": max_days,
                        "results_per_page": 50, "content-type": "application/json",
                    },
                    timeout=20,
                )
                r.raise_for_status()
            except Exception as e:
                log.warning("adzuna %s %r failed: %s", country, term, e)
                continue
            for j in r.json().get("results", []):
                jobs.append(Job(
                    title=j.get("title", ""),
                    company=(j.get("company") or {}).get("display_name", "?"),
                    location=(j.get("location") or {}).get("display_name", ""),
                    url=j.get("redirect_url", ""),
                    source=f"adzuna:{country}",
                    posted_at=(j.get("created") or "")[:10],
                    description=j.get("description", ""),
                ))
    log.info("adzuna: %d postings", len(jobs))
    return jobs
