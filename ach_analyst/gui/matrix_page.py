"""Hypotheses as columns, evidence as rows, scores in the cells.

Click cycles a score. Number keys set one and move down the column.
Colors are painted by delegates so a selection rectangle cannot hide an
inconsistent cell under a generic highlight.
"""

from __future__ import annotations

from decimal import Decimal

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QPushButton,
    QStackedWidget,
    QStyledItemDelegate,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ach_analyst.constants import DISCLAIMER, SCORE_CYCLE, SCORE_FULL, SORT_MODES
from ach_analyst.gui.theme import palette, qcolor, score_colors
from ach_analyst.gui.widgets import ChipRow, add_heading, banner, page_margins
from ach_analyst.scoring import (
    diagnosticity,
    evidence_weight,
    format_points,
    score_gap,
    score_project,
    sort_evidence,
)
from ach_analyst.textutil import short_text

SCORE_ROLE = Qt.ItemDataRole.UserRole
TITLE_ROLE = Qt.ItemDataRole.UserRole + 1
META_ROLE = Qt.ItemDataRole.UserRole + 2
EVIDENCE_ID_ROLE = Qt.ItemDataRole.UserRole + 3
HYPOTHESIS_ID_ROLE = Qt.ItemDataRole.UserRole + 4
ARCHIVED_ROLE = Qt.ItemDataRole.UserRole + 5

_DIRECT_KEYS = {
    Qt.Key.Key_1: "CC",
    Qt.Key.Key_2: "C",
    Qt.Key.Key_3: "N",
    Qt.Key.Key_4: "I",
    Qt.Key.Key_5: "II",
    Qt.Key.Key_0: "NA",
    Qt.Key.Key_Backspace: "NA",
}


class MatrixTable(QTableWidget):
    """Emits scoring requests. The page owns the project."""

    def __init__(self):
        super().__init__()
        self.score_requested = None
        self.cycle_requested = None
        self.menu_requested = None

    def mousePressEvent(self, event) -> None:
        super().mousePressEvent(event)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        index = self.indexAt(event.position().toPoint())
        if not index.isValid() or index.column() <= 0:
            return
        delta = -1 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
        if self.cycle_requested:
            self.cycle_requested(index.row(), index.column(), delta)

    def keyPressEvent(self, event) -> None:
        row = self.currentRow()
        column = self.currentColumn()
        if row < 0 or column <= 0:
            super().keyPressEvent(event)
            return
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            super().keyPressEvent(event)
            return
        key = event.key()
        text = event.text().upper()
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if key in _DIRECT_KEYS and self.score_requested:
            self.score_requested(row, column, _DIRECT_KEYS[key], True)
            return
        letter_codes = {
            "C": "CC" if shift else "C",
            "I": "II" if shift else "I",
            "N": "N",
            "A": "NA",
        }
        if text in letter_codes and self.score_requested:
            self.score_requested(row, column, letter_codes[text], True)
            return
        if key == Qt.Key.Key_Space and self.cycle_requested:
            self.cycle_requested(row, column, -1 if shift else 1)
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if row + 1 < self.rowCount():
                self.setCurrentCell(row + 1, column)
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event) -> None:
        index = self.indexAt(event.pos())
        if not index.isValid() or index.column() <= 0 or self.menu_requested is None:
            return
        self.menu_requested(index.row(), index.column(), event.globalPos())


class ScoreDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        code = index.data(SCORE_ROLE) or "NA"
        background, foreground = score_colors(code)
        painter.save()
        rect = option.rect.adjusted(0, 0, -1, -1)
        painter.fillRect(rect, qcolor(background))
        font = QFont(option.font)
        font.setBold(True)
        font.setPointSize(11)
        painter.setFont(font)
        painter.setPen(qcolor(foreground))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, code)
        if option.state & QStyle.StateFlag.State_Selected:
            pen = QPen(qcolor(palette()["accent"]))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawRect(rect.adjusted(1, 1, -2, -2))
        painter.restore()


class EvidenceDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        colors = palette()
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        archived = bool(index.data(ARCHIVED_ROLE))
        painter.save()
        rect = option.rect.adjusted(0, 0, -1, -1)
        painter.fillRect(rect, qcolor(colors["evidence_bg"]))
        if selected:
            pen = QPen(qcolor(colors["accent"]))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawRect(rect.adjusted(1, 1, -2, -2))
        title_rect = rect.adjusted(8, 6, -8, -28)
        meta_rect = rect.adjusted(8, rect.height() - 26, -8, -6)
        title_font = QFont(option.font)
        title_font.setBold(True)
        painter.setFont(title_font)
        title_color = colors["text_dim"] if archived else colors["text"]
        painter.setPen(qcolor(title_color))
        painter.drawText(
            title_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
            index.data(TITLE_ROLE) or "",
        )
        meta_font = QFont(option.font)
        meta_font.setPointSize(max(8, option.font.pointSize() - 1))
        painter.setFont(meta_font)
        painter.setPen(qcolor(colors["evidence_meta"]))
        painter.drawText(
            meta_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            index.data(META_ROLE) or "",
        )
        painter.restore()

    def sizeHint(self, option, index):
        hint = super().sizeHint(option, index)
        hint.setHeight(72)
        return hint


class MatrixPage(QWidget):
    def __init__(self, session, host):
        super().__init__()
        self.session = session
        self.host = host
        outer = QVBoxLayout(self)
        page_margins(outer)
        add_heading(
            outer,
            "Matrix",
            "One evidence item at a time. Ask how well it would fit if that hypothesis were true.",
        )
        self.disclaimer = banner(DISCLAIMER)
        outer.addWidget(self.disclaimer)

        toolbar = QHBoxLayout()
        sort_label = QLabel("Sort evidence")
        sort_label.setObjectName("hint")
        self.sort_combo = QComboBox()
        for key, label in SORT_MODES:
            self.sort_combo.addItem(label, key)
        self.sort_combo.setMinimumWidth(220)
        self.sort_combo.setToolTip("Sorting changes the view. It does not rewrite the entry order.")
        self.show_archived = QCheckBox("Show archived")
        self.show_archived.setToolTip("Archived rows stay out of the scores even when they are visible.")
        toolbar.addWidget(sort_label)
        toolbar.addWidget(self.sort_combo)
        toolbar.addSpacing(12)
        toolbar.addWidget(self.show_archived)
        toolbar.addStretch(1)
        outer.addLayout(toolbar)
        self.sort_combo.currentIndexChanged.connect(lambda *_: self._rebuild())
        self.show_archived.toggled.connect(lambda *_: self._rebuild())

        self.stack = QStackedWidget()
        self.empty_page = self._build_empty()
        self.matrix_pane = self._build_matrix()
        self.stack.addWidget(self.empty_page)
        self.stack.addWidget(self.matrix_pane)
        outer.addWidget(self.stack, 1)
        self._rebuilding = False

    def _build_empty(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        self.empty_label = QLabel()
        self.empty_label.setWordWrap(True)
        self.empty_label.setObjectName("pageSubtitle")
        buttons = QHBoxLayout()
        hypotheses = QPushButton("Add hypotheses")
        evidence = QPushButton("Add evidence")
        hypotheses.clicked.connect(lambda: self.host.show_page(1))
        evidence.clicked.connect(lambda: self.host.show_page(2))
        buttons.addWidget(hypotheses)
        buttons.addWidget(evidence)
        buttons.addStretch(1)
        layout.addWidget(self.empty_label)
        layout.addLayout(buttons)
        layout.addStretch(1)
        return page

    def _build_matrix(self) -> QWidget:
        pane = QWidget()
        layout = QVBoxLayout(pane)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(8)
        self.margin_label = QLabel()
        self.margin_label.setWordWrap(True)
        self.rank_row = ChipRow()
        self.cheat = QLabel(
            "Keys: 1 CC · 2 C · 3 N · 4 I · 5 II · 0 NA. "
            "Click cycles forward. Shift+click cycles backward. "
            "A score key moves down the column. Right-click to choose."
        )
        self.cheat.setWordWrap(True)
        self.cheat.setObjectName("hint")
        self.table = MatrixTable()
        self.table.score_requested = self.apply_score
        self.table.cycle_requested = self.cycle_score
        self.table.menu_requested = self._open_menu
        self.evidence_delegate = EvidenceDelegate(self.table)
        self.score_delegate = ScoreDelegate(self.table)
        self.table.setItemDelegateForColumn(0, self.evidence_delegate)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.table.setShowGrid(True)
        self.table.setWordWrap(False)
        self.table.horizontalHeader().setHighlightSections(False)
        self.table.horizontalHeader().setFixedHeight(58)
        self.table.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
        )
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        layout.addWidget(self.margin_label)
        layout.addWidget(self.rank_row)
        layout.addWidget(self.cheat)
        layout.addWidget(self.table, 1)
        return pane

    def on_show(self) -> None:
        self._rebuild()

    def _rebuild(self) -> None:
        if self._rebuilding:
            return
        self._rebuilding = True
        try:
            self._rebuild_now()
        finally:
            self._rebuilding = False

    def _rebuild_now(self) -> None:
        project = self.session.project
        hypotheses = project.ordered_hypotheses()
        evidence = list(project.ordered_evidence())
        if not self.show_archived.isChecked():
            evidence = [item for item in evidence if not item.archived]
        mode = self.sort_combo.currentData() or "manual"
        evidence = sort_evidence(project, evidence, mode)
        if not hypotheses or not evidence:
            self.stack.setCurrentIndex(0)
            self.empty_label.setText(self._empty_text(hypotheses, project))
            return
        self.stack.setCurrentIndex(1)
        self._fill(hypotheses, evidence)
        self._refresh_headers()

    def _empty_text(self, hypotheses, project) -> str:
        if not hypotheses and not project.evidence:
            return "Add at least one hypothesis and one evidence item to build the matrix."
        if not hypotheses:
            return "Add at least one hypothesis. Evidence is already in the file."
        if project.evidence and not self.show_archived.isChecked():
            active = [item for item in project.evidence if not item.archived]
            if not active:
                return "Every evidence item is archived. Show archived rows, or restore one on the Evidence page."
        return "Add an evidence item to build the matrix."

    def _fill(self, hypotheses, evidence) -> None:
        table = self.table
        table.setUpdatesEnabled(False)
        table.clear()
        table.setColumnCount(1 + len(hypotheses))
        table.setRowCount(len(evidence))
        table.setHorizontalHeaderLabels(["Evidence"] + [""] * len(hypotheses))
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(0, 360)
        table.setItemDelegateForColumn(0, self.evidence_delegate)
        for column in range(1, table.columnCount()):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(column, 136)
            table.setItemDelegateForColumn(column, self.score_delegate)
        project = self.session.project
        for row, item in enumerate(evidence):
            table.setRowHeight(row, 72)
            label = QTableWidgetItem()
            label.setData(TITLE_ROLE, short_text(item.description, 78) or "Untitled evidence")
            meta = f"{item.source_type} · {item.credibility} credibility · {item.relevance} relevance"
            if item.date:
                meta += f" · {item.date}"
            if item.archived:
                meta = "Archived, not scored · " + meta
            label.setData(META_ROLE, meta)
            label.setData(ARCHIVED_ROLE, item.archived)
            label.setData(EVIDENCE_ID_ROLE, item.id)
            label.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            label.setToolTip(self._evidence_tip(item))
            table.setItem(row, 0, label)
            for column, hypothesis in enumerate(hypotheses, start=1):
                cell = QTableWidgetItem()
                code = project.get_cell(item.id, hypothesis.id)
                cell.setData(SCORE_ROLE, code)
                cell.setData(EVIDENCE_ID_ROLE, item.id)
                cell.setData(HYPOTHESIS_ID_ROLE, hypothesis.id)
                cell.setText(code)
                cell.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                cell.setToolTip(f"{code} — {SCORE_FULL[code]}\nClick to cycle. Right-click to choose.")
                table.setItem(row, column, cell)
        table.setUpdatesEnabled(True)

    def _evidence_tip(self, item) -> str:
        lines = [
            item.description.strip() or "Untitled evidence",
            "",
            item.source_type,
            f"Credibility {item.credibility} · Relevance {item.relevance}",
            f"Weight {format_points(evidence_weight(item))}",
            f"Diagnosticity {format_points(diagnosticity(self.session.project, item))}",
        ]
        if item.date:
            lines.append(f"Date {item.date}")
        if item.archived:
            lines.append("Archived. Not included in the scores.")
        if item.notes.strip():
            lines.extend(["", item.notes.strip()])
        return "\n".join(lines)

    def _refresh_headers(self) -> None:
        ranked = score_project(self.session.project)
        by_id = {item.hypothesis_id: item for item in ranked}
        hypotheses = self.session.project.ordered_hypotheses()
        for column, hypothesis in enumerate(hypotheses, start=1):
            score = by_id.get(hypothesis.id)
            if score is None:
                continue
            header = QTableWidgetItem(
                f"#{score.rank}  {short_text(hypothesis.title, 16)}\n"
                f"raw {score.raw}  ·  w {format_points(score.weighted)}"
            )
            header.setToolTip(self._header_tip(hypothesis, score))
            header.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setHorizontalHeaderItem(column, header)
        evidence_header = QTableWidgetItem("Evidence")
        evidence_header.setTextAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.table.setHorizontalHeaderItem(0, evidence_header)
        self._refresh_rank(ranked)

    def _header_tip(self, hypothesis, score) -> str:
        lines = [hypothesis.title, ""]
        if hypothesis.description.strip():
            lines.extend([hypothesis.description.strip(), ""])
        lines.append(
            f"Raw {score.raw} ({score.i_count} × I, {score.ii_count} × II)"
        )
        lines.append(f"Weighted {format_points(score.weighted)}")
        lines.append(f"Rank {score.rank}")
        lines.append("")
        if score.contributions:
            lines.append("Inconsistent cells:")
            for entry in score.contributions:
                lines.append(
                    f"  {entry.cell}  +{format_points(entry.added)}  {short_text(entry.description, 90)}"
                )
        else:
            lines.append("No active evidence was scored inconsistent in this column.")
        return "\n".join(lines)

    def _refresh_rank(self, ranked) -> None:
        chips = []
        for score in ranked:
            chip = QLabel(
                f"#{score.rank}  {short_text(score.title, 28)}   {format_points(score.weighted)}"
            )
            chip.setObjectName("rankChipLead" if score.rank == 1 else "rankChip")
            chip.setToolTip(score.title)
            chips.append(chip)
        self.rank_row.set_chips(chips)
        if not ranked:
            self.margin_label.setText("")
            self.margin_label.setObjectName("hint")
            return
        leaders = [item for item in ranked if item.rank == ranked[0].rank]
        if len(leaders) > 1:
            names = ", ".join(item.title for item in leaders)
            self.margin_label.setText(f"The lead is tied on weighted inconsistency: {names}.")
            self.margin_label.setObjectName("warningBanner")
        else:
            gap = score_gap(ranked)
            thin = gap < Decimal("1.00")
            quality = "Thin lead." if thin else "Lead."
            self.margin_label.setText(
                f"{quality} {ranked[0].title} is ahead by {format_points(gap)} weighted points."
            )
            self.margin_label.setObjectName("warningBanner" if thin else "banner")
        self._restyle(self.margin_label)

    def _restyle(self, widget) -> None:
        # Object name changes do not restyle until the style is polished again.
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def apply_score(self, row: int, column: int, code: str, advance: bool = False) -> None:
        item = self.table.item(row, column)
        if item is None:
            return
        evidence_id = item.data(EVIDENCE_ID_ROLE)
        hypothesis_id = item.data(HYPOTHESIS_ID_ROLE)
        if not evidence_id or not hypothesis_id:
            return
        self.session.project.set_cell(evidence_id, hypothesis_id, code)
        self.session.touch()
        self._refresh_cell(row, column)
        self._refresh_headers()
        if advance and row + 1 < self.table.rowCount():
            self.table.setCurrentCell(row + 1, column)

    def cycle_score(self, row: int, column: int, delta: int) -> None:
        item = self.table.item(row, column)
        if item is None:
            return
        evidence_id = item.data(EVIDENCE_ID_ROLE)
        hypothesis_id = item.data(HYPOTHESIS_ID_ROLE)
        current = self.session.project.get_cell(evidence_id, hypothesis_id)
        index = SCORE_CYCLE.index(current) if current in SCORE_CYCLE else len(SCORE_CYCLE) - 1
        code = SCORE_CYCLE[(index + delta) % len(SCORE_CYCLE)]
        self.apply_score(row, column, code, advance=False)

    def _refresh_cell(self, row: int, column: int) -> None:
        item = self.table.item(row, column)
        if item is None:
            return
        code = self.session.project.get_cell(
            item.data(EVIDENCE_ID_ROLE),
            item.data(HYPOTHESIS_ID_ROLE),
        )
        item.setData(SCORE_ROLE, code)
        item.setText(code)
        item.setToolTip(f"{code} — {SCORE_FULL[code]}\nClick to cycle. Right-click to choose.")
        self.table.viewport().update()

    def _open_menu(self, row: int, column: int, global_pos) -> None:
        menu = QMenu(self)
        for code in SCORE_CYCLE:
            action = menu.addAction(f"{code}    {SCORE_FULL[code]}")
            action.triggered.connect(
                lambda checked=False, chosen=code, r=row, c=column: self.apply_score(r, c, chosen, False)
            )
        menu.exec(global_pos)
