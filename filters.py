import re

from .models import Job

# "3+ years", "minimum of 4 years", "at least 5 yrs", Dutch "3 jaar ervaring",
# German "3 Jahre Erfahrung", "3-5 years"
YEARS_RE = re.compile(
    r"(?:minimum of\s+|at least\s+|min\.?\s*)?(\d{1,2})\s*(?:-\s*\d{1,2}\s*)?\+?\s*"
    r"(?:years?|yrs?|jaar|jahre)",
    re.IGNORECASE,
)

JUNIOR_HINTS = re.compile(
    r"\b(junior|graduate|entry[- ]level|trainee|intern(ship)?|starter|werkstudent|"
    r"working student|early career|new grad|associate|thesis|graduation|afstudeer\w*)\b",
    re.IGNORECASE,
)

# Titles that signal an internship / thesis / graduation posting
# ("stage" / "stagiair" = Dutch for internship/intern)
INTERN_SIGNAL = re.compile(
    r"\b(intern(ship)?|thesis|graduation|afstudeer\w*|stage|stagiair\w*)\b",
    re.IGNORECASE,
)


def keyword_match(text: str, keywords: list[str]) -> bool:
    """True if any keyword occurs in text. Short keywords ("ai", "ml") must be
    whole words; longer ones just need to start at a word boundary
    ("data scien" → "data scientist"). Empty keyword list matches everything."""
    if not keywords:
        return True
    text = (text or "").lower()
    for k in keywords:
        k = k.strip().lower()
        pattern = rf"\b{re.escape(k)}\b" if len(k) <= 3 else rf"\b{re.escape(k)}"
        if re.search(pattern, text):
            return True
    return False


# Chinese characters anywhere in the title → Chinese-language role
CJK_RE = re.compile(r"[一-鿿]")

# Job-ad vocabulary that only appears in Dutch/German/French postings.
# Deliberately excludes "(m/w/d)"-style markers: those also appear on
# English-language ads in DACH/CH.
NON_ENGLISH_TITLE = re.compile(
    r"\b(medewerker|stagiair\w*|analist|adviseur|\w*ontwikkelaar\w*|beheerder|"
    r"financieel|bedrijfs\w*|gegevens\w*|"                       # Dutch
    r"\w*entwickler\w*|berater\w*|mitarbeiter\w*|praktikant\w*|"
    r"kaufmann|datenanalyst\w*|wirtschafts\w*|finanzen|"         # German
    r"ingénieur|développeur|alternance|stagiaire|conseiller|chargé)\b",
    re.IGNORECASE,
)

# "Dutch required" / "Nederlands vereist" / "fluent in German" / "native Mandarin" …
LANG_REQUIRED = re.compile(
    r"(?:dutch|german|french|mandarin|chinese|nederlands|deutsch|français)"
    r"[^.\n]{0,50}(?:required|mandatory|must|essential|vereist|verplicht|"
    r"erforderlich|voraussetzung|obligatoire)"
    r"|(?:fluent|fluency|native|proficien\w*)[^.\n]{0,25}"
    r"(?:dutch|german|french|mandarin|chinese)",
    re.IGNORECASE,
)


def is_english_friendly(job: Job) -> bool:
    if CJK_RE.search(job.title) or NON_ENGLISH_TITLE.search(job.title):
        return False
    if job.description:
        if LANG_REQUIRED.search(job.description):
            return False
        if len(job.description) > 100:
            try:
                from langdetect import detect
                if detect(job.description[:1500]) != "en":
                    return False
            except Exception:
                pass  # langdetect missing or text too odd to classify — keep the job
    return True


def required_years(text: str) -> int | None:
    """Best-effort: the maximum years-of-experience figure demanded in the text."""
    matches = [int(m.group(1)) for m in YEARS_RE.finditer(text or "")]
    plausible = [y for y in matches if y <= 15]
    return max(plausible) if plausible else None


def is_acceptable(job: Job, cfg: dict) -> bool:
    title = job.title.lower()

    if any(word.lower() in title for word in cfg.get("exclude_title", [])):
        return False

    if cfg.get("english_only") and not is_english_friendly(job):
        return False

    intern_topics = cfg.get("intern_require_title", [])
    if intern_topics and INTERN_SIGNAL.search(job.title) \
            and not keyword_match(job.title, intern_topics):
        return False

    require = cfg.get("require_title", [])
    if require and not any(word.lower() in title for word in require):
        return False

    max_years = cfg.get("max_years_experience")
    if max_years is not None:
        if JUNIOR_HINTS.search(job.title):
            return True  # explicitly junior in the title beats description heuristics
        years = required_years(job.description)
        if years is not None and years > max_years:
            return False
        if years is None and not job.description and not cfg.get("keep_unknown_seniority", True):
            return False
    return True


def apply_filters(jobs: list[Job], cfg: dict) -> list[Job]:
    return [j for j in jobs if is_acceptable(j, cfg)]
