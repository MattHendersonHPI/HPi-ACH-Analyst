"""Labels, weights, and enumerations shared by the engine, the GUI, and exports.

Keeping the score codes and the credibility/relevance weights in one place
stops the matrix, the summary, and the written report from drifting apart.
"""

from __future__ import annotations

APP_NAME = "HPi ACH Analyst"
SCHEMA_ID = "ach-analyst-project"
SCHEMA_VERSION = 1

# Click-to-cycle order. NA means the analyst has not judged the cell.
SCORE_CYCLE = ("CC", "C", "N", "I", "II", "NA")

SCORE_FULL = {
    "CC": "Strongly consistent",
    "C": "Consistent",
    "N": "Neutral / not applicable",
    "I": "Inconsistent",
    "II": "Strongly inconsistent",
    "NA": "Not assessed",
}

# Points added to an inconsistency score. Every other code adds nothing.
INCONSISTENCY_POINTS = {
    "I": 1,
    "II": 2,
}

# Same scale for credibility and relevance. Decimal strings, not floats:
# 1.4 × 1.4 must display as 1.96 when an analyst checks the arithmetic.
WEIGHTS = {
    "Low": "0.7",
    "Medium": "1.0",
    "High": "1.4",
}

CREDIBILITY_LEVELS = ("High", "Medium", "Low")
RELEVANCE_LEVELS = ("High", "Medium", "Low")

EVIDENCE_TYPES = (
    "Hard evidence",
    "Assumption",
    "Logical deduction",
    "Absence of evidence",
    "Open source",
    "Confidential",
    "Other",
)

DEFAULT_SCORE = "NA"

DISCLAIMER = (
    "Lowest inconsistency is tentatively most likely. "
    "Analyst judgment overrides the numbers."
)

ZERO_NOTE = (
    "A score of zero means no active evidence was scored inconsistent. "
    "It does not mean the hypothesis is proven."
)

SORT_MODES = (
    ("manual", "Entry order"),
    ("diagnosticity", "Diagnosticity (high first)"),
    ("credibility", "Credibility (high first)"),
    ("relevance", "Relevance (high first)"),
    ("date", "Date (newest first)"),
)


def normalize_score(value: str | None) -> str:
    key = (value or "").strip().upper()
    if key in SCORE_FULL:
        return key
    return DEFAULT_SCORE


def normalize_level(value: str | None, default: str = "Medium") -> str:
    key = (value or "").strip().title()
    if key in WEIGHTS:
        return key
    return default


def normalize_evidence_type(value: str | None) -> str:
    raw = (value or "").strip()
    for option in EVIDENCE_TYPES:
        if option.lower() == raw.lower():
            return option
    return "Other"
