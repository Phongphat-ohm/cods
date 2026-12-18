"""
Quick-Switch Document Type Bar Component
Placed in Step 4 form headers to let users jump directly between document types
for the current case (รายงานกระบวนฯ, คำพิพากษาตามยอม, รายงานเจ้าหน้าที่).
"""

from typing import Optional
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt, Signal

from services.icon_service import get_icon


QUICK_SWITCH_BTN_STYLE = """
    QPushButton {
        background-color: #f5f3ff;
        color: #4c1d95;
        border: 1.5px solid #d8b4fe;
        border-radius: 6px;
        padding: 7px 12px;
        font-size: 13px;
        font-weight: 600;
    }
    QPushButton:hover {
        background-color: #ede9fe;
        border-color: #a855f7;
        color: #3b0764;
    }
    QPushButton:pressed {
        background-color: #ddd6fe;
    }
"""


class DocTypeQuickSwitchBar(QWidget):
    """Header quick-switch buttons showing the 2 alternative document types."""

    switch_requested = Signal(str)  # "report" | "compromise" | "officer_report"

    def __init__(self, current_doc_type: str = "report", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._current_doc_type = current_doc_type
        self._init_ui()
        self.set_current_doc_type(current_doc_type)

    def _init_ui(self):
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 4, 0)
        self._layout.setSpacing(6)

        lbl = QLabel("สลับไป:")
        lbl.setStyleSheet("font-size: 12.5px; font-weight: 600; color: #64748b;")
        self._layout.addWidget(lbl)

        self.btn_compromise = QPushButton("คำพิพากษาตามยอม")
        self.btn_compromise.setObjectName("quickSwitchCompromiseBtn")
        self.btn_compromise.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_compromise.setIcon(get_icon("scale", color="#4c1d95", size=14))
        self.btn_compromise.setStyleSheet(QUICK_SWITCH_BTN_STYLE)
        self.btn_compromise.setToolTip("สลับไปจัดทำคำพิพากษาตามยอมสำหรับคดีนี้")
        self.btn_compromise.clicked.connect(lambda: self.switch_requested.emit("compromise"))

        self.btn_report = QPushButton("รายงานกระบวนฯ")
        self.btn_report.setObjectName("quickSwitchReportBtn")
        self.btn_report.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_report.setIcon(get_icon("file-text", color="#4c1d95", size=14))
        self.btn_report.setStyleSheet(QUICK_SWITCH_BTN_STYLE)
        self.btn_report.setToolTip("สลับไปจัดทำรายงานกระบวนพิจารณาสำหรับคดีนี้")
        self.btn_report.clicked.connect(lambda: self.switch_requested.emit("report"))

        self.btn_officer = QPushButton("รายงานเจ้าหน้าที่")
        self.btn_officer.setObjectName("quickSwitchOfficerBtn")
        self.btn_officer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_officer.setIcon(get_icon("clipboard-list", color="#4c1d95", size=14))
        self.btn_officer.setStyleSheet(QUICK_SWITCH_BTN_STYLE)
        self.btn_officer.setToolTip("สลับไปจัดทำรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓) สำหรับคดีนี้")
        self.btn_officer.clicked.connect(lambda: self.switch_requested.emit("officer_report"))

        self._buttons = {
            "compromise": self.btn_compromise,
            "report": self.btn_report,
            "officer_report": self.btn_officer,
        }
        for btn in self._buttons.values():
            self._layout.addWidget(btn)

    def set_current_doc_type(self, doc_type: str):
        """Show only the 2 alternative document type buttons in the exact requested order."""
        self._current_doc_type = doc_type

        if doc_type in ("report", "online_report"):
            visible_order = ["compromise", "officer_report"]
        elif doc_type == "compromise":
            visible_order = ["report", "officer_report"]
        elif doc_type == "officer_report":
            visible_order = ["compromise", "report"]
        else:
            visible_order = ["compromise", "officer_report"]

        # Reorder visible buttons cleanly inside the layout
        for btn in self._buttons.values():
            self._layout.removeWidget(btn)
            btn.setVisible(False)

        for key in visible_order:
            btn = self._buttons[key]
            self._layout.addWidget(btn)
            btn.setVisible(True)

    def visible_target_types(self):
        """Return ordered list of target doc types currently visible."""
        res = []
        for i in range(self._layout.count()):
            w = self._layout.itemAt(i).widget()
            for key, btn in self._buttons.items():
                if w is btn and not btn.isHidden():
                    res.append(key)
        return res
