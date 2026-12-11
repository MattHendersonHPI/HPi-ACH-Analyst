"""Inconsistency scores, ranking, diagnosticity, and the sensitivity check.

Both scores are rough guides. They count evidence against a hypothesis.
They do not measure how much evidence supports it, and they are not
probabilities.

Raw inconsistency
    I adds 1. II adds 2. CC, C, N, and NA add nothing.
    Archived evidence is ignored.

Weighted inconsistency
    Evidence weight = credibility weight × relevance weight.
    Low = 0.7, Medium = 1.0, High = 1.4.
    I adds 1 × weight. II adds 2 × weight.

Ranking
    Lowest weighted inconsistency is tentatively the most likely.
    Equal weighted scores share a rank. Raw score breaks a display tie
    only when the weighted scores differ; equal weighted scores stay tied
    even if the raw counts differ. The order among ties follows raw score,
    then title, so the list is stable, and the shared rank is what matters.

Diagnosticity
    For one evidence item, collect inconsistency points on every hypothesis
    that is not NA. If fewer than two hypotheses are assessed, or they all
    received the same points, diagnosticity is 0. Otherwise it is the
    average absolute deviation from the mean, multiplied by the evidence
    weight. High diagnosticity means the item separates hypotheses.
    It is a sort key, not a third score on the hypothesis.

Sensitivity
    Score the project again with each active item set aside (removed, or
    treated as neutral — the arithmetic is the same). Report items that
    change the lead or the rank order. This is a one-at-a-time removal
    test. It does not try every alternative reading of the evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from ach_analyst.constants import INCONSISTENCY_POINTS, WEIGHTS, normalize_level, normalize_score
from ach_analyst.models import Evidence, Project

TWOPLACES = Decimal("0.01")


def weight_of(level: str) -> Decimal:
    return Decimal(WEIGHTS[normalize_level(level)])


def evidence_weight(evidence: Evidence) -> Decimal:
    return weight_of(evidence.credibility) * weight_of(evidence.relevance)


def inconsistency_points(score: str) -> int:
    return INCONSISTENCY_POINTS.get(normalize_score(score), 0)


def format_points(value: Decimal) -> str:
    """Two decimal places, matching the hand calculation of the weights."""
    quantized = value.quantize(TWOPLACES)
    return format(quantized, "f")


@dataclass
class Contribution:
    evidence_id: str
    description: str
    cell: str
    points: int
    weight: Decimal
    added: Decimal


@dataclass
class HypothesisScore:
    hypothesis_id: str
    title: str
    raw: int
    weighted: Decimal
    i_count: int
    ii_count: int
    rank: int = 0
    contributions: list[Contribution] = field(default_factory=list)


@dataclass
class SensitivityItem:
    evidence_id: str
    description: str
    leader_changed: bool
    rank_changes: int
    gap_before: Decimal
    gap_after: Decimal
    max_delta: Decimal
    summary: str

    @property
    def impact_label(self) -> str:
        if self.leader_changed:
            return "High"
        if self.rank_changes:
            return "Medium"
        if self.max_delta > 0:
            return "Low"
        return "None"


def score_project(
    project: Project,
    evidence: list[Evidence] | None = None,
) -> list[HypothesisScore]:
    """Ranked hypothesis scores. Archived items never count.

    Pass ``evidence`` to score a subset, which is how the sensitivity check
    sets one item aside without copying the whole project.
    """
    if evidence is None:
        pool = project.active_evidence()
    else:
        pool = [item for item in evidence if not item.archived]
    scored: list[HypothesisScore] = []
    for hypothesis in project.ordered_hypotheses():
        raw = 0
        weighted = Decimal("0")
        i_count = 0
        ii_count = 0
        contributions: list[Contribution] = []
        for item in pool:
            cell = project.get_cell(item.id, hypothesis.id)
            points = inconsistency_points(cell)
            if points == 0:
                continue
            weight = evidence_weight(item)
            added = Decimal(points) * weight
            raw += points
            weighted += added
            if cell == "I":
                i_count += 1
            elif cell == "II":
                ii_count += 1
            contributions.append(
                Contribution(
                    evidence_id=item.id,
                    description=item.description,
                    cell=cell,
                    points=points,
                    weight=weight,
                    added=added,
                )
            )
        contributions.sort(key=lambda entry: (-entry.added, entry.description.lower()))
        scored.append(
            HypothesisScore(
                hypothesis_id=hypothesis.id,
                title=hypothesis.title,
                raw=raw,
                weighted=weighted,
                i_count=i_count,
                ii_count=ii_count,
                contributions=contributions,
            )
        )
    return _assign_ranks(scored)


def _assign_ranks(scored: list[HypothesisScore]) -> list[HypothesisScore]:
    ordered = sorted(
        scored,
        key=lambda item: (item.weighted, item.raw, item.title.lower(), item.hypothesis_id),
    )
    rank = 0
    previous: Decimal | None = None
    for index, item in enumerate(ordered):
        if previous is None or item.weighted != previous:
            rank = index + 1
            previous = item.weighted
        item.rank = rank
    return ordered


def leader_ids(ranked: list[HypothesisScore]) -> tuple[str, ...]:
    """Hypothesis ids tied for the lowest weighted score, in tentative order."""
    if not ranked:
        return tuple()
    best = ranked[0].weighted
    return tuple(item.hypothesis_id for item in ranked if item.weighted == best)


def score_gap(ranked: list[HypothesisScore]) -> Decimal:
    """Weighted points between the lead and the next distinct score.

    Zero when the project is empty or the lead is tied.
    """
    if len(ranked) < 2:
        return Decimal("0")
    best = ranked[0].weighted
    for item in ranked[1:]:
        if item.weighted != best:
            return item.weighted - best
    return Decimal("0")


def diagnosticity(project: Project, evidence: Evidence) -> Decimal:
    points: list[int] = []
    for hypothesis in project.ordered_hypotheses():
        cell = project.get_cell(evidence.id, hypothesis.id)
        if cell == "NA":
            continue
        points.append(inconsistency_points(cell))
    if len(points) < 2 or max(points) == min(points):
        return Decimal("0")
    count = Decimal(len(points))
    mean = Decimal(sum(points)) / count
    deviation = sum(abs(Decimal(value) - mean) for value in points) / count
    return deviation * evidence_weight(evidence)


def sort_evidence(project: Project, items: list[Evidence], mode: str) -> list[Evidence]:
    pool = list(items)
    if mode == "diagnosticity":
        return sorted(pool, key=lambda item: (-diagnosticity(project, item), item.order, item.id))
    if mode == "credibility":
        return sorted(pool, key=lambda item: (_level_rank(item.credibility), item.order, item.id))
    if mode == "relevance":
        return sorted(pool, key=lambda item: (_level_rank(item.relevance), item.order, item.id))
    if mode == "date":
        dated = [item for item in pool if item.date]
        undated = [item for item in pool if not item.date]
        dated.sort(key=lambda item: (item.date, item.order, item.id), reverse=True)
        undated.sort(key=lambda item: (item.order, item.id))
        return dated + undated
    return sorted(pool, key=lambda item: (item.order, item.id))


def _level_rank(level: str) -> int:
    return {"High": 0, "Medium": 1, "Low": 2}.get(normalize_level(level), 9)


def sensitivity(project: Project) -> list[SensitivityItem]:
    """How the ranking moves if each active item is set aside, most consequential first."""
    baseline = score_project(project)
    if not baseline:
        return []
    base_leaders = leader_ids(baseline)
    base_gap = score_gap(baseline)
    base_rank = {item.hypothesis_id: item.rank for item in baseline}
    base_weighted = {item.hypothesis_id: item.weighted for item in baseline}
    titles = {item.hypothesis_id: item.title for item in baseline}
    results: list[SensitivityItem] = []
    for evidence in project.active_evidence():
        remaining = [item for item in project.active_evidence() if item.id != evidence.id]
        revised = score_project(project, remaining)
        new_leaders = leader_ids(revised)
        new_rank = {item.hypothesis_id: item.rank for item in revised}
        moved = sum(1 for hypothesis_id, rank in base_rank.items() if new_rank.get(hypothesis_id) != rank)
        deltas = [
            base_weighted[item.hypothesis_id] - item.weighted
            for item in revised
            if item.hypothesis_id in base_weighted
        ]
        max_delta = max(deltas) if deltas else Decimal("0")
        if max_delta < 0:
            max_delta = Decimal("0")
        gap_after = score_gap(revised)
        # Membership of the lead, not the order inside a tie.
        changed = set(new_leaders) != set(base_leaders)
        results.append(
            SensitivityItem(
                evidence_id=evidence.id,
                description=evidence.description,
                leader_changed=changed,
                rank_changes=moved,
                gap_before=base_gap,
                gap_after=gap_after,
                max_delta=max_delta,
                summary=_sensitivity_summary(
                    evidence.description,
                    changed,
                    moved,
                    base_leaders,
                    new_leaders,
                    titles,
                    max_delta,
                ),
            )
        )
    results.sort(
        key=lambda item: (
            not item.leader_changed,
            -item.rank_changes,
            -item.max_delta,
            item.description.lower(),
        )
    )
    return results


def _sensitivity_summary(
    description: str,
    leader_changed: bool,
    rank_changes: int,
    before: tuple[str, ...],
    after: tuple[str, ...],
    titles: dict[str, str],
    max_delta: Decimal,
) -> str:
    del description  # The row already shows the description; the sentence states the effect.
    if leader_changed:
        return (
            f"Setting this aside changes the lead from {_name_list(before, titles)} "
            f"to {_name_list(after, titles)}."
        )
    if rank_changes:
        noun = "hypothesis moves" if rank_changes == 1 else "hypotheses move"
        return (
            f"Setting this aside does not change the lead. "
            f"{rank_changes} {noun} elsewhere in the order."
        )
    if max_delta > 0:
        return (
            "Setting this aside does not change the order. "
            f"The largest score drop is {format_points(max_delta)}."
        )
    return "Setting this aside does not change any score. It is not carrying the ranking."


def _name_list(hypothesis_ids: tuple[str, ...], titles: dict[str, str]) -> str:
    names = [titles.get(hypothesis_id, "a hypothesis") for hypothesis_id in hypothesis_ids]
    if not names:
        return "none"
    if len(names) == 1:
        return f"“{names[0]}”"
    if len(names) == 2:
        return f"a tie between “{names[0]}” and “{names[1]}”"
    quoted = ", ".join(f"“{name}”" for name in names[:-1])
    return f"a tie among {quoted}, and “{names[-1]}”"
