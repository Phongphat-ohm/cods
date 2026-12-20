"""
CODS First-Run Setup Wizard Dialog
5-step onboarding wizard introducing CODS and configuring user profile,
court defaults, bench pairs, templates / data import, and final summary.
Uses Global QSS tokens from ui/theme.py with zero inline setStyleSheet calls.
"""

import os
from typing import List, Dict, Any

from PySide6.QtWidgets import (
    QStackedWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QLineEdit, QCheckBox, QFrame, QWidget, QScrollArea,
    QFileDialog,
)
from PySide6.QtCore import Qt, Signal

from services import storage_service, icon_service
from ui.components.judicial_card import JudicialAccentCard
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_TEXT_MUTED,
    COLOR_DANGER,
    COLOR_BORDER_STANDARD,
    COLOR_SLATE_MUTED,
    COLOR_CARD_SURFACE,
)

_STEP_TITLES = [
    "ยินดีต้อนรับ",
    "ข้อมูลผู้ใช้และศาล",
    "คู่องค์คณะ",
    "แม่แบบและข้อมูล",
    "พร้อมใช้งาน",
]

_ONLINE_PLATFORMS = ["Google Meet", "Zoom", "Cisco Webex", "Microsoft Teams"]


class WelcomeWizardDialog(BaseModalDialog):
    """5-step setup wizard displayed on first launch or v2.0 upgrade."""

    wizard_finished = Signal(str, bool)  # (court_name, enable_tutorials)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ตั้งค่าเริ่มต้น - CODS")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.clamp_to_screen(740, 580, min_w=580, min_h=460)

        self.selected_excel_path: str = ""
        self._step_dots: List[QLabel] = []
        self._summary_labels: Dict[str, QLabel] = {}

        self.init_ui()
        self.update_nav()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = self.build_header(
            "ตั้งค่าเริ่มต้น CODS",
            "กรอกข้อมูลพื้นฐานที่จำเป็นก่อนเริ่มทำงาน ขั้นตอนเสริมสามารถข้ามและแก้ไขภายหลังได้",
            icon_name="scale",
        )
        root.addWidget(header)

        scroll = QScrollArea()
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.stack = QStackedWidget(self)
        self.stack.addWidget(self._create_intro_page())
        self.stack.addWidget(self._create_profile_and_court_page())
        self.stack.addWidget(self._create_bench_page())
        self.stack.addWidget(self._create_templates_and_import_page())
        self.stack.addWidget(self._create_summary_page())
        scroll.setWidget(self.stack)
        root.addWidget(scroll, 1)

        footer, bottom_bar = self.build_footer()

        # Compact step indicator (dots + current step name)
        indicator_row = QHBoxLayout()
        indicator_row.setSpacing(4)
        for _ in range(len(_STEP_TITLES)):
            dot = QLabel("●", self)
            dot.setObjectName("wizardStepDot")
            dot.setProperty("state", "pending")
            indicator_row.addWidget(dot)
            self._step_dots.append(dot)

        self.lbl_step_caption = QLabel("", self)
        self.lbl_step_caption.setObjectName("wizardStepCaption")
        indicator_row.addSpacing(8)
        indicator_row.addWidget(self.lbl_step_caption)
        bottom_bar.addLayout(indicator_row)
        bottom_bar.addStretch()

        self.btn_skip = QPushButton("ข้ามทั้งหมด", self)
        self.btn_skip.setObjectName("secondaryButtonSmall")
        self.btn_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_skip.clicked.connect(self.skip_wizard)
        bottom_bar.addWidget(self.btn_skip)

        self.btn_back = QPushButton("ย้อนกลับ", self)
        self.btn_back.setObjectName("secondaryButton")
        self.btn_back.setIcon(icon_service.get_icon("arrow-left", color=COLOR_TEXT_MUTED, size=14))
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.clicked.connect(self.prev_page)
        bottom_bar.addWidget(self.btn_back)

        self.btn_next = QPushButton("เริ่มตั้งค่า", self)
        self.btn_next.setObjectName("primaryButton")
        self.btn_next.setIcon(icon_service.get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(self.next_page)
        bottom_bar.addWidget(self.btn_next)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_next)

    # ------------------------------------------------------------------
    # Page 1: Welcome
    # ------------------------------------------------------------------
    def _create_intro_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 22, 28, 16)
        layout.setSpacing(18)

        card = JudicialAccentCard(
            stripe_color=COLOR_PRIMARY,
            border_color=COLOR_BORDER_STANDARD,
            bg_color=COLOR_SLATE_MUTED,
            stripe_width=4,
            radius=8,
            parent=page,
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 16, 20, 16)
        card_layout.setSpacing(6)

        lbl_lead = QLabel("พร้อมจัดทำเอกสารจากตารางนัด Excel", card)
        lbl_lead.setObjectName("cardSubTitle")
        card_layout.addWidget(lbl_lead)

        lbl_sub = QLabel(
            "นำเข้าข้อมูลคดีครั้งเดียวเพื่อสร้างรายงานกระบวนพิจารณา รายงานออนไลน์ คำพิพากษาตามยอม "
            "และรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓) ข้อมูลทั้งหมดจัดเก็บภายในเครื่องของท่าน",
            card,
        )
        lbl_sub.setObjectName("cardDesc")
        lbl_sub.setWordWrap(True)
        card_layout.addWidget(lbl_sub)
        layout.addWidget(card)

        highlights = [
            ("user", "ตั้งค่าชื่อและตำแหน่งผู้รายงาน รวมถึงชื่อศาลและระบบประชุมออนไลน์เริ่มต้น"),
            ("users", "บันทึกคู่องค์คณะผู้พิพากษาเพื่อให้ระบบเติมชื่อคู่ให้อัตโนมัติ (ข้ามได้)"),
            ("clipboard-list", "นำเข้าแพ็กเกจแม่แบบ (.cods) จัดการย่อหน้า หรือเลือกไฟล์ Excel เริ่มใช้งาน (ข้ามได้)"),
        ]
        feat_box = QVBoxLayout()
        feat_box.setSpacing(12)
        for icon_key, text in highlights:
            row = QHBoxLayout()
            row.setSpacing(12)
            lbl_ico = QLabel(page)
            lbl_ico.setPixmap(icon_service.get_pixmap(icon_key, COLOR_PRIMARY, 18))
            row.addWidget(lbl_ico, 0, Qt.AlignmentFlag.AlignTop)

            lbl_txt = QLabel(text, page)
            lbl_txt.setObjectName("cardDesc")
            lbl_txt.setWordWrap(True)
            row.addWidget(lbl_txt, 1)
            feat_box.addLayout(row)

        layout.addLayout(feat_box)
        layout.addStretch()
        return page

    # ------------------------------------------------------------------
    # Page 2: Profile & Court Defaults
    # ------------------------------------------------------------------
    def _create_profile_and_court_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 20, 28, 16)
        layout.setSpacing(14)

        lbl_head = QLabel("ข้อมูลผู้ใช้และค่าเริ่มต้นของศาล", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_head)

        lbl_desc = QLabel(
            "ระบบนำข้อมูลนี้ไปเติมในแบบฟอร์มและรายงานเจ้าหน้าที่อัตโนมัติ แก้ไขภายหลังได้ที่เมนูตั้งค่า",
            page,
        )
        lbl_desc.setObjectName("helperText")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)

        card = QFrame(page)
        card.setObjectName("wizardRowCard")
        grid = QGridLayout(card)
        grid.setContentsMargins(18, 16, 18, 16)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)

        lbl_owner = QLabel("ชื่อ–นามสกุลผู้ใช้งาน", card)
        lbl_owner.setObjectName("fieldLabel")
        self.txt_owner_name = QLineEdit(card)
        self.txt_owner_name.setPlaceholderText("ตัวอย่าง: นายสมชาย ใจดี")
        self.txt_owner_name.setText(storage_service.get_default_owner_name())

        lbl_pos = QLabel("ตำแหน่ง", card)
        lbl_pos.setObjectName("fieldLabel")
        self.txt_owner_position = QLineEdit(card)
        self.txt_owner_position.setPlaceholderText("ตัวอย่าง: เจ้าพนักงานศาลยุติธรรมชำนาญการ")
        self.txt_owner_position.setText(storage_service.get_default_owner_position())

        lbl_court = QLabel("ชื่อศาลประจำเครื่อง", card)
        lbl_court.setObjectName("fieldLabel")
        self.txt_court = QLineEdit(card)
        self.txt_court.setPlaceholderText("ตัวอย่าง: ศาลจังหวัดนนทบุรี")
        self.txt_court.setText(storage_service.get_default_court_name())

        lbl_plat = QLabel("แพลตฟอร์มออนไลน์เริ่มต้น", card)
        lbl_plat.setObjectName("fieldLabel")
        self.txt_platform = QLineEdit(card)
        self.txt_platform.setPlaceholderText("ตัวอย่าง: Google Meet, Zoom, Cisco Webex")
        self.txt_platform.setText(storage_service.get_default_online_platform())

        grid.addWidget(lbl_owner, 0, 0)
        grid.addWidget(self.txt_owner_name, 0, 1)
        grid.addWidget(lbl_pos, 1, 0)
        grid.addWidget(self.txt_owner_position, 1, 1)
        grid.addWidget(lbl_court, 2, 0)
        grid.addWidget(self.txt_court, 2, 1)
        grid.addWidget(lbl_plat, 3, 0)
        grid.addWidget(self.txt_platform, 3, 1)

        presets_row = QHBoxLayout()
        presets_row.setSpacing(6)
        lbl_pick = QLabel("เลือกด่วน:", card)
        lbl_pick.setObjectName("helperText")
        presets_row.addWidget(lbl_pick)
        for plat in _ONLINE_PLATFORMS:
            btn_p = QPushButton(plat, card)
            btn_p.setObjectName("secondaryButtonSmall")
            btn_p.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_p.clicked.connect(lambda _c=False, p=plat: self.txt_platform.setText(p))
            presets_row.addWidget(btn_p)
        presets_row.addStretch()
        grid.addLayout(presets_row, 4, 1)

        self.chk_officer_signatories = QCheckBox(
            "แสดงส่วนรายชื่อผู้มาศาลในรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓)",
            card,
        )
        self.chk_officer_signatories.setChecked(storage_service.get_officer_report_show_signatories())
        self.chk_officer_signatories.setCursor(Qt.CursorShape.PointingHandCursor)
        grid.addWidget(self.chk_officer_signatories, 5, 0, 1, 2)

        grid.setColumnStretch(1, 1)
        layout.addWidget(card)
        layout.addStretch()
        return page

    # ------------------------------------------------------------------
    # Page 3: Bench Pairs (Skippable)
    # ------------------------------------------------------------------
    def _create_bench_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 20, 28, 16)
        layout.setSpacing(12)

        head_row = QHBoxLayout()
        lbl_head = QLabel("คู่องค์คณะผู้พิพากษา", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        head_row.addWidget(lbl_head)
        head_row.addStretch()

        self.btn_open_bench_mgr = QPushButton("เปิดหน้าจัดการเต็ม", page)
        self.btn_open_bench_mgr.setObjectName("secondaryButtonSmall")
        self.btn_open_bench_mgr.setIcon(icon_service.get_icon("users", color=COLOR_PRIMARY, size=14))
        self.btn_open_bench_mgr.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_bench_mgr.clicked.connect(self._open_bench_manager)
        head_row.addWidget(self.btn_open_bench_mgr)
        layout.addLayout(head_row)

        lbl_desc = QLabel(
            "เพิ่มคู่ผู้พิพากษาที่ใช้ร่วมกันประจำเพื่อให้ระบบเติมชื่อองค์คณะให้อัตโนมัติ (ข้ามขั้นตอนนี้ได้)",
            page,
        )
        lbl_desc.setObjectName("helperText")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)

        add_card = QFrame(page)
        add_card.setObjectName("wizardRowCard")
        add_layout = QHBoxLayout(add_card)
        add_layout.setContentsMargins(14, 12, 14, 12)
        add_layout.setSpacing(8)

        self.txt_judge1 = QLineEdit(add_card)
        self.txt_judge1.setPlaceholderText("ผู้พิพากษาเจ้าของสำนวน")
        self.txt_judge2 = QLineEdit(add_card)
        self.txt_judge2.setPlaceholderText("องค์คณะ")
        self.txt_judge2.returnPressed.connect(self._quick_add_bench_pair)

        self.btn_add_bench = QPushButton("เพิ่มคู่", add_card)
        self.btn_add_bench.setObjectName("primaryButtonSmall")
        self.btn_add_bench.setIcon(icon_service.get_icon("plus", color=COLOR_CARD_SURFACE, size=13))
        self.btn_add_bench.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_bench.clicked.connect(self._quick_add_bench_pair)

        add_layout.addWidget(self.txt_judge1, 1)
        add_layout.addWidget(self.txt_judge2, 1)
        add_layout.addWidget(self.btn_add_bench)
        layout.addWidget(add_card)

        self.lbl_bench_error = QLabel("", page)
        self.lbl_bench_error.setObjectName("wizardErrorText")
        self.lbl_bench_error.setVisible(False)
        layout.addWidget(self.lbl_bench_error)

        self.lbl_bench_count = QLabel("", page)
        self.lbl_bench_count.setObjectName("fieldLabel")
        layout.addWidget(self.lbl_bench_count)

        self.bench_list_container = QWidget(page)
        self.bench_list_layout = QVBoxLayout(self.bench_list_container)
        self.bench_list_layout.setContentsMargins(0, 0, 0, 0)
        self.bench_list_layout.setSpacing(6)
        layout.addWidget(self.bench_list_container)

        layout.addStretch()
        self._refresh_bench_list()
        return page

    # ------------------------------------------------------------------
    # Page 4: Templates & Data Import (Skippable)
    # ------------------------------------------------------------------
    def _create_templates_and_import_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 20, 28, 16)
        layout.setSpacing(12)

        lbl_head = QLabel("แม่แบบและนำเข้าข้อมูล", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_head)

        lbl_desc = QLabel(
            "นำเข้าข้อมูลที่มีอยู่แล้วหรือเลือกไฟล์ตารางนัด Excel เพื่อเริ่มงานได้ทันที (ข้ามขั้นตอนนี้ได้)",
            page,
        )
        lbl_desc.setObjectName("helperText")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)

        # Card 1: .cods share package
        card_share, lay_share = self._build_action_card(
            parent=page,
            icon_name="folder-open",
            title="นำเข้าแพ็กเกจแชร์แม่แบบ (.cods)",
            desc="รับแม่แบบย่อหน้า คู่องค์คณะ หรือแม่แบบ Word จากเครื่องอื่นแบบออฟไลน์",
            btn_text="นำเข้า .cods",
            btn_callback=self._open_template_share,
        )
        layout.addWidget(card_share)

        # Card 2: Paragraph templates
        card_tpl, lay_tpl = self._build_action_card(
            parent=page,
            icon_name="clipboard-list",
            title="คลังแม่แบบย่อหน้า",
            desc="จัดการหรือเพิ่มข้อความย่อหน้าพร้อมตัวแปรสำหรับใช้ซ้ำในรายงาน",
            btn_text="จัดการแม่แบบ",
            btn_callback=self._open_template_manager,
        )
        self.lbl_tpl_status = QLabel("", card_tpl)
        self.lbl_tpl_status.setObjectName("helperText")
        lay_tpl.addWidget(self.lbl_tpl_status)
        layout.addWidget(card_tpl)

        # Card 3: Excel file picker
        card_xls, lay_xls = self._build_action_card(
            parent=page,
            icon_name="file-spreadsheet",
            title="เลือกไฟล์ตารางนัด Excel",
            desc="เมื่อกดเริ่มใช้งาน ระบบจะเปิดไฟล์นี้ไปยังตารางเลือกคดีให้ทันที",
            btn_text="เลือกไฟล์",
            btn_callback=self._browse_excel_file,
        )
        xls_status_row = QHBoxLayout()
        self.lbl_excel_status = QLabel("ยังไม่ได้เลือกไฟล์", card_xls)
        self.lbl_excel_status.setObjectName("helperText")
        xls_status_row.addWidget(self.lbl_excel_status, 1)

        self.btn_clear_excel = QPushButton("ล้างการเลือก", card_xls)
        self.btn_clear_excel.setObjectName("secondaryButtonSmall")
        self.btn_clear_excel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_excel.clicked.connect(self._clear_excel_file)
        self.btn_clear_excel.setVisible(False)
        xls_status_row.addWidget(self.btn_clear_excel)
        lay_xls.addLayout(xls_status_row)
        layout.addWidget(card_xls)

        layout.addStretch()
        self._refresh_template_status()
        return page

    # ------------------------------------------------------------------
    # Page 5: Summary
    # ------------------------------------------------------------------
    def _create_summary_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 20, 28, 16)
        layout.setSpacing(14)

        lbl_head = QLabel("ตรวจสอบก่อนเริ่มใช้งาน", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_head)

        lbl_desc = QLabel(
            "ค่าด้านล่างจะถูกบันทึกไว้ในเครื่องนี้ และสามารถปรับเปลี่ยนภายหลังได้ตลอดเวลา",
            page,
        )
        lbl_desc.setObjectName("helperText")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)

        summary_card = QFrame(page)
        summary_card.setObjectName("wizardRowCard")
        grid = QGridLayout(summary_card)
        grid.setContentsMargins(18, 16, 18, 16)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(10)

        rows = [
            ("owner", "ชื่อและตำแหน่งผู้ใช้งาน"),
            ("court", "ชื่อศาลประจำเครื่อง"),
            ("platform", "แพลตฟอร์มออนไลน์เริ่มต้น"),
            ("officer_sig", "ผู้มาศาลในรายงานเจ้าหน้าที่"),
            ("bench", "คู่องค์คณะที่บันทึก"),
            ("templates", "แม่แบบย่อหน้าในคลัง"),
            ("excel", "ไฟล์ตารางนัดที่จะเปิด"),
        ]
        for r_idx, (key, label_text) in enumerate(rows):
            lbl_k = QLabel(label_text, summary_card)
            lbl_k.setObjectName("wizardSummaryLabel")
            lbl_v = QLabel("", summary_card)
            lbl_v.setObjectName("wizardSummaryValue")
            lbl_v.setWordWrap(True)
            grid.addWidget(lbl_k, r_idx, 0)
            grid.addWidget(lbl_v, r_idx, 1)
            self._summary_labels[key] = lbl_v

        grid.setColumnStretch(1, 1)
        layout.addWidget(summary_card)

        self.chk_enable_tours = QCheckBox(
            "แสดงคำแนะนำการใช้งานตามขั้นตอนเมื่อเปิดแต่ละหน้าจอ",
            page,
        )
        self.chk_enable_tours.setChecked(True)
        self.chk_enable_tours.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.chk_enable_tours)

        layout.addStretch()
        return page

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _build_action_card(self, parent, icon_name: str, title: str, desc: str, btn_text: str, btn_callback):
        card = QFrame(parent)
        card.setObjectName("wizardRowCard")
        outer = QVBoxLayout(card)
        outer.setContentsMargins(16, 12, 16, 12)
        outer.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(12)

        lbl_ico = QLabel(card)
        lbl_ico.setPixmap(icon_service.get_pixmap(icon_name, COLOR_PRIMARY, 18))
        top.addWidget(lbl_ico, 0, Qt.AlignmentFlag.AlignTop)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        lbl_title = QLabel(title, card)
        lbl_title.setObjectName("fieldLabel")
        lbl_desc = QLabel(desc, card)
        lbl_desc.setObjectName("helperText")
        lbl_desc.setWordWrap(True)
        text_box.addWidget(lbl_title)
        text_box.addWidget(lbl_desc)
        top.addLayout(text_box, 1)

        btn = QPushButton(btn_text, card)
        btn.setObjectName("secondaryButton")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(btn_callback)
        top.addWidget(btn)

        outer.addLayout(top)
        return card, outer

    def _quick_add_bench_pair(self):
        j1 = self.txt_judge1.text().strip()
        j2 = self.txt_judge2.text().strip()
        if not j1 or not j2:
            self.lbl_bench_error.setText("กรุณากรอกทั้งชื่อผู้พิพากษาเจ้าของสำนวนและองค์คณะ")
            self.lbl_bench_error.setVisible(True)
            return

        pairs = storage_service.load_bench_pairs()
        if any(p.get("judge1", "").strip() == j1 for p in pairs):
            self.lbl_bench_error.setText(f"มีชื่อ '{j1}' อยู่ในคู่องค์คณะแล้ว")
            self.lbl_bench_error.setVisible(True)
            return

        pairs.append({"judge1": j1, "judge2": j2, "note": ""})
        storage_service.save_bench_pairs(pairs)
        self.lbl_bench_error.setVisible(False)
        self.txt_judge1.clear()
        self.txt_judge2.clear()
        self.txt_judge1.setFocus()
        self._refresh_bench_list()

    def _delete_bench_pair(self, judge1: str):
        storage_service.delete_bench_pair(judge1=judge1)
        self._refresh_bench_list()

    def _refresh_bench_list(self):
        while self.bench_list_layout.count():
            item = self.bench_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        pairs: List[Dict[str, Any]] = storage_service.load_bench_pairs()
        self.lbl_bench_count.setText(f"รายการที่บันทึกไว้ ({len(pairs)} คู่)")

        if not pairs:
            lbl_empty = QLabel("ยังไม่มีคู่องค์คณะ สามารถเพิ่มด้านบนหรือข้ามขั้นตอนนี้ได้", self.bench_list_container)
            lbl_empty.setObjectName("helperText")
            self.bench_list_layout.addWidget(lbl_empty)
            return

        for p in pairs[:6]:
            j1 = p.get("judge1", "")
            j2 = p.get("judge2", "")
            row_frame = QFrame(self.bench_list_container)
            row_frame.setObjectName("wizardBenchRow")
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(12, 6, 8, 6)
            row_layout.setSpacing(10)

            lbl = QLabel(f"{j1}  •  องค์คณะ: {j2}", row_frame)
            lbl.setObjectName("cardDesc")
            row_layout.addWidget(lbl, 1)

            btn_del = QPushButton("ลบ", row_frame)
            btn_del.setObjectName("secondaryButtonSmall")
            btn_del.setIcon(icon_service.get_icon("trash", color=COLOR_DANGER, size=12))
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.clicked.connect(lambda _c=False, name=j1: self._delete_bench_pair(name))
            row_layout.addWidget(btn_del)
            self.bench_list_layout.addWidget(row_frame)

        if len(pairs) > 6:
            lbl_more = QLabel(f"และอีก {len(pairs) - 6} คู่ (ดูทั้งหมดได้ในหน้าจัดการเต็ม)", self.bench_list_container)
            lbl_more.setObjectName("helperText")
            self.bench_list_layout.addWidget(lbl_more)

    def _open_bench_manager(self):
        from ui.dialogs.bench_manager_dialog import BenchManagerDialog
        dlg = BenchManagerDialog(self)
        dlg.exec()
        self._refresh_bench_list()

    def _open_template_share(self):
        from ui.dialogs.template_share_dialog import TemplateShareDialog
        dlg = TemplateShareDialog(self, initial_tab=1)
        dlg.exec()
        self._refresh_template_status()
        self._refresh_bench_list()

    def _open_template_manager(self):
        from ui.dialogs.template_manager_dialog import TemplateManagerDialog
        dlg = TemplateManagerDialog(self)
        dlg.exec()
        self._refresh_template_status()

    def _refresh_template_status(self):
        templates = storage_service.load_templates()
        sys_count = sum(1 for t in templates if t.get("is_system"))
        user_count = len(templates) - sys_count
        self.lbl_tpl_status.setText(
            f"มีแม่แบบในคลัง {len(templates)} รายการ (แม่แบบระบบ {sys_count} • แม่แบบส่วนตัว {user_count})"
        )

    def _browse_excel_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "เลือกไฟล์ตารางนัด Excel",
            "",
            "Excel Files (*.xlsx *.xls)",
        )
        if path and os.path.isfile(path):
            self.selected_excel_path = path
            self.lbl_excel_status.setText(f"เลือกแล้ว: {os.path.basename(path)}")
            self.btn_clear_excel.setVisible(True)
            self._update_final_button_label()

    def _clear_excel_file(self):
        self.selected_excel_path = ""
        self.lbl_excel_status.setText("ยังไม่ได้เลือกไฟล์")
        self.btn_clear_excel.setVisible(False)
        self._update_final_button_label()

    def _set_summary_value(self, key: str, text: str, status: str = "set"):
        lbl = self._summary_labels.get(key)
        if lbl is None:
            return
        lbl.setText(text)
        lbl.setProperty("status", status)
        lbl.style().unpolish(lbl)
        lbl.style().polish(lbl)

    def _refresh_summary(self):
        owner_name = self.txt_owner_name.text().strip()
        owner_pos = self.txt_owner_position.text().strip()
        if owner_name and owner_pos:
            self._set_summary_value("owner", f"{owner_name} ({owner_pos})", "set")
        elif owner_name or owner_pos:
            self._set_summary_value("owner", owner_name or owner_pos, "set")
        else:
            self._set_summary_value("owner", "ยังไม่ระบุ", "skipped")

        court = self.txt_court.text().strip()
        self._set_summary_value("court", court or "ยังไม่ระบุ", "set" if court else "skipped")

        plat = self.txt_platform.text().strip() or "Google Meet"
        self._set_summary_value("platform", plat, "set")

        show_sig = self.chk_officer_signatories.isChecked()
        self._set_summary_value("officer_sig", "แสดงผู้มาศาล" if show_sig else "ซ่อนผู้มาศาล", "set")

        bench_count = len(storage_service.load_bench_pairs())
        self._set_summary_value(
            "bench",
            f"{bench_count} คู่" if bench_count else "ข้าม (ยังไม่เพิ่ม)",
            "set" if bench_count else "skipped",
        )

        templates = storage_service.load_templates()
        self._set_summary_value("templates", f"{len(templates)} รายการ", "set" if templates else "skipped")

        if self.selected_excel_path:
            self._set_summary_value("excel", os.path.basename(self.selected_excel_path), "set")
        else:
            self._set_summary_value("excel", "ข้าม (เลือกภายหลังได้)", "skipped")

    def save_profile_settings(self):
        """Persist profile, court, online platform, and officer report defaults."""
        storage_service.set_default_owner_name(self.txt_owner_name.text().strip())
        storage_service.set_default_owner_position(self.txt_owner_position.text().strip())
        court_name = self.txt_court.text().strip()
        if court_name:
            storage_service.set_default_court_name(court_name)
        plat = self.txt_platform.text().strip() or "Google Meet"
        storage_service.set_default_online_platform(plat)
        storage_service.set_officer_report_show_signatories(self.chk_officer_signatories.isChecked())

    def _update_final_button_label(self):
        if self.stack.currentIndex() == self.stack.count() - 1:
            text = "เปิดตารางเลือกคดี" if self.selected_excel_path else "เริ่มใช้งาน CODS"
            self.btn_next.setText(text)
            self.btn_next.setIcon(icon_service.get_icon("check", color=COLOR_CARD_SURFACE, size=14))

    def update_nav(self):
        idx = self.stack.currentIndex()
        last_idx = self.stack.count() - 1

        self.btn_back.setVisible(idx > 0)
        self.btn_skip.setVisible(idx < last_idx)

        if idx == 0:
            self.btn_skip.setText("ข้ามทั้งหมด")
            self.btn_next.setText("เริ่มตั้งค่า")
            self.btn_next.setIcon(icon_service.get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))
        elif idx == 1:
            self.btn_skip.setText("ข้ามทั้งหมด")
            self.btn_next.setText("บันทึกและถัดไป")
            self.btn_next.setIcon(icon_service.get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))
            self.txt_owner_name.setFocus()
        elif idx in (2, 3):
            self.btn_skip.setText("ข้ามขั้นตอนนี้")
            self.btn_next.setText("ถัดไป")
            self.btn_next.setIcon(icon_service.get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))
        else:
            self._refresh_summary()
            self._update_final_button_label()

        for i, dot in enumerate(self._step_dots):
            state = "done" if i < idx else ("active" if i == idx else "pending")
            dot.setProperty("state", state)
            dot.style().unpolish(dot)
            dot.style().polish(dot)

        self.lbl_step_caption.setText(f"ขั้นที่ {idx + 1}/{len(_STEP_TITLES)}: {_STEP_TITLES[idx]}")

    def next_page(self):
        curr = self.stack.currentIndex()
        if curr == 1:
            self.save_profile_settings()
        if curr < self.stack.count() - 1:
            self.stack.setCurrentIndex(curr + 1)
            self.update_nav()
        else:
            self.finish_wizard()

    def prev_page(self):
        curr = self.stack.currentIndex()
        if curr > 0:
            self.stack.setCurrentIndex(curr - 1)
            self.update_nav()

    def _mark_wizard_seen(self):
        storage_service.mark_tutorial_completed("welcome_wizard", True)
        storage_service.mark_tutorial_completed("setup_wizard_v2_done", True)

    def reject(self):
        # Closing/Esc marks the wizard as seen so it does not keep nagging on every launch
        self._mark_wizard_seen()
        super().reject()

    def finish_wizard(self):
        self.save_profile_settings()
        self._mark_wizard_seen()

        enable_tours = self.chk_enable_tours.isChecked()
        if not enable_tours:
            for key in (
                "step_menu",
                "step_import",
                "step_table",
                "step_doctype",
                "step_form",
                "step_online_form",
                "step_officer_form",
            ):
                storage_service.mark_tutorial_completed(key, True)

        self.wizard_finished.emit(self.txt_court.text().strip(), enable_tours)
        self.accept()

    def skip_wizard(self):
        curr = self.stack.currentIndex()
        if curr in (2, 3):
            # Skip only this optional step and advance
            self.stack.setCurrentIndex(curr + 1)
            self.update_nav()
        else:
            self.reject()
