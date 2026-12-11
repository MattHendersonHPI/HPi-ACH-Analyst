"""Ranked hypotheses, the cell-by-cell arithmetic, sensitivity, and the write-up."""

from __future__ import annotations

from decimal import Decimal

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ach_analyst.constants import DISCLAIMER, ZERO_NOTE
from ach_analyst.gui.widgets import add_heading, banner, clear_layout, page_margins
from ach_analyst.scoring import format_points, score_gap, score_project, sensitivity
from ach_analyst.textutil import short_text


class RankTable(QTableWidget):
    """The layout must be told the fitted height. QTableWidget's own size hint
    stays near a couple of rows, and the next section is then placed on top
    of the last rank.
    """

    def __init__(self):
        super().__init__(0, 4)
        self._fitted = 0

    def set_fitted_height(self, height: int) -> None:
        self._fitted = height
        self.setFixedHeight(height)
        self.updateGeometry()

    def sizeHint(self):
        hint = super().sizeHint()
        if self._fitted:
            hint.setHeight(self._fitted)
        return hint

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        if self._fitted:
            hint.setHeight(self._fitted)
        return hint


class SummaryPage(QWidget):
    def __init__(self, session, host):
        super().__init__()
        self.session = session
        self.host = host
        self._scores = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        page_margins(layout)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        add_heading(
            layout,
            "Summary",
            "Lowest weighted inconsistency is the tentative lead. Read the cells that produced it before you brief it.",
        )
        layout.addWidget(banner(f"{DISCLAIMER}  {ZERO_NOTE}"))
        self.margin_label = banner("")
        layout.addWidget(self.margin_label)

        self.rank_table = RankTable()
        self.rank_table.setHorizontalHeaderLabels(["Rank", "Hypothesis", "Raw", "Weighted"])
        self.rank_table.verticalHeader().setVisible(False)
        self.rank_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.rank_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.rank_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.rank_table.verticalHeader().setDefaultSectionSize(32)
        self.rank_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rank_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rank_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.rank_table.horizontalHeader().setHighlightSections(False)
        self.rank_table.itemSelectionChanged.connect(self._show_detail)
        layout.addWidget(self.rank_table)

        detail_caption = QLabel("Where the weighted points came from")
        detail_caption.setObjectName("hint")
        layout.addWidget(detail_caption)
        self.detail = QLabel("Select a hypothesis.")
        self.detail.setWordWrap(True)
        self.detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.detail.setObjectName("detailBox")
        layout.addWidget(self.detail)

        sensitivity_caption = QLabel("If one item is set aside")
        sensitivity_caption.setObjectName("hint")
        layout.addWidget(sensitivity_caption)
        self.sensitivity_note = QLabel(
            "High means the lead changes. Medium means another rank changes. "
            "This reruns the scores with that single item removed. It does not test every other reading."
        )
        self.sensitivity_note.setWordWrap(True)
        self.sensitivity_note.setObjectName("hint")
        layout.addWidget(self.sensitivity_note)
        self.sensitivity_host = QWidget()
        self.sensitivity_layout = QVBoxLayout(self.sensitivity_host)
        self.sensitivity_layout.setContentsMargins(0, 0, 0, 0)
        self.sensitivity_layout.setSpacing(4)
        layout.addWidget(self.sensitivity_host)

        layout.addWidget(QLabel("Conclusions"))
        self.conclusions = QTextEdit()
        self.conclusions.setPlaceholderText(
            "Relative standing of the hypotheses, in your own words, including the ones you do not favor."
        )
        self.conclusions.setMinimumHeight(110)
        self.conclusions.setMaximumHeight(180)
        layout.addWidget(self.conclusions)

        layout.addWidget(QLabel("Indicators to watch"))
        self.indicators = QTextEdit()
        self.indicators.setPlaceholderText(
            "What you would expect to see if the lead is right, and what would raise a runner-up instead."
        )
        self.indicators.setMinimumHeight(90)
        self.indicators.setMaximumHeight(150)
        layout.addWidget(self.indicators)

        buttons = QHBoxLayout()
        markdown = QPushButton("Export Markdown")
        pdf = QPushButton("Export PDF")
        markdown.setObjectName("primary")
        pdf.setObjectName("primary")
        markdown.clicked.connect(self.host.export_markdown)
        pdf.clicked.connect(self.host.export_pdf)
        buttons.addWidget(markdown)
        buttons.addWidget(pdf)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        layout.addStretch(1)

        self.conclusions.textChanged.connect(self._on_conclusions)
        self.indicators.textChanged.connect(self._on_indicators)

    def on_show(self) -> None:
        self._load_text()
        self._load_scores()
        self._load_sensitivity()

    def _load_text(self) -> None:
        project = self.session.project
        for widget, value in (
            (self.conclusions, project.conclusions),
            (self.indicators, project.indicators),
        ):
            widget.blockSignals(True)
            widget.setPlainText(value)
            widget.blockSignals(False)

    def _load_scores(self) -> None:
        self._scores = score_project(self.session.project)
        table = self.rank_table
        table.blockSignals(True)
        table.setRowCount(len(self._scores))
        for row, score in enumerate(self._scores):
            values = [
                str(score.rank),
                score.title,
                str(score.raw),
                format_points(score.weighted),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                if column != 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                table.setItem(row, column, item)
        table.blockSignals(False)
        self._fit_rank_table()
        if self._scores:
            table.selectRow(0)
            leaders = [item for item in self._scores if item.rank == self._scores[0].rank]
            if len(leaders) > 1:
                names = ", ".join(item.title for item in leaders)
                self.margin_label.setText(f"The lead is tied: {names}.")
            else:
                gap = score_gap(self._scores)
                tone = "Thin lead." if gap < Decimal("1.00") else "Lead."
                self.margin_label.setText(
                    f"{tone} {self._scores[0].title} is ahead by {format_points(gap)} weighted points."
                )
        else:
            self.margin_label.setText("Add hypotheses and evidence before the scores mean anything.")
            self.detail.setText("No hypotheses to break down yet.")
        self._show_detail()

    def _fit_rank_table(self) -> None:
        """Show every rank. The page scrolls; the table itself does not."""
        table = self.rank_table
        header_h = table.horizontalHeader().sizeHint().height()
        if header_h < 24:
            header_h = 30
        row_h = table.verticalHeader().defaultSectionSize()
        if table.rowCount():
            row_h = max(row_h, table.rowHeight(0))
        body = row_h * table.rowCount()
        table.set_fitted_height(header_h + body + table.frameWidth() * 2 + 4)
        parent = table.parentWidget()
        layout = parent.layout() if parent is not None else None
        if layout is not None:
            layout.invalidate()
            layout.activate()

    def _show_detail(self) -> None:
        row = self.rank_table.currentRow()
        if row < 0 or row >= len(self._scores):
            return
        score = self._scores[row]
        lines = [
            score.title,
            f"Weighted {format_points(score.weighted)}   ·   raw {score.raw}   ·   rank {score.rank}",
            "",
        ]
        if not score.contributions:
            lines.append("No active evidence was scored inconsistent with this hypothesis.")
            lines.append(ZERO_NOTE)
        else:
            for entry in score.contributions:
                lines.append(
                    f"{entry.cell}    +{format_points(entry.added)}    "
                    f"weight {format_points(entry.weight)}    {entry.description}"
                )
            lines.append("")
            lines.append(f"Sum of additions: {format_points(score.weighted)}.")
        self.detail.setText("\n".join(lines))

    def _load_sensitivity(self) -> None:
        clear_layout(self.sensitivity_layout)
        items = [
            item
            for item in sensitivity(self.session.project)
            if item.impact_label != "None"
        ]
        if not items:
            label = QLabel("No active evidence currently moves a score.")
            label.setObjectName("hint")
            label.setWordWrap(True)
            self.sensitivity_layout.addWidget(label)
            return
        if not any(item.leader_changed or item.rank_changes for item in items):
            stable = QLabel("No single active item changes the rank order.")
            stable.setObjectName("hint")
            stable.setWordWrap(True)
            self.sensitivity_layout.addWidget(stable)
        for item in items[:8]:
            self.sensitivity_layout.addWidget(_SensitivityRow(item))

    def _on_conclusions(self) -> None:
        self.session.project.conclusions = self.conclusions.toPlainText()
        self.session.touch()

    def _on_indicators(self) -> None:
        self.session.project.indicators = self.indicators.toPlainText()
        self.session.touch()


class _SensitivityRow(QWidget):
    def __init__(self, item):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        badge = QLabel(item.impact_label)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedWidth(78)
        badge.setObjectName(
            {
                "High": "impactHigh",
                "Medium": "impactMedium",
                "Low": "impactLow",
            }.get(item.impact_label, "impactLow")
        )
        text = QLabel(f"{short_text(item.description, 160)}\n{item.summary}")
        text.setWordWrap(True)
        text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(text, 1)
