"""Small text helpers with no dependency on Qt or the project model."""

from __future__ import annotations

import re
from datetime import datetime


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat(timespec="seconds")


def format_stamp(value: str | None) -> str:
    if not value:
        return "not yet"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return value
    return parsed.strftime("%d %b %Y, %H:%M")


def short_text(text: str | None, limit: int) -> str:
    compact = " ".join((text or "").split())
    if len(compact) <= limit:
        return compact
    if limit <= 3:
        return compact[:limit]
    return compact[: limit - 3].rstrip() + "..."


def suggest_filename(title: str | None, extension: str = ".json") -> str:
    """A Windows-safe file name based on a project title."""
    cleaned = re.sub(r'[<>:"/\\|?*]', "", title or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip().rstrip(" .")
    if not cleaned:
        cleaned = "Untitled project"
    return cleaned[:80] + extension


def markdown_cell(text: str | None) -> str:
    compact = " ".join((text or "").split())
    return compact.replace("|", "\\|")
