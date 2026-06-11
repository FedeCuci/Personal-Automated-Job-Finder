from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Job:
    title: str
    company: str
    location: str
    url: str
    source: str                      # e.g. "linkedin", "greenhouse:mollie"
    posted_at: str = ""              # ISO date string when known
    description: str = ""
    found_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @property
    def key(self) -> str:
        """Dedup key: same role at same company counts once across boards."""
        return f"{self.company.strip().lower()}|{self.title.strip().lower()}|{self.location.strip().lower()[:20]}"
