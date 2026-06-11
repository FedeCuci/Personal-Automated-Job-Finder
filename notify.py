import logging
from datetime import datetime
from pathlib import Path

import requests

from .models import Job

log = logging.getLogger("job_finder.notify")


def _fmt(job: Job) -> str:
    line = f"{job.title} — {job.company} ({job.location})"
    if job.posted_at:
        line += f" · posted {job.posted_at}"
    return line


def to_console(jobs: list[Job]) -> None:
    print(f"\n🔔 {len(jobs)} new job(s) found:\n")
    for job in jobs:
        print(f"  • {_fmt(job)}  [{job.source}]")
        print(f"    {job.url}")
    print()


def to_digest(jobs: list[Job], path: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"\n## {stamp} — {len(jobs)} new\n"]
    lines += [f"- [{_fmt(j)}]({j.url}) `{j.source}`" for j in jobs]
    with Path(path).open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def to_telegram(jobs: list[Job], token: str, chat_id: str) -> None:
    # Telegram caps messages at 4096 chars; send in chunks of 8 jobs.
    for i in range(0, len(jobs), 8):
        chunk = jobs[i:i + 8]
        text = "🔔 New jobs:\n\n" + "\n\n".join(
            f"• {_fmt(j)}\n{j.url}" for j in chunk
        )
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
                timeout=15,
            )
            r.raise_for_status()
        except Exception as e:
            log.error("telegram send failed: %s", e)
            return


def notify(jobs: list[Job], cfg: dict) -> None:
    if not jobs:
        return
    if cfg.get("console", True):
        to_console(jobs)
    if cfg.get("digest_file"):
        to_digest(jobs, cfg["digest_file"])
    tg = cfg.get("telegram", {})
    if tg.get("enabled") and tg.get("bot_token") and tg.get("chat_id"):
        to_telegram(jobs, tg["bot_token"], tg["chat_id"])
