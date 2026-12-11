"""Markdown report. The arithmetic in the report is the same engine the matrix uses."""

from __future__ import annotations

from pathlib import Path

from ach_analyst import __version__
from ach_analyst.constants import APP_NAME, DISCLAIMER, SCORE_FULL, WEIGHTS, ZERO_NOTE
from ach_analyst.models import Project
from ach_analyst.scoring import (
    diagnosticity,
    evidence_weight,
    format_points,
    score_gap,
    score_project,
    sensitivity,
)
from ach_analyst.textutil import format_stamp, markdown_cell


def render_markdown(project: Project) -> str:
    ranked = score_project(project)
    by_id = {item.hypothesis_id: item for item in ranked}
    hypotheses = project.ordered_hypotheses()
    evidence = project.ordered_evidence()
    lines: list[str] = []
    add = lines.append

    add(f"# {project.title or 'ACH report'}")
    add("")
    add(f"*{APP_NAME} {__version__}. Generated locally. This file was not uploaded.*")
    add("")
    add(f"**Question.** {project.question.strip() or 'No question recorded.'}")
    add("")
    add(f"Created {format_stamp(project.created)}. Last modified {format_stamp(project.modified)}.")
    add("")
    add(f"> {DISCLAIMER}")
    add(">")
    add(f"> {ZERO_NOTE}")
    add("")

    add("## Scoring rules")
    add("")
    add("Raw inconsistency counts each I as 1 and each II as 2. CC, C, N, and NA add nothing.")
    add("")
    add(
        "Weighted inconsistency uses evidence weight = credibility × relevance. "
        f"Low = {WEIGHTS['Low']}, Medium = {WEIGHTS['Medium']}, High = {WEIGHTS['High']}. "
        "I adds 1 × weight. II adds 2 × weight. Archived evidence is listed and is not scored."
    )
    add("")
    add("Hypotheses are ordered by weighted inconsistency, lowest first. Equal weighted scores share a rank.")
    add("")

    if project.analyst_notes.strip():
        add("## Analyst notes")
        add("")
        add(project.analyst_notes.strip())
        add("")

    add("## Hypotheses")
    add("")
    if not hypotheses:
        add("No hypotheses recorded.")
        add("")
    for hypothesis in hypotheses:
        score = by_id.get(hypothesis.id)
        add(f"### {hypothesis.title}")
        add("")
        if hypothesis.description.strip():
            add(hypothesis.description.strip())
            add("")
        if score is not None:
            add(
                f"Rank {score.rank}. Raw {score.raw}. "
                f"Weighted {format_points(score.weighted)}."
            )
            add("")
            if score.contributions:
                add("| Evidence | Cell | Weight | Added |")
                add("| --- | --- | ---: | ---: |")
                for entry in score.contributions:
                    add(
                        f"| {markdown_cell(entry.description)} | {entry.cell} "
                        f"| {format_points(entry.weight)} | {format_points(entry.added)} |"
                    )
                add("")
                add(f"Sum of additions: {format_points(score.weighted)}.")
                add("")
            else:
                add("No active evidence was scored inconsistent with this hypothesis.")
                add("")
        if hypothesis.notes.strip():
            add(f"Notes. {hypothesis.notes.strip()}")
            add("")

    add("## Evidence")
    add("")
    if not evidence:
        add("No evidence recorded.")
        add("")
    else:
        add("| # | Evidence | Type | Date | Credibility | Relevance | Weight | Diagnosticity | Archived |")
        add("| ---: | --- | --- | --- | --- | --- | ---: | ---: | --- |")
        for index, item in enumerate(evidence, start=1):
            add(
                "| {index} | {desc} | {kind} | {date} | {cred} | {rel} | {weight} | {diag} | {arch} |".format(
                    index=index,
                    desc=markdown_cell(item.description),
                    kind=markdown_cell(item.source_type),
                    date=item.date or "—",
                    cred=item.credibility,
                    rel=item.relevance,
                    weight=format_points(evidence_weight(item)),
                    diag=format_points(diagnosticity(project, item)),
                    arch="Yes" if item.archived else "No",
                )
            )
        add("")
        for item in evidence:
            if item.notes.strip():
                add(f"**{item.description.strip()}.** {item.notes.strip()}")
                add("")

    add("## Matrix")
    add("")
    if not hypotheses or not evidence:
        add("The matrix needs at least one hypothesis and one evidence item.")
        add("")
    else:
        header = ["Evidence"] + [markdown_cell(item.title) for item in hypotheses]
        add("| " + " | ".join(header) + " |")
        add("| " + " | ".join(["---"] + ["---"] * len(hypotheses)) + " |")
        for item in evidence:
            prefix = "(archived) " if item.archived else ""
            row = [markdown_cell(prefix + item.description)]
            row.extend(project.get_cell(item.id, hypothesis.id) for hypothesis in hypotheses)
            add("| " + " | ".join(row) + " |")
        raw_row = ["**Raw inconsistency**"]
        weighted_row = ["**Weighted inconsistency**"]
        rank_row = ["**Rank**"]
        for hypothesis in hypotheses:
            score = by_id[hypothesis.id]
            raw_row.append(str(score.raw))
            weighted_row.append(format_points(score.weighted))
            rank_row.append(str(score.rank))
        for row in (raw_row, weighted_row, rank_row):
            add("| " + " | ".join(row) + " |")
        add("")
        add("Cell key: " + ", ".join(f"{code} = {label}" for code, label in SCORE_FULL.items()) + ".")
        add("")
        if ranked:
            gap = score_gap(ranked)
            lead = [item.title for item in ranked if item.rank == ranked[0].rank]
            if len(lead) > 1:
                add("The lead is tied on weighted inconsistency: " + ", ".join(lead) + ".")
            else:
                add(
                    f"Tentative lead: {lead[0]}, "
                    f"{format_points(gap)} weighted points ahead of the next distinct score."
                )
            add("")

    add("## Sensitivity")
    add("")
    add(
        "Each line reruns the scores with that one active item set aside. "
        "High means the lead changes. Medium means another rank changes. "
        "This is a removal test, not a review of every other reading of the evidence."
    )
    add("")
    items = [item for item in sensitivity(project) if item.max_delta > 0 or item.leader_changed]
    if not items:
        add("No active evidence currently moves a score.")
        add("")
    else:
        for item in items[:12]:
            add(f"- **{item.impact_label}.** {item.description.strip()} {item.summary}")
        add("")

    add("## Conclusions")
    add("")
    add(project.conclusions.strip() or "No conclusion recorded.")
    add("")
    add("## Indicators to watch")
    add("")
    add(project.indicators.strip() or "No indicators recorded.")
    add("")
    add("---")
    add("")
    add(DISCLAIMER)
    add("")
    return "\n".join(lines)


def write_markdown(path: Path, project: Project) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(project), encoding="utf-8")
