import logging

from ..models import Job

log = logging.getLogger("job_finder.jobspy")


def _s(val) -> str:
    """Stringify a pandas cell, mapping None/NaN/NaT to ''."""
    if val is None or val != val:
        return ""
    return str(val)


def fetch_jobspy(search_cfg: dict, source_cfg: dict) -> list[Job]:
    """LinkedIn / Indeed / Glassdoor / Google Jobs via python-jobspy."""
    from jobspy import scrape_jobs

    jobs: list[Job] = []
    sites = source_cfg.get("sites", ["linkedin", "indeed", "google"])
    hours_old = search_cfg.get("hours_old", 24)

    for region_name, region in search_cfg["regions"].items():
        if not region.get("enabled", False):
            continue
        sites_here = [s for s in sites if s != "glassdoor" or region.get("glassdoor", False)]
        for term in search_cfg["terms"] + region.get("extra_terms", []):
            try:
                df = scrape_jobs(
                    site_name=sites_here,
                    search_term=term,
                    google_search_term=f"{term} jobs in {region['jobspy_location']} since yesterday",
                    location=region["jobspy_location"],
                    results_wanted=source_cfg.get("results_wanted", 25),
                    hours_old=hours_old,
                    country_indeed=region.get("indeed_country", "netherlands"),
                    linkedin_fetch_description=source_cfg.get("linkedin_fetch_description", False),
                    verbose=0,
                )
            except Exception as e:
                log.warning("jobspy failed for %r in %s: %s", term, region_name, e)
                continue

            for _, row in df.iterrows():
                jobs.append(Job(
                    title=_s(row.get("title")),
                    company=_s(row.get("company")) or "?",
                    location=_s(row.get("location")) or region["jobspy_location"],
                    url=_s(row.get("job_url")),
                    source=_s(row.get("site")) or "jobspy",
                    posted_at=_s(row.get("date_posted")),
                    description=_s(row.get("description")),
                ))
            log.info("jobspy: %d results for %r in %s", len(df), term, region_name)
    return jobs
