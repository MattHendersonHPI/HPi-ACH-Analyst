"""Evidence list and editor, including archive and the live weight readout."""

from __future__ import annotations

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QTextEdit,
    QWidget,
)

from ach_analyst.constants import CREDIBILITY_LEVELS, EVIDENCE_TYPES, RELEVANCE_LEVELS
from ach_analyst.gui.dialogs import ask_yes_no
from ach_analyst.gui.records import RecordListPage
from ach_analyst.scoring import diagnosticity, evidence_weight, format_points, weight_of
from ach_analyst.textutil import short_text


class EvidencePage(RecordListPage):
    noun = "evidence item"
    noun_plural = "evidence items"
    empty_message = (
        "Add an evidence item. Say what it is, where it came from, "
        "and how much credibility and relevance you give it."
    )

    def __init__(self, session, host):
        super().__init__(
            session,
            host,
            "Evidence",
            "Rows of the matrix. Credibility and relevance set the weight used in the weighted score.",
            "Archive an item to keep it in the file without letting it affect the scores. "
            "Use that for material that turned out not to discriminate.",
        )

    def _build_form(self, host: QWidget) -> None:
        self.form = QFormLayout(host)
        self.form.setContentsMargins(12, 0, 0, 0)
        self.form.setSpacing(10)
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("What was observed, reported, or assumed?")
        self.description_edit.setMinimumHeight(90)
        self.description_edit.setMaximumHeight(150)
        self.source_combo = QComboBox()
        self.source_combo.addItems(EVIDENCE_TYPES)
        self.credibility_combo = QComboBox()
        self.credibility_combo.addItems(CREDIBILITY_LEVELS)
        self.relevance_combo = QComboBox()
        self.relevance_combo.addItems(RELEVANCE_LEVELS)
        self.has_date = QCheckBox("Include date")
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.currentDate())
        date_row = QWidget()
        date_layout = QHBoxLayout(date_row)
        date_layout.setContentsMargins(0, 0, 0, 0)
        date_layout.addWidget(self.has_date)
        date_layout.addWidget(self.date_edit, 1)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Optional. Source detail, caveats, what would change your reading.")
        self.notes_edit.setMinimumHeight(80)
        self.notes_edit.setMaximumHeight(140)
        self.archived_check = QCheckBox("Archived / non-diagnostic (kept, not scored)")
        self.weight_label = QLabel()
        self.weight_label.setWordWrap(True)
        self.weight_label.setObjectName("banner")
        self.diagnosticity_label = QLabel()
        self.diagnosticity_label.setWordWrap(True)
        self.diagnosticity_label.setObjectName("hint")
        self.form.addRow("Description", self.description_edit)
        self.form.addRow("Source / type", self.source_combo)
        self.form.addRow("Credibility", self.credibility_combo)
        self.form.addRow("Relevance", self.relevance_combo)
        self.form.addRow("Date", date_row)
        self.form.addRow("Notes", self.notes_edit)
        self.form.addRow("", self.archived_check)
        self.form.addRow("Weight", self.weight_label)
        self.form.addRow("Diagnosticity", self.diagnosticity_label)
        self.description_edit.textChanged.connect(self._on_description)
        self.source_combo.currentTextChanged.connect(self._on_source)
        self.credibility_combo.currentTextChanged.connect(self._on_credibility)
        self.relevance_combo.currentTextChanged.connect(self._on_relevance)
        self.has_date.toggled.connect(self._on_date)
        self.date_edit.dateChanged.connect(self._on_date)
        self.notes_edit.textChanged.connect(self._on_notes)
        self.archived_check.toggled.connect(self._on_archived)

    def _form_widgets(self) -> list:
        return [
            self.description_edit,
            self.source_combo,
            self.credibility_combo,
            self.relevance_combo,
            self.has_date,
            self.date_edit,
            self.notes_edit,
            self.archived_check,
        ]

    def _records(self) -> list:
        return self.session.project.ordered_evidence()

    def _record_by_id(self, record_id: str):
        return self.session.project.evidence_by_id(record_id)

    def _row_label(self, record, number: int) -> str:
        text = short_text(record.description, 46) or "Untitled evidence"
        if record.archived:
            text = "[Archived] " + text
        return f"{number}. {text}"

    def _fill_form(self, record) -> None:
        self.description_edit.setPlainText(record.description)
        self._set_combo(self.source_combo, record.source_type)
        self._set_combo(self.credibility_combo, record.credibility)
        self._set_combo(self.relevance_combo, record.relevance)
        parsed = QDate.fromString(record.date, "yyyy-MM-dd") if record.date else QDate()
        self.has_date.setChecked(parsed.isValid())
        self.date_edit.setEnabled(parsed.isValid())
        if parsed.isValid():
            self.date_edit.setDate(parsed)
        self.notes_edit.setPlainText(record.notes)
        self.archived_check.setChecked(record.archived)
        self._refresh_metrics(record)

    def _set_combo(self, combo: QComboBox, text: str) -> None:
        index = combo.findText(text)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _create_record(self):
        return self.session.project.add_evidence()

    def _delete_record(self, record_id: str) -> None:
        self.session.project.remove_evidence(record_id)

    def _move_record(self, record_id: str, delta: int) -> bool:
        return self.session.project.move_evidence(record_id, delta)

    def _confirm_delete(self, record) -> bool:
        name = short_text(record.description, 80) or "Untitled evidence"
        return ask_yes_no(
            self,
            "Delete evidence",
            f"Delete “{name}”? Scores for this row will be removed.",
        )

    def _focus_new_record(self) -> None:
        self.description_edit.setFocus()
        self.description_edit.selectAll()

    def _on_description(self) -> None:
        record = self._current_record()
        if record is None:
            return
        record.description = self.description_edit.toPlainText()
        self.session.touch()
        self._rename_current_row()

    def _on_source(self, text: str) -> None:
        record = self._current_record()
        if record is None or text not in EVIDENCE_TYPES:
            return
        record.source_type = text
        self.session.touch()

    def _on_credibility(self, text: str) -> None:
        record = self._current_record()
        if record is None or text not in CREDIBILITY_LEVELS:
            return
        record.credibility = text
        self.session.touch()
        self._refresh_metrics(record)

    def _on_relevance(self, text: str) -> None:
        record = self._current_record()
        if record is None or text not in RELEVANCE_LEVELS:
            return
        record.relevance = text
        self.session.touch()
        self._refresh_metrics(record)

    def _on_date(self, *_args) -> None:
        record = self._current_record()
        if record is None:
            return
        self.date_edit.setEnabled(self.has_date.isChecked())
        if self.has_date.isChecked():
            record.date = self.date_edit.date().toString("yyyy-MM-dd")
        else:
            record.date = ""
        self.session.touch()

    def _on_notes(self) -> None:
        record = self._current_record()
        if record is None:
            return
        record.notes = self.notes_edit.toPlainText()
        self.session.touch()

    def _on_archived(self, checked: bool) -> None:
        record = self._current_record()
        if record is None:
            return
        record.archived = bool(checked)
        self.session.touch()
        self._rename_current_row()
        self._refresh_metrics(record)

    def _refresh_metrics(self, record) -> None:
        weight = evidence_weight(record)
        self.weight_label.setText(
            f"{format_points(weight)}  =  {record.credibility} "
            f"({format_points(weight_of(record.credibility))})  ×  {record.relevance} "
            f"({format_points(weight_of(record.relevance))})"
        )
        value = diagnosticity(self.session.project, record)
        if record.archived:
            note = "Archived items stay out of the hypothesis scores."
        elif value == 0:
            note = "This item does not currently separate the assessed hypotheses."
        else:
            note = "Higher means the row separates hypotheses more. It is a sort key, not a third score."
        self.diagnosticity_label.setText(f"{format_points(value)}. {note}")
        self.diagnosticity_label.setToolTip(
            "Diagnosticity ignores NA. If every assessed hypothesis got the same inconsistency "
            "points, the value is 0. Otherwise it is the average absolute deviation of those "
            "points, multiplied by the evidence weight."
        )
