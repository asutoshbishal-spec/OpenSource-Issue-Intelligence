from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .app_utils import parse_datetime


@dataclass
class Issue:
    id: int
    number: int
    title: str
    body: str
    state: str
    html_url: str
    author: str
    labels: list[str] = field(default_factory=list)
    comments: int = 0
    reactions: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
    category: str = "other"
    priority_score: int = 0
    priority_level: str = "Low"

    @classmethod
    def from_github(cls, data: dict[str, Any]) -> "Issue":
        labels = [
            label.get("name", "")
            for label in data.get("labels", [])
            if isinstance(label, dict)
        ]

        reactions_data = data.get("reactions") or {}

        # Use total_count if present and is an integer
        if "total_count" in reactions_data and isinstance(
            reactions_data["total_count"], int
        ):
            reaction_count = reactions_data["total_count"]
        else:
            # Otherwise, sum individual reaction keys (excluding url and total_count)
            reaction_count = sum(
                value
                for key, value in reactions_data.items()
                if key not in ("url", "total_count") and isinstance(value, int)
            )

        return cls(
            id=data["id"],
            number=data["number"],
            title=data.get("title", ""),
            body=data.get("body") or "",
            state=data.get("state", "open"),
            html_url=data.get("html_url", ""),
            author=(data.get("user") or {}).get("login", "unknown"),
            labels=labels,
            comments=data.get("comments", 0),
            reactions=reaction_count,
            created_at=parse_datetime(data.get("created_at")),
            updated_at=parse_datetime(data.get("updated_at")),
        )

    def searchable_text(self) -> str:
        return f"{self.title} {self.body}"
