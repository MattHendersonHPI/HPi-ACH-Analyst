"""Confirmations and the short help texts."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QTextEdit, QVBoxLayout

from ach_analyst import __version__
from ach_analyst.constants import APP_NAME, DISCLAIMER, ZERO_NOTE


def ask_yes_no(parent, title: str, text: str) -> bool:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    box.setDefaultButton(QMessageBox.StandardButton.No)
    return box.exec() == QMessageBox.StandardButton.Yes


def ask_save_discard_cancel(parent, project_title: str) -> str:
    """Return 'save', 'discard', or 'cancel'."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle("Unsaved changes")
    box.setText(f"Save changes to “{project_title or 'Untitled project'}” before continuing?")
    box.setInformativeText("If you don't save, those changes will be lost.")
    save = box.addButton("Save", QMessageBox.ButtonRole.AcceptRole)
    discard = box.addButton("Don't save", QMessageBox.ButtonRole.DestructiveRole)
    cancel = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(save)
    box.exec()
    clicked = box.clickedButton()
    if clicked is save:
        return "save"
    if clicked is discard:
        return "discard"
    return "cancel"


def show_error(parent, title: str, text: str) -> None:
    QMessageBox.critical(parent, title, text)


def show_info(parent, title: str, text: str) -> None:
    QMessageBox.information(parent, title, text)


def show_text_dialog(parent, title: str, text: str) -> None:
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    dialog.resize(640, 520)
    layout = QVBoxLayout(dialog)
    editor = QTextEdit()
    editor.setReadOnly(True)
    editor.setPlainText(text)
    layout.addWidget(editor)
    row = QHBoxLayout()
    row.addStretch(1)
    close = QPushButton("Close")
    close.setObjectName("primary")
    close.clicked.connect(dialog.accept)
    row.addWidget(close)
    layout.addLayout(row)
    dialog.exec()


SCORING_HELP = f"""\
Both scores are rough guides. They count evidence against a hypothesis.
They are not probabilities, and a high consistency count is not a score.

{DISCLAIMER}

{ZERO_NOTE}

Raw inconsistency
  I adds 1.
  II adds 2.
  CC, C, N, and NA add nothing.
  Archived evidence is ignored.

Weighted inconsistency
  Evidence weight = credibility × relevance.
  Low = 0.7, Medium = 1.0, High = 1.4.
  I adds 1 × weight.
  II adds 2 × weight.
  Example: High credibility and High relevance weigh 1.4 × 1.4 = 1.96.
  A II on that item adds 3.92.

Ranking
  Lowest weighted inconsistency is tentatively the most likely.
  Equal weighted scores share a rank.

Diagnosticity
  A sort key for evidence, not a score on the hypothesis.
  NA cells are ignored. If fewer than two hypotheses are assessed, or they
  all received the same inconsistency points, diagnosticity is 0.
  Otherwise it is the average absolute deviation of those points, multiplied
  by the evidence weight. Higher means the item separates hypotheses more.

Sensitivity
  The summary reruns the scores with each active item set aside, one at a time.
  High: the lead changes.
  Medium: some other rank changes.
  Low: a score moves and the order does not.
  This is a removal test. It does not try every other reading of the evidence.
"""


SHORTCUT_HELP = """\
Projects
  Ctrl+N          New project
  Ctrl+O          Open project
  Ctrl+S          Save
  Ctrl+Shift+S    Save as
  Ctrl+1 … Ctrl+6 Switch section (Projects through Tutorial)
  F1              Tutorial

Hypotheses and evidence lists
  Delete          Delete the selected row (asks first)
  Ctrl+Up         Move the selected row up
  Ctrl+Down       Move the selected row down

Matrix
  Click           Cycle forward: CC, C, N, I, II, NA
  Shift+click     Cycle backward
  Right-click     Choose a score
  1               CC, strongly consistent
  2               C, consistent
  3               N, neutral / not applicable
  4               I, inconsistent
  5               II, strongly inconsistent
  0 or Backspace  NA, not assessed
  C / Shift+C     C or CC
  I / Shift+I     I or II
  N               N
  A               NA
  Space           Cycle forward
  Shift+Space     Cycle backward
  Arrow keys      Move between cells
  A number or letter score moves down the column so you can score the next row.
"""


ABOUT_TEXT = f"""\
{APP_NAME} {__version__}

A local tool for Analysis of Competing Hypotheses, for private investigators
and analysts who need to keep the work on their own machine.

The method is Richards J. Heuer Jr.'s, from Psychology of Intelligence Analysis.
This program is an independent implementation. It is not affiliated with the
author, the CIA, or PARC, and it does not reproduce the old PARC interface.

{DISCLAIMER}

Projects are JSON files on this computer. {APP_NAME} does not send them
anywhere and does not include telemetry.
"""


def show_scoring_help(parent) -> None:
    show_text_dialog(parent, "How scoring works", SCORING_HELP)


def show_shortcut_help(parent) -> None:
    show_text_dialog(parent, "Keyboard shortcuts", SHORTCUT_HELP)


def show_about(parent) -> None:
    box = QMessageBox(parent)
    box.setWindowTitle(f"About {APP_NAME}")
    box.setText(ABOUT_TEXT)
    box.setIcon(QMessageBox.Icon.Information)
    label = box.findChild(QLabel, "qt_msgbox_label")
    if label is not None:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    box.exec()
