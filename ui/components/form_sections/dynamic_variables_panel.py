"""
Dynamic Template Variables Panel Component.
Automatically scans active Word template and user paragraph cards for custom variable tags,
renders specialized typed input widgets, and coordinates bi-directional real-time synchronization.
"""

import os
import re
from typing import Dict, Any, List, Optional

from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLayout
)
from PySide6.QtCore import Qt, Signal, QTimer
import shiboken6

from services.docx_service import (
    extract_and_categorize_template_variables,
    FORBIDDEN_CONTROL_KEYWORDS,
    validate_template_variable,
)
from services.template_variable_service import parse_variable_tag, get_variable_replace_pattern
from services.icon_service import get_icon, get_pixmap
from ui.components.typed_variable_input import create_typed_variable_input
from ui.components.paragraph_card import ParagraphCard
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_CARD_SURFACE


def _clear_layout_recursive(layout: QLayout):
    """Recursively remove and schedule deletion of all widgets & nested layouts (prevents ghost widget leaks)."""
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        w = item.widget()
        if w is not None:
            w.hide()
            w.deleteLater()
        else:
            sub_layout = item.layout()
            if sub_layout is not None:
                _clear_layout_recursive(sub_layout)
                sub_layout.deleteLater()


class DynamicVariablesPanel(QFrame):
    """Component for dynamically detected template variables and inputs."""

    values_applied = Signal(int)  # Number of modified paragraphs
    variable_changed = Signal(str, str)  # var_name, new_val

    def __init__(self, parent: Optional[QFrame] = None):
        super().__init__(parent)
        self.dynamic_inputs: Dict[str, Any] = {}
        self._current_var_names: List[str] = []
        self._syncing_from_card: bool = False
        self.init_ui()

    def init_ui(self):
        self.setObjectName("previewCalloutBox")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 16)
        lay.setSpacing(10)

        # Compact Header Bar
        h_head = QHBoxLayout()
        h_head.setSpacing(10)
        lbl_ico = QLabel()
        lbl_ico.setPixmap(get_pixmap("tag", color=COLOR_PRIMARY, size=18))
        h_head.addWidget(lbl_ico)

        v_t = QVBoxLayout()
        v_t.setSpacing(2)
        self.lbl_title = QLabel("ตัวแปรในแม่แบบ")
        self.lbl_title.setObjectName("sectionHeaderTitle")
        self.lbl_desc = QLabel(
            "กรอกข้อมูลด้านล่าง (ซิงค์กับกล่องตัวแปรใต้ย่อหน้าแบบเรียลไทม์) กด Enter หรือปุ่มด้านขวาเพื่อแทนที่ในข้อความ"
        )
        self.lbl_desc.setObjectName("helperText")
        self.lbl_desc.setWordWrap(True)
        v_t.addWidget(self.lbl_title)
        v_t.addWidget(self.lbl_desc)
        h_head.addLayout(v_t, 1)

        self.btn_apply = QPushButton("แทนที่ในข้อความทั้งหมด")
        self.btn_apply.setObjectName("primaryButtonSmall")
        self.btn_apply.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply.setIcon(get_icon("check", color=COLOR_CARD_SURFACE, size=14))
        self.btn_apply.setToolTip("นำค่าที่กรอกทั้งหมดไปแทนที่ในข้อความย่อหน้าทันที (Enter)")
        h_head.addWidget(self.btn_apply)
        lay.addLayout(h_head)

        self.inputs_box = QVBoxLayout()
        self.inputs_box.setSpacing(10)
        lay.addLayout(self.inputs_box)
        self.setVisible(False)

    def scan_and_update(
        self,
        paragraph_cards: List[ParagraphCard],
        doc_type: str = "report",
        tpl_path: Optional[str] = None,
    ):
        """
        Scan all paragraph cards and active Word template for custom variables.
        Only rebuilds widgets when the detected variable set actually changes,
        and recursively deletes old nested layouts/widgets to prevent leaks.
        """
        is_compromise = (doc_type == "compromise")

        # 1. Extract variables from all paragraph cards
        card_vars = set()
        for card in paragraph_cards:
            txt = card.get_text() if hasattr(card, "get_text") else ""
            if txt:
                matches = re.findall(
                    r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
                    txt,
                )
                for m1, m2, m3 in matches:
                    tag = (m1 or m2 or m3).strip()
                    clean_tag = tag.lstrip("#/").strip()
                    clean_tag = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", clean_tag).strip()
                    if clean_tag and clean_tag not in FORBIDDEN_CONTROL_KEYWORDS and not clean_tag.startswith(("#", "/")):
                        valid, _ = validate_template_variable(clean_tag)
                        if valid:
                            card_vars.add(clean_tag)

        # 2. Extract variables from active Word template
        docx_vars = set()
        if tpl_path and os.path.exists(tpl_path):
            try:
                res = extract_and_categorize_template_variables(tpl_path)
                docx_vars = set(res.get("custom_variables", []))
            except Exception:
                pass

        custom_vars = card_vars.union(docx_vars)

        # 3. Filter out system-reserved variables already handled in dedicated sections
        if is_compromise:
            comp_handled = {
                "case_black_no", "case_red_no", "case_subject", "refund_total",
                "full_date", "d", "day", "date", "month", "year", "court",
                "court_name", "judge_1_name", "judge_2_name", "plaintiff_name", "defendant_name",
                "hearing_date",
            }
            custom_vars = custom_vars - comp_handled
        else:
            report_handled = {
                "case_black_no", "case_red_no", "court_name", "court", "ชื่อศาล",
                "case_type", "hearing_purpose", "appointment_date", "appointment_reason",
                "appointment_purpose", "นัดมาทำไม", "day", "d", "date", "month", "year",
                "hearing_date", "hearing_time", "plaintiff_name", "defendant_name",
                "judge_1_name", "judge_2_name", "judge_๑_name", "judge_๒_name",
                "signatories", "attendees_summary", "paragraphs", "position",
                "owner_name", "owner_position",
            }
            custom_vars = custom_vars - report_handled

        sorted_vars = sorted(list(custom_vars))

        # 4. If no custom variables found, cleanly clear and hide
        if not sorted_vars:
            if self._current_var_names or self.inputs_box.count():
                _clear_layout_recursive(self.inputs_box)
                self.dynamic_inputs.clear()
                self._current_var_names = []
            self.setVisible(False)
            return

        # 5. Diff check: if variable set hasn't changed, keep existing inputs intact (no focus loss!)
        if sorted_vars == self._current_var_names and self.dynamic_inputs:
            self.setVisible(True)
            return

        # 6. Preserve existing typed values and sync from paragraph cards
        current_values = {}
        for var, edt in self.dynamic_inputs.items():
            if shiboken6.isValid(edt):
                current_values[var] = edt.get_value() if hasattr(edt, "get_value") else edt.text().strip()

        for card in paragraph_cards:
            if hasattr(card, "chip_components"):
                for c_var, comp in card.chip_components.items():
                    if shiboken6.isValid(comp):
                        v = comp.get_value()
                        if v and not current_values.get(c_var):
                            current_values[c_var] = v

        # 7. Recursively clear old widgets/layouts before rebuilding
        _clear_layout_recursive(self.inputs_box)
        self.dynamic_inputs.clear()
        self._current_var_names = sorted_vars

        # 8. Generate rows (2 per row)
        row_layout = None
        for i, var_name in enumerate(sorted_vars):
            if i % 2 == 0:
                row_layout = QHBoxLayout()
                row_layout.setSpacing(14)
                self.inputs_box.addLayout(row_layout)

            v_col = QVBoxLayout()
            v_col.setSpacing(4)

            parsed = parse_variable_tag(var_name)
            display_label = parsed["name"] or var_name

            lbl = QLabel(display_label)
            lbl.setObjectName("fieldLabel")
            v_col.addWidget(lbl)

            editor = create_typed_variable_input(parsed, current_values.get(var_name, ""), self)

            if hasattr(editor, "value_changed"):
                editor.value_changed.connect(lambda val, v=var_name: self._emit_var_changed(v, val))
            elif hasattr(editor, "textChanged"):
                editor.textChanged.connect(lambda val, v=var_name: self._emit_var_changed(v, val))

            # Wire Enter key to apply button as advertised
            if hasattr(editor, "returnPressed"):
                editor.returnPressed.connect(self.btn_apply.click)

            v_col.addWidget(editor)
            self.dynamic_inputs[var_name] = editor

            if row_layout is not None:
                row_layout.addLayout(v_col, 1)

        if len(sorted_vars) % 2 != 0 and row_layout is not None:
            row_layout.addStretch(1)

        self.setVisible(True)

    def _emit_var_changed(self, var_name: str, val: str):
        if not self._syncing_from_card:
            self.variable_changed.emit(var_name, val)

    def apply_dynamic_values_to_paragraph_cards(self, paragraph_cards: List[ParagraphCard]):
        replacements = {}
        for var, edt in self.dynamic_inputs.items():
            if not shiboken6.isValid(edt):
                continue
            val = edt.get_value() if hasattr(edt, "get_value") else edt.text().strip()
            if val:
                replacements[var] = val
                base_n = parse_variable_tag(var)["name"]
                replacements[base_n] = val

        for card in paragraph_cards:
            if hasattr(card, "chip_components"):
                for var, comp in card.chip_components.items():
                    if not shiboken6.isValid(comp):
                        continue
                    val = comp.get_value()
                    if val and var not in replacements:
                        replacements[var] = val
                        base_n = getattr(comp, "base_name", parse_variable_tag(var)["name"])
                        replacements[base_n] = val

        if not replacements:
            return

        count_modified = 0
        for card in paragraph_cards:
            text = card.get_text()
            original = text
            for var, val in replacements.items():
                base_n = parse_variable_tag(var)["name"]
                pat = get_variable_replace_pattern(base_n)
                text = pat.sub(val, text)
            if text != original:
                card.set_text(text)
                count_modified += 1

        if count_modified > 0 and shiboken6.isValid(self) and shiboken6.isValid(self.btn_apply):
            self.btn_apply.setText(f"แทนที่เรียบร้อย ({count_modified} ย่อหน้า)")
            self.btn_apply.setStyleSheet(
                f"background-color: {COLOR_SUCCESS}; color: {COLOR_CARD_SURFACE}; "
                f"border: 2px solid {COLOR_SUCCESS}; border-radius: 5px; padding: 5px 12px; font-weight: 600;"
            )
            QTimer.singleShot(2000, self._restore_apply_btn)
            self.values_applied.emit(count_modified)

    def _restore_apply_btn(self):
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.btn_apply):
            return
        self.btn_apply.setStyleSheet("")
        self.btn_apply.setText("แทนที่ในข้อความทั้งหมด")

    def get_dynamic_values(self) -> Dict[str, str]:
        values = {}
        for var, edt in self.dynamic_inputs.items():
            if not shiboken6.isValid(edt):
                continue
            val = edt.get_value() if hasattr(edt, "get_value") else edt.text().strip()
            if val:
                values[var] = val
                base_n = parse_variable_tag(var)["name"]
                values[base_n] = val
        return values

    def sync_var_from_card(self, var_name: str, new_val: str):
        """Synchronize variable value from card chip to panel input field without signal bounce."""
        if var_name in self.dynamic_inputs:
            comp = self.dynamic_inputs[var_name]
            if not shiboken6.isValid(comp):
                return
            cur = comp.get_value() if hasattr(comp, "get_value") else comp.text()
            if cur != new_val:
                self._syncing_from_card = True
                try:
                    if hasattr(comp, "set_value"):
                        comp.set_value(new_val)
                    elif hasattr(comp, "setText"):
                        comp.setText(new_val)
                finally:
                    self._syncing_from_card = False
