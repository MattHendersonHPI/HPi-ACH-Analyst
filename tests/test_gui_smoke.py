"""Build the window offscreen, score a cell from the keyboard, and export.

This does not replace a look at the window on a real desktop. It does catch
a crash in construction, a matrix that ignores scores, and a save that
cannot be opened again.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

from ach_analyst.examples import EMBARRASSMENT, ILLNESS  # noqa: E402
from ach_analyst.gui.app import MainWindow  # noqa: E402
from ach_analyst.scoring import score_project  # noqa: E402
from ach_analyst.settings import Settings  # noqa: E402
from ach_analyst.storage import load_project_file  # noqa: E402


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        root = Path(self._temp.name)
        settings = Settings(root / "settings.json")
        settings.project_folder = str(root / "projects")
        settings.theme = "dark"
        self.window = MainWindow(settings)
        self.window.show()
        self._app.processEvents()

    def tearDown(self) -> None:
        self.window.session.dirty = False
        self.window.close()
        self._app.processEvents()
        self._temp.cleanup()

    def test_example_matrix_keyboard_and_save(self) -> None:
        self.window.load_example("summit")
        self._app.processEvents()
        self.assertEqual(self.window.stack.currentIndex(), 3)
        project = self.window.session.project
        self.assertEqual(project.get_cell("se-statement", ILLNESS), "CC")
        table = self.window.matrix_page.table
        self.assertGreater(table.rowCount(), 1)
        self.assertGreater(table.columnCount(), 2)

        # Column 1 is the first hypothesis. Row 0 is the first evidence item
        # in entry order, which is the official statement.
        table.setCurrentCell(0, 1)
        before = table.item(0, 1).data(Qt.ItemDataRole.UserRole)
        self.assertEqual(before, "CC")
        QTest.keyClick(table, Qt.Key.Key_5)
        self._app.processEvents()
        self.assertEqual(project.get_cell("se-statement", ILLNESS), "II")
        ranked = {item.hypothesis_id: item for item in score_project(project)}
        # The original II-free illness column gained a strongly inconsistent cell.
        self.assertGreater(ranked[ILLNESS].weighted, ranked[EMBARRASSMENT].weighted)

        shot_dir = Path(tempfile.gettempdir()) / "ach-analyst-smoke"
        shot_dir.mkdir(parents=True, exist_ok=True)
        shot = shot_dir / "matrix.png"
        self.window.resize(1360, 860)
        self._app.processEvents()
        self._assert_rank_chips_wrap()
        self.window.grab().save(str(shot))
        self.assertTrue(shot.exists())
        self.assertGreater(shot.stat().st_size, 1000)

        self.window.show_page(4, force=True)
        self._app.processEvents()
        summary = shot_dir / "summary.png"
        self.window.grab().save(str(summary))
        self.assertGreater(summary.stat().st_size, 1000)

        self.window.show_page(1, force=True)
        self._app.processEvents()
        self.window.grab().save(str(shot_dir / "hypotheses.png"))

        self.window.set_theme("light")
        self.window.show_page(3, force=True)
        self._app.processEvents()
        light = shot_dir / "matrix-light.png"
        self.window.grab().save(str(light))

        path = Path(self.window.settings.project_folder) / "summit.json"
        self.assertTrue(self.window._write(path))
        loaded, _saved, warnings = load_project_file(path)
        self.assertEqual(warnings, [])
        self.assertEqual(loaded.get_cell("se-statement", ILLNESS), "II")
        self.assertFalse(self.window.session.dirty)

    def test_add_hypothesis_and_evidence_through_the_pages(self) -> None:
        self.window.new_project()
        self.window.show_page(1, force=True)
        self.window.hypotheses_page._on_add()
        self.window.hypotheses_page.title_edit.setText("Left on purpose")
        self.window.hypotheses_page._on_title("Left on purpose")
        self.window.show_page(2, force=True)
        self.window.evidence_page._on_add()
        self.window.evidence_page.description_edit.setPlainText("A note in the file")
        self.window.evidence_page._on_description()
        self.window.show_page(3, force=True)
        self._app.processEvents()
        self.assertEqual(self.window.matrix_page.table.rowCount(), 1)
        self.assertEqual(self.window.matrix_page.table.columnCount(), 2)
        self.assertEqual(self.window.session.project.hypotheses[0].title, "Left on purpose")

    def _assert_rank_chips_wrap(self) -> None:
        row = self.window.matrix_page.rank_row
        chips = [
            child
            for child in row.findChildren(QLabel)
            if child.objectName().startswith("rankChip")
        ]
        self.assertEqual(len(chips), 5)
        positions = set()
        for chip in chips:
            self.assertGreaterEqual(chip.height(), 28)
            self.assertGreaterEqual(chip.width(), 80)
            self.assertLessEqual(chip.width(), 460)
            geo = chip.geometry()
            self.assertGreaterEqual(geo.x(), 0)
            self.assertLessEqual(geo.right(), row.width())
            self.assertLessEqual(geo.bottom(), row.height())
            positions.add((geo.x(), geo.y()))
        self.assertEqual(len(positions), 5)
        # Two lines at most. A stretched single row, or a vertical stack, fails this.
        self.assertLessEqual(row.height(), chips[0].height() * 2 + 24)


if __name__ == "__main__":
    unittest.main()
