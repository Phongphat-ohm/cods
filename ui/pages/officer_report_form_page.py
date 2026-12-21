"""
Step 4 (Officer Report): 3-Section Sequential Wizard Workflow for Form 23 (รายงานเจ้าหน้าที่ ตกลงกันได้)
Section 1: Case Information & Reporting Officer
Section 2: Optional Bottom Signatories Toggle & Signatories Manager
Section 3: Optional Report Paragraphs & Word Document Generator
"""

import os
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QMessageBox, QStackedWidget, QFileDialog,
    QSizePolicy, QCheckBox
)
from PySide6.QtCore import Qt, Signal

from constants import DEFAULT_CASE_TYPES
from services.docx_service import generate_officer_report_docx, format_attendees_summary
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.components.signatories_manager import SignatoriesManagerWidget
from ui.components.form_sections import (
    CaseInfoSectionWidget,
    OwnerInfoSectionWidget,
    ParagraphsSectionWidget,
    DynamicVariablesPanel,
    InlineDocumentSummaryWidget,
)
from ui.components.paragraph_card import ParagraphCard
from ui.pages.base_form_page import BaseFormPage
from ui.theme import COLOR_PRIMARY, COLOR_INFO


class OfficerReportFormPage(BaseFormPage):
    """Step 4 (Officer Report): 3-section modular wizard for Form 23 (รายงานเจ้าหน้าที่ ตกลงกันได้)."""

    owner_saved_as_default = Signal(str, str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc_type: str = "officer_report"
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
            self._build_header_bar(
                "ขั้นตอนที่ 4: จัดทำรายงานเจ้าหน้าที่ (ตกลงกันได้) — แบบพิมพ์ ๒๓",
                self.doc_type,
            )
        )

        # -------------------------------------------------------------
        # Section Stepper Tabs
        # -------------------------------------------------------------
        stepper_bar, tab_buttons = self._build_stepper_bar([
            ("1. ข้อมูลคดีและเจ้าหน้าที่", "file-text", 0),
            ("2. ผู้มาศาลและลายเซ็น", "users", 1),
            ("3. ย่อหน้าข้อความ", "clipboard-list", 2),
            ("4. ตรวจสอบและสร้างเอกสาร", "check-circle", 3),
        ])
        self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3, self.btn_sec_tab4 = tab_buttons
        layout.addLayout(stepper_bar)

        # -------------------------------------------------------------
        # Sub Stacked Widget (Sequential Sections)
        # -------------------------------------------------------------
        self.form_sub_stack = QStackedWidget()
        self.form_sub_stack.setObjectName("formSubStack")

        # SUB-PAGE 0: Case Info & Officer
        self.page_sec1 = QWidget()
        sec1_vbox = QVBoxLayout(self.page_sec1)
        sec1_vbox.setContentsMargins(0, 0, 0, 0)
        sec1_vbox.setSpacing(12)

        scroll_sec1, lay_sec1 = self._build_scroll_section(margins=(18, 16, 18, 16), spacing=18)

        self.case_info_widget = CaseInfoSectionWidget(self.case_types_list, self)
        self.case_info_widget.court_saved_as_default.connect(self.court_saved_as_default.emit)
        lay_sec1.addWidget(self.case_info_widget)

        self.owner_info_widget = OwnerInfoSectionWidget(self)
        self.owner_info_widget.owner_saved_as_default.connect(self.owner_saved_as_default.emit)
        lay_sec1.addWidget(self.owner_info_widget)
        lay_sec1.addStretch()

        sec1_vbox.addWidget(scroll_sec1, 1)

        sec1_bottom, _btn_sec1_back, self.btn_sec1_next = self._build_bottom_bar(
            back_text="กลับตารางเลือกคดี",
            back_callback=self.back_to_table_requested.emit,
            back_tooltip="กลับไปยังตารางเลือกคดี",
            primary_text="ต่อไป: ผู้มาศาลและลายเซ็น",
            primary_callback=lambda: self.set_form_section(1),
            primary_tooltip="ไปยังแท็บถัดไป [Alt+→]",
        )
        sec1_vbox.addLayout(sec1_bottom)
        self.form_sub_stack.addWidget(self.page_sec1)

        # SUB-PAGE 1: Signatories Toggle & Manager
        self.page_sec2 = QWidget()
        sec2_vbox = QVBoxLayout(self.page_sec2)
        sec2_vbox.setContentsMargins(0, 0, 0, 0)
        sec2_vbox.setSpacing(10)

        scroll_sec2, lay_sec2 = self._build_scroll_section(
            margins=(16, 12, 16, 12), spacing=12, horizontal_off=True
        )

        toggle_card = QFrame()
        toggle_card.setObjectName("innerGroupFrame")
        t_lay = QVBoxLayout(toggle_card)
        t_lay.setContentsMargins(18, 14, 18, 14)
        t_lay.setSpacing(6)

        self.chk_show_signatories = QCheckBox("แสดงช่องลายเซ็นด้านล่างในเอกสาร Word")
        self.chk_show_signatories.setCursor(Qt.CursorShape.PointingHandCursor)
        chk_font = self.chk_show_signatories.font()
        chk_font.setPointSize(11)
        chk_font.setBold(True)
        self.chk_show_signatories.setFont(chk_font)
        initial_show = storage_service.get_officer_report_show_signatories()
        self.chk_show_signatories.setChecked(initial_show)
        self.chk_show_signatories.toggled.connect(self._on_show_signatories_toggled)
        t_lay.addWidget(self.chk_show_signatories)

        lbl_toggle_desc = QLabel(
            "เปิดเพื่อแสดงเส้นลงลายมือชื่อและตำแหน่งด้านล่างของเอกสาร "
            "หรือปิดเพื่อนำส่วนลงลายมือชื่อออกทั้งหมด (ระบบจดจำค่าล่าสุดอัตโนมัติ)"
        )
        lbl_toggle_desc.setObjectName("cardDesc")
        lbl_toggle_desc.setWordWrap(True)
        t_lay.addWidget(lbl_toggle_desc)
        lay_sec2.addWidget(toggle_card)

        self.sig_hidden_banner = QFrame()
        self.sig_hidden_banner.setObjectName("statusBannerInfo")
        h_banner_lay = QHBoxLayout(self.sig_hidden_banner)
        h_banner_lay.setContentsMargins(16, 14, 16, 14)
        h_banner_lay.setSpacing(12)

        h_icon = QLabel()
        h_icon.setPixmap(get_pixmap("info", color=COLOR_INFO, size=20))
        h_banner_lay.addWidget(h_icon, 0, Qt.AlignmentFlag.AlignTop)

        lbl_hidden = QLabel(
            "ปิดการแสดงช่องลายเซ็นด้านล่างแล้ว ระบบจะนำส่วนลงลายมือชื่อออกจากไฟล์ Word "
            "โดยไม่เว้นบรรทัดว่าง แต่รายชื่อผู้มาศาลด้านล่างจะยังถูกนำไปใส่ในข้อความต้นรายงาน"
        )
        lbl_hidden.setWordWrap(True)
        h_banner_lay.addWidget(lbl_hidden, 1)
        lay_sec2.addWidget(self.sig_hidden_banner)

        self.signatories_widget = SignatoriesManagerWidget()
        self.signatories_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay_sec2.addWidget(self.signatories_widget, 1)
        lay_sec2.addStretch()

        self._apply_signatories_visibility(initial_show)

        sec2_vbox.addWidget(scroll_sec2, 1)

        sec2_bottom, _btn_sec2_back, _btn_sec2_next = self._build_bottom_bar(
            back_text="ย้อนกลับ: ข้อมูลคดีและเจ้าหน้าที่",
            back_callback=lambda: self.set_form_section(0),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="ต่อไป: ย่อหน้าข้อความ",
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

        self.paragraphs_widget = ParagraphsSectionWidget(self)
        self.paragraphs_widget.template_select_requested.connect(self.handle_add_paragraph_from_template)
        self.paragraphs_widget.paragraphs_changed.connect(self.scan_and_update_dynamic_fields)
        self.paragraphs_widget.paragraphs_changed.connect(self.mark_dirty)
        self.paragraphs_widget.paragraphs_changed.connect(self.update_officer_summary)
        self.paragraphs_widget.chip_value_changed.connect(self._sync_var_from_card)
        self.paragraphs_widget.chip_value_changed.connect(lambda *_: self.update_officer_summary())
        lay_sec3.addWidget(self.paragraphs_widget)
        lay_sec3.addStretch()

        sec3_vbox.addWidget(scroll_sec3, 1)

        sec3_bottom, _btn_sec3_back, _btn_sec3_next = self._build_bottom_bar(
            back_text="ย้อนกลับ: ผู้มาศาลและลายเซ็น",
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
        self.inline_summary_officer = InlineDocumentSummaryWidget(self)
        self.inline_summary_officer.edit_section_requested.connect(self.set_form_section)
        lay_sec4.addWidget(self.inline_summary_officer)
        lay_sec4.addStretch()
        sec4_vbox.addWidget(scroll_sec4, 1)

        btn_check_tpl = QPushButton("ตรวจสอบ/กู้คืนแม่แบบ Word")
        btn_check_tpl.setObjectName("secondaryButton")
        btn_check_tpl.setIcon(get_icon("shield", color=COLOR_PRIMARY, size=15))
        btn_check_tpl.setToolTip("ตรวจสอบความสมบูรณ์หรือกู้คืนแม่แบบรายงานเจ้าหน้าที่ต้นฉบับ")
        btn_check_tpl.clicked.connect(self.open_template_recovery)

        sec4_bottom, _btn_sec4_back, self.btn_generate = self._build_bottom_bar(
            back_text="ย้อนกลับ: ย่อหน้าข้อความ",
            back_callback=lambda: self.set_form_section(2),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="สร้างรายงานเจ้าหน้าที่ (.docx)",
            primary_callback=self.handle_generate_docx,
            primary_tooltip="สร้างไฟล์ Word [Ctrl+S หรือ F5]",
            primary_object_name="generateButton",
            primary_icon="file-text",
            extra_right_buttons=[btn_check_tpl],
        )
        sec4_vbox.addLayout(sec4_bottom)
        self.form_sub_stack.addWidget(self.page_sec4_summary)

        layout.addWidget(self.form_sub_stack, 1)

        self._connect_dirty_signals(
            self.case_info_widget.txt_case_black,
            self.case_info_widget.txt_case_red,
            self.case_info_widget.txt_court_name,
            self.case_info_widget.txt_case_type,
            self.case_info_widget.txt_hearing_purpose,
            self.case_info_widget.txt_hearing_date,
            self.case_info_widget.txt_time,
            self.case_info_widget.txt_plaintiff,
            self.case_info_widget.txt_defendant,
            self.owner_info_widget.txt_owner_name,
            self.owner_info_widget.txt_owner_position,
        )

        self.set_form_section(0)
        self._begin_load()
        try:
            self.add_paragraph_card("")
        finally:
            self._end_load()

    # -------------------------------------------------------------------------
    # Compatibility Properties
    # -------------------------------------------------------------------------
    @property
    def txt_case_black(self):
        return self.case_info_widget.txt_case_black

    @property
    def txt_court_name(self):
        return self.case_info_widget.txt_court_name

    @property
    def txt_hearing_date(self):
        return self.case_info_widget.txt_hearing_date

    @property
    def txt_case_type(self):
        return self.case_info_widget.txt_case_type

    @property
    def paragraph_cards(self) -> List[ParagraphCard]:
        return self.paragraphs_widget.paragraph_cards

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        if not self.txt_court_name.text().strip():
            self.case_info_widget.refresh_default_court()
        self.focus_first_field()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._hide_autocomplete_popups()

    # -------------------------------------------------------------------------
    # Signatories Toggle Logic
    # -------------------------------------------------------------------------
    def _on_show_signatories_toggled(self, checked: bool):
        storage_service.set_officer_report_show_signatories(checked)
        self._apply_signatories_visibility(checked)

    def _apply_signatories_visibility(self, show: bool):
        self.signatories_widget.setVisible(True)
        self.sig_hidden_banner.setVisible(not show)

    def is_signatories_shown(self) -> bool:
        return self.chk_show_signatories.isChecked()

    # -------------------------------------------------------------------------
    # State & Section Navigation
    # -------------------------------------------------------------------------
    def update_case_types(self, case_types: List[str]):
        self.case_types_list = case_types
        self.case_info_widget.update_case_types(case_types)

    def refresh_preset_roles(self):
        if hasattr(self.signatories_widget, "refresh_chips"):
            self.signatories_widget.refresh_chips()

    def refresh_default_owner(self):
        self.owner_info_widget.load_defaults()

    def max_section_index(self) -> int:
        return 3

    def set_form_section(self, sec_idx: int):
        sec_idx = max(0, min(sec_idx, self.max_section_index()))
        self.form_section = sec_idx
        self.form_sub_stack.setCurrentIndex(sec_idx)
        self._polish_stepper_tabs(
            [self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3, self.btn_sec_tab4],
            sec_idx,
        )
        if sec_idx == 2:
            self.scan_and_update_dynamic_fields()
        elif sec_idx == 3:
            self.scan_and_update_dynamic_fields()
            self.update_officer_summary()
        self.focus_first_field()

    def focus_first_field(self):
        if not self.isVisible():
            return
        if self.form_section == 0:
            self.case_info_widget.focus_first_empty_field()
        elif self.form_section == 1:
            if self.chk_show_signatories.isChecked():
                self.signatories_widget.setFocus()
            else:
                self.chk_show_signatories.setFocus()
        elif self.form_section == 2:
            if self.paragraph_cards:
                card0 = self.paragraph_cards[0]
                if hasattr(card0, "txt_editor"):
                    card0.txt_editor.setFocus()
                elif hasattr(card0, "txt_content"):
                    card0.txt_content.setFocus()
        elif self.form_section == 3:
            self.btn_generate.setFocus()

    def has_unsaved_content(self) -> bool:
        if self._is_dirty:
            return True
        if any(card.get_text().strip() for card in self.paragraph_cards):
            return True
        if self.signatories_widget.get_signatories():
            return True
        return False

    def load_case_data(self, row: Dict[str, Any], mapping: Dict[str, str]):
        """Load selected Excel case row into Section 1 and reset Sections 2 & 3."""
        self._begin_load()
        try:
            self.case_info_widget.load_case_row(row, mapping)
            self.owner_info_widget.load_defaults()

            saved_show = storage_service.get_officer_report_show_signatories()
            self.chk_show_signatories.blockSignals(True)
            self.chk_show_signatories.setChecked(saved_show)
            self.chk_show_signatories.blockSignals(False)
            self._apply_signatories_visibility(saved_show)
            self.signatories_widget.clear_all()

            self.paragraphs_widget.clear_paragraphs()
            self.add_paragraph_card("")
            self.set_form_section(0)
        finally:
            self._end_load()

    def load_case_row(self, row: Dict[str, Any], mapping: Dict[str, str]):
        """Alias matching FormPage/OnlineFormPage API."""
        self.load_case_data(row, mapping)

    # -------------------------------------------------------------------------
    # Paragraph & Dynamic Variables Delegation
    # -------------------------------------------------------------------------
    def add_paragraph_card(self, initial_text: str = "") -> ParagraphCard:
        card = self.paragraphs_widget.add_paragraph_card(initial_text)
        self.scan_and_update_dynamic_fields()
        return card

    def get_active_template_path(self) -> Optional[str]:
        tpl_dir = storage_service.get_templates_dir()
        if not tpl_dir or not os.path.exists(tpl_dir):
            return None

        candidates = [
            "รายงานเจ้าหน้าที่ ตกลงกันได้.docx",
            "รายงานเจ้าหน้าที่ตกลงกันได้.docx",
            "รายงานเจ้าหน้าที่.docx",
        ]
        for c in candidates:
            p = os.path.join(tpl_dir, c)
            if os.path.exists(p):
                return p

        for f in os.listdir(tpl_dir):
            if f.endswith(".docx") and not f.startswith("~$"):
                if "รายงานเจ้าหน้าที่" in f:
                    return os.path.join(tpl_dir, f)
        return None

    def scan_and_update_dynamic_fields(self):
        tpl_path = self.get_active_template_path()
        self.dynamic_variables_panel.scan_and_update(self.paragraph_cards, self.doc_type, tpl_path)
        self.dynamic_variables_panel.setVisible(False)

    def update_officer_summary(self):
        """Refresh the live inline summary & warnings card on Tab 3 for Officer Report (Form 23)."""
        if not hasattr(self, "inline_summary_officer"):
            return
        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()
        raw_paragraphs = self._collect_paragraphs_with_replacements(self.paragraph_cards, dyn_replacements)
        owner_data = self.owner_info_widget.get_data()
        all_sigs = self.signatories_widget.get_signatories()
        show_sigs = self.chk_show_signatories.isChecked()
        sigs_list = all_sigs if show_sigs else []
        attendees_summary = format_attendees_summary(all_sigs) if all_sigs else ""
        payload = {
            **self.case_info_widget.get_case_data(),
            "hearing_date": self.case_info_widget.get_hearing_date(),
            "owner_name": owner_data["owner_name"],
            "owner_position": owner_data["owner_position"],
            "attendees_summary": attendees_summary,
            "show_signatories": show_sigs,
            "signatories": sigs_list,
            "paragraphs": raw_paragraphs,
        }
        self.inline_summary_officer.update_summary("officer_report", payload)

    # -------------------------------------------------------------------------
    # Document Generation
    # -------------------------------------------------------------------------
    def get_default_output_filename(self) -> str:
        case_black = self.txt_case_black.text().strip()
        safe_black = self._sanitize_filename_part(case_black)
        return f"รายงานเจ้าหน้าที่_ตกลงกันได้_{safe_black}.docx"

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

        owner_data = self.owner_info_widget.get_data()
        if not owner_data["owner_name"] or not owner_data["owner_position"]:
            missing_parts = []
            if not owner_data["owner_name"]:
                missing_parts.append("• ชื่อ-สกุลเจ้าหน้าที่ผู้รายงาน")
            if not owner_data["owner_position"]:
                missing_parts.append("• ตำแหน่งเจ้าหน้าที่ผู้รายงาน")

            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle("ข้อมูลเจ้าหน้าที่ยังไม่ครบถ้วน")
            msg.setText(
                "ยังไม่ได้กรอกข้อมูลเจ้าหน้าที่ผู้รายงานดังนี้:\n"
                + "\n".join(missing_parts)
                + "\n\nท่านต้องการดำเนินการสร้างไฟล์ Word ต่อโดยเว้นว่างช่องดังกล่าวหรือไม่?"
            )
            btn_continue = msg.addButton("สร้างไฟล์ต่อ", QMessageBox.ButtonRole.AcceptRole)
            btn_back = msg.addButton("กลับไปกรอกข้อมูล", QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(btn_back)
            msg.exec()

            if msg.clickedButton() != btn_continue:
                self.set_form_section(0)
                if not owner_data["owner_name"]:
                    self.owner_info_widget.txt_owner_name.setFocus()
                else:
                    self.owner_info_widget.txt_owner_position.setFocus()
                return

        tpl_path = self.get_active_template_path()
        if not tpl_path or not os.path.exists(tpl_path):
            tpl_dir = storage_service.get_templates_dir()
            QMessageBox.critical(
                self,
                "ไม่พบไฟล์แม่แบบ",
                f"ไม่พบไฟล์แม่แบบ Word สำหรับรายงานเจ้าหน้าที่ (.docx) ในโฟลเดอร์:\n{tpl_dir}\n\n"
                "ต้องการไฟล์: 'รายงานเจ้าหน้าที่ ตกลงกันได้.docx'",
            )
            return

        tpl_path = self._check_and_offer_template_recovery(tpl_path, "officer_report", self.get_active_template_path)
        if not tpl_path:
            return

        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()
        raw_paragraphs = self._collect_paragraphs_with_replacements(self.paragraph_cards, dyn_replacements)

        case_data = self.case_info_widget.get_case_data()
        all_sigs = self.signatories_widget.get_signatories()
        show_sigs = self.chk_show_signatories.isChecked()
        sigs_list = all_sigs if show_sigs else []
        attendees_summary = format_attendees_summary(all_sigs) if all_sigs else ""

        data = {
            "case_black_no": case_data.get("case_black_no", ""),
            "case_red_no": case_data.get("case_red_no", ""),
            "court_name": case_data.get("court_name", ""),
            "case_type": case_data.get("case_type", ""),
            "hearing_purpose": case_data.get("hearing_purpose", ""),
            "appointment_date": case_data.get("appointment_date", ""),
            "appointment_reason": case_data.get("hearing_purpose", ""),
            "appointment_purpose": case_data.get("hearing_purpose", ""),
            "นัดมาทำไม": case_data.get("hearing_purpose", ""),
            "date": d_val,
            "day": d_val,
            "d": d_val,
            "month": m_val,
            "year": y_val,
            "hearing_time": case_data.get("hearing_time", ""),
            "plaintiff_name": case_data.get("plaintiff_name", ""),
            "defendant_name": case_data.get("defendant_name", ""),
            "owner_name": owner_data["owner_name"],
            "owner_position": owner_data["owner_position"],
            "attendees_summary": attendees_summary,
            "paragraphs": raw_paragraphs,
            "show_signatories": show_sigs,
            "signatories": sigs_list,
        }
        self._inject_custom_variables(data, dyn_replacements, self.paragraph_cards)

        summary_payload = {
            **data,
            "hearing_date": raw_hearing_date,
        }
        if not self._confirm_with_summary_dialog("officer_report", summary_payload):
            return

        default_filename = self.get_default_output_filename()
        save_path, _ = QFileDialog.getSaveFileName(
            self, "บันทึกรายงานเจ้าหน้าที่ (.docx)", default_filename, "Word Document (*.docx)"
        )
        if not save_path:
            return

        out = self._run_docx_generation(
            generate_officer_report_docx, tpl_path, save_path, data, "รายงานเจ้าหน้าที่ (ตกลงกันได้)"
        )
        if out:
            self.reset_dirty()

    def open_template_recovery(self):
        self.handle_check_or_recover_template("officer_report")

    def get_tutorial_steps(self):
        """Return tutorial steps for Officer Report Form Page."""
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.owner_info_widget,
                title="ข้อมูลเจ้าหน้าที่ผู้รายงาน",
                description="ระบบดึงชื่อและตำแหน่งเจ้าหน้าที่เริ่มต้นมาเติมให้อัตโนมัติ สามารถแก้ไขเฉพาะคดีนี้หรือกดตั้งเป็นค่าเริ่มต้น",
                preferred_position="top",
            ),
            TutorialStep(
                target=self.btn_sec_tab2,
                title="เลือกแสดงหรือซ่อนช่องลายเซ็นด้านล่าง",
                description="ในแท็บที่ 2 ท่านสามารถเปิดหรือปิดการแสดงช่องลายเซ็นด้านล่างสุดของรายงานเจ้าหน้าที่",
                preferred_position="bottom",
            ),
        ]
