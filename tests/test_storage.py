"""JSON projects round-trip, and a bad file fails with a readable error."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ach_analyst.examples import build_example
from ach_analyst.models import Project
from ach_analyst.scoring import score_project
from ach_analyst.storage import StorageError, list_project_files, load_project_file, save_project_file


class StorageTests(unittest.TestCase):
    def test_round_trip_keeps_scores(self) -> None:
        original = build_example("claim")
        before = [(item.hypothesis_id, item.weighted, item.raw) for item in score_project(original)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "claim.json"
            save_project_file(path, original)
            loaded, saved_at, warnings = load_project_file(path)
        self.assertEqual(warnings, [])
        self.assertTrue(saved_at)
        self.assertEqual(loaded.example_key, "claim")
        self.assertEqual(loaded.question, original.question)
        after = [(item.hypothesis_id, item.weighted, item.raw) for item in score_project(loaded)]
        self.assertEqual(before, after)
        self.assertTrue(loaded.evidence_by_id("ce-statement").archived)
        self.assertEqual(loaded.get_cell("ce-statement", "ch-total"), "C")

    def test_missing_cell_means_not_assessed(self) -> None:
        project = Project.new_blank()
        project.add_hypothesis("H", hypothesis_id="h")
        project.add_evidence("E", evidence_id="e")
        self.assertEqual(project.get_cell("e", "h"), "NA")
        project.set_cell("e", "h", "N")
        self.assertEqual(project.get_cell("e", "h"), "N")
        project.set_cell("e", "h", "NA")
        self.assertNotIn(("e", "h"), project.cells)

    def test_rejects_a_file_that_is_not_ours(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "notes.json"
            path.write_text(json.dumps({"hello": "world"}), encoding="utf-8")
            with self.assertRaises(StorageError):
                load_project_file(path)
            summaries, warnings = list_project_files(Path(folder))
        self.assertEqual(summaries, [])
        self.assertTrue(warnings)

    def test_future_version_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "newer.json"
            path.write_text(
                json.dumps({"format": "ach-analyst-project", "version": 99, "project": {}}),
                encoding="utf-8",
            )
            with self.assertRaises(StorageError) as caught:
                load_project_file(path)
        self.assertIn("newer", str(caught.exception).lower())


if __name__ == "__main__":
    unittest.main()
