"""
CODS Welcome Wizard Dialog
4-step first-launch onboarding wizard introducing CODS,
summarizing the workflow, and configuring initial court settings.
"""

from PySide6.QtWidgets import (
    QStackedWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QCheckBox, QFrame, QWidget, QScrollArea
)
from PySide6.QtCore import Qt, Signal

from services import storage_service, icon_service
from ui.components.judicial_card import JudicialAccentCard
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_PRIMARY, COLOR_BORDER_STANDARD, COLOR_SLATE_MUTED, COLOR_CARD_SURFACE


class WelcomeWizardDialog(BaseModalDialog):
    """4-step welcome wizard displayed when CODS is launched for the first time."""
    wizard_finished = Signal(str, bool)  # (court_name, enable_tutorials)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ยินดีต้อนรับสู่ CODS")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.clamp_to_screen(700, 540, min_w=560, min_h=440)
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = self.build_header(
            "ยินดีต้อนรับสู่ CODS",
            "ระบบสนับสนุนการจัดทำเอกสารกระบวนพิจารณา คำพิพากษาตามยอม และรายงานเจ้าหน้าที่",
            icon_name="scale",
        )
        root.addWidget(header)

        # Scrollable stacked pages for high-DPI safety
        scroll = QScrollArea()
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.stack = QStackedWidget(self)
        self.stack.addWidget(self._create_intro_page())
        self.stack.addWidget(self._create_workflow_page())
        self.stack.addWidget(self._create_library_page())
        self.stack.addWidget(self._create_setup_page())
        scroll.setWidget(self.stack)
        root.addWidget(scroll, 1)

        # Standardized Footer Bar
        footer, bottom_bar = self.build_footer()

        self.lbl_dots = QLabel("●  ○  ○  ○", self)
        self.lbl_dots.setStyleSheet(f"color: {COLOR_PRIMARY}; font-size: 14px; font-weight: 600;")
        bottom_bar.addWidget(self.lbl_dots)
        bottom_bar.addStretch()

        self.btn_skip = QPushButton("ข้ามการแนะนำ", self)
        self.btn_skip.setObjectName("secondaryButtonSmall")
        self.btn_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_skip.clicked.connect(self.skip_wizard)
        bottom_bar.addWidget(self.btn_skip)

        self.btn_back = QPushButton("ย้อนกลับ", self)
        self.btn_back.setObjectName("secondaryButton")
        self.btn_back.setIcon(icon_service.get_icon("arrow-left", color="#334155", size=14))
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.clicked.connect(self.prev_page)
        self.btn_back.setEnabled(False)
        bottom_bar.addWidget(self.btn_back)

        self.btn_next = QPushButton("ถัดไป", self)
        self.btn_next.setObjectName("primaryButton")
        self.btn_next.setIcon(icon_service.get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(self.next_page)
        bottom_bar.addWidget(self.btn_next)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_next)

    def _create_intro_page(self) -> QWidget:
        """Page 1: Introduction & Highlights."""
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(14)

        card = JudicialAccentCard(
            stripe_color=COLOR_PRIMARY,
            border_color=COLOR_BORDER_STANDARD,
            bg_color=COLOR_SLATE_MUTED,
            stripe_width=4,
            radius=8,
            parent=page,
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(6)

        lbl_lead = QLabel("จัดทำเอกสารราชการจากไฟล์ตารางนัด Excel", card)
        lbl_lead.setObjectName("cardSubTitle")
        card_layout.addWidget(lbl_lead)

        lbl_sub = QLabel(
            "ระบบนำเข้าข้อมูลจากไฟล์ Excel มาจัดทำรายงานกระบวนพิจารณา รายงานกระบวนพิจารณาออนไลน์ "
            "คำพิพากษาตามยอม และรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓) โดยประมวลผลทั้งหมดภายในเครื่องของท่าน",
            card,
        )
        lbl_sub.setObjectName("cardDesc")
        lbl_sub.setWordWrap(True)
        card_layout.addWidget(lbl_sub)
        layout.addWidget(card)

        features = [
            ("file-text", "รองรับรายงานกระบวนพิจารณา (ปกติ/ออนไลน์), คำพิพากษาตามยอม และรายงานเจ้าหน้าที่"),
            ("scale", "บันทึกคู่องค์คณะผู้พิพากษาเพื่อเติมชื่อองค์คณะให้อัตโนมัติ"),
            ("clipboard-list", "คลังแม่แบบย่อหน้าพร้อมตัวแปรที่สร้างช่องกรอกตามประเภทข้อมูล"),
            ("users", "จัดการรายชื่อผู้มาศาลและเรียงลำดับตามธรรมเนียมปฏิบัติของศาล"),
        ]

        feat_layout = QVBoxLayout()
        feat_layout.setSpacing(10)
        for icon_key, text in features:
            row = QHBoxLayout()
            row.setSpacing(12)
            lbl_ico = QLabel(page)
            lbl_ico.setPixmap(icon_service.get_pixmap(icon_key, COLOR_PRIMARY, 18))
            row.addWidget(lbl_ico, 0, Qt.AlignmentFlag.AlignTop)

            lbl_txt = QLabel(text, page)
            lbl_txt.setObjectName("cardDesc")
            lbl_txt.setWordWrap(True)
            row.addWidget(lbl_txt, 1)
            feat_layout.addLayout(row)

        layout.addLayout(feat_layout)
        layout.addStretch()
        return page

    def _create_workflow_page(self) -> QWidget:
        """Page 2: 4-Step Workflow Overview."""
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(10)

        lbl_head = QLabel("ขั้นตอนการทำงาน 4 ขั้นตอน", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_head)

        steps = [
            ("1", "นำเข้าไฟล์ตารางนัด Excel", "ลากไฟล์ .xlsx หรือ .xls มาวาง หรือกดเลือกไฟล์จากเครื่อง (Ctrl+O)"),
            ("2", "ค้นหาและเลือกคดี", "กรองค้นหาเลขคดีหรือชื่อคู่ความจากตาราง (Ctrl+F)"),
            ("3", "เลือกประเภทเอกสาร", "เลือกรายงานกระบวนพิจารณา (ปกติ/ออนไลน์), คำพิพากษาตามยอม หรือรายงานเจ้าหน้าที่"),
            ("4", "ตรวจสอบและสร้างเอกสาร", "ตรวจข้อมูลคดี องค์คณะ ผู้มาศาล หรือย่อหน้าเพิ่มเติม แล้วสร้างไฟล์ Word (.docx)"),
        ]

        for num, title, desc in steps:
            step_box = QFrame(page)
            step_box.setObjectName("previewCalloutBox")
            s_layout = QHBoxLayout(step_box)
            s_layout.setContentsMargins(14, 10, 14, 10)
            s_layout.setSpacing(14)

            badge = QLabel(num, step_box)
            badge.setFixedSize(26, 26)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setStyleSheet(
                f"background-color: {COLOR_PRIMARY}; color: {COLOR_CARD_SURFACE}; "
                f"font-weight: 600; font-size: 13px; border-radius: 13px;"
            )
            s_layout.addWidget(badge)

            info_vbox = QVBoxLayout()
            info_vbox.setSpacing(2)
            lbl_stitle = QLabel(title, step_box)
            lbl_stitle.setObjectName("fieldLabel")
            info_vbox.addWidget(lbl_stitle)

            lbl_sdesc = QLabel(desc, step_box)
            lbl_sdesc.setObjectName("helperText")
            lbl_sdesc.setWordWrap(True)
            info_vbox.addWidget(lbl_sdesc)

            s_layout.addLayout(info_vbox, 1)
            layout.addWidget(step_box)

        layout.addStretch()
        return page

    def _create_library_page(self) -> QWidget:
        """Page 3: Data Library & Settings Tools Overview."""
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(10)

        lbl_head = QLabel("คลังข้อมูลและการตั้งค่า", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_head)

        lbl_desc = QLabel("เข้าถึงเครื่องมือเหล่านี้ได้ตลอดเวลาจากหน้าหลักและแถบเมนูด้านซ้าย", page)
        lbl_desc.setObjectName("helperText")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)

        tools = [
            ("clipboard-list", "คลังแม่แบบย่อหน้า (Ctrl+T)", "จัดเก็บข้อความที่ใช้ประจำพร้อมตัวแปรสำหรับเติมข้อมูล"),
            ("users", "คู่องค์คณะผู้พิพากษา (Ctrl+B)", "จับคู่ผู้พิพากษาเจ้าของสำนวนและองค์คณะเพื่อเติมชื่ออัตโนมัติ"),
            ("user", "บทบาทผู้มาศาล", "กำหนดปุ่มลัดบทบาทผู้มาศาลที่ใช้บ่อย"),
            ("settings", "ตั้งค่าข้อมูลพื้นฐาน", "กำหนดชื่อศาลเริ่มต้น ระบบออนไลน์ และเจ้าหน้าที่ผู้รายงาน"),
        ]

        for icon_key, title, desc in tools:
            tool_box = QFrame(page)
            tool_box.setObjectName("previewCalloutBox")
            t_layout = QHBoxLayout(tool_box)
            t_layout.setContentsMargins(12, 9, 12, 9)
            t_layout.setSpacing(12)

            ico_lbl = QLabel(tool_box)
            ico_lbl.setPixmap(icon_service.get_pixmap(icon_key, color=COLOR_PRIMARY, size=18))
            t_layout.addWidget(ico_lbl)

            info_vbox = QVBoxLayout()
            info_vbox.setSpacing(2)
            lbl_title = QLabel(title, tool_box)
            lbl_title.setObjectName("fieldLabel")
            info_vbox.addWidget(lbl_title)

            lbl_sub = QLabel(desc, tool_box)
            lbl_sub.setObjectName("helperText")
            lbl_sub.setWordWrap(True)
            info_vbox.addWidget(lbl_sub)

            t_layout.addLayout(info_vbox, 1)
            layout.addWidget(tool_box)

        layout.addStretch()
        return page

    def _create_setup_page(self) -> QWidget:
        """Page 4: Quick Initial Setup (Default Court Name)."""
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(14)

        lbl_head = QLabel("ตั้งค่าเริ่มต้นประจำเครื่อง", page)
        lbl_head.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_head)

        lbl_desc = QLabel(
            "ระบุชื่อศาลประจำเครื่องของท่านเพื่อให้ระบบเติมลงในเอกสารทุกฉบับอัตโนมัติ (สามารถแก้ไขภายหลังได้)",
            page,
        )
        lbl_desc.setObjectName("cardDesc")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)

        vbox_input = QVBoxLayout()
        vbox_input.setSpacing(6)

        lbl_court = QLabel("ชื่อศาลประจำเครื่อง", page)
        lbl_court.setObjectName("fieldLabel")
        vbox_input.addWidget(lbl_court)

        self.txt_court = QLineEdit(page)
        self.txt_court.setPlaceholderText("ตัวอย่าง: ศาลจังหวัดนนทบุรี")
        self.txt_court.setText(storage_service.get_default_court_name())
        self.txt_court.returnPressed.connect(self.finish_wizard)
        vbox_input.addWidget(self.txt_court)
        layout.addLayout(vbox_input)

        self.chk_enable_tours = QCheckBox("แสดงคำแนะนำการใช้งานตามขั้นตอนเมื่อเปิดแต่ละหน้าจอ", page)
        self.chk_enable_tours.setChecked(True)
        self.chk_enable_tours.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.chk_enable_tours)

        layout.addStretch()
        return page

    def update_nav(self):
        idx = self.stack.currentIndex()
        self.btn_back.setEnabled(idx > 0)

        dots = ["○", "○", "○", "○"]
        dots[idx] = "●"
        self.lbl_dots.setText("  ".join(dots))

        if idx == self.stack.count() - 1:
            self.btn_next.setText("เริ่มต้นใช้งาน")
            self.btn_next.setIcon(icon_service.get_icon("check", color=COLOR_CARD_SURFACE, size=14))
            self.txt_court.setFocus()
        else:
            self.btn_next.setText("ถัดไป")
            self.btn_next.setIcon(icon_service.get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))

    def next_page(self):
        curr = self.stack.currentIndex()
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

    def reject(self):
        # Pressing Escape marks the wizard as seen so it does not keep popping up on every launch
        storage_service.mark_tutorial_completed("welcome_wizard", True)
        super().reject()

    def finish_wizard(self):
        court_name = self.txt_court.text().strip()
        if court_name:
            storage_service.set_default_court_name(court_name)

        storage_service.mark_tutorial_completed("welcome_wizard", True)

        enable_tours = self.chk_enable_tours.isChecked()
        if not enable_tours:
            storage_service.mark_tutorial_completed("step_import", True)
            storage_service.mark_tutorial_completed("step_table", True)
            storage_service.mark_tutorial_completed("step_doctype", True)
            storage_service.mark_tutorial_completed("step_form", True)

        self.wizard_finished.emit(court_name, enable_tours)
        self.accept()

    def skip_wizard(self):
        self.reject()
