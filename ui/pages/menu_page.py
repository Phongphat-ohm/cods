"""
Page 0: Main Menu & Dashboard
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QScrollArea
)
from PySide6.QtCore import Qt, Signal
from services.icon_service import get_icon, get_pixmap, get_app_logo_pixmap
from services import storage_service
from constants import APP_NAME, APP_VERSION
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_TEXT_SUBTLE, COLOR_CARD_SURFACE


class ClickableDocCard(QFrame):
    """Clickable and keyboard-accessible card container."""
    clicked = Signal()

    def __init__(self, object_name: str = "docTypeCard", parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class MenuPage(QWidget):
    """Main menu and dashboard landing page."""

    start_requested = Signal()
    template_manager_requested = Signal()
    bench_manager_requested = Signal()
    signatory_roles_requested = Signal()
    court_settings_requested = Signal()
    template_share_requested = Signal()
    about_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def _create_utility_card(
        self,
        icon_name: str,
        title: str,
        desc: str,
        btn_label: str,
        tooltip: str,
        callback,
    ) -> tuple[ClickableDocCard, QLabel, QPushButton]:
        card = ClickableDocCard(object_name="menuSubCardFrame")
        card.clicked.connect(callback)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(10)
        lbl_ic = QLabel()
        lbl_ic.setPixmap(get_pixmap(icon_name, color=COLOR_PRIMARY, size=22))
        lbl_ic.setFixedSize(24, 24)
        lbl_t = QLabel(title)
        lbl_t.setObjectName("cardSubTitle")
        lbl_t.setWordWrap(True)
        head.addWidget(lbl_ic)
        head.addWidget(lbl_t, 1)
        lay.addLayout(head)

        lbl_d = QLabel(desc)
        lbl_d.setObjectName("cardDesc")
        lbl_d.setWordWrap(True)
        lay.addWidget(lbl_d)
        lay.addStretch()

        btn = QPushButton(btn_label)
        btn.setObjectName("secondaryButton")
        btn.setIcon(get_icon(icon_name, color=COLOR_PRIMARY, size=14))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.clicked.connect(callback)
        lay.addWidget(btn, alignment=Qt.AlignmentFlag.AlignRight)

        return card, lbl_d, btn

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll_area = QScrollArea(self)
        scroll_area.setObjectName("borderlessScrollArea")
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(16)

        # Welcome Header
        header_layout = QHBoxLayout()
        header_layout.setSpacing(16)
        header_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        logo_label = QLabel()
        logo_label.setPixmap(get_app_logo_pixmap(size=56))
        logo_label.setFixedSize(56, 56)
        logo_label.setScaledContents(True)
        header_layout.addWidget(logo_label)

        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        title = QLabel(f"ระบบงานศาล {APP_NAME}")
        title.setObjectName("welcomeTitle")
        title.setWordWrap(True)
        subtitle = QLabel(
            "จัดทำรายงานกระบวนพิจารณา (ปกติและออนไลน์) คำพิพากษาตามยอม และรายงานเจ้าหน้าที่ "
            "จากตารางนัด Excel สู่ไฟล์ Microsoft Word (.docx)"
        )
        subtitle.setObjectName("welcomeSubtitle")
        subtitle.setWordWrap(True)
        self.lbl_sub = subtitle
        v_title.addWidget(title)
        v_title.addWidget(subtitle)
        header_layout.addLayout(v_title, 1)

        layout.addLayout(header_layout)
        layout.addSpacing(4)

        # Section 1: Main Workflow
        lbl_sec_docs = QLabel("จัดทำเอกสารคดี")
        lbl_sec_docs.setObjectName("sectionHeaderTitle")
        layout.addWidget(lbl_sec_docs)

        card_report = ClickableDocCard(object_name="docTypeCard")
        self.card_report = card_report
        card_report.clicked.connect(self.start_requested.emit)
        c1_layout = QVBoxLayout(card_report)
        c1_layout.setContentsMargins(24, 20, 24, 20)
        c1_layout.setSpacing(10)

        c1_header = QHBoxLayout()
        c1_header.setSpacing(14)
        icon_box1 = QLabel()
        icon_box1.setPixmap(get_pixmap("file-text", color=COLOR_PRIMARY, size=34))
        c1_header.addWidget(icon_box1)

        v_doc1_title = QVBoxLayout()
        v_doc1_title.setSpacing(2)
        lbl_doc1_name = QLabel("สร้างเอกสารจากตารางนัด Excel")
        lbl_doc1_name.setObjectName("docTypeTitle")
        lbl_doc1_name.setWordWrap(True)
        v_doc1_title.addWidget(lbl_doc1_name)

        lbl_doc1_sub = QLabel(
            "นำเข้าไฟล์ .xlsx หรือ .xls → เลือกคดี → เลือกประเภทเอกสาร → สร้างไฟล์ Word (.docx)"
        )
        lbl_doc1_sub.setObjectName("helperText")
        lbl_doc1_sub.setWordWrap(True)
        v_doc1_title.addWidget(lbl_doc1_sub)
        c1_header.addLayout(v_doc1_title, 1)

        btn_start_1 = QPushButton("เริ่มสร้างเอกสาร")
        btn_start_1.setObjectName("primaryButtonLarge")
        btn_start_1.setIcon(get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=16))
        btn_start_1.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_start_1.setToolTip("เริ่มนำเข้าตารางนัด Excel เพื่อจัดทำเอกสาร (Ctrl+O)")
        btn_start_1.clicked.connect(self.start_requested.emit)
        self.btn_start_1 = btn_start_1
        c1_header.addWidget(btn_start_1)
        c1_layout.addLayout(c1_header)

        layout.addWidget(card_report)
        layout.addSpacing(4)

        # Section 2: Library & Settings (2x2 + clean bottom card)
        utils_head = QHBoxLayout()
        self.lbl_sec_utils = QLabel("คลังข้อมูลและการตั้งค่า")
        self.lbl_sec_utils.setObjectName("sectionHeaderTitle")
        utils_head.addWidget(self.lbl_sec_utils)
        utils_head.addStretch()

        self.btn_template_share = QPushButton("ส่งออก / นำเข้าแพ็กเกจ")
        self.btn_template_share.setObjectName("secondaryButton")
        self.btn_template_share.setIcon(get_icon("save", color=COLOR_PRIMARY, size=15))
        self.btn_template_share.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_template_share.setToolTip("ส่งออกหรือนำเข้าชุดแม่แบบย่อหน้า คู่องค์คณะ บทบาท และแม่แบบ Word (.cods)")
        self.btn_template_share.clicked.connect(self.template_share_requested.emit)
        utils_head.addWidget(self.btn_template_share)
        layout.addLayout(utils_head)

        sub_cards_layout = QGridLayout()
        sub_cards_layout.setSpacing(14)

        self.card_tpl, _, self.btn_tpl = self._create_utility_card(
            "clipboard-list",
            "คลังแม่แบบย่อหน้าส่วนตัว",
            "จัดเก็บข้อความที่ใช้ประจำ แบ่งหมวดหมู่ และกำหนดตัวแปรเพื่อนำมาเติมในเอกสาร",
            "เปิดคลังแม่แบบ",
            "จัดการคลังแม่แบบย่อหน้าส่วนตัว (Ctrl+T)",
            self.template_manager_requested.emit,
        )
        sub_cards_layout.addWidget(self.card_tpl, 0, 0)

        self.card_bench, _, self.btn_bench = self._create_utility_card(
            "users",
            "คู่องค์คณะผู้พิพากษา",
            "บันทึกคู่ผู้พิพากษาเจ้าของสำนวนและองค์คณะ เพื่อให้ระบบเติมชื่ออัตโนมัติ",
            "จัดการคู่องค์คณะ",
            "จัดการคู่องค์คณะผู้พิพากษา (Ctrl+B)",
            self.bench_manager_requested.emit,
        )
        sub_cards_layout.addWidget(self.card_bench, 0, 1)

        self.card_roles, _, self.btn_roles = self._create_utility_card(
            "user",
            "บทบาทผู้มาศาล",
            "กำหนดปุ่มลัดบทบาทผู้มาศาลที่ใช้ประจำ เช่น โจทก์ จำเลย ทนายความ",
            "จัดการบทบาท",
            "จัดการปุ่มลัดบทบาทผู้มาศาล",
            self.signatory_roles_requested.emit,
        )
        sub_cards_layout.addWidget(self.card_roles, 1, 0)

        self.card_court, self.lbl_menu_court_desc, self.btn_court = self._create_utility_card(
            "settings",
            "ตั้งค่าข้อมูลพื้นฐาน",
            "",
            "ตั้งค่าข้อมูล",
            "ตั้งค่าชื่อศาลเริ่มต้น ระบบประชุมออนไลน์ และเจ้าหน้าที่ผู้รายงาน",
            self.court_settings_requested.emit,
        )
        self.update_court_description()
        sub_cards_layout.addWidget(self.card_court, 1, 1)

        # Compact About row (balanced visual footprint)
        self.card_about = ClickableDocCard(object_name="menuSubCardFrame")
        self.card_about.clicked.connect(self.about_requested.emit)
        c5_layout = QHBoxLayout(self.card_about)
        c5_layout.setContentsMargins(18, 14, 18, 14)
        c5_layout.setSpacing(12)

        icon5 = QLabel()
        icon5.setPixmap(get_pixmap("info", color=COLOR_PRIMARY, size=20))
        c5_layout.addWidget(icon5)

        v_about = QVBoxLayout()
        v_about.setSpacing(2)
        title5 = QLabel(f"เกี่ยวกับระบบ {APP_NAME} รุ่น {APP_VERSION}")
        title5.setObjectName("fieldLabel")
        desc5 = QLabel("ดูรายละเอียดสภาพแวดล้อม ประวัติการอัปเดต และเปิดโฟลเดอร์ฐานข้อมูลหรือแม่แบบ Word")
        desc5.setObjectName("helperText")
        desc5.setWordWrap(True)
        v_about.addWidget(title5)
        v_about.addWidget(desc5)
        c5_layout.addLayout(v_about, 1)

        self.btn_about = QPushButton("เกี่ยวกับระบบ")
        self.btn_about.setObjectName("secondaryButtonSmall")
        self.btn_about.setIcon(get_icon("info", color=COLOR_PRIMARY, size=14))
        self.btn_about.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_about.setToolTip("แสดงรายละเอียดระบบและโฟลเดอร์ไฟล์ (F12)")
        self.btn_about.clicked.connect(self.about_requested.emit)
        c5_layout.addWidget(self.btn_about)

        sub_cards_layout.addWidget(self.card_about, 2, 0, 1, 2)

        layout.addLayout(sub_cards_layout)
        layout.addStretch()

        scroll_area.setWidget(content_widget)
        root_layout.addWidget(scroll_area)

    def showEvent(self, event):
        super().showEvent(event)
        self.update_court_description()

    def update_court_description(self, court_name=None):
        c = court_name if court_name is not None else storage_service.get_default_court_name()
        plat = storage_service.get_default_online_platform() or "Google Meet"
        o_name = storage_service.get_default_owner_name()
        o_pos = storage_service.get_default_owner_position()

        if o_name and o_pos:
            owner_part = f"เจ้าหน้าที่: {o_name} ({o_pos})"
        elif o_name:
            owner_part = f"เจ้าหน้าที่: {o_name}"
        elif o_pos:
            owner_part = f"ตำแหน่ง: {o_pos}"
        else:
            owner_part = "ยังไม่ได้กำหนดเจ้าหน้าที่ผู้รายงาน"

        if c:
            self.lbl_menu_court_desc.setText(f"ศาลเริ่มต้น: {c} • ออนไลน์: {plat} • {owner_part}")
            self.lbl_menu_court_desc.setStyleSheet(f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 500;")
        else:
            self.lbl_menu_court_desc.setText(f"ยังไม่ได้กำหนดชื่อศาลเริ่มต้น • ออนไลน์: {plat} • {owner_part}")
            self.lbl_menu_court_desc.setStyleSheet(f"font-size: 13px; color: {COLOR_TEXT_SUBTLE};")

    def get_tutorial_steps(self):
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.card_report,
                title="จัดทำเอกสารคดี (4 ขั้นตอน)",
                description="นำเข้าไฟล์ Excel เลือกคดี เลือกประเภทเอกสาร และสร้างไฟล์ Word (.docx)",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.card_tpl,
                title="คลังแม่แบบย่อหน้าส่วนตัว",
                description="จัดเก็บข้อความสำเร็จรูปพร้อมตัวแปร [ชื่อตัวแปร] เพื่อให้ระบบสร้างช่องกรอกอัตโนมัติ",
                preferred_position="top",
            ),
            TutorialStep(
                target=self.card_bench,
                title="คู่องค์คณะผู้พิพากษา",
                description="จับคู่ผู้พิพากษาเจ้าของสำนวนและองค์คณะ เพื่อให้ระบบเติมชื่ออัตโนมัติ",
                preferred_position="top",
            ),
            TutorialStep(
                target=self.card_roles,
                title="บทบาทผู้มาศาล",
                description="กำหนดปุ่มลัดบทบาทผู้มาศาล เช่น โจทก์ จำเลย ทนายความ สำหรับหน้าฟอร์มเอกสาร",
                preferred_position="top",
            ),
            TutorialStep(
                target=self.card_court,
                title="ตั้งค่าข้อมูลพื้นฐาน",
                description="กำหนดชื่อศาลเริ่มต้น ระบบประชุมออนไลน์ และข้อมูลเจ้าหน้าที่ผู้รายงานสำหรับแบบพิมพ์ ๒๓",
                preferred_position="top",
            ),
        ]
