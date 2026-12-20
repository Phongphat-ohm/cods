"""
Variable Chip Component Widget
A clean, official judicial chip component that represents a template variable
with a specialized typed input and safe one-click inline replacement.
"""

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, Signal, QTimer
import shiboken6
from services.icon_service import get_icon
from services.template_variable_service import parse_variable_tag
from ui.components.typed_variable_input import create_typed_variable_input
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_CARD_SURFACE


class VariableChipComponent(QFrame):
    """
    Interactive Chip Component for a template variable.
    Displays pure text inside a clean chip label, along with a specialized
    input (Date Picker, Time Picker, Currency/Number, Select, TextArea, or Text).
    """

    value_changed = Signal(str, str)  # (var_name, new_value)
    apply_requested = Signal(str, str)  # (var_name, value_to_apply)

    def __init__(self, var_name: str, initial_value: str = "", parent=None):
        super().__init__(parent)
        self.var_name = var_name.strip()
        self.meta = parse_variable_tag(self.var_name)
        self.base_name = self.meta["name"] or self.var_name
        self.setObjectName("innerGroupFrame")
        self.init_ui(initial_value)

    def init_ui(self, initial_value: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(10)

        # 1. Clean variable name badge
        self.lbl_chip = QLabel(self.base_name)
        self.lbl_chip.setObjectName("paragraphBadge")
        layout.addWidget(self.lbl_chip)

        # 2. Specialized Typed Input field
        self.txt_value = create_typed_variable_input(self.meta, initial_value, parent=self)
        if hasattr(self.txt_value, "textChanged"):
            self.txt_value.textChanged.connect(lambda txt: self.value_changed.emit(self.var_name, txt))
        if hasattr(self.txt_value, "returnPressed"):
            self.txt_value.returnPressed.connect(self.handle_apply)
        layout.addWidget(self.txt_value, 1)

        # 3. Action button: Apply value into text (high-contrast hover icon)
        self.btn_apply = QPushButton("แทนที่ในข้อความ")
        self.btn_apply.setObjectName("secondaryButtonSmall")
        self.btn_apply.setIcon(get_icon("check", color=COLOR_PRIMARY, size=13))
        self.btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply.setToolTip(f"นำค่าที่กรอกไปแทนที่ตัวแปร \"{self.base_name}\" ในข้อความ (Enter)")
        self.btn_apply.clicked.connect(self.handle_apply)
        layout.addWidget(self.btn_apply)

    def get_value(self) -> str:
        if hasattr(self.txt_value, "get_value"):
            return self.txt_value.get_value().strip()
        return self.txt_value.text().strip()

    def set_value(self, val: str):
        if self.get_value() != val:
            if hasattr(self.txt_value, "set_value"):
                self.txt_value.set_value(val)
            else:
                self.txt_value.setText(val)

    def handle_apply(self):
        val = self.get_value()
        self.apply_requested.emit(self.var_name, val)
        # Guard against widget destruction triggered synchronously by apply_requested
        if val and shiboken6.isValid(self) and shiboken6.isValid(self.btn_apply):
            self.btn_apply.setText("แทนที่แล้ว")
            self.btn_apply.setIcon(get_icon("check", color=COLOR_CARD_SURFACE, size=13))
            self.btn_apply.setStyleSheet(
                f"background-color: {COLOR_SUCCESS}; color: {COLOR_CARD_SURFACE}; "
                f"border: 1px solid {COLOR_SUCCESS}; border-radius: 5px; padding: 5px 11px; font-weight: 600;"
            )
            QTimer.singleShot(1500, self._restore_apply_btn)

    def _restore_apply_btn(self):
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.btn_apply):
            return
        self.btn_apply.setStyleSheet("")
        self.btn_apply.setText("แทนที่ในข้อความ")
        self.btn_apply.setIcon(get_icon("check", color=COLOR_PRIMARY, size=13))
