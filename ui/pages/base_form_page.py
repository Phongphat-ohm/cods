"""
Base class for Step 4 Workflow Form Pages.
Consolidates header bar (DocTypeQuickSwitchBar + single change-case button),
stepper tabs, scroll containers, bottom action bars, dynamic variable replacement,
Word template validation/recovery, and docx generation with WaitCursor & PermissionError handling.
"""

import os
import re
from typing import List, Dict, Any, Optional, Tuple, Callable

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QMessageBox, QApplication
)
from PySide6.QtCore import Qt, Signal

from services import storage_service
from services.icon_service import get_icon
from services.template_variable_service import (
    parse_variable_tag, get_variable_replace_pattern, parse_thai_date_components
)
from ui.components.doc_type_quick_switch import DocTypeQuickSwitchBar
from ui.theme import COLOR_PRIMARY


class BaseFormPage(QWidget):
    """Shared base widget for CODS Step 4 document form pages."""

    back_to_doc_type_requested = Signal()
    back_to_table_requested = Signal()
    court_saved_as_default = Signal(str)
    quick_switch_doc_type_requested = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.form_section: int = 0
        self._is_dirty: bool = False
        self._suppress_dirty: bool = False

    # -------------------------------------------------------------------------
    # Dirty State Tracking
    # -------------------------------------------------------------------------
    def mark_dirty(self):
        """Mark the current form as having user modifications."""
        if not self._suppress_dirty:
            self._is_dirty = True

    def reset_dirty(self):
        """Clear dirty state after loading a fresh case row."""
        self._is_dirty = False

    def _begin_load(self):
        self._suppress_dirty = True

    def _end_load(self):
        self._suppress_dirty = False
        self._is_dirty = False

    def _connect_dirty_signals(self, *widgets):
        """Wire common change signals on input widgets to mark_dirty()."""
        for w in widgets:
            if w is None:
                continue
            if hasattr(w, "textChanged"):
                w.textChanged.connect(lambda *_args: self.mark_dirty())
            elif hasattr(w, "toggled"):
                w.toggled.connect(lambda *_args: self.mark_dirty())
            elif hasattr(w, "currentTextChanged"):
                w.currentTextChanged.connect(lambda *_args: self.mark_dirty())

    # -------------------------------------------------------------------------
    # Shared UI Builders (Zero Inline QSS)
    # -------------------------------------------------------------------------
    def _build_header_bar(self, title_text: str, current_doc_type: str) -> QHBoxLayout:
        """Build the Step 4 header with DocTypeQuickSwitchBar and a single change-case button."""
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        self.lbl_page_title = QLabel(title_text)
        self.lbl_page_title.setObjectName("stepPageTitle")
        header_layout.addWidget(self.lbl_page_title)
        header_layout.addStretch()

        self.quick_switch_bar = DocTypeQuickSwitchBar(current_doc_type, self)
        self.quick_switch_bar.switch_requested.connect(self.quick_switch_doc_type_requested.emit)
        header_layout.addWidget(self.quick_switch_bar)

        self.btn_back_table = QPushButton("เปลี่ยนคดี")
        self.btn_back_table.setObjectName("secondaryButton")
        self.btn_back_table.setIcon(get_icon("rotate-ccw", color=COLOR_PRIMARY, size=15))
        self.btn_back_table.setToolTip("กลับไปยังตารางเลือกคดี")
        self.btn_back_table.clicked.connect(self.back_to_table_requested.emit)
        header_layout.addWidget(self.btn_back_table)
        return header_layout

    def _build_stepper_bar(
        self, tabs: List[Tuple[str, str, int]]
    ) -> Tuple[QHBoxLayout, List[QPushButton]]:
        """Build section stepper tab buttons from (label, icon_name, section_index) tuples."""
        stepper_bar = QHBoxLayout()
        stepper_bar.setSpacing(10)
        buttons: List[QPushButton] = []
        for label, icon_name, sec_idx in tabs:
            btn = QPushButton(label)
            btn.setObjectName("stepperTabButton")
            btn.setIcon(get_icon(icon_name, color=COLOR_PRIMARY, size=16))
            btn.clicked.connect(lambda _checked=False, idx=sec_idx: self.set_form_section(idx))
            stepper_bar.addWidget(btn)
            buttons.append(btn)
        return stepper_bar, buttons

    def _build_scroll_section(
        self,
        margins: Tuple[int, int, int, int] = (18, 16, 18, 16),
        spacing: int = 16,
        horizontal_off: bool = False,
    ) -> Tuple[QScrollArea, QVBoxLayout]:
        """Create a resizable scroll area with a vertical layout container."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("scrollArea")
        if horizontal_off:
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(*margins)
        container_layout.setSpacing(spacing)
        scroll.setWidget(container)
        return scroll, container_layout

    def _build_bottom_bar(
        self,
        back_text: str,
        back_callback: Callable,
        back_tooltip: str = "",
        primary_text: str = "",
        primary_callback: Optional[Callable] = None,
        primary_tooltip: str = "",
        primary_object_name: str = "primaryButtonLarge",
        primary_icon: str = "arrow-right",
        extra_right_buttons: Optional[List[QPushButton]] = None,
    ) -> Tuple[QHBoxLayout, QPushButton, Optional[QPushButton]]:
        """Build a standardized section footer bar with left Back and right Primary buttons."""
        bar = QHBoxLayout()
        bar.setSpacing(10)

        btn_back = QPushButton(back_text)
        btn_back.setObjectName("secondaryButton")
        btn_back.setIcon(get_icon("arrow-left", color=COLOR_PRIMARY, size=15))
        if back_tooltip:
            btn_back.setToolTip(back_tooltip)
        btn_back.clicked.connect(back_callback)
        bar.addWidget(btn_back)
        bar.addStretch()

        if extra_right_buttons:
            for extra_btn in extra_right_buttons:
                bar.addWidget(extra_btn)

        btn_primary = None
        if primary_text and primary_callback is not None:
            btn_primary = QPushButton(primary_text)
            btn_primary.setObjectName(primary_object_name)
            btn_primary.setIcon(get_icon(primary_icon, color="#ffffff", size=16))
            if primary_tooltip:
                btn_primary.setToolTip(primary_tooltip)
            btn_primary.clicked.connect(primary_callback)
            bar.addWidget(btn_primary)

        return bar, btn_back, btn_primary

    def _polish_stepper_tabs(self, buttons: List[QPushButton], active_idx: int):
        """Update active property on stepper tab buttons and re-polish styles."""
        for i, btn in enumerate(buttons):
            btn.setProperty("active", i == active_idx)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _hide_autocomplete_popups(self):
        """Hide any open autocomplete popups when leaving the page."""
        for attr in ("txt_case_type", "txt_compromise_subject"):
            w = getattr(self, attr, None)
            if w is not None and hasattr(w, "hide_popup"):
                w.hide_popup()

    # -------------------------------------------------------------------------
    # Validation, Template Recovery & Document Generation Helpers
    # -------------------------------------------------------------------------
    def _validate_date_or_warn(
        self,
        raw_date: str,
        target_section: int = 0,
        focus_widget: Optional[QWidget] = None,
    ) -> Optional[Tuple[str, str, str]]:
        """Validate a Thai date string; warn and focus widget if incomplete."""
        d, m, y = parse_thai_date_components(raw_date)
        if not (d and m and y):
            QMessageBox.warning(
                self,
                "รูปแบบวันที่ไม่ถูกต้องหรือกรอกไม่ครบ",
                "กรุณากรอกวันที่ให้ครบทั้ง วัน เดือน และ พ.ศ.\n\n"
                "ตัวอย่างรูปแบบที่รองรับ:\n"
                "• 18 ธันวาคม 2569\n"
                "• 18 ธ.ค. 69\n"
                "• 18/12/2569 หรือ 18/12/69",
            )
            self.set_form_section(target_section)
            if focus_widget is not None:
                focus_widget.setFocus()
                if hasattr(focus_widget, "selectAll"):
                    focus_widget.selectAll()
            return None
        return d, m, y

    def _check_and_offer_template_recovery(
        self,
        tpl_path: str,
        tpl_key: str,
        get_path_fn: Callable[[], Optional[str]],
    ) -> Optional[str]:
        """Validate Word template before generation; offer safe backup-and-restore if invalid."""
        from services.template_recovery_service import validate_word_template, restore_word_template

        v_res = validate_word_template(tpl_path, tpl_key)
        if v_res["valid"] or v_res.get("status_level") != "error":
            return tpl_path

        missing_items = []
        for ml in v_res.get("missing_loops", []):
            missing_items.append(f"• {ml['issue']} ({ml['start_tag']} ... {ml['end_tag']})")
        for mr in v_res.get("missing_required", []):
            missing_items.append(f"• {mr['tag']} ({mr['description']})")
        for se in v_res.get("syntax_errors", []):
            missing_items.append(f"• {se}")
        missing_text = "\n".join(missing_items) if missing_items else v_res["status_message"]

        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle("แม่แบบเอกสารไม่สมบูรณ์")
        msg.setText(
            f"ไฟล์แม่แบบ '{v_res['filename']}' ตรวจพบข้อผิดพลาดที่ไม่สามารถสร้างเอกสารได้:\n\n"
            f"{missing_text}\n\n"
            "ท่านต้องการกู้คืนแม่แบบเป็นค่าเริ่มต้นของระบบหรือไม่?\n"
            "(ระบบจะสำรองไฟล์เดิมไว้ในโฟลเดอร์ templates/backup/ ให้อัตโนมัติ)"
        )
        btn_restore = msg.addButton("กู้คืนแม่แบบเริ่มต้น", QMessageBox.ButtonRole.AcceptRole)
        btn_cancel = msg.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
        msg.setDefaultButton(btn_cancel)
        msg.exec()

        if msg.clickedButton() != btn_restore:
            return None

        ok, restore_msg, _bkp = restore_word_template(v_res["filename"])
        if not ok:
            QMessageBox.critical(self, "กู้คืนแม่แบบไม่สำเร็จ", restore_msg)
            return None

        QMessageBox.information(self, "กู้คืนแม่แบบสำเร็จ", f"{restore_msg}\n\nระบบจะดำเนินการสร้างเอกสารต่อทันที")
        refreshed = get_path_fn()
        return refreshed if (refreshed and os.path.exists(refreshed)) else tpl_path

    def _collect_paragraphs_with_replacements(
        self,
        paragraph_cards: list,
        dyn_replacements: Dict[str, str],
    ) -> List[str]:
        """Collect paragraph texts with card-level values taking precedence over global values."""
        regular, after_comp = self._collect_split_paragraphs_with_replacements(paragraph_cards, dyn_replacements)
        return regular + after_comp

    def _collect_split_paragraphs_with_replacements(
        self,
        paragraph_cards: list,
        dyn_replacements: Dict[str, str],
    ) -> Tuple[List[str], List[str]]:
        """
        Collect paragraph texts split into:
          - regular_paragraphs: normal user/template paragraphs (inserted in {#paragraphs} loop)
          - after_compromise_paragraphs: button 1 / button 2 preset cards (inserted right after
            'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้...' in user-dragged order)
        """
        after_comp_keys = {"reduce_attorney_fee", "reduce_attorney_and_cost"}
        regular_paragraphs: List[str] = []
        after_compromise_paragraphs: List[str] = []

        for card in paragraph_cards:
            txt = card.get_text()
            if not txt:
                continue

            card_vals: Dict[str, str] = {}
            if hasattr(card, "chip_components"):
                for c_var, comp in card.chip_components.items():
                    val = comp.get_value()
                    if val:
                        card_vals[c_var] = val
            elif hasattr(card, "var_inputs"):
                for c_var, inp in card.var_inputs.items():
                    val = inp.text().strip() if hasattr(inp, "text") else getattr(inp, "get_value", lambda: "")()
                    if val:
                        card_vals[c_var] = val

            # Card-specific values take precedence over global dynamic values
            combined_replacements: Dict[str, str] = {
                **{k: v for k, v in dyn_replacements.items() if v},
                **card_vals,
            }

            for var_name, val in combined_replacements.items():
                if val:
                    base_n = parse_variable_tag(var_name)["name"]
                    pat = get_variable_replace_pattern(base_n)
                    txt = pat.sub(lambda _m, replacement=val: replacement, txt)

            if getattr(card, "preset_key", None) in after_comp_keys:
                after_compromise_paragraphs.append(txt)
            else:
                regular_paragraphs.append(txt)

        return regular_paragraphs, after_compromise_paragraphs

    def _inject_custom_variables(
        self,
        data: Dict[str, Any],
        dyn_replacements: Dict[str, str],
        paragraph_cards: Optional[list] = None,
    ):
        """Inject dynamic & card-level variables into docx context using both raw tag and base name."""
        for var_name, val in dyn_replacements.items():
            if val:
                data[var_name] = val
                data[parse_variable_tag(var_name)["name"]] = val
        if paragraph_cards:
            for card in paragraph_cards:
                if hasattr(card, "chip_components"):
                    for c_var, comp in card.chip_components.items():
                        val = comp.get_value()
                        if val:
                            data[c_var] = val
                            data[parse_variable_tag(c_var)["name"]] = val

    def _run_docx_generation(
        self,
        generate_fn: Callable[[str, str, Dict[str, Any]], Any],
        tpl_path: str,
        save_path: str,
        data: Dict[str, Any],
        doc_label: str,
    ) -> Optional[str]:
        """Run docx generation with WaitCursor, PermissionError handling, and Thai success dialog."""
        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                result = generate_fn(tpl_path, save_path, data)
            finally:
                while QApplication.overrideCursor():
                    QApplication.restoreOverrideCursor()

            out_path = result if isinstance(result, str) and result else save_path

            msg = QMessageBox(self)
            msg.setWindowTitle("สร้างเอกสารสำเร็จ")
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setText(f"สร้าง{doc_label}เรียบร้อยแล้ว\n\nตำแหน่งไฟล์:\n{out_path}")
            btn_open = msg.addButton("เปิดโฟลเดอร์ไฟล์", QMessageBox.ButtonRole.ActionRole)
            btn_close = msg.addButton("ปิด", QMessageBox.ButtonRole.AcceptRole)
            msg.setDefaultButton(btn_close)
            msg.exec()

            if msg.clickedButton() == btn_open:
                storage_service.reveal_file_in_explorer(out_path)
            return out_path
        except PermissionError:
            QMessageBox.critical(
                self,
                "ไม่สามารถบันทึกเอกสารได้",
                f"ไม่สามารถเขียนทับไฟล์ได้:\n{save_path}\n\n"
                "กรุณาปิดโปรแกรม Microsoft Word ที่เปิดไฟล์นี้อยู่ แล้วลองใหม่อีกครั้ง",
            )
            return None
        except Exception as e:
            QMessageBox.critical(
                self,
                "เกิดข้อผิดพลาด",
                f"ไม่สามารถสร้าง{doc_label}ได้:\n{str(e)}",
            )
            return None

    # -------------------------------------------------------------------------
    # Shared Paragraph & Dynamic Variable Sync Helpers
    # -------------------------------------------------------------------------
    def _get_active_dynamic_variables_panel(self):
        """Return the active DynamicVariablesPanel for the current form / doc_type."""
        if getattr(self, "doc_type", None) == "compromise" and hasattr(self, "dynamic_variables_panel_comp"):
            return self.dynamic_variables_panel_comp
        return getattr(self, "dynamic_variables_panel", None)

    def handle_add_paragraph_from_template(self):
        """Open TemplateSelectDialog and append the chosen template as a new paragraph card."""
        from ui.dialogs.template_select_dialog import TemplateSelectDialog

        dlg = TemplateSelectDialog(self)
        if dlg.exec() and dlg.selected_content:
            self.add_paragraph_card(dlg.selected_content)

    def apply_dynamic_values_to_paragraph_cards(self):
        """Apply global dynamic variable values to all paragraph cards and re-scan."""
        panel = self._get_active_dynamic_variables_panel()
        cards = getattr(self, "paragraph_cards", [])
        if panel is not None:
            panel.apply_dynamic_values_to_paragraph_cards(cards)
        if hasattr(self, "scan_and_update_dynamic_fields"):
            self.scan_and_update_dynamic_fields()

    def _sync_var_to_cards(self, var_name: str, new_val: str):
        """Propagate a dynamic variable edit from the panel into matching paragraph card chips."""
        for card in getattr(self, "paragraph_cards", []):
            if hasattr(card, "chip_components") and var_name in card.chip_components:
                comp = card.chip_components[var_name]
                if comp.get_value() != new_val:
                    comp.set_value(new_val)

    def _sync_var_from_card(self, var_name: str, new_val: str):
        """Propagate a chip variable edit from a paragraph card back into the active panel."""
        panel = self._get_active_dynamic_variables_panel()
        if panel is not None:
            panel.sync_var_from_card(var_name, new_val)

    def _confirm_with_summary_dialog(
        self,
        doc_type: str,
        summary_payload: Dict[str, Any],
        summary_section_index: int = 3,
    ) -> bool:
        """
        Show the unified pre-generation DocumentSummaryDialog with completeness validation.
        If the user is already on the inline summary tab (form_section == summary_section_index),
        skip the redundant modal dialog and return True directly.
        If user clicks an Edit/Fix button, switches straight to that section and returns False.
        Returns True only when user confirms generating the Word document.
        """
        if self.form_section == summary_section_index:
            return True

        from ui.dialogs.doc_summary_dialog import DocumentSummaryDialog
        dlg = DocumentSummaryDialog(doc_type, summary_payload, self)
        accepted = bool(dlg.exec())
        if not accepted and dlg.jump_to_section is not None and hasattr(self, "set_form_section"):
            self.set_form_section(dlg.jump_to_section)
        return accepted

    def handle_check_or_recover_template(self, tpl_key: str = "report"):
        """Open TemplateRecoveryDialog pre-selected to tpl_key and refresh variables."""
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog(self, initial_tpl_key=tpl_key)
        dlg.exec()
        if hasattr(self, "scan_and_update_dynamic_fields"):
            self.scan_and_update_dynamic_fields()

    @staticmethod
    def _sanitize_filename_part(value: str) -> str:
        return re.sub(r'[\\/*?:"<>|]', "-", value) if value else "ไม่ระบุเลขคดี"
