"""Small widgets shared by the pages."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QRect, QSize, Qt
from PyQt6.QtGui import QFontMetrics
from PyQt6.QtWidgets import QLabel, QLayout, QSizePolicy, QVBoxLayout, QWidget


def add_heading(layout, title: str, subtitle: str) -> None:
    heading = QLabel(title)
    heading.setObjectName("pageTitle")
    sub = QLabel(subtitle)
    sub.setObjectName("pageSubtitle")
    sub.setWordWrap(True)
    layout.addWidget(heading)
    layout.addWidget(sub)


def banner(text: str, *, warning: bool = False) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setObjectName("warningBanner" if warning else "banner")
    return label


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        child = item.layout()
        if child is not None:
            clear_layout(child)


class ElidedLabel(QLabel):
    """A single-line label that keeps the middle of a long path."""

    def __init__(self, text: str = ""):
        super().__init__()
        self._full = text
        self.setMinimumWidth(80)

    def set_full_text(self, text: str) -> None:
        self._full = text
        self.setToolTip(text)
        self._apply()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply()

    def _apply(self) -> None:
        width = max(40, self.width() - 4)
        self.setText(
            QFontMetrics(self.font()).elidedText(self._full, Qt.TextElideMode.ElideMiddle, width)
        )


class FlowLayout(QLayout):
    """Left-to-right wrap. Items keep their size hint and do not stretch."""

    def __init__(self, parent=None, spacing: int = 8):
        super().__init__(parent)
        self.setSpacing(spacing)
        self._items = []

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect) -> None:
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        margins = self.contentsMargins()
        area = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x = area.x()
        y = area.y()
        line_height = 0
        spacing = max(0, self.spacing())
        for item in self._items:
            hint = item.sizeHint()
            hint = hint.expandedTo(item.minimumSize())
            next_x = x + hint.width() + spacing
            if line_height > 0 and next_x - spacing > area.right() + 1:
                x = area.x()
                y += line_height + spacing
                next_x = x + hint.width() + spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())
        if line_height == 0:
            return margins.top() + margins.bottom()
        return y + line_height - rect.y() + margins.bottom()


class ChipRow(QWidget):
    """Rank chips that wrap onto another line instead of stretching or clipping."""

    def __init__(self):
        super().__init__()
        self._layout = FlowLayout(self, spacing=8)
        self._layout.setContentsMargins(0, 0, 0, 0)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def set_chips(self, chips: list[QLabel]) -> None:
        clear_layout(self._layout)
        for chip in chips:
            chip.setWordWrap(False)
            # Preferred labels grow to fill a row. Fixed keeps the text at its own width.
            chip.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            metrics = QFontMetrics(chip.font())
            chip.setMinimumSize(metrics.horizontalAdvance(chip.text()) + 28, metrics.height() + 16)
            self._layout.addWidget(chip)
        self.updateGeometry()

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._layout.heightForWidth(width)


def page_margins(layout: QVBoxLayout) -> None:
    layout.setContentsMargins(24, 20, 24, 20)
    layout.setSpacing(12)
