"""
Time Variable Input Component
Court hearing time picker with grouped quick presets (ทางการ นาฬิกา / แบบย่อ น.),
keyboard normalization, and manual typing support.
"""

import re
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton, QMenu
from PySide6.QtCore import Qt, Signal, QPoint
from services.icon_service import get_icon
from ui.theme import COLOR_PRIMARY


class TimeVariableInputWidget(QWidget):
    """
    Dedicated Time Variable Input Widget with grouped court preset hours
    (formal 'นาฬิกา' and abbreviated 'น.') and automatic format normalization.
    """

    textChanged = Signal(str)
    returnPressed = Signal()

    def __init__(self, initial_value: str = "", format_style: str = "full", parent=None):
        super().__init__(parent)
        self.format_style = (format_style or "full").strip().lower()
        self._suppress_signal = False
        self.init_ui(initial_value)

    def init_ui(self, initial_value: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.txt_time = QLineEdit()
        self.txt_time.setObjectName("formInput")
        self.txt_time.setPlaceholderText("เช่น 09.00 นาฬิกา หรือ 09.30 น.")
        self.txt_time.setText(initial_value)
        self.txt_time.textChanged.connect(self._on_text_changed)
        self.txt_time.editingFinished.connect(self._normalize_on_finish)
        self.txt_time.returnPressed.connect(self.returnPressed.emit)
        layout.addWidget(self.txt_time, 1)

        self.btn_presets = QPushButton("เลือกเวลา")
        self.btn_presets.setObjectName("secondaryButtonSmall")
        self.btn_presets.setIcon(get_icon("clock", color=COLOR_PRIMARY, size=14))
        self.btn_presets.setToolTip("เลือกเวลานัดพิจารณาของศาล")
        self.btn_presets.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_presets.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_presets.clicked.connect(self.show_time_menu)
        layout.addWidget(self.btn_presets)

    def _on_text_changed(self, text: str):
        if not self._suppress_signal:
            self.textChanged.emit(text)

    def _normalize_on_finish(self):
        """Normalize shorthand numeric inputs like '9:00', '0900', '13.30' into Thai court format."""
        raw = self.txt_time.text().strip()
        if not raw:
            return
        m = re.fullmatch(r"(\d{1,2})[:.]?(\d{2})", raw)
        if not m:
            return
        hh, mm = int(m.group(1)), int(m.group(2))
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            return
        suffix = "น." if self.format_style in ("short", "ย่อ", "น.") else "นาฬิกา"
        formatted = f"{hh:02d}.{mm:02d} {suffix}"
        if formatted != raw:
            self._suppress_signal = True
            self.txt_time.setText(formatted)
            self._suppress_signal = False
            self.textChanged.emit(formatted)

    def text(self) -> str:
        return self.txt_time.text().strip()

    def get_value(self) -> str:
        return self.text()

    def set_value(self, val: str):
        self._suppress_signal = True
        self.txt_time.setText(val or "")
        self._suppress_signal = False

    def setText(self, val: str):
        self.set_value(val)

    def show_time_menu(self):
        menu = QMenu(self)

        formal_times = [
            "09.00 นาฬิกา",
            "09.30 นาฬิกา",
            "10.00 นาฬิกา",
            "10.30 นาฬิกา",
            "11.00 นาฬิกา",
            "13.30 นาฬิกา",
            "14.00 นาฬิกา",
            "14.30 นาฬิกา",
            "15.00 นาฬิกา",
            "15.30 นาฬิกา",
            "16.00 นาฬิกา",
        ]
        short_times = [
            "09.00 น.",
            "09.30 น.",
            "10.00 น.",
            "10.30 น.",
            "13.30 น.",
            "14.00 น.",
            "14.30 น.",
            "15.00 น.",
        ]

        header_formal = menu.addAction("รูปแบบทางการ (นาฬิกา)")
        header_formal.setEnabled(False)
        for t in formal_times:
            action = menu.addAction(t)
            action.triggered.connect(lambda checked=False, val=t: self.txt_time.setText(val))

        menu.addSeparator()

        header_short = menu.addAction("รูปแบบย่อ (น.)")
        header_short.setEnabled(False)
        for t in short_times:
            action = menu.addAction(t)
            action.triggered.connect(lambda checked=False, val=t: self.txt_time.setText(val))

        menu.exec(self.btn_presets.mapToGlobal(QPoint(0, self.btn_presets.height())))
