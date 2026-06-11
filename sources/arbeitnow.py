"""Arbeitnow job board API — free, no key, strong DACH/EU coverage."""
import logging

import requests

from ..models import Job

log = logging.getLogger("job_finder.arbeitnow")
API = "https://www.arbeitnow.com/api/job-board-api"


def fetch_arbeitnow(search_cfg: dict, location_keywords: list[str] | None = None) -> list[Job]:
    try:
        r = requests.get(API, timeout=20)
        r.raise_for_status()
    except Exception as e:
        log.warning("arbeitnow unreachable: %s", e)
        return []

    terms = [t.lower() for t in search_cfg["terms"]]
    # match on individual significant words too ("junior", "machine learning", …)
    words = {w for t in terms for w in t.split() if len(w) > 2}

    jobs = []
    for j in r.json().get("data", []):
        title = (j.get("title") or "").lower()
        if not (any(t in title for t in terms) or sum(w in title for w in words) >= 2):
            continue
        location = (j.get("location") or "").lower()
        if location_keywords and not any(k.lower() in location for k in location_keywords):
            continue
        jobs.append(Job(
            title=j.get("title", ""),
            company=j.get("company_name", "?"),
            location=j.get("location", ""),
            url=j.get("url", ""),
            source="arbeitnow",
            description=j.get("description", "")[:2000],
        ))
    log.info("arbeitnow: %d matching postings", len(jobs))
    return jobs
