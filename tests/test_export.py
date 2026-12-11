"""Reports contain the question, the matrix, and the same scores as the app."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ach_analyst.constants import DISCLAIMER
from ach_analyst.examples import build_example
from ach_analyst.export_md import render_markdown
from ach_analyst.export_pdf import write_pdf
from ach_analyst.scoring import format_points, score_project


class ExportTests(unittest.TestCase):
    def test_markdown_matches_the_engine(self) -> None:
        project = build_example("summit")
        text = render_markdown(project)
        self.assertIn(project.question, text)
        self.assertIn(DISCLAIMER, text)
        lead = score_project(project)[0]
        self.assertIn(lead.title, text)
        self.assertIn(format_points(lead.weighted), text)
        self.assertIn("| Evidence |", text)
        self.assertIn("II", text)
        self.assertIn("Indicators to watch", text)

    def test_pdf_is_a_pdf(self) -> None:
        project = build_example("claim")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.pdf"
            write_pdf(path, project)
            data = path.read_bytes()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 1000)


if __name__ == "__main__":
    unittest.main()
