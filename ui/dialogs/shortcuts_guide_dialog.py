"""
Shortcuts Guide Dialog Component
Dialog displaying the comprehensive keyboard shortcuts cheat sheet.
"""
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea
)
from PySide6.QtCore import Qt
from ui.dialogs.base_dialog import BaseModalDialog


class ShortcutsGuideDialog(BaseModalDialog):
    """Dialog displaying the comprehensive keyboard shortcuts cheat sheet."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("คู่มือคีย์ลัดการทำงาน - CODS")
        self.clamp_to_screen(740, 560, min_w=540, min_h=400)
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = self.build_header(
            "คู่มือคีย์ลัดการทำงาน",
            "รายการแป้นพิมพ์ลัดสำหรับนำทาง เลือกคดี และจัดทำเอกสารทุกประเภท",
            icon_name="help-circle",
        )
        root.addWidget(header)

        content_widget = QWidget()
        f_layout = QVBoxLayout(content_widget)
        f_layout.setContentsMargins(20, 14, 20, 16)
        f_layout.setSpacing(10)

        shortcuts_data = [
            ("การนำทางและขั้นตอนการทำงาน", [
                ("Ctrl + H", "กลับหน้าหลัก"),
                ("Ctrl + 1 / 2 / 3 / 4", "สลับไปยังขั้นตอนที่ 1 (นำเข้าไฟล์), 2 (ตารางคดี), 3 (เลือกประเภทเอกสาร), 4 (ฟอร์มเอกสาร)"),
                ("Ctrl + O", "เปิดหน้าต่างเลือกไฟล์ Excel ตารางนัด"),
                ("Ctrl + F", "ไปยังช่องค้นหาคดีในหน้าตารางคดี"),
                ("Alt + ← / Alt + →", "สลับแท็บย่อยก่อนหน้า / ถัดไปภายในหน้าฟอร์มขั้นตอนที่ 4"),
                ("ลูกศร ← / →", "สลับเลือกประเภทเอกสารในขั้นตอนที่ 3 (รายงานกระบวนฯ / คำพิพากษาตามยอม / รายงานเจ้าหน้าที่)"),
            ]),
            ("การกรอกฟอร์มและรายการคำแนะนำ", [
                ("คลิก / โฟกัสช่องกรอก", "แสดงรายการคำแนะนำอัตโนมัติ"),
                ("ลูกศร ↑ / ↓", "เลื่อนเลือกรายการในรายการคำแนะนำ"),
                ("Enter หรือ Tab", "ยืนยันรายการที่เลือกและเติมลงในช่องกรอก"),
                ("Esc", "ปิดรายการคำแนะนำหรือปิดหน้าต่างย่อย"),
            ]),
            ("การสร้างเอกสารและเครื่องมือจัดการข้อมูล", [
                ("Ctrl + S หรือ F5", "สร้างไฟล์เอกสาร Word (.docx) ในหน้าฟอร์มขั้นตอนที่ 4"),
                ("Ctrl + T", "เปิดคลังแม่แบบย่อหน้าส่วนตัว"),
                ("Ctrl + B", "เปิดหน้าต่างจัดการคู่องค์คณะผู้พิพากษา"),
                ("F12 หรือ Ctrl + I", "เปิดหน้าต่างเกี่ยวกับระบบและโฟลเดอร์ไฟล์"),
                ("F1", "เปิดคู่มือคีย์ลัดนี้"),
            ]),
        ]

        for category, items in shortcuts_data:
            cat_lbl = QLabel(category)
            cat_lbl.setObjectName("sectionHeaderTitle")
            f_layout.addWidget(cat_lbl)

            for key, desc in items:
                row = QHBoxLayout()
                row.setSpacing(12)

                badge = QLabel(key)
                badge.setObjectName("shortcutKeyBadge")
                badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                badge.setFixedWidth(165)
                row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

                desc_lbl = QLabel(desc)
                desc_lbl.setObjectName("cardDesc")
                desc_lbl.setWordWrap(True)
                row.addWidget(desc_lbl, 1)
                f_layout.addLayout(row)

            f_layout.addSpacing(4)

        f_layout.addStretch()

        body_wrap = QVBoxLayout()
        body_wrap.setContentsMargins(20, 14, 20, 14)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(content_widget)
        body_wrap.addWidget(scroll_area, 1)
        root.addLayout(body_wrap, 1)

        footer, btn_bar = self.build_footer()
        btn_bar.addStretch()
        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.reject)
        btn_bar.addWidget(btn_close)
        root.addWidget(footer)

        self.configure_dialog_buttons(primary_btn=btn_close)
