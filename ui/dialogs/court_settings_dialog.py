"""
Court Settings Dialog Component
Responsive dialog to configure and save default court name, online platform,
and reporting officer defaults.
"""
from typing import Optional, List, Callable
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt

from constants import COMMON_OWNER_POSITIONS
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.components.signatories_manager import FlowLayout
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_PRIMARY, COLOR_CARD_SURFACE


class CourtSettingsDialog(BaseModalDialog):
    """Responsive dialog to configure and save default basic settings."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("ตั้งค่าข้อมูลพื้นฐาน - CODS")
        self.clamp_to_screen(680, 620, min_w=520, min_h=460)
        self.init_ui()

    def _create_section_card(self, icon_name: str, title: str, subtitle: str = "") -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("innerGroupFrame")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 16)
        card_layout.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(10)

        lbl_ic = QLabel()
        lbl_ic.setPixmap(get_pixmap(icon_name, color=COLOR_PRIMARY, size=18))
        lbl_ic.setFixedSize(22, 22)
        lbl_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head.addWidget(lbl_ic, 0, Qt.AlignmentFlag.AlignTop)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        lbl_t = QLabel(title)
        lbl_t.setObjectName("cardSubTitle")
        lbl_t.setWordWrap(True)
        v_head.addWidget(lbl_t)

        if subtitle:
            lbl_sub = QLabel(subtitle)
            lbl_sub.setObjectName("helperText")
            lbl_sub.setWordWrap(True)
            v_head.addWidget(lbl_sub)

        head.addLayout(v_head, 1)
        card_layout.addLayout(head)
        return card, card_layout

    def _create_preset_flow(self, items: List[str], on_pick: Callable[[str], None]) -> QWidget:
        container = QWidget()
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        flow = FlowLayout(container, margin=0, h_spacing=6, v_spacing=6)
        for item_text in items:
            btn = QPushButton(item_text)
            btn.setObjectName("tagButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setAutoDefault(False)
            btn.clicked.connect(lambda _, val=item_text: on_pick(val))
            flow.addWidget(btn)
        return container

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        header = self.build_header(
            "ตั้งค่าข้อมูลพื้นฐาน",
            "กำหนดค่าเริ่มต้นประจำเครื่องสำหรับชื่อศาล ระบบประชุมออนไลน์ และเจ้าหน้าที่ผู้รายงาน",
            icon_name="settings",
        )
        root_layout.addWidget(header)

        # Scrollable Body
        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("borderlessScrollArea")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self.scroll_content = QWidget()
        self.scroll_content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        body_layout = QVBoxLayout(self.scroll_content)
        body_layout.setContentsMargins(20, 16, 20, 16)
        body_layout.setSpacing(12)

        # Card 1: Default Court Name
        card_court, lay_court = self._create_section_card(
            "scale",
            "ชื่อศาลเริ่มต้น",
            "ใช้เติมลงในช่องศาลของเอกสารทุกประเภทโดยอัตโนมัติ",
        )
        self.txt_court = QLineEdit()
        self.txt_court.setPlaceholderText("ตัวอย่าง: ศาลแพ่ง, ศาลแพ่งกรุงเทพใต้, ศาลจังหวัดนนทบุรี")
        self.txt_court.setText(storage_service.get_default_court_name())
        self.txt_court.returnPressed.connect(self.save_court)
        lay_court.addWidget(self.txt_court)

        lbl_court_presets = QLabel("เลือกด่วน:")
        lbl_court_presets.setObjectName("helperText")
        lay_court.addWidget(lbl_court_presets)
        lay_court.addWidget(self._create_preset_flow(
            ["ศาลแพ่ง", "ศาลแพ่งกรุงเทพใต้", "ศาลแพ่งธนบุรี", "ศาลจังหวัดนนทบุรี", "ศาลแขวงดอนเมือง"],
            self.txt_court.setText,
        ))
        body_layout.addWidget(card_court)
        self.card_court = card_court

        # Card 2: Default Online Platform
        card_plat, lay_plat = self._create_section_card(
            "users",
            "ระบบการประชุมออนไลน์เริ่มต้น",
            "ใช้เป็นค่าเริ่มต้นเมื่อจัดทำรายงานกระบวนพิจารณาออนไลน์",
        )
        self.txt_platform = QLineEdit()
        self.txt_platform.setPlaceholderText("ตัวอย่าง: Google Meet, Zoom, Cisco Webex, Microsoft Teams")
        self.txt_platform.setText(storage_service.get_default_online_platform())
        self.txt_platform.returnPressed.connect(self.save_court)
        lay_plat.addWidget(self.txt_platform)

        lbl_plat_presets = QLabel("เลือกด่วน:")
        lbl_plat_presets.setObjectName("helperText")
        lay_plat.addWidget(lbl_plat_presets)
        lay_plat.addWidget(self._create_preset_flow(
            ["Google Meet", "Zoom", "Cisco Webex", "Microsoft Teams"],
            self.txt_platform.setText,
        ))
        body_layout.addWidget(card_plat)

        # Card 3: Reporting Officer Defaults
        card_owner, lay_owner = self._create_section_card(
            "user",
            "ข้อมูลเจ้าหน้าที่ผู้รายงานเริ่มต้น",
            "ใช้เติมชื่อและตำแหน่งอัตโนมัติในแบบฟอร์มรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓)",
        )

        owner_row = QHBoxLayout()
        owner_row.setSpacing(14)

        v_oname = QVBoxLayout()
        v_oname.setSpacing(5)
        lbl_oname = QLabel("ชื่อ-สกุลเจ้าหน้าที่")
        lbl_oname.setObjectName("fieldLabel")
        v_oname.addWidget(lbl_oname)
        self.txt_owner_name = QLineEdit()
        self.txt_owner_name.setPlaceholderText("ตัวอย่าง: นายสมชาย ใจดี")
        self.txt_owner_name.setText(storage_service.get_default_owner_name())
        self.txt_owner_name.returnPressed.connect(self.save_court)
        v_oname.addWidget(self.txt_owner_name)
        owner_row.addLayout(v_oname, 1)

        v_opos = QVBoxLayout()
        v_opos.setSpacing(5)
        lbl_opos = QLabel("ตำแหน่ง")
        lbl_opos.setObjectName("fieldLabel")
        v_opos.addWidget(lbl_opos)
        self.txt_owner_position = QLineEdit()
        self.txt_owner_position.setPlaceholderText("ตัวอย่าง: นิติกรปฏิบัติการ, เจ้าพนักงานศาลยุติธรรม")
        self.txt_owner_position.setText(storage_service.get_default_owner_position())
        self.txt_owner_position.returnPressed.connect(self.save_court)
        v_opos.addWidget(self.txt_owner_position)
        owner_row.addLayout(v_opos, 1)

        lay_owner.addLayout(owner_row)

        lbl_pos_presets = QLabel("ตำแหน่งที่ใช้ประจำ:")
        lbl_pos_presets.setObjectName("helperText")
        lay_owner.addWidget(lbl_pos_presets)
        lay_owner.addWidget(self._create_preset_flow(
            list(COMMON_OWNER_POSITIONS),
            self.txt_owner_position.setText,
        ))
        body_layout.addWidget(card_owner)

        # Card 4: Template Recovery Shortcut
        frame_tpl = QFrame()
        frame_tpl.setObjectName("previewCalloutBox")
        f_tpl_layout = QHBoxLayout(frame_tpl)
        f_tpl_layout.setContentsMargins(16, 12, 16, 12)
        f_tpl_layout.setSpacing(12)

        icon_tpl = QLabel()
        icon_tpl.setPixmap(get_pixmap("file-text", color=COLOR_PRIMARY, size=20))
        f_tpl_layout.addWidget(icon_tpl)

        v_tpl = QVBoxLayout()
        v_tpl.setSpacing(2)
        lbl_tpl_title = QLabel("ตรวจสอบและกู้คืนแม่แบบเอกสาร Word (.docx)")
        lbl_tpl_title.setObjectName("fieldLabel")
        lbl_tpl_desc = QLabel("ตรวจสอบตัวแปรที่ขาดหายหรือกู้คืนไฟล์แม่แบบต้นฉบับของระบบ")
        lbl_tpl_desc.setObjectName("helperText")
        lbl_tpl_desc.setWordWrap(True)
        v_tpl.addWidget(lbl_tpl_title)
        v_tpl.addWidget(lbl_tpl_desc)
        f_tpl_layout.addLayout(v_tpl, 1)

        btn_open_recovery = QPushButton("ตรวจสอบแม่แบบ...")
        btn_open_recovery.setObjectName("secondaryButtonSmall")
        btn_open_recovery.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open_recovery.clicked.connect(self.open_template_recovery)
        f_tpl_layout.addWidget(btn_open_recovery)

        body_layout.addWidget(frame_tpl)
        body_layout.addStretch()

        self.scroll_area.setWidget(self.scroll_content)
        root_layout.addWidget(self.scroll_area, 1)

        # Footer Bar
        footer, btn_bar = self.build_footer()
        btn_bar.addStretch()

        btn_cancel = QPushButton("ยกเลิก")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(btn_cancel)

        self.btn_save = QPushButton("บันทึกการตั้งค่า")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=15))
        self.btn_save.clicked.connect(self.save_court)
        btn_bar.addWidget(self.btn_save)

        root_layout.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_save)

    def save_court(self):
        c_name = self.txt_court.text().strip()
        p_name = self.txt_platform.text().strip() or "Google Meet"
        o_name = self.txt_owner_name.text().strip()
        o_pos = self.txt_owner_position.text().strip()

        storage_service.set_default_court_name(c_name)
        storage_service.set_default_online_platform(p_name)
        storage_service.set_default_owner_name(o_name)
        storage_service.set_default_owner_position(o_pos)
        self.accept()

    def open_template_recovery(self):
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog(self)
        dlg.exec()
