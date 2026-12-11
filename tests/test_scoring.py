"""Hand-checked inconsistency arithmetic."""

from __future__ import annotations

import unittest
from decimal import Decimal

from ach_analyst.models import Project
from ach_analyst.scoring import (
    diagnosticity,
    evidence_weight,
    format_points,
    score_gap,
    score_project,
    sensitivity,
    sort_evidence,
)


def _project() -> Project:
    project = Project.new_blank()
    project.add_hypothesis("Alpha", hypothesis_id="h-alpha")
    project.add_hypothesis("Beta", hypothesis_id="h-beta")
    # High × High = 1.96. II against Alpha adds 3.92.
    project.add_evidence(
        "Strong against alpha",
        credibility="High",
        relevance="High",
        evidence_id="e-strong",
    )
    # Low × Low = 0.49. I against Beta adds 0.49.
    project.add_evidence(
        "Thin against beta",
        credibility="Low",
        relevance="Low",
        evidence_id="e-thin",
    )
    project.add_evidence(
        "Set aside",
        credibility="High",
        relevance="High",
        archived=True,
        evidence_id="e-archived",
    )
    project.set_cell("e-strong", "h-alpha", "II")
    project.set_cell("e-strong", "h-beta", "C")
    project.set_cell("e-thin", "h-alpha", "CC")
    project.set_cell("e-thin", "h-beta", "I")
    project.set_cell("e-archived", "h-beta", "II")
    project.set_cell("e-strong", "h-alpha", "II")
    return project


class ScoringTests(unittest.TestCase):
    def test_weights_and_ignored_codes(self) -> None:
        project = _project()
        strong = project.evidence_by_id("e-strong")
        thin = project.evidence_by_id("e-thin")
        self.assertEqual(evidence_weight(strong), Decimal("1.96"))
        self.assertEqual(evidence_weight(thin), Decimal("0.49"))
        by_id = {item.hypothesis_id: item for item in score_project(project)}
        # CC, C, and the archived II add nothing. NA is the missing cells.
        self.assertEqual(by_id["h-alpha"].raw, 2)
        self.assertEqual(by_id["h-alpha"].weighted, Decimal("3.92"))
        self.assertEqual(by_id["h-beta"].raw, 1)
        self.assertEqual(by_id["h-beta"].weighted, Decimal("0.49"))
        self.assertEqual(by_id["h-beta"].i_count, 1)
        self.assertEqual(by_id["h-alpha"].ii_count, 1)

    def test_rank_is_lowest_weighted_first(self) -> None:
        ranked = score_project(_project())
        self.assertEqual([item.hypothesis_id for item in ranked], ["h-beta", "h-alpha"])
        self.assertEqual(ranked[0].rank, 1)
        self.assertEqual(ranked[1].rank, 2)
        self.assertEqual(score_gap(ranked), Decimal("3.43"))
        self.assertEqual(format_points(ranked[0].weighted), "0.49")

    def test_raw_and_weighted_can_disagree(self) -> None:
        project = Project.new_blank()
        project.add_hypothesis("Heavy", hypothesis_id="h1")
        project.add_hypothesis("Several thin", hypothesis_id="h2")
        project.add_evidence("One solid contradiction", credibility="High", relevance="High", evidence_id="e1")
        for index in range(3):
            project.add_evidence(
                f"Thin {index}",
                credibility="Low",
                relevance="Low",
                evidence_id=f"t{index}",
            )
            project.set_cell(f"t{index}", "h2", "I")
        project.set_cell("e1", "h1", "II")
        by_id = {item.hypothesis_id: item for item in score_project(project)}
        # Heavy raw 2 is lower than raw 3, but weighted 3.92 is worse than 1.47.
        self.assertEqual(by_id["h1"].raw, 2)
        self.assertEqual(by_id["h2"].raw, 3)
        self.assertEqual(by_id["h1"].weighted, Decimal("3.92"))
        self.assertEqual(by_id["h2"].weighted, Decimal("1.47"))
        self.assertEqual(score_project(project)[0].hypothesis_id, "h2")

    def test_ties_share_a_rank(self) -> None:
        project = Project.new_blank()
        project.add_hypothesis("Same A", hypothesis_id="a")
        project.add_hypothesis("Same B", hypothesis_id="b")
        project.add_evidence("Both inconsistent", credibility="Medium", relevance="Medium", evidence_id="e")
        project.set_cell("e", "a", "I")
        project.set_cell("e", "b", "I")
        ranked = score_project(project)
        self.assertEqual(ranked[0].rank, 1)
        self.assertEqual(ranked[1].rank, 1)
        self.assertEqual(score_gap(ranked), Decimal("0"))

    def test_neutral_and_na_are_not_inconsistency(self) -> None:
        project = Project.new_blank()
        project.add_hypothesis("Only", hypothesis_id="h")
        project.add_evidence("Item", evidence_id="e")
        for code in ("CC", "C", "N", "NA"):
            project.set_cell("e", "h", code)
            scored = score_project(project)[0]
            self.assertEqual(scored.weighted, Decimal("0"), code)
            self.assertEqual(scored.raw, 0, code)

    def test_removing_the_only_hit_on_the_leader_changes_the_lead(self) -> None:
        project = _project()
        # Beta leads only because the thin item is inconsistent with it? 
        # No: Beta's score is 0.49 and Alpha's is 3.92, so Beta leads.
        # Setting aside the strong item drops Alpha to 0, which takes the lead.
        items = {item.evidence_id: item for item in sensitivity(project)}
        self.assertTrue(items["e-strong"].leader_changed)
        self.assertIn("Alpha", items["e-strong"].summary)
        self.assertFalse(items["e-thin"].leader_changed)

    def test_diagnosticity_is_zero_when_every_hypothesis_is_treated_alike(self) -> None:
        project = _project()
        project.set_cell("e-strong", "h-alpha", "C")
        project.set_cell("e-strong", "h-beta", "CC")
        strong = project.evidence_by_id("e-strong")
        self.assertEqual(diagnosticity(project, strong), Decimal("0"))
        project.set_cell("e-strong", "h-alpha", "II")
        project.set_cell("e-strong", "h-beta", "C")
        self.assertGreater(diagnosticity(project, strong), Decimal("0"))

    def test_sort_modes(self) -> None:
        project = _project()
        dated = project.add_evidence("Dated", date="2026-01-02", evidence_id="e-dated")
        older = project.add_evidence("Older", date="2020-05-01", evidence_id="e-older")
        undated = project.add_evidence("Undated", evidence_id="e-undated")
        ordered = sort_evidence(project, project.ordered_evidence(), "date")
        self.assertEqual(ordered[0].id, dated.id)
        self.assertEqual(ordered[1].id, older.id)
        self.assertEqual(ordered[-1].id, undated.id)
        manual = sort_evidence(project, project.ordered_evidence(), "manual")
        self.assertEqual([item.order for item in manual], list(range(len(manual))))

    def test_delete_hypothesis_drops_its_cells(self) -> None:
        project = _project()
        project.remove_hypothesis("h-alpha")
        self.assertIsNone(project.hypothesis_by_id("h-alpha"))
        self.assertNotIn(("e-strong", "h-alpha"), project.cells)
        self.assertEqual(len(score_project(project)), 1)


if __name__ == "__main__":
    unittest.main()
