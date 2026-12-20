"""
Number Variable Input Component
Currency and numeric variable input with comma auto-formatting and toggleable '+ บาท' helper.
"""

import re
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton
from PySide6.QtCore import Qt, Signal
from services.template_variable_service import format_number_comma

_NON_CURRENCY_KEYWORDS = ("พยาน", "งวด", "วัน", "เดือน", "ปี", "อัตรา", "ร้อยละ", "เปอร์เซ็นต์", "คน", "ราย", "ฉบับ", "ข้อ")


class NumberVariableInputWidget(QWidget):
    """
    Dedicated Number/Currency Widget with comma auto-formatting and toggleable Baht helper.
    """

    textChanged = Signal(str)
    returnPressed = Signal()

    def __init__(self, initial_value: str = "", format_style: str = "", var_name: str = "", parent=None):
        super().__init__(parent)
        self.format_style = (format_style or "").strip().lower()
        self.var_name = (var_name or "").strip()
        self._suppress_signal = False
        self._show_baht = not any(kw in self.var_name for kw in _NON_CURRENCY_KEYWORDS)
        self.init_ui(initial_value)

    def init_ui(self, initial_value: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.txt_num = QLineEdit()
        self.txt_num.setObjectName("formInput")
        self.txt_num.setPlaceholderText("ระบุจำนวนเงินหรือตัวเลข..." if self._show_baht else "ระบุตัวเลข...")
        formatted_initial = self._safe_format(initial_value) if initial_value else ""
        self.txt_num.setText(formatted_initial)
        self.txt_num.textChanged.connect(self._on_text_changed)
        self.txt_num.editingFinished.connect(self._format_on_finish)
        self.txt_num.returnPressed.connect(self.returnPressed.emit)
        layout.addWidget(self.txt_num, 1)

        self.btn_baht = QPushButton("+ บาท")
        self.btn_baht.setObjectName("secondaryButtonSmall")
        self.btn_baht.setToolTip("ใส่เครื่องหมายจุลภาค (,) และสลับคำว่า 'บาท' ท้ายจำนวนเงิน")
        self.btn_baht.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_baht.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_baht.clicked.connect(self._append_baht)
        self.btn_baht.setVisible(self._show_baht)
        layout.addWidget(self.btn_baht)

    @staticmethod
    def _safe_format(val: str) -> str:
        s = (val or "").strip()
        if not s:
            return ""
        # Normalize leading-dot decimals like ".5" -> "0.5"
        if re.match(r"^\.\d+", s):
            s = "0" + s
        return format_number_comma(s)

    @staticmethod
    def _has_digits(val: str) -> bool:
        return bool(re.search(r"[0-9๐-๙]", val or ""))

    def _on_text_changed(self, text: str):
        if not self._suppress_signal:
            self.textChanged.emit(text)

    def _format_on_finish(self):
        curr = self.txt_num.text().strip()
        if curr:
            formatted = self._safe_format(curr)
            if formatted != curr:
                self._suppress_signal = True
                self.txt_num.setText(formatted)
                self._suppress_signal = False
                self.textChanged.emit(formatted)

    def _append_baht(self):
        curr = self.txt_num.text().strip()
        if not curr or not self._has_digits(curr):
            return
        if curr.endswith("บาท"):
            # Toggle off trailing "บาท"
            new_val = curr[:-3].strip()
        else:
            formatted = self._safe_format(curr)
            new_val = f"{formatted} บาท"
        if new_val != curr:
            self._suppress_signal = True
            self.txt_num.setText(new_val)
            self._suppress_signal = False
            self.textChanged.emit(new_val)

    def text(self) -> str:
        curr = self.txt_num.text().strip()
        return self._safe_format(curr) if curr else ""

    def get_value(self) -> str:
        return self.text()

    def set_value(self, val: str):
        formatted = self._safe_format(val) if val else ""
        self._suppress_signal = True
        self.txt_num.setText(formatted)
        self._suppress_signal = False

    def setText(self, val: str):
        self.set_value(val)
