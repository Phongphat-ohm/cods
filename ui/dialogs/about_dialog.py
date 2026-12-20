"""
About Dialog Component for CODS (Court Official Document System)
Clean Judicial Slate styling, accurate runtime specs, Changelog, and Folder Access.
"""

import os
import platform
from typing import Optional

import PySide6
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTabWidget, QScrollArea, QMessageBox
)
from PySide6.QtCore import Qt, QTimer

import constants
from services import storage_service
from services.icon_service import get_icon, get_pixmap, get_app_logo_pixmap
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS


class AboutDialog(BaseModalDialog):
    """Comprehensive 'About CODS' modal dialog with system specs, changelog, and folder tools."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(f"เกี่ยวกับระบบ - {constants.APP_NAME} (รุ่น {constants.APP_VERSION})")
        self.clamp_to_screen(680, 560, min_w=560, min_h=460)
        self.init_ui()

    def showEvent(self, event):
        super().showEvent(event)
        self.center_on_parent()
        QTimer.singleShot(0, self.center_on_parent)

    def center_on_parent(self):
        parent = self.parent()
        if parent and parent.isVisible():
            base_rect = parent.window().geometry()
        else:
            from PySide6.QtGui import QGuiApplication
            screen = QGuiApplication.primaryScreen()
            base_rect = screen.availableGeometry() if screen else self.geometry()
        frame = self.frameGeometry()
        frame.moveCenter(base_rect.center())
        self.move(frame.topLeft())

    def _open_folder_safe(self, path: str):
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "ไม่พบโฟลเดอร์", f"ไม่พบโฟลเดอร์ที่ตำแหน่ง:\n{path}")
            return
        try:
            storage_service.open_folder_in_explorer(path)
        except Exception as exc:
            QMessageBox.warning(self, "ไม่สามารถเปิดโฟลเดอร์ได้", f"ไม่สามารถเปิดโฟลเดอร์ได้:\n{exc}")

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Clean Header Hero (zero pill badge clutter)
        header = QFrame()
        header.setObjectName("dialogHeader")
        h_hero = QHBoxLayout(header)
        h_hero.setContentsMargins(22, 16, 22, 16)
        h_hero.setSpacing(16)

        logo_lbl = QLabel()
        logo_lbl.setPixmap(get_app_logo_pixmap(size=56))
        logo_lbl.setFixedSize(56, 56)
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h_hero.addWidget(logo_lbl, 0, Qt.AlignmentFlag.AlignVCenter)

        v_hero_info = QVBoxLayout()
        v_hero_info.setSpacing(3)

        lbl_app_name = QLabel(f"{constants.APP_NAME} — {constants.APP_FULL_NAME}")
        lbl_app_name.setObjectName("dialogTitle")
        lbl_app_name.setWordWrap(True)
        v_hero_info.addWidget(lbl_app_name)

        lbl_app_sub = QLabel(constants.APP_SUBTITLE)
        lbl_app_sub.setObjectName("dialogSubtitle")
        lbl_app_sub.setWordWrap(True)
        v_hero_info.addWidget(lbl_app_sub)

        lbl_meta = QLabel(
            f"รุ่น {constants.APP_VERSION} • เผยแพร่ {constants.APP_RELEASE_DATE} • ทำงานแบบออฟไลน์ภายในเครื่อง"
        )
        lbl_meta.setObjectName("helperText")
        lbl_meta.setWordWrap(True)
        v_hero_info.addWidget(lbl_meta)

        h_hero.addLayout(v_hero_info, 1)
        root.addWidget(header)

        # Tabs Body
        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 14)
        tabs = QTabWidget()
        tabs.addTab(self.create_overview_tab(), "ภาพรวมระบบ")
        tabs.addTab(self.create_changelog_tab(), "ประวัติการอัปเดต")
        tabs.addTab(self.create_specs_tab(), "ข้อมูลสภาพแวดล้อม")
        body.addWidget(tabs, 1)
        root.addLayout(body, 1)

        # Standardized Footer
        footer, h_bottom = self.build_footer()
        lbl_org = QLabel(f"หน่วยงาน: {constants.APP_ORGANIZATION}")
        lbl_org.setObjectName("helperText")
        h_bottom.addWidget(lbl_org)
        h_bottom.addStretch()

        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.reject)
        h_bottom.addWidget(btn_close)
        root.addWidget(footer)

        self.configure_dialog_buttons(primary_btn=btn_close)

    def create_overview_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)

        lbl_desc = QLabel(
            "ระบบ CODS ช่วยเจ้าหน้าที่ศาลยุติธรรมจัดทำรายงานกระบวนพิจารณา รายงานกระบวนพิจารณาออนไลน์ "
            "คำพิพากษาตามยอม และรายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๒, ๒๓ และ ๓๐) "
            "จากไฟล์ตารางนัด Excel (.xlsx / .xls) สู่เอกสาร Microsoft Word (.docx)"
        )
        lbl_desc.setObjectName("cardDesc")
        lbl_desc.setWordWrap(True)
        lay.addWidget(lbl_desc)

        box_hl = QFrame()
        box_hl.setObjectName("previewCalloutBox")
        v_hl = QVBoxLayout(box_hl)
        v_hl.setContentsMargins(14, 12, 14, 12)
        v_hl.setSpacing(6)

        highlights = [
            ("ทำงานแบบออฟไลน์ภายในเครื่อง", "ประมวลผลและจัดเก็บข้อมูลทั้งหมดในเครื่อง ไม่เชื่อมต่อเครือข่ายภายนอก"),
            ("ฐานข้อมูล SQLite ภายในเครื่อง", "จัดเก็บคู่องค์คณะ แม่แบบย่อหน้า บทบาทผู้มาศาล และการตั้งค่าอย่างเป็นระบบ"),
            ("จับคู่องค์คณะและจัดลำดับผู้มาศาล", "เติมชื่อองค์คณะอัตโนมัติ และจัดเรียงผู้มาศาลตามธรรมเนียมปฏิบัติของศาล"),
            ("ตรวจสอบและกู้คืนแม่แบบ Word", "ตรวจสอบความครบถ้วนของตัวแปรในแม่แบบและสำรองไฟล์เดิมก่อนกู้คืน"),
        ]
        for title, desc in highlights:
            row = QHBoxLayout()
            row.setSpacing(8)
            ico = QLabel()
            ico.setPixmap(get_pixmap("check", color=COLOR_SUCCESS, size=14))
            row.addWidget(ico, 0, Qt.AlignmentFlag.AlignTop)
            lbl = QLabel(f"<b>{title}:</b> {desc}")
            lbl.setObjectName("cardDesc")
            lbl.setWordWrap(True)
            row.addWidget(lbl, 1)
            v_hl.addLayout(row)
        lay.addWidget(box_hl)

        lbl_folders_title = QLabel("ตำแหน่งโฟลเดอร์จัดเก็บข้อมูลและแม่แบบ")
        lbl_folders_title.setObjectName("fieldLabel")
        lay.addWidget(lbl_folders_title)

        data_dir = storage_service.resolve_data_dir()
        templates_dir = storage_service.get_templates_dir()

        for label_txt, dir_path, btn_txt in [
            ("ฐานข้อมูล:", data_dir, "เปิดโฟลเดอร์ฐานข้อมูล"),
            ("แม่แบบ Word:", templates_dir, "เปิดโฟลเดอร์แม่แบบ"),
        ]:
            h_row = QHBoxLayout()
            h_row.setSpacing(10)
            lbl_path = QLabel(f"<b>{label_txt}</b> {dir_path}")
            lbl_path.setObjectName("helperText")
            lbl_path.setWordWrap(True)
            h_row.addWidget(lbl_path, 1)

            btn_open = QPushButton(btn_txt)
            btn_open.setObjectName("secondaryButtonSmall")
            btn_open.setIcon(get_icon("folder-open", color=COLOR_PRIMARY, size=14))
            btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_open.clicked.connect(lambda _=False, p=dir_path: self._open_folder_safe(p))
            h_row.addWidget(btn_open)
            lay.addLayout(h_row)

        lay.addStretch()
        scroll.setWidget(w)
        return scroll

    def create_changelog_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)

        for entry in getattr(constants, "APP_CHANGELOG", []):
            card = QFrame()
            card.setObjectName("innerGroupFrame")
            v_card = QVBoxLayout(card)
            v_card.setContentsMargins(14, 12, 14, 12)
            v_card.setSpacing(6)

            h_card_top = QHBoxLayout()
            lbl_v = QLabel(f"รุ่น {entry.get('version')}")
            lbl_v.setObjectName("cardSubTitle")
            h_card_top.addWidget(lbl_v)
            lbl_d = QLabel(f"• {entry.get('date')}")
            lbl_d.setObjectName("helperText")
            h_card_top.addWidget(lbl_d)
            h_card_top.addStretch()
            v_card.addLayout(h_card_top)

            for hl in entry.get("highlights", []):
                r = QHBoxLayout()
                r.setSpacing(8)
                ico = QLabel()
                ico.setPixmap(get_pixmap("check", color=COLOR_PRIMARY, size=13))
                r.addWidget(ico, 0, Qt.AlignmentFlag.AlignTop)
                lbl = QLabel(hl)
                lbl.setObjectName("cardDesc")
                lbl.setWordWrap(True)
                r.addWidget(lbl, 1)
                v_card.addLayout(r)

            lay.addWidget(card)

        lay.addStretch()
        scroll.setWidget(w)
        return scroll

    def create_specs_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        lbl_head = QLabel("ข้อมูลจำเพาะระบบและสภาพแวดล้อมการทำงาน")
        lbl_head.setObjectName("fieldLabel")
        lay.addWidget(lbl_head)

        specs_table = [
            ("ชื่อระบบ", f"{constants.APP_FULL_NAME} ({constants.APP_NAME})"),
            ("รุ่นโปรแกรม", f"{constants.APP_VERSION} ({constants.APP_RELEASE_DATE})"),
            ("โหมดการทำงาน", "ออฟไลน์ภายในเครื่อง"),
            ("แบบพิมพ์ที่รองรับ", "แบบพิมพ์ ๒๒ (รายงานกระบวนฯ / ออนไลน์), แบบพิมพ์ ๓๐ (คำพิพากษาตามยอม), แบบพิมพ์ ๒๓ (รายงานเจ้าหน้าที่)"),
            ("Python", f"Python {platform.python_version()} ({platform.architecture()[0]})"),
            ("PySide6", f"PySide6 {PySide6.__version__}"),
            ("ฐานข้อมูล", "SQLite 3"),
            ("ระบบปฏิบัติการ", f"{platform.system()} {platform.release()}"),
        ]

        card = QFrame()
        card.setObjectName("innerGroupFrame")
        v_card = QVBoxLayout(card)
        v_card.setContentsMargins(14, 12, 14, 12)
        v_card.setSpacing(8)

        for label, val in specs_table:
            row = QHBoxLayout()
            row.setSpacing(12)
            lbl_k = QLabel(label)
            lbl_k.setObjectName("fieldLabel")
            lbl_k.setFixedWidth(135)
            row.addWidget(lbl_k, 0, Qt.AlignmentFlag.AlignTop)

            lbl_v = QLabel(val)
            lbl_v.setObjectName("cardDesc")
            lbl_v.setWordWrap(True)
            row.addWidget(lbl_v, 1)
            v_card.addLayout(row)

        lay.addWidget(card)
        lay.addStretch()
        scroll.setWidget(w)
        return scroll
