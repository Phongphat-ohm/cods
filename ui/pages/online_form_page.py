"""
Step 4 (Online): 3-Section Sequential Wizard Workflow for Online Court Proceedings Report
Section 1: Case Information & Bench Judges Pairing
Section 2: Online Platform & Signatories / Attendees Ordering
Section 3: Optional Paragraphs & Online Word Document Generator (.docx)
"""

import os
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QMessageBox,
    QStackedWidget, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Signal

from constants import DEFAULT_CASE_TYPES
from services.docx_service import (
    generate_online_report_docx,
    format_online_attendees_summary
)
from services import storage_service
from services.icon_service import get_icon
from ui.components.online_signatories_manager import OnlineSignatoriesManagerWidget
from ui.components.form_sections import (
    CaseInfoSectionWidget,
    BenchPairingWidget,
    ParagraphsSectionWidget,
    DynamicVariablesPanel,
    InlineDocumentSummaryWidget,
)
from ui.components.paragraph_card import ParagraphCard
from ui.pages.base_form_page import BaseFormPage
from ui.theme import COLOR_PRIMARY


class OnlineFormPage(BaseFormPage):
    """Step 4: Dedicated 3-section form for Online Court Proceedings Report."""

    bench_manager_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc_type: str = "online_report"
        self.case_types_list: List[str] = list(DEFAULT_CASE_TYPES)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 18, 28, 18)
        layout.setSpacing(12)

        # -------------------------------------------------------------
        # Header Bar (DocTypeQuickSwitchBar + single change-case button)
        # -------------------------------------------------------------
        layout.addLayout(
            self._build_header_bar("ขั้นตอนที่ 4: จัดทำรายงานกระบวนพิจารณาออนไลน์", self.doc_type)
        )

        # -------------------------------------------------------------
        # Section Stepper Tabs
        # -------------------------------------------------------------
        stepper_bar, tab_buttons = self._build_stepper_bar([
            ("1. ข้อมูลคดีและองค์คณะ", "file-text", 0),
            ("2. รายชื่อผู้มาศาลออนไลน์", "users", 1),
            ("3. ย่อหน้าเพิ่มเติม", "scale", 2),
            ("4. ตรวจสอบและสร้างเอกสาร", "check-circle", 3),
        ])
        self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3, self.btn_sec_tab4 = tab_buttons
        layout.addLayout(stepper_bar)

        # -------------------------------------------------------------
        # Sub Stacked Widget (3 Sequential Sections)
        # -------------------------------------------------------------
        self.form_sub_stack = QStackedWidget()
        self.form_sub_stack.setObjectName("formSubStack")

        # SUB-PAGE 0: Case Info & Bench
        self.page_sec1 = QWidget()
        sec1_vbox = QVBoxLayout(self.page_sec1)
        sec1_vbox.setContentsMargins(0, 0, 0, 0)
        sec1_vbox.setSpacing(12)

        scroll_sec1, lay_sec1 = self._build_scroll_section(margins=(18, 16, 18, 16), spacing=18)

        self.case_info_widget = CaseInfoSectionWidget(self.case_types_list, self)
        self.case_info_widget.court_saved_as_default.connect(self.court_saved_as_default.emit)
        lay_sec1.addWidget(self.case_info_widget)

        self.bench_widget = BenchPairingWidget(self)
        self.bench_widget.bench_manager_requested.connect(self.bench_manager_requested.emit)
        lay_sec1.addWidget(self.bench_widget)
        lay_sec1.addStretch()

        sec1_vbox.addWidget(scroll_sec1, 1)

        sec1_bottom, _btn_sec1_back, self.btn_sec1_next = self._build_bottom_bar(
            back_text="กลับตารางเลือกคดี",
            back_callback=self.back_to_table_requested.emit,
            back_tooltip="กลับไปยังตารางเลือกคดี",
            primary_text="ต่อไป: รายชื่อผู้มาศาลออนไลน์",
            primary_callback=self.handle_next_to_attendees,
            primary_tooltip="ไปยังแท็บถัดไป [Alt+→]",
        )
        sec1_vbox.addLayout(sec1_bottom)
        self.form_sub_stack.addWidget(self.page_sec1)

        # SUB-PAGE 1: Online Signatories
        self.page_sec2 = QWidget()
        sec2_vbox = QVBoxLayout(self.page_sec2)
        sec2_vbox.setContentsMargins(0, 0, 0, 0)
        sec2_vbox.setSpacing(10)

        scroll_sec2, lay_sec2 = self._build_scroll_section(
            margins=(12, 8, 12, 8), spacing=8, horizontal_off=True
        )

        self.signatories_widget = OnlineSignatoriesManagerWidget()
        self.signatories_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay_sec2.addWidget(self.signatories_widget, 1)

        sec2_vbox.addWidget(scroll_sec2, 1)

        sec2_bottom, _btn_sec2_back, _btn_sec2_next = self._build_bottom_bar(
            back_text="ย้อนกลับ: ข้อมูลคดี",
            back_callback=lambda: self.set_form_section(0),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="ต่อไป: ย่อหน้ากระบวนพิจารณา",
            primary_callback=lambda: self.set_form_section(2),
            primary_tooltip="ไปยังแท็บถัดไป [Alt+→]",
        )
        sec2_vbox.addLayout(sec2_bottom)
        self.form_sub_stack.addWidget(self.page_sec2)

        # SUB-PAGE 2: Paragraphs & Generate
        self.page_sec3 = QWidget()
        sec3_vbox = QVBoxLayout(self.page_sec3)
        sec3_vbox.setContentsMargins(0, 0, 0, 0)
        sec3_vbox.setSpacing(12)

        scroll_sec3, lay_sec3 = self._build_scroll_section(margins=(18, 16, 18, 16), spacing=14)

        self.dynamic_variables_panel = DynamicVariablesPanel(self)
        self.dynamic_variables_panel.setVisible(False)
        self.dynamic_variables_panel.btn_apply.clicked.connect(self.apply_dynamic_values_to_paragraph_cards)
        self.dynamic_variables_panel.variable_changed.connect(self._sync_var_to_cards)

        self.paragraphs_widget = ParagraphsSectionWidget(self, enable_report_presets=True)
        self.paragraphs_widget.template_select_requested.connect(self.handle_add_paragraph_from_template)
        self.paragraphs_widget.paragraphs_changed.connect(self.scan_and_update_dynamic_fields)
        self.paragraphs_widget.paragraphs_changed.connect(self.mark_dirty)
        self.paragraphs_widget.paragraphs_changed.connect(self.update_online_summary)
        self.paragraphs_widget.chip_value_changed.connect(self._sync_var_from_card)
        self.paragraphs_widget.chip_value_changed.connect(lambda *_: self.update_online_summary())
        lay_sec3.addWidget(self.paragraphs_widget)
        lay_sec3.addStretch()

        sec3_vbox.addWidget(scroll_sec3, 1)

        sec3_bottom, _btn_sec3_back, _btn_sec3_next = self._build_bottom_bar(
            back_text="ย้อนกลับ: รายชื่อผู้มาศาลออนไลน์",
            back_callback=lambda: self.set_form_section(1),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="ต่อไป: ตรวจสอบและสร้างเอกสาร",
            primary_callback=lambda: self.set_form_section(3),
            primary_tooltip="ไปยังขั้นตอนตรวจสอบและสรุปข้อมูล [Alt+→]",
        )
        sec3_vbox.addLayout(sec3_bottom)
        self.form_sub_stack.addWidget(self.page_sec3)

        # SUB-PAGE 3: Summary & Generate
        self.page_sec4_summary = QWidget()
        sec4_vbox = QVBoxLayout(self.page_sec4_summary)
        sec4_vbox.setContentsMargins(0, 0, 0, 0)
        sec4_vbox.setSpacing(12)

        scroll_sec4, lay_sec4 = self._build_scroll_section(margins=(18, 16, 18, 16), spacing=14)
        self.inline_summary_online = InlineDocumentSummaryWidget(self)
        self.inline_summary_online.edit_section_requested.connect(self.set_form_section)
        lay_sec4.addWidget(self.inline_summary_online)
        lay_sec4.addStretch()
        sec4_vbox.addWidget(scroll_sec4, 1)

        btn_check_tpl = QPushButton("ตรวจสอบ/กู้คืนแม่แบบ Word ออนไลน์")
        btn_check_tpl.setObjectName("secondaryButton")
        btn_check_tpl.setIcon(get_icon("shield", color=COLOR_PRIMARY, size=15))
        btn_check_tpl.setToolTip("ตรวจสอบความสมบูรณ์หรือกู้คืนแม่แบบ Word ออนไลน์ต้นฉบับ")
        btn_check_tpl.clicked.connect(lambda: self.handle_check_or_recover_template("online_report"))

        sec4_bottom, _btn_sec4_back, self.btn_generate = self._build_bottom_bar(
            back_text="ย้อนกลับ: ย่อหน้าเพิ่มเติม",
            back_callback=lambda: self.set_form_section(2),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="สร้างรายงานกระบวนพิจารณาออนไลน์ (.docx)",
            primary_callback=self.handle_generate_docx,
            primary_tooltip="สร้างไฟล์ Word [Ctrl+S หรือ F5]",
            primary_object_name="generateButton",
            primary_icon="file-text",
            extra_right_buttons=[btn_check_tpl],
        )
        sec4_vbox.addLayout(sec4_bottom)
        self.form_sub_stack.addWidget(self.page_sec4_summary)

        layout.addWidget(self.form_sub_stack, 1)

        # -------------------------------------------------------------
        # Backward Compatibility Field Aliases
        # -------------------------------------------------------------
        self.txt_case_black = self.case_info_widget.txt_case_black
        self.txt_case_red = self.case_info_widget.txt_case_red
        self.txt_court_name = self.case_info_widget.txt_court_name
        self.txt_case_type = self.case_info_widget.txt_case_type
        self.txt_hearing_purpose = self.case_info_widget.txt_hearing_purpose
        self.txt_day = self.case_info_widget.txt_day
        self.txt_month = self.case_info_widget.txt_month
        self.txt_year = self.case_info_widget.txt_year
        self.txt_hearing_date = self.case_info_widget.txt_hearing_date
        self.txt_time = self.case_info_widget.txt_time
        self.txt_plaintiff = self.case_info_widget.txt_plaintiff
        self.txt_defendant = self.case_info_widget.txt_defendant

        self.txt_judge1 = self.bench_widget.txt_judge1
        self.txt_judge2 = self.bench_widget.txt_judge2
        self.lbl_bench_status = self.bench_widget.lbl_bench_status

        self.group_dyn_fields = self.dynamic_variables_panel

        self._connect_dirty_signals(
            self.txt_case_black, self.txt_case_red, self.txt_court_name,
            self.txt_case_type, self.txt_hearing_purpose, self.txt_hearing_date,
            self.txt_time, self.txt_plaintiff, self.txt_defendant,
            self.txt_judge1, self.txt_judge2,
        )

    # -------------------------------------------------------------------------
    # Backward Compatibility Properties & Delegates
    # -------------------------------------------------------------------------
    @property
    def cmb_judge1(self):
        return self.bench_widget.cmb_judge1

    @property
    def paragraph_cards(self) -> List[ParagraphCard]:
        return self.paragraphs_widget.paragraph_cards

    @property
    def dynamic_inputs(self) -> Dict[str, Any]:
        return self.dynamic_variables_panel.dynamic_inputs

    # -------------------------------------------------------------------------
    # Lifecycle & Navigation Events
    # -------------------------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_judge1_completer()
        if not self.txt_court_name.text().strip():
            self.refresh_default_court()
        self.focus_first_field()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._hide_autocomplete_popups()

    def max_section_index(self) -> int:
        return 3

    def set_form_section(self, idx: int):
        idx = max(0, min(idx, self.max_section_index()))
        self.form_section = idx
        if idx == 0:
            self.form_sub_stack.setCurrentWidget(self.page_sec1)
        elif idx == 1:
            self.form_sub_stack.setCurrentWidget(self.page_sec2)
        elif idx == 2:
            self.scan_and_update_dynamic_fields()
            self.form_sub_stack.setCurrentWidget(self.page_sec3)
        elif idx == 3:
            self.scan_and_update_dynamic_fields()
            self.update_online_summary()
            self.form_sub_stack.setCurrentWidget(self.page_sec4_summary)

        self._polish_stepper_tabs(
            [self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3, self.btn_sec_tab4],
            idx,
        )
        self.focus_first_field()

    def focus_first_field(self):
        if not self.isVisible():
            return
        if self.form_section == 0:
            self.case_info_widget.focus_first_empty_field()
        elif self.form_section == 1:
            self.signatories_widget.setFocus()
        elif self.form_section == 2:
            if self.paragraph_cards:
                card0 = self.paragraph_cards[0]
                if hasattr(card0, "txt_editor"):
                    card0.txt_editor.setFocus()
                elif hasattr(card0, "txt_content"):
                    card0.txt_content.setFocus()
        elif self.form_section == 3:
            self.btn_generate.setFocus()

    def handle_next_to_attendees(self):
        self.bench_widget.confirm_bench_pair_if_needed()
        self.set_form_section(1)

    # -------------------------------------------------------------------------
    # Delegation to Sub-Components
    # -------------------------------------------------------------------------
    def update_case_types(self, new_types: List[str]):
        self.case_types_list = list(new_types)
        self.case_info_widget.update_case_types(new_types)

    def load_case_row(self, row: Dict[str, Any], mapping: Dict[str, str]):
        self._begin_load()
        try:
            self.case_info_widget.load_case_row(row, mapping)
            self.bench_widget.load_bench_data(row, mapping)
        finally:
            self._end_load()

    def save_current_court_as_default(self):
        self.case_info_widget.save_current_court_as_default()

    def refresh_default_court(self):
        self.case_info_widget.refresh_default_court()

    def refresh_judge1_completer(self):
        self.bench_widget.refresh_completers()

    def handle_judge1_changed(self, text: str):
        self.bench_widget.handle_judge1_changed(text)

    def handle_save_current_pairing(self):
        self.bench_widget.handle_save_current_pairing()

    def confirm_bench_pair_if_needed(self):
        return self.bench_widget.confirm_bench_pair_if_needed()

    def update_bench_status(self, text: str, style: str = ""):
        self.bench_widget.update_bench_status(text, style)

    def add_paragraph_card(self, initial_text: str = "") -> ParagraphCard:
        card = self.paragraphs_widget.add_paragraph_card(initial_text)
        self.scan_and_update_dynamic_fields()
        return card

    def reorder_paragraph_cards(self, src_idx: int, target_idx: int):
        self.paragraphs_widget.reorder_paragraph_cards(src_idx, target_idx)

    def move_paragraph_up(self, card: ParagraphCard):
        self.paragraphs_widget.move_paragraph_up(card)

    def move_paragraph_down(self, card: ParagraphCard):
        self.paragraphs_widget.move_paragraph_down(card)

    def delete_paragraph_card(self, card: ParagraphCard):
        self.paragraphs_widget.delete_paragraph_card(card)

    def rebuild_paragraph_layout(self):
        self.paragraphs_widget.rebuild_paragraph_layout()

    def refresh_paragraph_indices(self):
        self.paragraphs_widget.refresh_paragraph_indices()

    # -------------------------------------------------------------------------
    # Dynamic Variables Sync Logic
    # -------------------------------------------------------------------------
    def get_active_template_path(self) -> Optional[str]:
        tpl_dir = storage_service.get_templates_dir()
        if not tpl_dir or not os.path.exists(tpl_dir):
            return None

        candidates = [
            "รายงานกระบวนพิจารณาออนใลน์.docx",
            "รายงานกระบวนพิจารณาออนไลน์.docx",
            "template_online.docx",
            "online.docx",
        ]
        for c in candidates:
            p = os.path.join(tpl_dir, c)
            if os.path.exists(p):
                return p

        for f in os.listdir(tpl_dir):
            if f.endswith(".docx") and not f.startswith("~$"):
                f_lower = f.lower()
                if "ออนใลน์" in f or "ออนไลน์" in f or "online" in f_lower or "อิเล็กทรอนิกส์" in f:
                    return os.path.join(tpl_dir, f)
        return None

    def scan_and_update_dynamic_fields(self):
        tpl_path = self.get_active_template_path()
        self.dynamic_variables_panel.scan_and_update(self.paragraph_cards, self.doc_type, tpl_path)
        self.dynamic_variables_panel.setVisible(False)

    def update_online_summary(self):
        """Refresh the live inline summary & warnings card on Tab 3 for Online Report."""
        if not hasattr(self, "inline_summary_online"):
            return
        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()
        raw_paragraphs, after_comp_paragraphs = self._collect_split_paragraphs_with_replacements(
            self.paragraph_cards, dyn_replacements
        )
        signatories_data = self.signatories_widget.get_signatories()
        meeting_platform = self.signatories_widget.get_platform()
        payload = {
            **self.case_info_widget.get_case_data(),
            "hearing_date": self.case_info_widget.get_hearing_date(),
            "judge_1_name": self.txt_judge1.text().strip(),
            "judge_2_name": self.txt_judge2.text().strip(),
            "meeting_platform": meeting_platform,
            "signatories": signatories_data,
            "attendees_summary": format_online_attendees_summary(signatories_data, platform=meeting_platform),
            "paragraphs": raw_paragraphs,
            "after_compromise_paragraphs": after_comp_paragraphs,
            "early_compromise": self.paragraphs_widget.get_early_compromise_config(),
            "active_preset_labels": self.paragraphs_widget.get_active_preset_labels(),
        }
        self.inline_summary_online.update_summary("online_report", payload)

    # -------------------------------------------------------------------------
    # Document Generation
    # -------------------------------------------------------------------------
    def trigger_generate_document(self):
        self.handle_generate_docx()

    def handle_generate_docx(self):
        case_black = self.txt_case_black.text().strip()
        if not case_black:
            QMessageBox.warning(self, "ข้อมูลยังไม่ครบ", "กรุณาระบุคดีหมายเลขดำในแบบฟอร์ม")
            self.set_form_section(0)
            self.txt_case_black.setFocus()
            return

        raw_hearing_date = self.case_info_widget.get_hearing_date()
        if raw_hearing_date:
            parsed_dt = self._validate_date_or_warn(raw_hearing_date, target_section=0, focus_widget=self.txt_hearing_date)
            if parsed_dt is None:
                return
            d_val, m_val, y_val = parsed_dt
        else:
            d_val, m_val, y_val = "", "", ""

        tpl_path = self.get_active_template_path()
        if not tpl_path or not os.path.exists(tpl_path):
            tpl_dir = storage_service.get_templates_dir()
            QMessageBox.critical(
                self,
                "ไม่พบไฟล์แม่แบบ",
                f"ไม่พบไฟล์แม่แบบ Word สำหรับรายงานออนไลน์ (.docx) ในโฟลเดอร์:\n{tpl_dir}\n\n"
                "ต้องการไฟล์: 'รายงานกระบวนพิจารณาออนไลน์.docx'",
            )
            return

        tpl_path = self._check_and_offer_template_recovery(tpl_path, "online_report", self.get_active_template_path)
        if not tpl_path:
            return

        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()
        raw_paragraphs, after_comp_paragraphs = self._collect_split_paragraphs_with_replacements(
            self.paragraph_cards, dyn_replacements
        )
        early_comp_cfg = self.paragraphs_widget.get_early_compromise_config()

        signatories_data = self.signatories_widget.get_signatories()
        meeting_platform = self.signatories_widget.get_platform()
        attendees_summary = format_online_attendees_summary(signatories_data, platform=meeting_platform)

        data = {
            "case_black_no": case_black,
            "case_red_no": self.txt_case_red.text().strip(),
            "court_name": self.txt_court_name.text().strip(),
            "case_type": self.txt_case_type.text().strip(),
            "hearing_purpose": self.txt_hearing_purpose.text().strip(),
            "appointment_date": self.txt_hearing_purpose.text().strip(),
            "appointment_reason": self.txt_hearing_purpose.text().strip(),
            "appointment_purpose": self.txt_hearing_purpose.text().strip(),
            "นัดมาทำไม": self.txt_hearing_purpose.text().strip(),
            "day": d_val,
            "date": d_val,
            "month": m_val,
            "year": y_val,
            "hearing_time": self.txt_time.text().strip(),
            "plaintiff_name": self.txt_plaintiff.text().strip(),
            "defendant_name": self.txt_defendant.text().strip(),
            "judge_1_name": self.txt_judge1.text().strip(),
            "judge_2_name": self.txt_judge2.text().strip(),
            "signatories": signatories_data,
            "attendees_summary": attendees_summary,
            "paragraphs": raw_paragraphs,
            "after_compromise_paragraphs": after_comp_paragraphs,
            "early_compromise": early_comp_cfg,
        }
        self._inject_custom_variables(data, dyn_replacements, self.paragraph_cards)

        summary_payload = {
            **data,
            "hearing_date": raw_hearing_date,
            "meeting_platform": meeting_platform,
            "active_preset_labels": self.paragraphs_widget.get_active_preset_labels(),
        }
        if not self._confirm_with_summary_dialog("online_report", summary_payload):
            return

        safe_black = self._sanitize_filename_part(case_black)
        default_filename = f"รายงานกระบวนพิจารณาออนไลน์_{safe_black}.docx"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "บันทึกรายงานกระบวนพิจารณาออนไลน์ (.docx)", default_filename, "Word Document (*.docx)"
        )
        if not save_path:
            return

        out = self._run_docx_generation(
            generate_online_report_docx, tpl_path, save_path, data, "รายงานกระบวนพิจารณาออนไลน์"
        )
        if out:
            self.reset_dirty()

    def has_unsaved_content(self) -> bool:
        """Return True if the user edited the form or added non-empty paragraphs/signatories."""
        if self._is_dirty:
            return True
        if self.paragraphs_widget.is_early_compromise_enabled():
            return True
        if any(hasattr(card, "get_text") and card.get_text().strip() for card in self.paragraph_cards):
            return True
        if self.signatories_widget.get_signatories():
            return True
        return False

    def get_tutorial_steps(self):
        """Return tutorial steps for Step 4 (Online Form Page)."""
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.txt_judge1,
                title="ระบบจับคู่องค์คณะผู้พิพากษา",
                description="พิมพ์หรือเลือกชื่อผู้พิพากษาเจ้าของสำนวน เมื่อพบประวัติการจับคู่ ระบบจะเติมชื่อองค์คณะคนที่ 2 ให้อัตโนมัติ",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.btn_sec_tab2,
                title="แท็บที่ 2: รายชื่อผู้มาศาลออนไลน์",
                description="เลือกช่องทางการประชุมออนไลน์ และทำเครื่องหมายผู้เข้าร่วมผ่านระบบภาพและเสียง",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.btn_sec_tab3,
                title="แท็บที่ 3: ย่อหน้าและสร้างรายงาน",
                description="พิมพ์หรือดึงข้อความจากแม่แบบย่อหน้า และกดสร้างไฟล์ Word ออนไลน์ หรือกด Ctrl+S",
                preferred_position="bottom",
            ),
        ]
