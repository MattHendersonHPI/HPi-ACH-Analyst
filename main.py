"""Launch HPi ACH Analyst.

Run from this folder:

    python main.py

Or double-click ``HPi ACH Analyst.bat``.
"""

from __future__ import annotations

import sys


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "hpi.ach.analyst.desktop.1"
            )
        except (AttributeError, OSError):
            pass

    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication

    from ach_analyst.constants import APP_NAME
    from ach_analyst.gui.app import MainWindow, _excepthook
    from ach_analyst.gui.theme import app_icon

    sys.excepthook = _excepthook
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("HPi")
    app.setFont(QFont("Segoe UI", 10))
    app.setWindowIcon(app_icon())
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
