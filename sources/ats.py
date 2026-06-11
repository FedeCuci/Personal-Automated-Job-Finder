"""Direct polling of company ATS (applicant tracking system) public APIs.

Postings show up here the moment a company publishes them — often hours or
days before LinkedIn/Indeed aggregate them. This is how you apply first.
"""
import logging

import requests

from ..filters import keyword_match as _matches
from ..models import Job

log = logging.getLogger("job_finder.ats")
TIMEOUT = 15
HEADERS = {"User-Agent": "job-finder/1.0 (personal job search)"}


def _greenhouse(slug: str) -> list[Job]:
    r = requests.get(
        f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
        headers=HEADERS, timeout=TIMEOUT,
    )
    r.raise_for_status()
    return [
        Job(
            title=j.get("title", ""),
            company=slug,
            location=(j.get("location") or {}).get("name", ""),
            url=j.get("absolute_url", ""),
            source=f"greenhouse:{slug}",
            posted_at=(j.get("updated_at") or "")[:10],
        )
        for j in r.json().get("jobs", [])
    ]


def _lever(slug: str) -> list[Job]:
    r = requests.get(
        f"https://api.lever.co/v0/postings/{slug}?mode=json",
        headers=HEADERS, timeout=TIMEOUT,
    )
    r.raise_for_status()
    return [
        Job(
            title=j.get("text", ""),
            company=slug,
            location=(j.get("categories") or {}).get("location", "") or "",
            url=j.get("hostedUrl", ""),
            source=f"lever:{slug}",
        )
        for j in r.json()
    ]


def _ashby(slug: str) -> list[Job]:
    r = requests.get(
        f"https://api.ashbyhq.com/posting-api/job-board/{slug}",
        headers=HEADERS, timeout=TIMEOUT,
    )
    r.raise_for_status()
    return [
        Job(
            title=j.get("title", ""),
            company=slug,
            location=j.get("location", ""),
            url=j.get("jobUrl", ""),
            source=f"ashby:{slug}",
            posted_at=(j.get("publishedAt") or "")[:10],
        )
        for j in r.json().get("jobs", [])
    ]


FETCHERS = {"greenhouse": _greenhouse, "lever": _lever, "ashby": _ashby}


def fetch_ats(ats_cfg: dict) -> list[Job]:
    jobs: list[Job] = []
    loc_kw = ats_cfg.get("location_keywords", [])
    title_kw = ats_cfg.get("title_keywords", [])

    for system, fetcher in FETCHERS.items():
        for slug in ats_cfg.get(system, []) or []:
            try:
                found = fetcher(slug)
            except Exception as e:
                log.warning("%s board %r unreachable (check the slug): %s", system, slug, e)
                continue
            kept = [
                j for j in found
                if _matches(j.location, loc_kw) and _matches(j.title, title_kw)
            ]
            log.info("%s:%s — %d postings, %d match your filters", system, slug, len(found), len(kept))
            jobs.extend(kept)
    return jobs
