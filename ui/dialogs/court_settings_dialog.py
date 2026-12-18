"""
Court Settings Dialog Component
Responsive dialog to configure and save default court name, online platform,
and reporting officer (owner_name, owner_position) settings.
"""
from typing import Optional, List, Callable
from PySide6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt

from constants import COMMON_OWNER_POSITIONS
from services import storage_service
from services.icon_service import get_icon, get_pixmap, get_app_logo_icon
from ui.components.signatories_manager import FlowLayout


CHIP_BUTTON_STYLE = """
    QPushButton {
        background-color: #f8fafc;
        color: #4c1d95;
        border: 1px solid #ddd6fe;
        border-radius: 6px;
        font-size: 12.5px;
        font-weight: 500;
        padding: 5px 10px;
    }
    QPushButton:hover {
        background-color: #f3e8ff;
        border-color: #a855f7;
    }
    QPushButton:pressed {
        background-color: #ede9fe;
    }
"""

CARD_STYLE = """
    QFrame#settingsSectionCard {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
    }
"""

INPUT_STYLE = """
    QLineEdit {
        background-color: #ffffff;
        border: 1.5px solid #cbd5e1;
        border-radius: 7px;
        padding: 8px 12px;
        font-size: 13.5px;
        color: #0f172a;
    }
    QLineEdit:focus {
        border: 2px solid #7c3aed;
        background-color: #ffffff;
    }
"""


