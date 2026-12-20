"""
Step 4 Form Page: 3-Section Sequential Wizard Workflow
Supports Normal Proceedings Report (รายงานกระบวนพิจารณา) and Compromise Judgment (คำพิพากษาตามยอม).
"""

import os
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QMessageBox, QStackedWidget, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt, Signal

from constants import DEFAULT_CASE_TYPES
from services.docx_service import (
    generate_report_docx,
    generate_compromise_docx,
    format_attendees_summary
)
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.components.signatories_manager import SignatoriesManagerWidget
from ui.components.form_sections import (
    CaseInfoSectionWidget,
    BenchPairingWidget,
    CompromiseDetailsWidget,
    ParagraphsSectionWidget,
    DynamicVariablesPanel,
    InlineDocumentSummaryWidget,
)
from ui.components.paragraph_card import ParagraphCard
from ui.pages.base_form_page import BaseFormPage
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_WARNING


class FormPage(BaseFormPage):
    """Step 4: Modular 3-section form wizard for report and compromise documents."""

    bench_manager_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc_type: str = "report"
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
            self._build_header_bar("ขั้นตอนที่ 4: จัดทำรายงานกระบวนพิจารณาคดี", self.doc_type)
        )

        # -------------------------------------------------------------
        # Section Stepper Tabs
        # -------------------------------------------------------------
        stepper_bar, tab_buttons = self._build_stepper_bar([
            ("1. ข้อมูลคดีและองค์คณะ", "file-text", 0),
            ("2. รายชื่อผู้มาศาล", "users", 1),
            ("3. ย่อหน้าเพิ่มเติม", "scale", 2),
            ("4. ตรวจสอบและสร้างเอกสาร", "check-circle", 3),
        ])
        self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3, self.btn_sec_tab4 = tab_buttons
        layout.addLayout(stepper_bar)

        # -------------------------------------------------------------
        # Sub Stacked Widget (Sequential Sections)
        # -------------------------------------------------------------
        self.form_sub_stack = QStackedWidget()
        self.form_sub_stack.setObjectName("formSubStack")

        # =============================================================
        # SUB-PAGE 0 (Section 1: ข้อมูลคดีความและองค์คณะ)
        # =============================================================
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
            primary_text="ต่อไป: รายชื่อผู้มาศาล",
            primary_callback=self.handle_next_to_attendees,
            primary_tooltip="ไปยังแท็บถัดไป [Alt+→]",
        )
        sec1_vbox.addLayout(sec1_bottom)
        self.form_sub_stack.addWidget(self.page_sec1)

        # =============================================================
        # SUB-PAGE 1 (Section 2: เลือกรายชื่อผู้มาศาลสำหรับรายงาน)
        # =============================================================
        self.page_sec2 = QWidget()
        sec2_vbox = QVBoxLayout(self.page_sec2)
        sec2_vbox.setContentsMargins(0, 0, 0, 0)
        sec2_vbox.setSpacing(10)

        scroll_sec2, lay_sec2 = self._build_scroll_section(
            margins=(12, 8, 12, 8), spacing=8, horizontal_off=True
        )

        self.signatories_widget = SignatoriesManagerWidget()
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

        # =============================================================
        # SUB-PAGE 2 (Section 3: ย่อหน้ากระบวนพิจารณา & สร้างรายงาน Word)
        # =============================================================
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
        self.paragraphs_widget.paragraphs_changed.connect(self.update_report_summary)
        self.paragraphs_widget.chip_value_changed.connect(self._sync_var_from_card)
        self.paragraphs_widget.chip_value_changed.connect(lambda *_: self.update_report_summary())
        lay_sec3.addWidget(self.paragraphs_widget)
        lay_sec3.addStretch()

        sec3_vbox.addWidget(scroll_sec3, 1)

        sec3_bottom, _btn_sec3_back, _btn_sec3_next = self._build_bottom_bar(
            back_text="ย้อนกลับ: รายชื่อผู้มาศาล",
            back_callback=lambda: self.set_form_section(1),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="ต่อไป: ตรวจสอบและสร้างเอกสาร",
            primary_callback=lambda: self.set_form_section(3),
            primary_tooltip="ไปยังขั้นตอนตรวจสอบและสรุปข้อมูล [Alt+→]",
        )
        sec3_vbox.addLayout(sec3_bottom)
        self.form_sub_stack.addWidget(self.page_sec3)

        # =============================================================
        # SUB-PAGE 3 (Section 4: ตรวจสอบข้อมูลและสร้างรายงาน Word)
        # =============================================================
        self.page_sec4_summary = QWidget()
        sec4_vbox = QVBoxLayout(self.page_sec4_summary)
        sec4_vbox.setContentsMargins(0, 0, 0, 0)
        sec4_vbox.setSpacing(12)

        scroll_sec4, lay_sec4 = self._build_scroll_section(margins=(18, 16, 18, 16), spacing=14)
        self.inline_summary_report = InlineDocumentSummaryWidget(self)
        self.inline_summary_report.edit_section_requested.connect(self.set_form_section)
        lay_sec4.addWidget(self.inline_summary_report)
        lay_sec4.addStretch()
        sec4_vbox.addWidget(scroll_sec4, 1)

        btn_check_tpl = QPushButton("ตรวจสอบ/กู้คืนแม่แบบ Word")
        btn_check_tpl.setObjectName("secondaryButton")
        btn_check_tpl.setIcon(get_icon("shield", color=COLOR_PRIMARY, size=15))
        btn_check_tpl.setToolTip("ตรวจสอบความสมบูรณ์หรือกู้คืนแม่แบบ Word ต้นฉบับ")
        btn_check_tpl.clicked.connect(lambda: self.handle_check_or_recover_template("report"))

        sec4_bottom, _btn_sec4_back, self.btn_generate = self._build_bottom_bar(
            back_text="ย้อนกลับ: ย่อหน้าเพิ่มเติม",
            back_callback=lambda: self.set_form_section(2),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="สร้างรายงานกระบวนพิจารณา (.docx)",
            primary_callback=self.handle_generate_docx,
            primary_tooltip="สร้างไฟล์ Word [Ctrl+S หรือ F5]",
            primary_object_name="generateButton",
            primary_icon="file-text",
            extra_right_buttons=[btn_check_tpl],
        )
        sec4_vbox.addLayout(sec4_bottom)
        self.form_sub_stack.addWidget(self.page_sec4_summary)

        # =============================================================
        # SUB-PAGE 3 (Compromise Section 2: ข้อมูลสัญญาประนีประนอมยอมความ)
        # =============================================================
        self.page_sec2_compromise = QWidget()
        sec2_comp_vbox = QVBoxLayout(self.page_sec2_compromise)
        sec2_comp_vbox.setContentsMargins(0, 0, 0, 0)
        sec2_comp_vbox.setSpacing(12)

        scroll_sec2_comp, lay_sec2_comp = self._build_scroll_section(margins=(18, 16, 18, 16), spacing=18)

        self.compromise_widget = CompromiseDetailsWidget(self)
        self.compromise_widget.connect_case_date_button(self.fill_compromise_date_from_excel)
        lay_sec2_comp.addWidget(self.compromise_widget)
        lay_sec2_comp.addStretch()

        sec2_comp_vbox.addWidget(scroll_sec2_comp, 1)

        sec2_comp_bottom, _btn_c2_back, _btn_c2_next = self._build_bottom_bar(
            back_text="ย้อนกลับ: ข้อมูลคดีและองค์คณะ",
            back_callback=lambda: self.set_form_section(0),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="ต่อไป: สรุปและสร้างเอกสาร",
            primary_callback=lambda: self.set_form_section(2),
            primary_tooltip="ไปยังแท็บถัดไป [Alt+→]",
        )
        sec2_comp_vbox.addLayout(sec2_comp_bottom)
        self.form_sub_stack.addWidget(self.page_sec2_compromise)

        # =============================================================
        # SUB-PAGE 4 (Compromise Section 3: สรุปและสร้างคำพิพากษาตามยอม)
        # =============================================================
        self.page_sec3_compromise = QWidget()
        sec3_comp_vbox = QVBoxLayout(self.page_sec3_compromise)
        sec3_comp_vbox.setContentsMargins(0, 0, 0, 0)
        sec3_comp_vbox.setSpacing(12)

        scroll_sec3_comp, lay_sec3_comp = self._build_scroll_section(margins=(22, 18, 22, 18), spacing=16)

        self.dynamic_variables_panel_comp = DynamicVariablesPanel(self)
        self.dynamic_variables_panel_comp.setVisible(False)
        self.dynamic_variables_panel_comp.btn_apply.clicked.connect(self.apply_dynamic_values_to_paragraph_cards)
        self.dynamic_variables_panel_comp.variable_changed.connect(self._sync_var_to_cards)

        lay_sec3_comp.addWidget(self.compromise_widget.summary_card)

        # Readiness & Quick-Edit Callout Banner (uses theme #statusBannerSuccess / #statusBannerWarning)
        self.comp_notice_frame = QFrame()
        self.comp_notice_frame.setObjectName("statusBannerSuccess")
        not_lay = QHBoxLayout(self.comp_notice_frame)
        not_lay.setContentsMargins(16, 14, 16, 14)
        not_lay.setSpacing(14)

        self.lbl_comp_notice_icon = QLabel()
        self.lbl_comp_notice_icon.setFixedSize(24, 24)
        self.lbl_comp_notice_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_comp_notice_icon.setPixmap(get_pixmap("check-circle", color=COLOR_SUCCESS, size=22))
        not_lay.addWidget(self.lbl_comp_notice_icon, 0, Qt.AlignmentFlag.AlignTop)

        v_not_text = QVBoxLayout()
        v_not_text.setSpacing(4)
        self.lbl_comp_notice_title = QLabel("พร้อมสร้างเอกสารคำพิพากษาตามยอม")
        font_t = self.lbl_comp_notice_title.font()
        font_t.setPointSize(11)
        font_t.setBold(True)
        self.lbl_comp_notice_title.setFont(font_t)
        v_not_text.addWidget(self.lbl_comp_notice_title)

        self.lbl_comp_notice_desc = QLabel(
            "ระบบได้รวมข้อมูลคดี ศาล คู่ความ สัญญาประนีประนอมยอมความ และยอดเงินคืนค่าขึ้นศาลเรียบร้อยแล้ว "
            "ท่านสามารถกดปุ่ม \"สร้างคำพิพากษาตามยอม (.docx)\" ด้านล่างเพื่อสร้างไฟล์ Word"
        )
        self.lbl_comp_notice_desc.setWordWrap(True)
        v_not_text.addWidget(self.lbl_comp_notice_desc)
        not_lay.addLayout(v_not_text, 1)

        v_quick_edit = QVBoxLayout()
        v_quick_edit.setSpacing(6)
        btn_qe_case = QPushButton("แก้ไขข้อมูลคดี")
        btn_qe_case.setObjectName("secondaryButtonSmall")
        btn_qe_case.setIcon(get_icon("edit", color=COLOR_PRIMARY, size=13))
        btn_qe_case.clicked.connect(lambda: self.set_form_section(0))
        v_quick_edit.addWidget(btn_qe_case)

        btn_qe_comp = QPushButton("แก้ไขรายละเอียดตามยอม")
        btn_qe_comp.setObjectName("secondaryButtonSmall")
        btn_qe_comp.setIcon(get_icon("edit", color=COLOR_PRIMARY, size=13))
        btn_qe_comp.clicked.connect(lambda: self.set_form_section(1))
        v_quick_edit.addWidget(btn_qe_comp)
        not_lay.addLayout(v_quick_edit)

        lay_sec3_comp.addWidget(self.comp_notice_frame)

        self.inline_summary_comp = InlineDocumentSummaryWidget(self)
        self.inline_summary_comp.edit_section_requested.connect(self.set_form_section)
        lay_sec3_comp.addWidget(self.inline_summary_comp)
        lay_sec3_comp.addStretch()

        sec3_comp_vbox.addWidget(scroll_sec3_comp, 1)

        btn_c3_tpl_check = QPushButton("ตรวจสอบ/กู้คืนแม่แบบ Word")
        btn_c3_tpl_check.setObjectName("secondaryButton")
        btn_c3_tpl_check.setIcon(get_icon("shield", color=COLOR_PRIMARY, size=15))
        btn_c3_tpl_check.clicked.connect(lambda: self.handle_check_or_recover_template("compromise"))

        sec3_comp_bottom, _btn_c3_back, self.btn_generate_compromise = self._build_bottom_bar(
            back_text="ย้อนกลับ: ข้อมูลคำพิพากษาตามยอม",
            back_callback=lambda: self.set_form_section(1),
            back_tooltip="ไปยังแท็บก่อนหน้า [Alt+←]",
            primary_text="สร้างคำพิพากษาตามยอม (.docx)",
            primary_callback=self.handle_generate_compromise_docx,
            primary_tooltip="สร้างไฟล์ Word [Ctrl+S หรือ F5]",
            primary_object_name="generateButton",
            primary_icon="file-text",
            extra_right_buttons=[btn_c3_tpl_check],
        )
        sec3_comp_vbox.addLayout(sec3_comp_bottom)
        self.form_sub_stack.addWidget(self.page_sec3_compromise)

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

        self.txt_compromise_subject = self.compromise_widget.txt_compromise_subject
        self.txt_compromise_date = self.compromise_widget.txt_compromise_date
        self.txt_refund_total = self.compromise_widget.txt_refund_total
        self.lbl_comp_summary_text = self.compromise_widget.lbl_comp_summary_text

        self.group_dyn_fields = self.dynamic_variables_panel
        self.group_dyn_fields_comp = self.dynamic_variables_panel_comp

        # Track user edits for accurate unsaved-changes prompts
        self._connect_dirty_signals(
            self.txt_case_black, self.txt_case_red, self.txt_court_name,
            self.txt_case_type, self.txt_hearing_purpose, self.txt_hearing_date,
            self.txt_time, self.txt_plaintiff, self.txt_defendant,
            self.txt_judge1, self.txt_judge2,
            self.txt_compromise_subject, self.txt_compromise_date, self.txt_refund_total,
        )

        # Real-time 2-way date sync between Section 1 (Case Info) and Section 2 (Compromise)
        self._syncing_date = False
        self.case_info_widget.hearing_date_changed.connect(self._on_case_date_changed)
        self.compromise_widget.compromise_date_changed.connect(self._on_compromise_date_changed)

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
        if self.doc_type == "compromise":
            return self.dynamic_variables_panel_comp.dynamic_inputs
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

    def set_doc_type(self, doc_type: str):
        self.doc_type = doc_type
        if hasattr(self, "quick_switch_bar"):
            self.quick_switch_bar.set_current_doc_type(doc_type)
        if doc_type == "compromise":
            self.paragraphs_widget.set_report_presets_visible(False)
            self.btn_sec_tab4.setVisible(False)
            self.lbl_page_title.setText("ขั้นตอนที่ 4: จัดทำคำพิพากษาตามยอม")
            self.btn_sec_tab1.setText("1. ข้อมูลคดีและองค์คณะ")
            self.btn_sec_tab2.setText("2. ข้อมูลคำพิพากษาตามยอม")
            self.btn_sec_tab2.setIcon(get_icon("scale", color=COLOR_PRIMARY, size=16))
            self.btn_sec_tab3.setText("3. สรุปและสร้างเอกสาร")
            self.btn_sec_tab3.setIcon(get_icon("check", color=COLOR_PRIMARY, size=16))
            self.btn_sec1_next.setText("ต่อไป: ข้อมูลคำพิพากษาตามยอม")
            self.btn_sec1_next.setToolTip("ไปยังแท็บถัดไป [Alt+→]")

            sec1_date = self.case_info_widget.get_hearing_date()
            sec2_date = self.txt_compromise_date.text().strip()
            if sec1_date and not sec2_date:
                self.compromise_widget.set_compromise_date(sec1_date, emit_signal=False)
            elif sec2_date and not sec1_date:
                self.case_info_widget.set_hearing_date(sec2_date, emit_signal=False)
            if self.form_section > 2:
                self.form_section = 2
        else:
            self.paragraphs_widget.set_report_presets_visible(True)
            self.btn_sec_tab4.setVisible(True)
            self.lbl_page_title.setText("ขั้นตอนที่ 4: จัดทำรายงานกระบวนพิจารณาคดี")
            self.btn_sec_tab1.setText("1. ข้อมูลคดีและองค์คณะ")
            self.btn_sec_tab2.setText("2. รายชื่อผู้มาศาล")
            self.btn_sec_tab2.setIcon(get_icon("users", color=COLOR_PRIMARY, size=16))
            self.btn_sec_tab3.setText("3. ย่อหน้าเพิ่มเติม")
            self.btn_sec_tab3.setIcon(get_icon("scale", color=COLOR_PRIMARY, size=16))
            self.btn_sec1_next.setText("ต่อไป: รายชื่อผู้มาศาล")
            self.btn_sec1_next.setToolTip("ไปยังแท็บถัดไป [Alt+→]")

        if not self.txt_court_name.text().strip():
            self.refresh_default_court()
        if self.isVisible():
            self.set_form_section(self.form_section)

    def max_section_index(self) -> int:
        return 2 if self.doc_type == "compromise" else 3

    def set_form_section(self, idx: int):
        idx = max(0, min(idx, self.max_section_index()))
        self.form_section = idx
        if self.doc_type == "compromise":
            if idx == 0:
                self.form_sub_stack.setCurrentWidget(self.page_sec1)
            elif idx == 1:
                self.form_sub_stack.setCurrentWidget(self.page_sec2_compromise)
            elif idx == 2:
                self.update_compromise_summary()
                self.scan_and_update_dynamic_fields()
                self.form_sub_stack.setCurrentWidget(self.page_sec3_compromise)
        else:
            if idx == 0:
                self.form_sub_stack.setCurrentWidget(self.page_sec1)
            elif idx == 1:
                self.form_sub_stack.setCurrentWidget(self.page_sec2)
            elif idx == 2:
                self.scan_and_update_dynamic_fields()
                self.form_sub_stack.setCurrentWidget(self.page_sec3)
            elif idx == 3:
                self.scan_and_update_dynamic_fields()
                self.update_report_summary()
                self.form_sub_stack.setCurrentWidget(self.page_sec4_summary)

        self._polish_stepper_tabs(
            [self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3, self.btn_sec_tab4],
            idx,
        )
        self.focus_first_field()

    def focus_first_field(self):
        """Automatically focus the most appropriate field for the active section."""
        if not self.isVisible():
            return
        if self.form_section == 0:
            self.case_info_widget.focus_first_empty_field()
        elif self.form_section == 1:
            if self.doc_type == "compromise":
                if not self.txt_compromise_subject.text().strip():
                    self.txt_compromise_subject.setFocus()
                elif not self.txt_compromise_date.text().strip():
                    self.txt_compromise_date.setFocus()
                elif not self.txt_refund_total.text().strip():
                    self.txt_refund_total.setFocus()
            else:
                self.signatories_widget.setFocus()
        elif self.form_section == 2:
            if self.doc_type == "compromise":
                self.btn_generate_compromise.setFocus()
            elif self.paragraph_cards:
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
            d, m, y = self.case_info_widget.load_case_row(row, mapping)
            self.bench_widget.load_bench_data(row, mapping)
            self.compromise_widget.load_compromise_data(row, mapping, d, m, y)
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

    def _on_case_date_changed(self, text: str):
        if self._syncing_date or self.doc_type != "compromise":
            return
        self._syncing_date = True
        try:
            self.compromise_widget.set_compromise_date(text, emit_signal=False)
        finally:
            self._syncing_date = False

    def _on_compromise_date_changed(self, text: str):
        if self._syncing_date:
            return
        self._syncing_date = True
        try:
            self.case_info_widget.set_hearing_date(text, emit_signal=False)
        finally:
            self._syncing_date = False

    def fill_compromise_date_from_excel(self):
        excel_date = getattr(self.case_info_widget, "_case_excel_date", "").strip()
        if excel_date:
            self.compromise_widget.set_compromise_date(excel_date, emit_signal=True)
            return
        self.compromise_widget.fill_compromise_date_from_values(
            self.txt_day.text().strip(),
            self.txt_month.text().strip(),
            self.txt_year.text().strip(),
        )

    def fill_compromise_date_today(self):
        self.compromise_widget.fill_compromise_date_today()

    @staticmethod
    def format_thai_currency(text: str) -> str:
        return CompromiseDetailsWidget.format_thai_currency(text)

    def handle_refund_total_edited(self, raw_text: str):
        self.compromise_widget.handle_refund_total_edited(raw_text)

    def convert_refund_to_thai_digits(self):
        self.compromise_widget.convert_refund_to_thai_digits()

    def update_report_summary(self):
        """Refresh the live inline summary & warnings card on Tab 3 for Normal Report."""
        if not hasattr(self, "inline_summary_report") or self.doc_type == "compromise":
            return
        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()
        raw_paragraphs, after_comp_paragraphs = self._collect_split_paragraphs_with_replacements(
            self.paragraph_cards, dyn_replacements
        )
        signatories = self.signatories_widget.get_signatories()
        payload = {
            **self.case_info_widget.get_case_data(),
            "hearing_date": self.case_info_widget.get_hearing_date(),
            "judge_1_name": self.txt_judge1.text().strip(),
            "judge_2_name": self.txt_judge2.text().strip(),
            "signatories": [{"position": pos} for pos in signatories],
            "attendees_summary": format_attendees_summary(signatories),
            "paragraphs": raw_paragraphs,
            "after_compromise_paragraphs": after_comp_paragraphs,
            "early_compromise": self.paragraphs_widget.get_early_compromise_config(),
            "active_preset_labels": self.paragraphs_widget.get_active_preset_labels(),
        }
        self.inline_summary_report.update_summary("report", payload)

    def update_compromise_summary(self):
        case_data = self.case_info_widget.get_case_data()
        j1, j2 = self.bench_widget.get_judges()
        self.compromise_widget.update_summary(case_data, j1, j2)

        missing = self.compromise_widget.get_missing_required_fields(case_data)
        if not missing:
            self.comp_notice_frame.setObjectName("statusBannerSuccess")
            self.lbl_comp_notice_icon.setPixmap(get_pixmap("check-circle", color=COLOR_SUCCESS, size=22))
            self.lbl_comp_notice_title.setText("พร้อมสร้างเอกสารคำพิพากษาตามยอม")
            self.lbl_comp_notice_desc.setText(
                "ระบบได้รวมข้อมูลคดี ศาล คู่ความ สัญญาประนีประนอมยอมความ และยอดเงินคืนค่าขึ้นศาลเรียบร้อยแล้ว "
                "ท่านสามารถกดปุ่ม \"สร้างคำพิพากษาตามยอม (.docx)\" ด้านล่างเพื่อสร้างไฟล์ Word"
            )
        else:
            self.comp_notice_frame.setObjectName("statusBannerWarning")
            self.lbl_comp_notice_icon.setPixmap(get_pixmap("alert-triangle", color=COLOR_WARNING, size=22))
            self.lbl_comp_notice_title.setText("ยังมีข้อมูลที่จำเป็นยังไม่ได้กรอก")
            self.lbl_comp_notice_desc.setText(
                f"กรุณาตรวจสอบและกรอกข้อมูลให้ครบถ้วนก่อนสร้างไฟล์: {', '.join(missing)}"
            )
        self.comp_notice_frame.style().unpolish(self.comp_notice_frame)
        self.comp_notice_frame.style().polish(self.comp_notice_frame)

        if hasattr(self, "inline_summary_comp"):
            comp_payload = {
                **case_data,
                "hearing_date": self.txt_compromise_date.text().strip() or self.case_info_widget.get_hearing_date(),
                "judge_1_name": j1,
                "judge_2_name": j2,
                "case_subject": self.txt_compromise_subject.text().strip(),
                "full_date": self.txt_compromise_date.text().strip(),
                "refund_total": self.txt_refund_total.text().strip(),
            }
            self.inline_summary_comp.update_summary("compromise", comp_payload)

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

        if self.doc_type == "compromise":
            candidates = ["คำพิพากษาตามยอม.docx", "template2.docx"]
            for c in candidates:
                p = os.path.join(tpl_dir, c)
                if os.path.exists(p):
                    return p
            for f in os.listdir(tpl_dir):
                if f.endswith(".docx") and not f.startswith("~$"):
                    if "ตามยอม" in f or "ประนีประนอม" in f or "template2" in f:
                        return os.path.join(tpl_dir, f)
        else:
            candidates = ["รายงานกระบวนพิจารณา.docx", "template.docx"]
            for c in candidates:
                p = os.path.join(tpl_dir, c)
                if os.path.exists(p):
                    return p
            for f in os.listdir(tpl_dir):
                if f.endswith(".docx") and not f.startswith("~$"):
                    if any(kw in f for kw in ["ออนใลน์", "ออนไลน์", "online", "ตามยอม", "ประนีประนอม", "เจ้าหน้าที่"]):
                        continue
                    if "รายงาน" in f or "กระบวน" in f or "template" in f:
                        return os.path.join(tpl_dir, f)
        return None

    def scan_and_update_dynamic_fields(self):
        if self.doc_type == "compromise":
            return
        tpl_path = self.get_active_template_path()
        self.dynamic_variables_panel.scan_and_update(self.paragraph_cards, self.doc_type, tpl_path)
        self.dynamic_variables_panel.setVisible(False)
        self.dynamic_variables_panel_comp.setVisible(False)

    # -------------------------------------------------------------------------
    # Word Document Generation
    # -------------------------------------------------------------------------
    def trigger_generate_document(self):
        if self.doc_type == "compromise":
            self.handle_generate_compromise_docx()
        else:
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
                f"ไม่พบไฟล์แม่แบบ Word สำหรับรายงานกระบวนพิจารณา (.docx) ในโฟลเดอร์:\n{tpl_dir}\n\n"
                "ต้องการไฟล์: 'รายงานกระบวนพิจารณา.docx'",
            )
            return

        tpl_path = self._check_and_offer_template_recovery(tpl_path, "report", self.get_active_template_path)
        if not tpl_path:
            return

        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()
        raw_paragraphs, after_comp_paragraphs = self._collect_split_paragraphs_with_replacements(
            self.paragraph_cards, dyn_replacements
        )
        early_comp_cfg = self.paragraphs_widget.get_early_compromise_config()
        signatories = self.signatories_widget.get_signatories()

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
            "signatories": [{"position": pos} for pos in signatories],
            "attendees_summary": format_attendees_summary(signatories),
            "paragraphs": raw_paragraphs,
            "after_compromise_paragraphs": after_comp_paragraphs,
            "early_compromise": early_comp_cfg,
        }
        self._inject_custom_variables(data, dyn_replacements, self.paragraph_cards)

        summary_payload = {
            **data,
            "hearing_date": raw_hearing_date,
            "active_preset_labels": self.paragraphs_widget.get_active_preset_labels(),
        }
        if not self._confirm_with_summary_dialog("report", summary_payload):
            return

        safe_black = self._sanitize_filename_part(case_black)
        default_filename = f"รายงาน_{safe_black}.docx"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "บันทึกรายงานกระบวนพิจารณา (.docx)", default_filename, "Word Document (*.docx)"
        )
        if not save_path:
            return

        out = self._run_docx_generation(
            generate_report_docx, tpl_path, save_path, data, "รายงานกระบวนพิจารณา"
        )
        if out:
            self.reset_dirty()

    def handle_generate_compromise_docx(self):
        case_black = self.txt_case_black.text().strip()
        if not case_black:
            QMessageBox.warning(self, "ข้อมูลยังไม่ครบ", "กรุณาระบุคดีหมายเลขดำในแบบฟอร์ม")
            self.set_form_section(0)
            self.txt_case_black.setFocus()
            return

        subject = self.txt_compromise_subject.text().strip()
        if not subject:
            QMessageBox.warning(self, "ข้อมูลยังไม่ครบ", "กรุณาระบุ 'เรื่อง (ข้อหาแห่งคดี)' ซึ่งจำเป็นต้องใช้ในคำพิพากษาตามยอม")
            self.set_form_section(1)
            self.txt_compromise_subject.setFocus()
            return

        c_date = self.txt_compromise_date.text().strip()
        if not c_date:
            QMessageBox.warning(self, "ข้อมูลยังไม่ครบ", "กรุณาระบุ 'ฉบับลงวันที่ (สัญญาประนีประนอมยอมความ)' ซึ่งจำเป็นต้องใช้ในคำพิพากษาตามยอม")
            self.set_form_section(1)
            self.txt_compromise_date.setFocus()
            return

        parsed_comp_dt = self._validate_date_or_warn(c_date, target_section=1, focus_widget=self.txt_compromise_date)
        if parsed_comp_dt is None:
            return
        d_val, m_val, y_val = parsed_comp_dt

        refund = self.txt_refund_total.text().strip()
        if not refund:
            QMessageBox.warning(self, "ข้อมูลยังไม่ครบ", "กรุณาระบุ 'คืนค่าขึ้นศาลเป็นกรณีพิเศษ (บาท)' ซึ่งจำเป็นต้องใช้ในคำพิพากษาตามยอม")
            self.set_form_section(1)
            self.txt_refund_total.setFocus()
            return

        refund = self.format_thai_currency(refund) or refund
        self.txt_refund_total.setText(refund)

        prev_doc_type = self.doc_type
        self.doc_type = "compromise"
        try:
            tpl_path = self.get_active_template_path()
        finally:
            self.doc_type = prev_doc_type

        if not tpl_path or not os.path.exists(tpl_path):
            tpl_dir = storage_service.get_templates_dir()
            QMessageBox.critical(
                self,
                "ไม่พบไฟล์แม่แบบ",
                f"ไม่พบไฟล์แม่แบบ Word 'คำพิพากษาตามยอม.docx' ในโฟลเดอร์:\n{tpl_dir}\n\n"
                "กรุณาวางไฟล์แม่แบบไว้ในโฟลเดอร์ templates/",
            )
            return

        def _get_comp_tpl():
            cur = self.doc_type
            self.doc_type = "compromise"
            try:
                return self.get_active_template_path()
            finally:
                self.doc_type = cur

        tpl_path = self._check_and_offer_template_recovery(tpl_path, "compromise", _get_comp_tpl)
        if not tpl_path:
            return

        thai_digits = str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")
        d_th = d_val.translate(thai_digits) if d_val else ""

        court_val = self.txt_court_name.text().strip() or storage_service.get_default_court_name()
        if not self.txt_court_name.text().strip() and court_val:
            self.txt_court_name.setText(court_val)

        data = {
            "case_black_no": case_black,
            "case_red_no": self.txt_case_red.text().strip(),
            "d": d_th or d_val,
            "day": d_th or d_val,
            "date": d_th or d_val,
            "month": m_val,
            "year": y_val,
            "court_name": court_val,
            "case_type": self.txt_case_type.text().strip(),
            "case_subject": subject,
            "plaintiff_name": self.txt_plaintiff.text().strip(),
            "defendant_name": self.txt_defendant.text().strip(),
            "full_date": c_date,
            "refund_total": refund,
            "judge_1_name": self.txt_judge1.text().strip(),
            "judge_2_name": self.txt_judge2.text().strip(),
        }

        dyn_replacements = self.dynamic_variables_panel_comp.get_dynamic_values()
        self._inject_custom_variables(data, dyn_replacements)

        summary_payload = {
            **data,
            "hearing_date": c_date,
            "hearing_time": self.txt_time.text().strip(),
        }
        if not self._confirm_with_summary_dialog("compromise", summary_payload, summary_section_index=2):
            return

        safe_black = self._sanitize_filename_part(case_black)
        default_filename = f"คำพิพากษาตามยอม_{safe_black}.docx"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "บันทึกคำพิพากษาตามยอม (.docx)", default_filename, "Word Document (*.docx)"
        )
        if not save_path:
            return

        out = self._run_docx_generation(
            generate_compromise_docx, tpl_path, save_path, data, "คำพิพากษาตามยอม"
        )
        if out:
            self.reset_dirty()

    def get_tutorial_steps(self):
        """Return context-aware tutorial steps for Step 4 (Report or Compromise)."""
        from ui.components.tutorial_overlay import TutorialStep

        if self.doc_type == "compromise":
            return [
                TutorialStep(
                    target=self.txt_judge1,
                    title="ระบบจับคู่องค์คณะผู้พิพากษา",
                    description="พิมพ์หรือเลือกชื่อผู้พิพากษาเจ้าของสำนวน เมื่อพบประวัติการจับคู่ ระบบจะเติมชื่อองค์คณะคนที่ 2 ให้อัตโนมัติ",
                    preferred_position="bottom",
                ),
                TutorialStep(
                    target=self.btn_sec_tab2,
                    title="แท็บที่ 2: ข้อมูลคำพิพากษาตามยอม",
                    description="กรอกเรื่องแห่งคดี วันที่สัญญาประนีประนอมยอมความ และยอดเงินคืนค่าขึ้นศาลเป็นกรณีพิเศษ",
                    preferred_position="bottom",
                ),
                TutorialStep(
                    target=self.btn_sec_tab3,
                    title="แท็บที่ 3: สรุปและสร้างเอกสาร",
                    description="ตรวจสอบความครบถ้วนของข้อมูลทั้งหมด แล้วกดสร้างไฟล์ Word คำพิพากษาตามยอม หรือกด Ctrl+S",
                    preferred_position="bottom",
                ),
            ]

        return [
            TutorialStep(
                target=self.txt_judge1,
                title="ระบบจับคู่องค์คณะผู้พิพากษา",
                description="พิมพ์หรือเลือกชื่อผู้พิพากษาเจ้าของสำนวน เมื่อพบประวัติการจับคู่ ระบบจะเติมชื่อองค์คณะคนที่ 2 ให้อัตโนมัติ",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.btn_sec_tab2,
                title="แท็บที่ 2: รายชื่อผู้มาศาล",
                description="เลือกบทบาทผู้มาศาล เช่น โจทก์ จำเลย ทนายความ พร้อมจัดเรียงตามลำดับพิธีการศาลไทย",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.btn_sec_tab3,
                title="แท็บที่ 3: ย่อหน้าและสร้างรายงาน",
                description="พิมพ์หรือดึงข้อความจากแม่แบบย่อหน้า และกดสร้างไฟล์ Word หรือกด Ctrl+S",
                preferred_position="bottom",
            ),
        ]

    def has_unsaved_content(self) -> bool:
        """Return True if the user edited the form or added non-empty paragraphs/signatories."""
        if self._is_dirty:
            return True
        if self.doc_type != "compromise" and self.paragraphs_widget.is_early_compromise_enabled():
            return True
        if any(hasattr(card, "get_text") and card.get_text().strip() for card in self.paragraph_cards):
            return True
        if self.doc_type != "compromise" and self.signatories_widget.get_signatories():
            return True
        return False
