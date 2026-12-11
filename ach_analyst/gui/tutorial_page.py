"""The eight steps, with a jump into the part of the program each step uses."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ach_analyst.gui.widgets import add_heading, banner, page_margins
from ach_analyst.tutorial import tutorial_steps


class TutorialPage(QWidget):
    def __init__(self, session, host):
        super().__init__()
        self.session = session
        self.host = host
        self.steps = tutorial_steps()
        self.index = 0
        outer = QVBoxLayout(self)
        page_margins(outer)
        add_heading(
            outer,
            "Tutorial",
            "Eight steps of Analysis of Competing Hypotheses. The wording is for this program. The order is Heuer's.",
        )

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        self.step_list = QListWidget()
        self.step_list.setMinimumWidth(240)
        for step in self.steps:
            self.step_list.addItem(QListWidgetItem(f"{step.number}.  {step.title}"))
        self.step_list.currentRowChanged.connect(self._on_row)
        splitter.addWidget(self.step_list)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 0, 0, 0)
        self.heading = QLabel()
        self.heading.setObjectName("pageTitle")
        self.heading.setWordWrap(True)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.body.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        body_scroll = QScrollArea()
        body_scroll.setWidgetResizable(True)
        body_scroll.setFrameShape(QFrame.Shape.NoFrame)
        body_host = QWidget()
        body_layout = QVBoxLayout(body_host)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.addWidget(self.body)
        body_layout.addStretch(1)
        body_scroll.setWidget(body_host)
        self.try_this = banner("")
        buttons = QHBoxLayout()
        self.back = QPushButton("Back")
        self.next = QPushButton("Next")
        self.jump = QPushButton("Open the page")
        self.jump.setObjectName("primary")
        self.back.clicked.connect(self._back)
        self.next.clicked.connect(self._next)
        self.jump.clicked.connect(self._jump)
        buttons.addWidget(self.back)
        buttons.addWidget(self.next)
        buttons.addStretch(1)
        buttons.addWidget(self.jump)
        right_layout.addWidget(self.heading)
        right_layout.addWidget(body_scroll, 1)
        right_layout.addWidget(self.try_this)
        right_layout.addLayout(buttons)
        right_layout.addStretch(1)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([260, 820])
        outer.addWidget(splitter, 1)

        practice = QHBoxLayout()
        practice_label = QLabel("Practice files")
        practice_label.setObjectName("hint")
        summit = QPushButton("Load summit example")
        claim = QPushButton("Load injury-claim example")
        blank = QPushButton("New blank project")
        summit.clicked.connect(lambda: self.host.load_example("summit"))
        claim.clicked.connect(lambda: self.host.load_example("claim"))
        blank.clicked.connect(self.host.new_project)
        practice.addWidget(practice_label)
        practice.addWidget(summit)
        practice.addWidget(claim)
        practice.addWidget(blank)
        practice.addStretch(1)
        outer.addLayout(practice)
        self._show_step()

    def on_show(self) -> None:
        self._show_step()

    def _on_row(self, row: int) -> None:
        if row < 0 or row == self.index:
            return
        self.index = row
        self._show_step()

    def _show_step(self) -> None:
        step = self.steps[self.index]
        self.step_list.blockSignals(True)
        self.step_list.setCurrentRow(self.index)
        self.step_list.blockSignals(False)
        self.heading.setText(f"Step {step.number}. {step.title}")
        self.body.setText(step.body)
        self.try_this.setText(step.try_this)
        self.jump.setText(step.page_label)
        self.jump.setVisible(step.page_index is not None)
        self.back.setEnabled(self.index > 0)
        self.next.setEnabled(self.index < len(self.steps) - 1)

    def _back(self) -> None:
        if self.index > 0:
            self.index -= 1
            self._show_step()

    def _next(self) -> None:
        if self.index < len(self.steps) - 1:
            self.index += 1
            self._show_step()

    def _jump(self) -> None:
        step = self.steps[self.index]
        if step.page_index is not None:
            self.host.show_page(step.page_index)