class CourtSettingsDialog(QDialog):
    """Responsive dialog to configure and save default basic settings."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("ตั้งค่าข้อมูลพื้นฐาน - CODS")
        self.setWindowIcon(get_app_logo_icon())
        self.setMinimumSize(520, 500)
        self.setSizeGripEnabled(True)

        # Compact, well-proportioned default size
        self.resize(700, 640)

        self.init_ui()

    def _create_section_card(self, icon_name: str, title: str, subtitle: str = "") -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("settingsSectionCard")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        card.setStyleSheet(CARD_STYLE)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(10)

        icon_box = QFrame()
        icon_box.setFixedSize(34, 34)
        icon_box.setStyleSheet(
            "background-color: #f5f3ff; border: 1px solid #ddd6fe; border-radius: 8px;"
        )
        ib_lay = QVBoxLayout(icon_box)
        ib_lay.setContentsMargins(0, 0, 0, 0)
        ib_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_ic = QLabel()
        lbl_ic.setPixmap(get_pixmap(icon_name, color="#4c1d95", size=18))
        ib_lay.addWidget(lbl_ic)
        head.addWidget(icon_box)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        lbl_t = QLabel(title)
        lbl_t.setWordWrap(True)
        lbl_t.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #0f172a;")
        v_head.addWidget(lbl_t)

        if subtitle:
            lbl_sub = QLabel(subtitle)
            lbl_sub.setWordWrap(True)
            lbl_sub.setStyleSheet("font-size: 12px; color: #64748b;")
            v_head.addWidget(lbl_sub)

        head.addLayout(v_head, 1)
        card_layout.addLayout(head)
        return card, card_layout

    def _create_preset_flow(self, items: List[str], on_pick: Callable[[str], None]) -> QWidget:
        """Build a wrapping FlowLayout container of quick-pick preset chips."""
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        flow = FlowLayout(container, margin=0, h_spacing=8, v_spacing=8)
        for item_text in items:
            btn = QPushButton(item_text)
            btn.setObjectName("secondaryButtonSmall")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(CHIP_BUTTON_STYLE)
            btn.clicked.connect(lambda _, val=item_text: on_pick(val))
            flow.addWidget(btn)
        return container

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # -------------------------------------------------------------
        # Fixed Header Bar
        # -------------------------------------------------------------
        header_bar = QFrame()
        header_bar.setObjectName("settingsHeaderBar")
        header_bar.setStyleSheet("""
            QFrame#settingsHeaderBar {
                background-color: #ffffff;
                border-bottom: 1px solid #e2e8f0;
            }
        """)
        header_lay = QHBoxLayout(header_bar)
        header_lay.setContentsMargins(24, 18, 24, 16)
        header_lay.setSpacing(14)

        hdr_icon_box = QFrame()
        hdr_icon_box.setFixedSize(44, 44)
        hdr_icon_box.setStyleSheet(
            "background-color: #f5f3ff; border: 1.5px solid #ddd6fe; border-radius: 10px;"
        )
        hib_lay = QVBoxLayout(hdr_icon_box)
        hib_lay.setContentsMargins(0, 0, 0, 0)
        hib_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_hdr_icon = QLabel()
        lbl_hdr_icon.setPixmap(get_pixmap("settings", color="#4c1d95", size=24))
        hib_lay.addWidget(lbl_hdr_icon)
        header_lay.addWidget(hdr_icon_box)

        hdr_text = QVBoxLayout()
        hdr_text.setSpacing(2)
        lbl_title = QLabel("ตั้งค่าข้อมูลพื้นฐาน (Basic Settings)")
        lbl_title.setWordWrap(True)
        lbl_title.setStyleSheet("font-size: 18px; font-weight: 700; color: #4c1d95;")
        hdr_text.addWidget(lbl_title)

        lbl_desc = QLabel(
            "กำหนดค่าเริ่มต้นประจำเครื่องสำหรับชื่อศาล ระบบประชุมออนไลน์ และเจ้าหน้าที่ผู้รายงาน "
            "เพื่อนำไปเติมในแบบฟอร์มเอกสารโดยอัตโนมัติ"
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("font-size: 12.5px; color: #475569;")
        hdr_text.addWidget(lbl_desc)
        header_lay.addLayout(hdr_text, 1)

        root_layout.addWidget(header_bar)

        # -------------------------------------------------------------
        # Responsive Scrollable Body (auto-fits width to dialog window)
        # -------------------------------------------------------------
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet(
            "QScrollArea { border: none; background-color: #f8fafc; }"
        )

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("settingsScrollContent")
        self.scroll_content.setStyleSheet(
            "QWidget#settingsScrollContent { background-color: #f8fafc; }"
        )
        self.scroll_content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        body_layout = QVBoxLayout(self.scroll_content)
        body_layout.setContentsMargins(20, 16, 20, 16)
        body_layout.setSpacing(12)

        # Card 1: Default Court Name
        card_court, lay_court = self._create_section_card(
            "scale",
            "ชื่อศาลเริ่มต้น (Default Court Name)",
            "ใช้เติมลงในช่องศาลของรายงานกระบวนพิจารณา คำพิพากษาตามยอม และรายงานเจ้าหน้าที่โดยอัตโนมัติ"
        )
        self.txt_court = QLineEdit()
        self.txt_court.setMinimumWidth(0)
        self.txt_court.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_court.setStyleSheet(INPUT_STYLE)
        self.txt_court.setPlaceholderText("เช่น ศาลแพ่ง, ศาลแพ่งกรุงเทพใต้, ศาลจังหวัดนนทบุรี")
        self.txt_court.setText(storage_service.get_default_court_name())
        lay_court.addWidget(self.txt_court)

        lbl_court_presets = QLabel("เลือกด่วนจากรายการยอดนิยม:")
        lbl_court_presets.setStyleSheet("font-size: 12px; color: #64748b; font-weight: 500;")
        lay_court.addWidget(lbl_court_presets)
        lay_court.addWidget(self._create_preset_flow(
            ["ศาลแพ่ง", "ศาลแพ่งกรุงเทพใต้", "ศาลแพ่งธนบุรี", "ศาลจังหวัดนนทบุรี", "ศาลแขวงดอนเมือง"],
            self.txt_court.setText
        ))
        body_layout.addWidget(card_court)
        self.card_court = card_court

        # Card 2: Default Online Meeting Platform
        card_plat, lay_plat = self._create_section_card(
            "users",
            "ระบบการประชุมออนไลน์เริ่มต้น (Default Online Platform)",
            "ใช้เป็นค่าเริ่มต้นเมื่อจัดทำรายงานกระบวนพิจารณาแบบออนไลน์ผ่านจอภาพ"
        )
        self.txt_platform = QLineEdit()
        self.txt_platform.setMinimumWidth(0)
        self.txt_platform.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_platform.setStyleSheet(INPUT_STYLE)
        self.txt_platform.setPlaceholderText("เช่น Google Meet, Zoom, Cisco Webex, Microsoft Teams")
        self.txt_platform.setText(storage_service.get_default_online_platform())
        lay_plat.addWidget(self.txt_platform)

        lbl_plat_presets = QLabel("เลือกด่วนจากระบบยอดนิยม:")
        lbl_plat_presets.setStyleSheet("font-size: 12px; color: #64748b; font-weight: 500;")
        lay_plat.addWidget(lbl_plat_presets)
        lay_plat.addWidget(self._create_preset_flow(
            ["Google Meet", "Zoom", "Cisco Webex", "Microsoft Teams"],
            self.txt_platform.setText
        ))
        body_layout.addWidget(card_plat)

        # Card 3: Reporting Officer Defaults (owner_name & owner_position)
        card_owner, lay_owner = self._create_section_card(
            "user",
            "ข้อมูลเจ้าหน้าที่ผู้รายงานเริ่มต้น (Default Reporting Officer)",
            "ใช้เติมตัวแปร owner_name และ owner_position อัตโนมัติในแบบฟอร์มรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓)"
        )

        owner_row = QHBoxLayout()
        owner_row.setSpacing(14)

        v_oname = QVBoxLayout()
        v_oname.setSpacing(5)
        lbl_oname = QLabel("ชื่อ-สกุลเจ้าหน้าที่ (owner_name)")
        lbl_oname.setWordWrap(True)
        lbl_oname.setStyleSheet("font-size: 13px; font-weight: 600; color: #1e293b;")
        v_oname.addWidget(lbl_oname)
        self.txt_owner_name = QLineEdit()
        self.txt_owner_name.setMinimumWidth(0)
        self.txt_owner_name.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_owner_name.setStyleSheet(INPUT_STYLE)
        self.txt_owner_name.setPlaceholderText("เช่น นายสมชาย ใจดี")
        self.txt_owner_name.setText(storage_service.get_default_owner_name())
        v_oname.addWidget(self.txt_owner_name)
        owner_row.addLayout(v_oname, 1)

        v_opos = QVBoxLayout()
        v_opos.setSpacing(5)
        lbl_opos = QLabel("ตำแหน่ง (owner_position)")
        lbl_opos.setWordWrap(True)
        lbl_opos.setStyleSheet("font-size: 13px; font-weight: 600; color: #1e293b;")
        v_opos.addWidget(lbl_opos)
        self.txt_owner_position = QLineEdit()
        self.txt_owner_position.setMinimumWidth(0)
        self.txt_owner_position.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_owner_position.setStyleSheet(INPUT_STYLE)
        self.txt_owner_position.setPlaceholderText("เช่น นิติกรปฏิบัติการ, เจ้าพนักงานศาลยุติธรรม")
        self.txt_owner_position.setText(storage_service.get_default_owner_position())
        v_opos.addWidget(self.txt_owner_position)
        owner_row.addLayout(v_opos, 1)

        lay_owner.addLayout(owner_row)

        lbl_pos_presets = QLabel("เลือกด่วนตำแหน่งยอดนิยม:")
        lbl_pos_presets.setStyleSheet("font-size: 12px; color: #64748b; font-weight: 500;")
        lay_owner.addWidget(lbl_pos_presets)
        lay_owner.addWidget(self._create_preset_flow(
            list(COMMON_OWNER_POSITIONS),
            self.txt_owner_position.setText
        ))
        body_layout.addWidget(card_owner)

        # Card 4: Template Diagnostics & Recovery
        frame_tpl = QFrame()
        frame_tpl.setObjectName("courtSettingsTplFrame")
        frame_tpl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        frame_tpl.setStyleSheet("""
            QFrame#courtSettingsTplFrame {
                background-color: #faf5ff;
                border: 1.5px solid #ddd6fe;
                border-radius: 10px;
            }
        """)
        f_tpl_layout = QHBoxLayout(frame_tpl)
        f_tpl_layout.setContentsMargins(18, 14, 18, 14)
        f_tpl_layout.setSpacing(12)

        icon_tpl = QLabel()
        icon_tpl.setPixmap(get_pixmap("file-text", color="#4c1d95", size=24))
        f_tpl_layout.addWidget(icon_tpl)

        v_tpl = QVBoxLayout()
        v_tpl.setSpacing(2)
        lbl_tpl_title = QLabel("ระบบตรวจสอบและกู้คืนแม่แบบเอกสาร Word (.docx)")
        lbl_tpl_title.setWordWrap(True)
        lbl_tpl_title.setStyleSheet("font-size: 13.5px; font-weight: 600; color: #0f172a; background: transparent;")
        lbl_tpl_desc = QLabel("ตรวจสอบความถูกต้อง ตรวจหาตัวแปรที่ขาดหาย หรือกู้คืนแม่แบบเดิมของโปรแกรม")
        lbl_tpl_desc.setWordWrap(True)
        lbl_tpl_desc.setStyleSheet("font-size: 12px; color: #64748b; background: transparent;")
        v_tpl.addWidget(lbl_tpl_title)
        v_tpl.addWidget(lbl_tpl_desc)
        f_tpl_layout.addLayout(v_tpl, 1)

        btn_open_recovery = QPushButton("ตรวจสอบ/กู้คืนแม่แบบ...")
        btn_open_recovery.setObjectName("secondaryButtonSmall")
        btn_open_recovery.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open_recovery.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #4c1d95;
                border: 1.5px solid #c4b5fd;
                border-radius: 7px;
                padding: 7px 14px;
                font-size: 12.5px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #f3e8ff;
                border-color: #a855f7;
            }
        """)
        btn_open_recovery.clicked.connect(self.open_template_recovery)
        f_tpl_layout.addWidget(btn_open_recovery)

        body_layout.addWidget(frame_tpl)
        body_layout.addStretch()

        self.scroll_area.setWidget(self.scroll_content)
        root_layout.addWidget(self.scroll_area, 1)

        # -------------------------------------------------------------
        # Fixed Footer Action Bar
        # -------------------------------------------------------------
        footer_bar = QFrame()
        footer_bar.setObjectName("settingsFooterBar")
        footer_bar.setStyleSheet("""
            QFrame#settingsFooterBar {
                background-color: #ffffff;
                border-top: 1px solid #e2e8f0;
            }
        """)
        btn_bar = QHBoxLayout(footer_bar)
        btn_bar.setContentsMargins(24, 14, 24, 14)
        btn_bar.setSpacing(10)
        btn_bar.addStretch()

        btn_cancel = QPushButton("ยกเลิก")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #1e293b;
                border: 1.5px solid #cbd5e1;
                border-radius: 7px;
                padding: 9px 20px;
                font-size: 13.5px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #f1f5f9;
                color: #0f172a;
            }
            QPushButton:pressed {
                background-color: #e2e8f0;
            }
        """)
        btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(btn_cancel)

        btn_save = QPushButton("บันทึกการตั้งค่า")
        btn_save.setObjectName("primaryButton")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setIcon(get_icon("save", color="#ffffff", size=15))
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #4c1d95;
                color: #ffffff;
                font-size: 13.5px;
                font-weight: 600;
                padding: 9px 22px;
                border-radius: 7px;
                border: none;
            }
            QPushButton:hover {
                background-color: #5b21b6;
            }
            QPushButton:pressed {
                background-color: #3b0764;
            }
        """)
        btn_save.clicked.connect(self.save_court)
        btn_bar.addWidget(btn_save)

        root_layout.addWidget(footer_bar)

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_scroll_content_width()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_scroll_content_width()

    def _sync_scroll_content_width(self):
        if hasattr(self, "scroll_area") and hasattr(self, "scroll_content"):
            vp_width = self.scroll_area.viewport().width()
            if vp_width > 0:
                self.scroll_content.setMinimumWidth(vp_width)
                self.scroll_content.setMaximumWidth(vp_width)

    def save_court(self):
        c_name = self.txt_court.text().strip()
        p_name = self.txt_platform.text().strip() or "Google Meet"
        o_name = self.txt_owner_name.text().strip()
        o_pos = self.txt_owner_position.text().strip()

        storage_service.set_default_court_name(c_name)
        storage_service.set_default_online_platform(p_name)
        storage_service.set_default_owner_name(o_name)
        storage_service.set_default_owner_position(o_pos)

        info_lines = [
            f"ชื่อศาลเริ่มต้น: {c_name}" if c_name else "ชื่อศาลเริ่มต้น: (ค่าว่าง)",
            f"ระบบประชุมออนไลน์เริ่มต้น: {p_name}",
            f"ชื่อเจ้าหน้าที่ผู้รายงาน: {o_name}" if o_name else "ชื่อเจ้าหน้าที่ผู้รายงาน: (ค่าว่าง)",
            f"ตำแหน่งเจ้าหน้าที่: {o_pos}" if o_pos else "ตำแหน่งเจ้าหน้าที่: (ค่าว่าง)",
        ]

        QMessageBox.information(
            self, "บันทึกสำเร็จ",
            "บันทึกการตั้งค่าเรียบร้อยแล้ว:\n" + "\n".join(info_lines) +
            "\n\nระบบจะนำไปแสดงในแบบฟอร์มโดยอัตโนมัติ"
        )
        self.accept()

    def open_template_recovery(self):
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog(self)
        dlg.exec()
