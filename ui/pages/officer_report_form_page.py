"""
Page 4 (Officer Report): 3-Section Sequential Wizard Workflow for Form 23 (รายงานเจ้าหน้าที่ ตกลงกันได้)
Section 1: Case Information & Reporting Officer (owner_name, owner_position)
Section 2: Optional Bottom Signatories Toggle & Signatories Manager
Section 3: Optional Report Paragraphs & Word Document Generator
"""

import os
import re
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QMessageBox, QStackedWidget, QFileDialog,
    QSizePolicy, QCheckBox
)
from PySide6.QtCore import Qt, Signal

from constants import DEFAULT_CASE_TYPES
from services.docx_service import generate_officer_report_docx, format_attendees_summary
from services.template_variable_service import get_variable_replace_pattern, parse_thai_date_components
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.dialogs.template_select_dialog import TemplateSelectDialog
from ui.components.signatories_manager import SignatoriesManagerWidget
from ui.components.form_sections import (
    CaseInfoSectionWidget,
    OwnerInfoSectionWidget,
    ParagraphsSectionWidget,
    DynamicVariablesPanel,
)
from ui.components.paragraph_card import ParagraphCard
from ui.components.doc_type_quick_switch import DocTypeQuickSwitchBar


class OfficerReportFormPage(QWidget):
    """Step 4 (Officer Report): 3-section modular wizard for Form 23 (รายงานเจ้าหน้าที่ ตกลงกันได้)."""

    back_to_doc_type_requested = Signal()
    back_to_table_requested = Signal()
    court_saved_as_default = Signal(str)
    owner_saved_as_default = Signal(str, str)
    quick_switch_doc_type_requested = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc_type: str = "officer_report"
        self.form_section: int = 0
        self.case_types_list: List[str] = list(DEFAULT_CASE_TYPES)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 20, 32, 20)
        layout.setSpacing(14)

        # -------------------------------------------------------------
        # Header Bar
        # -------------------------------------------------------------
        header_layout = QHBoxLayout()
        self.lbl_page_title = QLabel("ขั้นตอนที่ 4: จัดทำรายงานเจ้าหน้าที่ (ตกลงกันได้) — แบบพิมพ์ ๒๓")
        self.lbl_page_title.setObjectName("stepPageTitle")
        header_layout.addWidget(self.lbl_page_title)
        header_layout.addStretch()

        self.quick_switch_bar = DocTypeQuickSwitchBar("officer_report", self)
        self.quick_switch_bar.switch_requested.connect(self.quick_switch_doc_type_requested.emit)
        header_layout.addWidget(self.quick_switch_bar)

        btn_back_doctype = QPushButton("เปลี่ยนประเภทเอกสาร")
        btn_back_doctype.setObjectName("secondaryButton")
        btn_back_doctype.setIcon(get_icon("arrow-left", color="#4c1d95", size=15))
        btn_back_doctype.setStyleSheet(
            "QPushButton { border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 7px 14px; font-weight: 500; font-size: 13.5px; background: #ffffff; color: #1e293b; } "
            "QPushButton:hover { background-color: #f3e8ff; border-color: #c084fc; color: #4c1d95; }"
        )
        btn_back_doctype.setToolTip("ย้อนกลับไปยังขั้นตอนเลือกประเภทเอกสาร [PgUp]")
        btn_back_doctype.clicked.connect(self.back_to_doc_type_requested.emit)
        header_layout.addWidget(btn_back_doctype)

        btn_back_table = QPushButton("เปลี่ยนคดี (กลับตาราง)")
        btn_back_table.setObjectName("secondaryButton")
        btn_back_table.setIcon(get_icon("rotate-ccw", color="#4c1d95", size=15))
        btn_back_table.setStyleSheet(
            "QPushButton { border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 7px 14px; font-weight: 500; font-size: 13.5px; background: #ffffff; color: #1e293b; } "
            "QPushButton:hover { background-color: #f3e8ff; border-color: #c084fc; color: #4c1d95; }"
        )
        btn_back_table.setToolTip("กลับไปยังตารางเลือกคดี")
        btn_back_table.clicked.connect(self.back_to_table_requested.emit)
        header_layout.addWidget(btn_back_table)
        layout.addLayout(header_layout)

        # -------------------------------------------------------------
        # Section Stepper Tabs (Breadcrumbs)
        # -------------------------------------------------------------
        stepper_bar = QHBoxLayout()
        stepper_bar.setSpacing(10)

        self.btn_sec_tab1 = QPushButton("1. ข้อมูลคดี & เจ้าหน้าที่")
        self.btn_sec_tab1.setObjectName("stepperTabButton")
        self.btn_sec_tab1.setIcon(get_icon("file-text", color="#4c1d95", size=16))
        self.btn_sec_tab1.clicked.connect(lambda: self.set_form_section(0))
        stepper_bar.addWidget(self.btn_sec_tab1)

        self.btn_sec_tab2 = QPushButton("2. ช่องลายเซ็นด้านล่าง")
        self.btn_sec_tab2.setObjectName("stepperTabButton")
        self.btn_sec_tab2.setIcon(get_icon("users", color="#4c1d95", size=16))
        self.btn_sec_tab2.clicked.connect(lambda: self.set_form_section(1))
        stepper_bar.addWidget(self.btn_sec_tab2)

        self.btn_sec_tab3 = QPushButton("3. ย่อหน้าข้อความ & สร้างรายงาน")
        self.btn_sec_tab3.setObjectName("stepperTabButton")
        self.btn_sec_tab3.setIcon(get_icon("clipboard-list", color="#4c1d95", size=16))
        self.btn_sec_tab3.clicked.connect(lambda: self.set_form_section(2))
        stepper_bar.addWidget(self.btn_sec_tab3)
        layout.addLayout(stepper_bar)

        # -------------------------------------------------------------
        # Sub Stacked Widget (Sequential Sections)
        # -------------------------------------------------------------
        self.form_sub_stack = QStackedWidget()
        self.form_sub_stack.setObjectName("formSubStack")

        # =============================================================
        # SUB-PAGE 0 (Section 1: ข้อมูลคดี & เจ้าหน้าที่ผู้รายงาน)
        # =============================================================
        self.page_sec1 = QWidget()
        sec1_vbox = QVBoxLayout(self.page_sec1)
        sec1_vbox.setContentsMargins(0, 0, 0, 0)
        sec1_vbox.setSpacing(12)

        scroll_sec1 = QScrollArea()
        scroll_sec1.setWidgetResizable(True)
        scroll_sec1.setObjectName("scrollArea")
        container_sec1 = QWidget()
        lay_sec1 = QVBoxLayout(container_sec1)
        lay_sec1.setContentsMargins(18, 16, 18, 16)
        lay_sec1.setSpacing(18)

        self.case_info_widget = CaseInfoSectionWidget(self.case_types_list, self)
        self.case_info_widget.court_saved_as_default.connect(self.court_saved_as_default.emit)
        lay_sec1.addWidget(self.case_info_widget)

        self.owner_info_widget = OwnerInfoSectionWidget(self)
        self.owner_info_widget.owner_saved_as_default.connect(self.owner_saved_as_default.emit)
        lay_sec1.addWidget(self.owner_info_widget)
        lay_sec1.addStretch()

        scroll_sec1.setWidget(container_sec1)
        sec1_vbox.addWidget(scroll_sec1)

        # Bottom Bar Section 1
        sec1_bottom = QHBoxLayout()
        btn_sec1_back = QPushButton("กลับเลือกประเภทเอกสาร")
        btn_sec1_back.setObjectName("secondaryButton")
        btn_sec1_back.setIcon(get_icon("arrow-left", color="#4c1d95", size=16))
        btn_sec1_back.setStyleSheet(
            "QPushButton { border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 9px 16px; font-weight: 500; font-size: 14px; background: #ffffff; color: #1e293b; } "
            "QPushButton:hover { background-color: #f3e8ff; border-color: #c084fc; color: #4c1d95; }"
        )
        btn_sec1_back.setToolTip("ย้อนกลับหน้าเลือกประเภทเอกสาร [PgUp]")
        btn_sec1_back.clicked.connect(self.back_to_doc_type_requested.emit)
        sec1_bottom.addWidget(btn_sec1_back)
        sec1_bottom.addStretch()

        self.btn_sec1_next = QPushButton("ต่อไป: ตั้งค่าช่องลายเซ็นด้านล่าง")
        self.btn_sec1_next.setObjectName("primaryButtonLarge")
        self.btn_sec1_next.setIcon(get_icon("arrow-right", color="#ffffff", size=16))
        self.btn_sec1_next.setStyleSheet(
            "QPushButton { background-color: #4c1d95; color: #ffffff; padding: 13px 30px; font-size: 16px; font-weight: 600; border-radius: 8px; border: 1px solid #3b0764; } "
            "QPushButton:hover { background-color: #5b21b6; } "
            "QPushButton:pressed { background-color: #3b0764; }"
        )
        self.btn_sec1_next.setToolTip("ไปยังขั้นตอนตั้งค่าช่องลายเซ็นด้านล่าง [PgDown]")
        self.btn_sec1_next.clicked.connect(lambda: self.set_form_section(1))
        sec1_bottom.addWidget(self.btn_sec1_next)
        sec1_vbox.addLayout(sec1_bottom)

        self.form_sub_stack.addWidget(self.page_sec1)

        # =============================================================
        # SUB-PAGE 1 (Section 2: สวิตช์แสดง/ซ่อนช่องลายเซ็นด้านล่าง)
        # =============================================================
        self.page_sec2 = QWidget()
        sec2_vbox = QVBoxLayout(self.page_sec2)
        sec2_vbox.setContentsMargins(0, 0, 0, 0)
        sec2_vbox.setSpacing(10)

        scroll_sec2 = QScrollArea()
        scroll_sec2.setWidgetResizable(True)
        scroll_sec2.setObjectName("scrollArea")
        scroll_sec2.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container_sec2 = QWidget()
        lay_sec2 = QVBoxLayout(container_sec2)
        lay_sec2.setContentsMargins(16, 12, 16, 12)
        lay_sec2.setSpacing(12)

        # Toggle card for showing/hiding bottom signatories
        toggle_card = QFrame()
        toggle_card.setObjectName("officerSigToggleCard")
        toggle_card.setStyleSheet("""
            QFrame#officerSigToggleCard {
                background-color: #f5f3ff;
                border: 1.5px solid #c4b5fd;
                border-radius: 10px;
            }
        """)
        t_lay = QVBoxLayout(toggle_card)
        t_lay.setContentsMargins(18, 14, 18, 14)
        t_lay.setSpacing(6)

        self.chk_show_signatories = QCheckBox("แสดงช่องลายเซ็นด้านล่างในเอกสาร Word")
        self.chk_show_signatories.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_show_signatories.setStyleSheet("""
            QCheckBox {
                font-size: 15.5px;
                font-weight: 700;
                color: #3b0764;
                spacing: 10px;
            }
            QCheckBox::indicator {
                width: 22px;
                height: 22px;
            }
        """)
        initial_show = storage_service.get_officer_report_show_signatories()
        self.chk_show_signatories.setChecked(initial_show)
        self.chk_show_signatories.toggled.connect(self._on_show_signatories_toggled)
        t_lay.addWidget(self.chk_show_signatories)

        lbl_toggle_desc = QLabel(
            "เปิดเพื่อแสดงเส้นลงลายมือชื่อ (........................................ ตำแหน่ง) ด้านล่างสุดของเอกสาร "
            "หรือปิดเพื่อนำส่วนลงลายมือชื่อด้านล่างออกทั้งหมด (จดจำค่าล่าสุดอัตโนมัติ)"
        )
        lbl_toggle_desc.setWordWrap(True)
        lbl_toggle_desc.setStyleSheet("font-size: 13px; color: #475569; padding-left: 32px;")
        t_lay.addWidget(lbl_toggle_desc)
        lay_sec2.addWidget(toggle_card)

        # Hidden-state info banner
        self.sig_hidden_banner = QFrame()
        self.sig_hidden_banner.setObjectName("sigHiddenBanner")
        self.sig_hidden_banner.setStyleSheet("""
            QFrame#sigHiddenBanner {
                background-color: #f8fafc;
                border: 1.5px dashed #cbd5e1;
                border-radius: 10px;
            }
        """)
        h_banner_lay = QHBoxLayout(self.sig_hidden_banner)
        h_banner_lay.setContentsMargins(20, 24, 20, 24)
        h_banner_lay.setSpacing(12)
        h_icon = QLabel()
        h_icon.setPixmap(get_pixmap("info", color="#64748b", size=22))
        h_banner_lay.addWidget(h_icon)
        lbl_hidden = QLabel(
            "ปิดการแสดงช่องลายเซ็นด้านล่างแล้ว — ระบบจะลบส่วนลงลายมือชื่อ ({#signatories}) ออกจากไฟล์ Word "
            "อย่างสะอาดไม่เหลือบรรทัดว่าง สามารถกด 'ต่อไป' เพื่อเข้าสู่ขั้นตอนย่อหน้าข้อความได้ทันที"
        )
        lbl_hidden.setWordWrap(True)
        lbl_hidden.setStyleSheet("font-size: 13.5px; color: #475569; font-weight: 500;")
        h_banner_lay.addWidget(lbl_hidden, 1)
        lay_sec2.addWidget(self.sig_hidden_banner)

        # Signatories Manager Widget (shown when checkbox is checked)
        self.signatories_widget = SignatoriesManagerWidget()
        self.signatories_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay_sec2.addWidget(self.signatories_widget, 1)
        lay_sec2.addStretch()

        self._apply_signatories_visibility(initial_show)

        scroll_sec2.setWidget(container_sec2)
        sec2_vbox.addWidget(scroll_sec2, 1)

        # Bottom Bar Section 2
        sec2_bottom = QHBoxLayout()
        btn_sec2_back = QPushButton("ย้อนกลับ: ข้อมูลคดี & เจ้าหน้าที่")
        btn_sec2_back.setObjectName("secondaryButton")
        btn_sec2_back.setIcon(get_icon("arrow-left", color="#4c1d95", size=16))
        btn_sec2_back.setStyleSheet(
            "QPushButton { border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 9px 16px; font-weight: 500; font-size: 14px; background: #ffffff; color: #1e293b; } "
            "QPushButton:hover { background-color: #f3e8ff; border-color: #c084fc; color: #4c1d95; }"
        )
        btn_sec2_back.setToolTip("ย้อนกลับไปยังข้อมูลคดี [PgUp]")
        btn_sec2_back.clicked.connect(lambda: self.set_form_section(0))
        sec2_bottom.addWidget(btn_sec2_back)
        sec2_bottom.addStretch()

        btn_sec2_next = QPushButton("ต่อไป: ย่อหน้าข้อความ & สร้างรายงาน")
        btn_sec2_next.setObjectName("primaryButtonLarge")
        btn_sec2_next.setIcon(get_icon("arrow-right", color="#ffffff", size=16))
        btn_sec2_next.setStyleSheet(
            "QPushButton { background-color: #4c1d95; color: #ffffff; padding: 13px 30px; font-size: 16px; font-weight: 600; border-radius: 8px; border: 1px solid #3b0764; } "
            "QPushButton:hover { background-color: #5b21b6; } "
            "QPushButton:pressed { background-color: #3b0764; }"
        )
        btn_sec2_next.setToolTip("ไปยังขั้นตอนย่อหน้าข้อความ [PgDown]")
        btn_sec2_next.clicked.connect(lambda: self.set_form_section(2))
        sec2_bottom.addWidget(btn_sec2_next)
        sec2_vbox.addLayout(sec2_bottom)

        self.form_sub_stack.addWidget(self.page_sec2)

        # =============================================================
        # SUB-PAGE 2 (Section 3: ย่อหน้าข้อความ & สร้างรายงาน Word)
        # =============================================================
        self.page_sec3 = QWidget()
        sec3_vbox = QVBoxLayout(self.page_sec3)
        sec3_vbox.setContentsMargins(0, 0, 0, 0)
        sec3_vbox.setSpacing(12)

        scroll_sec3 = QScrollArea()
        scroll_sec3.setWidgetResizable(True)
        scroll_sec3.setObjectName("scrollArea")
        container_sec3 = QWidget()
        lay_sec3 = QVBoxLayout(container_sec3)
        lay_sec3.setContentsMargins(18, 16, 18, 16)
        lay_sec3.setSpacing(14)

        # Dynamic Variables Panel (headless/hidden for two-way sync across cards)
        self.dynamic_variables_panel = DynamicVariablesPanel(self)
        self.dynamic_variables_panel.setVisible(False)
        self.dynamic_variables_panel.btn_apply.clicked.connect(self.apply_dynamic_values_to_paragraph_cards)
        self.dynamic_variables_panel.variable_changed.connect(self._sync_var_to_cards)

        # Paragraphs Management Component
        self.paragraphs_widget = ParagraphsSectionWidget(self)
        self.paragraphs_widget.template_select_requested.connect(self.handle_add_paragraph_from_template)
        self.paragraphs_widget.paragraphs_changed.connect(self.scan_and_update_dynamic_fields)
        self.paragraphs_widget.chip_value_changed.connect(self._sync_var_from_card)
        lay_sec3.addWidget(self.paragraphs_widget)
        lay_sec3.addStretch()

        scroll_sec3.setWidget(container_sec3)
        sec3_vbox.addWidget(scroll_sec3)

        # Bottom Bar Section 3
        sec3_bottom = QHBoxLayout()
        btn_sec3_back = QPushButton("ย้อนกลับ: ช่องลายเซ็นด้านล่าง")
        btn_sec3_back.setObjectName("secondaryButton")
        btn_sec3_back.setIcon(get_icon("arrow-left", color="#4c1d95", size=16))
        btn_sec3_back.setStyleSheet(
            "QPushButton { border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 9px 16px; font-weight: 500; font-size: 14px; background: #ffffff; color: #1e293b; } "
            "QPushButton:hover { background-color: #f3e8ff; border-color: #c084fc; color: #4c1d95; }"
        )
        btn_sec3_back.setToolTip("ย้อนกลับไปยังช่องลายเซ็นด้านล่าง [PgUp]")
        btn_sec3_back.clicked.connect(lambda: self.set_form_section(1))
        sec3_bottom.addWidget(btn_sec3_back)
        sec3_bottom.addStretch()

        btn_check_tpl = QPushButton("ตรวจสอบ/กู้คืนแม่แบบ Word")
        btn_check_tpl.setObjectName("secondaryButton")
        btn_check_tpl.setIcon(get_icon("file-text", color="#4c1d95", size=16))
        btn_check_tpl.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #4c1d95;
                border: 1.5px solid #d8b4fe;
                border-radius: 6px;
                padding: 10px 16px;
                font-weight: 500;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #f3e8ff;
                border-color: #a855f7;
            }
        """)
        btn_check_tpl.setToolTip("ตรวจสอบความถูกต้องของแม่แบบรายงานเจ้าหน้าที่ หรือกู้คืนแม่แบบเริ่มต้น")
        btn_check_tpl.clicked.connect(self.open_template_recovery)
        sec3_bottom.addWidget(btn_check_tpl)

        btn_generate = QPushButton("สร้างรายงานเจ้าหน้าที่ (Word .docx)")
        btn_generate.setObjectName("primaryButtonLarge")
        btn_generate.setIcon(get_icon("file-text", color="#ffffff", size=18))
        btn_generate.setStyleSheet(
            "QPushButton { background-color: #4c1d95; color: #ffffff; padding: 13px 32px; font-size: 16px; font-weight: 600; border-radius: 8px; border: 1px solid #3b0764; } "
            "QPushButton:hover { background-color: #5b21b6; } "
            "QPushButton:pressed { background-color: #3b0764; }"
        )
        btn_generate.setToolTip("สร้างไฟล์ Word รายงานเจ้าหน้าที่ [Ctrl+S หรือ F5]")
        btn_generate.clicked.connect(self.handle_generate_docx)
        sec3_bottom.addWidget(btn_generate)
        sec3_vbox.addLayout(sec3_bottom)

        self.form_sub_stack.addWidget(self.page_sec3)
        layout.addWidget(self.form_sub_stack, 1)

        # Initialize Section 0
        self.set_form_section(0)
        self.add_paragraph_card("")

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
    def paragraph_cards(self) -> List[ParagraphCard]:
        return self.paragraphs_widget.paragraph_cards

    # -------------------------------------------------------------------------
    # Signatories Toggle Logic
    # -------------------------------------------------------------------------
    def _on_show_signatories_toggled(self, checked: bool):
        storage_service.set_officer_report_show_signatories(checked)
        self._apply_signatories_visibility(checked)

    def _apply_signatories_visibility(self, show: bool):
        self.signatories_widget.setVisible(show)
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
        if hasattr(self.signatories_widget, 'refresh_chips'):
            self.signatories_widget.refresh_chips()

    def refresh_default_owner(self):
        self.owner_info_widget.load_defaults()

    def set_form_section(self, sec_idx: int):
        self.form_section = sec_idx
        self.form_sub_stack.setCurrentIndex(sec_idx)

        for idx, btn in enumerate([self.btn_sec_tab1, self.btn_sec_tab2, self.btn_sec_tab3]):
            btn.setProperty("active", idx == sec_idx)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        if sec_idx == 2:
            self.scan_and_update_dynamic_fields()

    def focus_first_field(self):
        self.case_info_widget.focus_first_empty_field()

    def has_unsaved_content(self) -> bool:
        if any(card.get_text() for card in self.paragraph_cards):
            return True
        if self.chk_show_signatories.isChecked() and self.signatories_widget.get_signatories():
            return True
        return False

    def load_case_data(self, row: Dict[str, Any], mapping: Dict[str, str]):
        """Load selected Excel case row into Section 1 and reset Section 2 & 3."""
        self.case_info_widget.load_case_row(row, mapping)
        self.owner_info_widget.load_defaults()

        # Reload persisted signatories visibility preference and clear per-case list
        saved_show = storage_service.get_officer_report_show_signatories()
        self.chk_show_signatories.blockSignals(True)
        self.chk_show_signatories.setChecked(saved_show)
        self.chk_show_signatories.blockSignals(False)
        self._apply_signatories_visibility(saved_show)
        self.signatories_widget.clear_all()

        # Reset Section 3 to 1 empty paragraph card
        self.paragraphs_widget.clear_paragraphs()
        self.add_paragraph_card("")
        self.set_form_section(0)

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

    def handle_add_paragraph_from_template(self):
        dlg = TemplateSelectDialog(self)
        if dlg.exec() and dlg.selected_content:
            self.add_paragraph_card(dlg.selected_content)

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

    def apply_dynamic_values_to_paragraph_cards(self):
        self.dynamic_variables_panel.apply_dynamic_values_to_paragraph_cards(self.paragraph_cards)
        self.scan_and_update_dynamic_fields()

    def _sync_var_to_cards(self, var_name: str, new_val: str):
        for card in self.paragraph_cards:
            if hasattr(card, 'chip_components') and var_name in card.chip_components:
                comp = card.chip_components[var_name]
                if comp.get_value() != new_val:
                    comp.set_value(new_val)

    def _sync_var_from_card(self, var_name: str, new_val: str):
        self.dynamic_variables_panel.sync_var_from_card(var_name, new_val)

    # -------------------------------------------------------------------------
    # Document Generation
    # -------------------------------------------------------------------------
    def get_default_output_filename(self) -> str:
        case_black = self.txt_case_black.text().strip()
        safe_black = re.sub(r'[\\/*?:"<>|]', '-', case_black) if case_black else "ไม่ระบุเลขคดี"
        return f"รายงานเจ้าหน้าที่_ตกลงกันได้_{safe_black}.docx"

    def trigger_generate_document(self):
        self.handle_generate_docx()

    def handle_generate_docx(self):
        case_black = self.txt_case_black.text().strip()
        if not case_black:
            QMessageBox.warning(self, "แจ้งเตือน", "กรุณาระบุคดีหมายเลขดำที่ในแบบฟอร์ม")
            self.set_form_section(0)
            self.txt_case_black.setFocus()
            return

        raw_hearing_date = self.case_info_widget.get_hearing_date()
        if raw_hearing_date:
            d_val, m_val, y_val = parse_thai_date_components(raw_hearing_date)
            if not (d_val and m_val and y_val):
                QMessageBox.warning(
                    self, "รูปแบบวันที่ไม่ถูกต้องหรือกรอกไม่ครบ",
                    "กรุณากรอกวันที่ให้ครบทั้ง วัน เดือน และ พ.ศ.\n\n"
                    "ตัวอย่างรูปแบบที่รองรับ:\n"
                    "• 18 ธันวาคม 2569\n"
                    "• 18 ธ.ค. 69\n"
                    "• 18/12/2569 หรือ 18/12/69"
                )
                self.set_form_section(0)
                self.txt_hearing_date.setFocus()
                self.txt_hearing_date.selectAll()
                return
        else:
            d_val, m_val, y_val = "", "", ""

        # Warn (non-blocking) if owner_name or owner_position is empty
        owner_data = self.owner_info_widget.get_data()
        if not owner_data["owner_name"] or not owner_data["owner_position"]:
            missing_parts = []
            if not owner_data["owner_name"]:
                missing_parts.append("• ชื่อ-สกุลเจ้าหน้าที่ (owner_name)")
            if not owner_data["owner_position"]:
                missing_parts.append("• ตำแหน่งเจ้าหน้าที่ (owner_position)")
            reply = QMessageBox.question(
                self, "ข้อมูลเจ้าหน้าที่ยังไม่ครบถ้วน",
                "ยังไม่ได้กรอกข้อมูลเจ้าหน้าที่ผู้รายงานดังต่อไปนี้:\n"
                + "\n".join(missing_parts)
                + "\n\nท่านต้องการดำเนินการสร้างไฟล์ Word ต่อโดยเว้นว่างช่องดังกล่าวหรือไม่?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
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
                self, "ข้อผิดพลาด",
                f"ไม่พบไฟล์ Template Word สำหรับรายงานเจ้าหน้าที่ (.docx) ในโฟลเดอร์:\n{tpl_dir}\n\n"
                f"ต้องการไฟล์: 'รายงานเจ้าหน้าที่ ตกลงกันได้.docx'"
            )
            return

        from services.template_recovery_service import validate_word_template, restore_word_template
        v_res = validate_word_template(tpl_path, "officer_report")
        if not v_res["valid"] and v_res.get("status_level") == "error":
            missing_items = []
            for ml in v_res.get("missing_loops", []):
                missing_items.append(f"• {ml['issue']} ({ml['start_tag']} ... {ml['end_tag']})")
            for se in v_res.get("syntax_errors", []):
                missing_items.append(f"• {se}")
            missing_text = "\n".join(missing_items) if missing_items else v_res["status_message"]

            reply = QMessageBox.warning(
                self, "แม่แบบเอกสารไม่สมบูรณ์",
                f"ไฟล์แม่แบบ '{v_res['filename']}' ตรวจพบข้อผิดพลาดที่ไม่สามารถสร้างเอกสารได้:\n\n"
                f"{missing_text}\n\n"
                f"ท่านต้องการให้ระบบกู้คืนแม่แบบเป็นค่าเริ่มต้นของโปรแกรมเดี๋ยวนี้หรือไม่?\n"
                f"(ระบบจะสำรองไฟล์ปัจจุบันไว้ใน templates/backup/ ให้อัตโนมัติ)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply == QMessageBox.StandardButton.Yes:
                ok, msg, _ = restore_word_template(v_res["filename"])
                if ok:
                    QMessageBox.information(self, "กู้คืนแม่แบบสำเร็จ", f"{msg}\n\nระบบจะเริ่มสร้างเอกสารต่อให้ทันทีครับ")
                    tpl_path = self.get_active_template_path()
                else:
                    QMessageBox.critical(self, "กู้คืนล้มเหลว", msg)
                    return
            else:
                return

        default_filename = self.get_default_output_filename()
        save_path, _ = QFileDialog.getSaveFileName(
            self, "บันทึกรายงานเจ้าหน้าที่ (.docx)", default_filename, "Word Document (*.docx)"
        )
        if not save_path:
            return

        dyn_replacements = self.dynamic_variables_panel.get_dynamic_values()

        raw_paragraphs = []
        for card in self.paragraph_cards:
            txt = card.get_text()
            if not txt:
                continue

            card_vals = {}
            if hasattr(card, 'chip_components'):
                for c_var, comp in card.chip_components.items():
                    val = comp.get_value()
                    if val:
                        card_vals[c_var] = val
            elif hasattr(card, 'var_inputs'):
                for c_var, inp in card.var_inputs.items():
                    val = inp.text().strip() if hasattr(inp, 'text') else getattr(inp, 'get_value', lambda: '')()
                    if val:
                        card_vals[c_var] = val

            merged_vals = dict(dyn_replacements)
            merged_vals.update(card_vals)

            for v_name, v_val in merged_vals.items():
                if v_val:
                    pattern = get_variable_replace_pattern(v_name)
                    txt = re.sub(pattern, lambda m, val=v_val: val, txt)

            raw_paragraphs.append(txt)

        case_data = self.case_info_widget.get_case_data()
        show_sigs = self.chk_show_signatories.isChecked()
        sigs_list = self.signatories_widget.get_signatories() if show_sigs else []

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
            "attendees_summary": format_attendees_summary(sigs_list) if sigs_list else "",
            "paragraphs": raw_paragraphs,
            "show_signatories": show_sigs,
            "signatories": sigs_list,
        }
        for v_name, v_val in dyn_replacements.items():
            if v_name not in data:
                data[v_name] = v_val

        try:
            out = generate_officer_report_docx(tpl_path, save_path, data)
            msg = QMessageBox(self)
            msg.setWindowTitle("สร้างเอกสารสำเร็จ")
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setText(f"บันทึกรายงานเจ้าหน้าที่ (ตกลงกันได้) เรียบร้อยแล้ว!\n\nตำแหน่งไฟล์:\n{out}")
            btn_open = msg.addButton("เปิดโฟลเดอร์ไฟล์", QMessageBox.ButtonRole.ActionRole)
            msg.addButton("ตกลง", QMessageBox.ButtonRole.AcceptRole)
            msg.exec()

            if msg.clickedButton() == btn_open:
                storage_service.open_folder_in_explorer(os.path.dirname(os.path.abspath(out)), select_file=out)

        except Exception as e:
            QMessageBox.critical(self, "ข้อผิดพลาด", f"ไม่สามารถสร้างไฟล์ Word ได้:\n{str(e)}")

    def open_template_recovery(self):
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog(self)
        dlg.exec()
        self.scan_and_update_dynamic_fields()

    def get_tutorial_steps(self):
        """Return tutorial steps for Officer Report Form Page."""
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.owner_info_widget,
                title="ข้อมูลเจ้าหน้าที่ผู้รายงาน",
                description="ระบบดึงชื่อและตำแหน่งเจ้าหน้าที่เริ่มต้นมาเติมให้อัตโนมัติ สามารถแก้ไขเฉพาะคดีนี้หรือกด 'ตั้งเป็นค่าเริ่มต้น' ได้ทันที",
                preferred_position="top",
            ),
            TutorialStep(
                target=self.btn_sec_tab2,
                title="เลือกแสดงหรือซ่อนช่องลายเซ็นด้านล่าง",
                description="ในขั้นตอนที่ 2 สามารถติ๊กเปิด/ปิดการแสดงช่องลายเซ็นด้านล่างสุดของรายงานเจ้าหน้าที่ได้ตามต้องการ",
                preferred_position="bottom",
            ),
        ]
