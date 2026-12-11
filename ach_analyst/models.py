"""Project, hypothesis, and evidence records.

A project file stores judgments, not calculated scores. Scores are derived
whenever the matrix or a report is shown, so an old file cannot carry a
stale total after the weighting rules change.

Matrix cells are stored only when the analyst has assessed them. A missing
cell is NA (not assessed), which is different from N (a judged neutral).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from ach_analyst.constants import (
    DEFAULT_SCORE,
    normalize_evidence_type,
    normalize_level,
    normalize_score,
)
from ach_analyst.textutil import now_iso


def new_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class Hypothesis:
    id: str
    title: str
    description: str = ""
    notes: str = ""
    order: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "notes": self.notes,
            "order": self.order,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> Hypothesis:
        return cls(
            id=str(raw.get("id") or new_id()),
            title=str(raw.get("title") or "Untitled hypothesis"),
            description=str(raw.get("description") or ""),
            notes=str(raw.get("notes") or ""),
            order=int(raw.get("order") or 0),
        )


@dataclass
class Evidence:
    id: str
    description: str
    source_type: str = "Hard evidence"
    date: str = ""
    credibility: str = "Medium"
    relevance: str = "Medium"
    notes: str = ""
    archived: bool = False
    order: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "description": self.description,
            "source_type": self.source_type,
            "date": self.date,
            "credibility": self.credibility,
            "relevance": self.relevance,
            "notes": self.notes,
            "archived": self.archived,
            "order": self.order,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> Evidence:
        date = str(raw.get("date") or "").strip()
        return cls(
            id=str(raw.get("id") or new_id()),
            description=str(raw.get("description") or "Untitled evidence"),
            source_type=normalize_evidence_type(raw.get("source_type")),
            date=date,
            credibility=normalize_level(raw.get("credibility")),
            relevance=normalize_level(raw.get("relevance")),
            notes=str(raw.get("notes") or ""),
            archived=bool(raw.get("archived")),
            order=int(raw.get("order") or 0),
        )


@dataclass
class Project:
    id: str
    title: str
    question: str = ""
    analyst_notes: str = ""
    conclusions: str = ""
    indicators: str = ""
    created: str = ""
    modified: str = ""
    hypotheses: list[Hypothesis] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    # Keyed by (evidence_id, hypothesis_id). Absent means NA.
    cells: dict[tuple[str, str], str] = field(default_factory=dict)
    example_key: str = ""

    @classmethod
    def new_blank(cls) -> Project:
        stamp = now_iso()
        return cls(
            id=new_id(),
            title="Untitled project",
            created=stamp,
            modified=stamp,
        )

    def to_dict(self) -> dict:
        cells = [
            {
                "evidence_id": evidence_id,
                "hypothesis_id": hypothesis_id,
                "score": score,
            }
            for (evidence_id, hypothesis_id), score in sorted(self.cells.items())
            if score != DEFAULT_SCORE
        ]
        return {
            "id": self.id,
            "title": self.title,
            "question": self.question,
            "analyst_notes": self.analyst_notes,
            "conclusions": self.conclusions,
            "indicators": self.indicators,
            "created": self.created,
            "modified": self.modified,
            "example_key": self.example_key,
            "hypotheses": [item.to_dict() for item in self.ordered_hypotheses()],
            "evidence": [item.to_dict() for item in self.ordered_evidence()],
            "cells": cells,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> tuple[Project, list[str]]:
        """Return the project and any non-fatal warnings about dropped cells."""
        warnings: list[str] = []
        hypotheses = [Hypothesis.from_dict(item) for item in raw.get("hypotheses") or []]
        evidence = [Evidence.from_dict(item) for item in raw.get("evidence") or []]
        _unique_ids(hypotheses)
        _unique_ids(evidence)
        _compact(hypotheses)
        _compact(evidence)
        hypothesis_ids = {item.id for item in hypotheses}
        evidence_ids = {item.id for item in evidence}
        cells: dict[tuple[str, str], str] = {}
        for entry in raw.get("cells") or []:
            if not isinstance(entry, dict):
                warnings.append("A matrix cell was not a record and was skipped.")
                continue
            evidence_id = str(entry.get("evidence_id") or "")
            hypothesis_id = str(entry.get("hypothesis_id") or "")
            if evidence_id not in evidence_ids or hypothesis_id not in hypothesis_ids:
                warnings.append(
                    "A matrix cell referred to a missing hypothesis or evidence item and was skipped."
                )
                continue
            score = normalize_score(entry.get("score"))
            if score == DEFAULT_SCORE:
                continue
            cells[(evidence_id, hypothesis_id)] = score
        stamp = now_iso()
        project = cls(
            id=str(raw.get("id") or new_id()),
            title=str(raw.get("title") or "Untitled project"),
            question=str(raw.get("question") or ""),
            analyst_notes=str(raw.get("analyst_notes") or ""),
            conclusions=str(raw.get("conclusions") or ""),
            indicators=str(raw.get("indicators") or ""),
            created=str(raw.get("created") or stamp),
            modified=str(raw.get("modified") or stamp),
            hypotheses=hypotheses,
            evidence=evidence,
            cells=cells,
            example_key=str(raw.get("example_key") or ""),
        )
        return project, warnings

    def ordered_hypotheses(self) -> list[Hypothesis]:
        return sorted(self.hypotheses, key=lambda item: (item.order, item.id))

    def ordered_evidence(self) -> list[Evidence]:
        return sorted(self.evidence, key=lambda item: (item.order, item.id))

    def active_evidence(self) -> list[Evidence]:
        """Evidence that counts toward scores. Archived rows stay in the file."""
        return [item for item in self.ordered_evidence() if not item.archived]

    def hypothesis_by_id(self, hypothesis_id: str) -> Hypothesis | None:
        for item in self.hypotheses:
            if item.id == hypothesis_id:
                return item
        return None

    def evidence_by_id(self, evidence_id: str) -> Evidence | None:
        for item in self.evidence:
            if item.id == evidence_id:
                return item
        return None

    def add_hypothesis(
        self,
        title: str = "New hypothesis",
        description: str = "",
        notes: str = "",
        hypothesis_id: str | None = None,
    ) -> Hypothesis:
        item = Hypothesis(
            id=hypothesis_id or new_id(),
            title=title.strip() or "New hypothesis",
            description=description,
            notes=notes,
            order=len(self.hypotheses),
        )
        self.hypotheses.append(item)
        _compact(self.hypotheses)
        return item

    def add_evidence(
        self,
        description: str = "New evidence",
        source_type: str = "Hard evidence",
        date: str = "",
        credibility: str = "Medium",
        relevance: str = "Medium",
        notes: str = "",
        archived: bool = False,
        evidence_id: str | None = None,
    ) -> Evidence:
        item = Evidence(
            id=evidence_id or new_id(),
            description=description.strip() or "New evidence",
            source_type=normalize_evidence_type(source_type),
            date=date.strip(),
            credibility=normalize_level(credibility),
            relevance=normalize_level(relevance),
            notes=notes,
            archived=archived,
            order=len(self.evidence),
        )
        self.evidence.append(item)
        _compact(self.evidence)
        return item

    def remove_hypothesis(self, hypothesis_id: str) -> None:
        self.hypotheses = [item for item in self.hypotheses if item.id != hypothesis_id]
        self.cells = {
            key: score for key, score in self.cells.items() if key[1] != hypothesis_id
        }
        _compact(self.hypotheses)

    def remove_evidence(self, evidence_id: str) -> None:
        self.evidence = [item for item in self.evidence if item.id != evidence_id]
        self.cells = {
            key: score for key, score in self.cells.items() if key[0] != evidence_id
        }
        _compact(self.evidence)

    def move_hypothesis(self, hypothesis_id: str, delta: int) -> bool:
        return _move(self.hypotheses, hypothesis_id, delta)

    def move_evidence(self, evidence_id: str, delta: int) -> bool:
        return _move(self.evidence, evidence_id, delta)

    def get_cell(self, evidence_id: str, hypothesis_id: str) -> str:
        return self.cells.get((evidence_id, hypothesis_id), DEFAULT_SCORE)

    def set_cell(self, evidence_id: str, hypothesis_id: str, score: str) -> None:
        if self.evidence_by_id(evidence_id) is None:
            return
        if self.hypothesis_by_id(hypothesis_id) is None:
            return
        normalized = normalize_score(score)
        key = (evidence_id, hypothesis_id)
        if normalized == DEFAULT_SCORE:
            self.cells.pop(key, None)
        else:
            self.cells[key] = normalized


def _unique_ids(items: list) -> None:
    seen: set[str] = set()
    for item in items:
        if item.id in seen:
            item.id = new_id()
        seen.add(item.id)


def _compact(items: list) -> None:
    items.sort(key=lambda item: (item.order, item.id))
    for index, item in enumerate(items):
        item.order = index


def _move(items: list, item_id: str, delta: int) -> bool:
    ordered = sorted(items, key=lambda item: (item.order, item.id))
    index = next((i for i, item in enumerate(ordered) if item.id == item_id), None)
    if index is None:
        return False
    target = index + delta
    if target < 0 or target >= len(ordered):
        return False
    ordered[index], ordered[target] = ordered[target], ordered[index]
    for position, item in enumerate(ordered):
        item.order = position
    items[:] = ordered
    return True
