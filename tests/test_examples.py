"""The practice matrices keep the teaching story the code comments describe."""

from __future__ import annotations

import unittest
from decimal import Decimal

from ach_analyst.examples import (
    CLAIM_HISTORY,
    DOMESTIC,
    EMBARRASSMENT,
    EXAGGERATED,
    FABRICATED,
    ILLNESS,
    PREEXISTING,
    SECURITY,
    SIGNAL,
    SUMMIT_QUIET,
    TOTAL,
    build_example,
    example_catalog,
)
from ach_analyst.scoring import score_project, sensitivity
from ach_analyst.tutorial import tutorial_steps


class ExampleTests(unittest.TestCase):
    def test_catalog_and_tutorial_length(self) -> None:
        self.assertEqual([item[0] for item in example_catalog()], ["summit", "claim"])
        self.assertEqual(len(tutorial_steps()), 8)
        self.assertEqual([step.number for step in tutorial_steps()], list(range(1, 9)))

    def test_summit_scores(self) -> None:
        project = build_example("summit")
        by_id = {item.hypothesis_id: item for item in score_project(project)}
        self.assertEqual(by_id[EMBARRASSMENT].weighted, Decimal("2.10"))
        self.assertEqual(by_id[DOMESTIC].weighted, Decimal("2.80"))
        self.assertEqual(by_id[SIGNAL].weighted, Decimal("7.28"))
        self.assertEqual(by_id[ILLNESS].weighted, Decimal("10.64"))
        self.assertEqual(by_id[SECURITY].weighted, Decimal("11.20"))
        # Same raw score, different weighted score: the point of showing both.
        self.assertEqual(by_id[EMBARRASSMENT].raw, 2)
        self.assertEqual(by_id[DOMESTIC].raw, 2)
        ranked = score_project(project)
        self.assertEqual(ranked[0].hypothesis_id, EMBARRASSMENT)
        self.assertEqual(ranked[1].hypothesis_id, DOMESTIC)
        self.assertEqual(ranked[0].rank, 1)
        self.assertEqual(ranked[1].rank, 2)

    def test_summit_sensitivity_hinges_on_the_quiet_capital(self) -> None:
        project = build_example("summit")
        found = next(item for item in sensitivity(project) if item.evidence_id == SUMMIT_QUIET)
        self.assertTrue(found.leader_changed)
        self.assertEqual(found.impact_label, "High")
        self.assertIn("Domestic crisis", found.summary)

    def test_claim_scores_and_archived_assumption(self) -> None:
        project = build_example("claim")
        by_id = {item.hypothesis_id: item for item in score_project(project)}
        self.assertEqual(by_id[EXAGGERATED].weighted, Decimal("0"))
        self.assertEqual(by_id[PREEXISTING].weighted, Decimal("1.96"))
        self.assertEqual(by_id[FABRICATED].weighted, Decimal("3.92"))
        self.assertEqual(by_id[TOTAL].weighted, Decimal("10.24"))
        ranked = score_project(project)
        self.assertEqual(ranked[0].hypothesis_id, EXAGGERATED)
        self.assertEqual(ranked[0].rank, 1)
        # The archived "groceries mean no injury" assumption would have hit exaggeration.
        self.assertTrue(project.evidence_by_id("ce-bad-assumption").archived)
        self.assertEqual(by_id[EXAGGERATED].raw, 0)

    def test_claim_history_is_what_separates_the_top_two(self) -> None:
        project = build_example("claim")
        found = next(item for item in sensitivity(project) if item.evidence_id == CLAIM_HISTORY)
        self.assertTrue(found.leader_changed)
        self.assertIn("tie", found.summary)

    def test_examples_are_fresh_copies(self) -> None:
        first = build_example("summit")
        first.set_cell("se-statement", ILLNESS, "II")
        second = build_example("summit")
        self.assertEqual(second.get_cell("se-statement", ILLNESS), "CC")


if __name__ == "__main__":
    unittest.main()
