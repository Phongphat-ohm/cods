"""
Typed Variable Input Widget Factory
Instantiates the appropriate specialized variable widget according to type and options.
"""

from typing import Any
from PySide6.QtWidgets import QWidget, QLineEdit, QPlainTextEdit, QVBoxLayout
from PySide6.QtCore import Signal
from ui.components.variable_inputs.date_picker import ThaiDatePickerWidget
from ui.components.variable_inputs.time_input import TimeVariableInputWidget
from ui.components.variable_inputs.number_input import NumberVariableInputWidget
from ui.components.variable_inputs.select_input import SelectVariableInputWidget


class TextAreaVariableInputWidget(QWidget):
    """Multi-line text input widget with consistent get_value/set_value/textChanged API."""

    textChanged = Signal(str)

    def __init__(self, initial_value: str = "", placeholder: str = "", parent=None):
        super().__init__(parent)
        self._suppress_signal = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.txt_area = QPlainTextEdit()
        self.txt_area.setObjectName("formInput")
        self.txt_area.setPlaceholderText(placeholder or "กรอกข้อความ...")
        self.txt_area.setMinimumHeight(72)
        self.txt_area.setMaximumHeight(140)
        if initial_value:
            self.txt_area.setPlainText(initial_value)
        self.txt_area.textChanged.connect(self._on_changed)
        layout.addWidget(self.txt_area)

    def _on_changed(self):
        if not self._suppress_signal:
            self.textChanged.emit(self.text())

    def text(self) -> str:
        return self.txt_area.toPlainText().strip()

    def get_value(self) -> str:
        return self.text()

    def set_value(self, val: str):
        self._suppress_signal = True
        self.txt_area.setPlainText(val or "")
        self._suppress_signal = False

    def setText(self, val: str):
        self.set_value(val)


def create_typed_variable_input(var_def: Any, initial_value: str = "", parent=None) -> QWidget:
    """
    Factory function to create the appropriate specialized input widget
    matching the variable's type and format specifications.
    Accepts either parsed variable dict or raw variable tag string.
    """
    if isinstance(var_def, str):
        from services.template_variable_service import parse_variable_tag
        var_def = parse_variable_tag(var_def)

    v_type = var_def.get("type", "text")
    v_format = var_def.get("format_style", "full")
    v_name = (var_def.get("name") or "").strip()
    options = var_def.get("options", [])

    if v_type == "date":
        return ThaiDatePickerWidget(initial_value=initial_value, default_format=v_format, parent=parent)
    elif v_type == "time":
        return TimeVariableInputWidget(initial_value=initial_value, format_style=v_format, parent=parent)
    elif v_type == "number":
        return NumberVariableInputWidget(
            initial_value=initial_value,
            format_style=v_format,
            var_name=v_name,
            parent=parent,
        )
    elif v_type == "select":
        return SelectVariableInputWidget(options=options, initial_value=initial_value, parent=parent)
    elif v_type == "textarea":
        placeholder = f"กรอกข้อมูล {v_name}..." if v_name else "กรอกข้อความ..."
        return TextAreaVariableInputWidget(initial_value=initial_value, placeholder=placeholder, parent=parent)
    else:
        txt = QLineEdit(parent)
        txt.setObjectName("formInput")
        txt.setPlaceholderText(f"กรอกข้อมูล {v_name}..." if v_name else "กรอกข้อมูล...")
        txt.setText(initial_value)
        return txt
