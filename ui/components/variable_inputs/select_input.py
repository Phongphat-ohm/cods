"""
Select Variable Input Component
Interactive autocomplete dropdown select with substring filtering (MatchContains),
non-intrusive focus behavior, and freeform text fallback.
"""

from typing import List
from PySide6.QtWidgets import QWidget, QHBoxLayout, QComboBox, QCompleter
from PySide6.QtCore import Qt, Signal


class SelectVariableInputWidget(QWidget):
    """
    Interactive Autocomplete Select Widget:
    - Search-as-you-type autocomplete with MatchContains (does not steal focus on click)
    - Leaves empty value blank (currentIndex = -1) so placeholder shows properly
    - Allows picking from dropdown OR typing custom input freely
    - Clear button to quickly reset
    """

    textChanged = Signal(str)
    returnPressed = Signal()

    def __init__(self, options: List[str] = None, initial_value: str = "", parent=None):
        super().__init__(parent)
        self.options = [opt.strip() for opt in (options or []) if opt.strip()]
        self._suppress_signal = False
        self.init_ui(initial_value)

    def init_ui(self, initial_value: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.cmb_select = QComboBox()
        self.cmb_select.setObjectName("formInput")
        self.cmb_select.setEditable(True)
        self.cmb_select.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        for opt in self.options:
            self.cmb_select.addItem(opt)

        # Explicitly clear default selection so empty initial_value never pre-selects options[0]
        self.cmb_select.setCurrentIndex(-1)

        line_edit = self.cmb_select.lineEdit()
        if self.options:
            line_edit.setPlaceholderText("พิมพ์ค้นหา หรือกดลูกศรเพื่อเลือกจากรายการ...")
        else:
            line_edit.setPlaceholderText("พิมพ์ข้อความ...")
        line_edit.setClearButtonEnabled(True)

        # Autocomplete Completer with MatchContains and unified theme popup
        self.completer = QCompleter(self.options, self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        popup = self.completer.popup()
        if popup is not None:
            popup.setObjectName("autocompleteList")
        self.cmb_select.setCompleter(self.completer)

        if initial_value:
            self.set_value(initial_value)
        else:
            self.cmb_select.setEditText("")

        self.cmb_select.currentTextChanged.connect(self._on_text_changed)
        line_edit.returnPressed.connect(self.returnPressed.emit)

        layout.addWidget(self.cmb_select, 1)

    def _on_text_changed(self, text: str):
        if not self._suppress_signal:
            self.textChanged.emit(text)

    def text(self) -> str:
        return self.cmb_select.currentText().strip()

    def get_value(self) -> str:
        return self.text()

    def set_value(self, val: str):
        self._suppress_signal = True
        clean = val or ""
        if not clean:
            self.cmb_select.setCurrentIndex(-1)
            self.cmb_select.setEditText("")
        else:
            idx = self.cmb_select.findText(clean)
            if idx >= 0:
                self.cmb_select.setCurrentIndex(idx)
            else:
                self.cmb_select.setCurrentIndex(-1)
                self.cmb_select.setEditText(clean)
        self._suppress_signal = False

    def setText(self, val: str):
        self.set_value(val)
