"""
Save Template Modal Component
Quick modal to save paragraph text as a personal template directly from a paragraph card.
"""
import re
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QMessageBox, QFrame
)
from PySide6.QtCore import Qt
from services import storage_service
from services.docx_service import validate_template_variable
from services.icon_service import get_icon
from ui.components.template_chip_highlighter import TemplateChipHighlighter
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_CARD_SURFACE


class SaveTemplateModal(BaseModalDialog):
    """Quick modal to save paragraph text as a template directly from a paragraph card."""

    def __init__(self, content: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("บันทึกเป็นแม่แบบย่อหน้าส่วนตัว - CODS")
        self.content = content
        self.clamp_to_screen(560, 480, min_w=460, min_h=400)
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = self.build_header(
            "บันทึกเป็นแม่แบบย่อหน้าส่วนตัว",
            "เก็บข้อความย่อหน้านี้ไว้ในคลังส่วนตัวเพื่อเรียกใช้งานซ้ำได้ทันที",
            icon_name="save",
        )
        root.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(22, 16, 22, 16)
        body.setSpacing(10)

        lbl_name = QLabel("ชื่อแม่แบบย่อหน้า *")
        lbl_name.setObjectName("fieldLabel")
        body.addWidget(lbl_name)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("ตัวอย่าง: รายงานกระบวนพิจารณาเลื่อนนัด")
        self.txt_title.returnPressed.connect(self.save)
        body.addWidget(self.txt_title)

        lbl_cat = QLabel("หมวดหมู่")
        lbl_cat.setObjectName("fieldLabel")
        body.addWidget(lbl_cat)

        self.txt_category = QLineEdit()
        self.txt_category.setText("ส่วนตัว")
        self.txt_category.returnPressed.connect(self.save)
        body.addWidget(self.txt_category)

        lbl_preview = QLabel("ข้อความที่จะบันทึก *")
        lbl_preview.setObjectName("fieldLabel")
        body.addWidget(lbl_preview)

        self.txt_content = QTextEdit()
        cleaned_content = re.sub(r"\{\{\s*([^}]+?)\s*\}\}", r"[\1]", self.content or "")
        cleaned_content = re.sub(r"\{([^{}\n]+?)\}", r"[\1]", cleaned_content)
        cleaned_content = re.sub(r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]", r"[\1]", cleaned_content)
        self.txt_content.setPlainText(cleaned_content)
        self.txt_content.setMinimumHeight(110)
        self.highlighter = TemplateChipHighlighter(self.txt_content)
        body.addWidget(self.txt_content, 1)

        tip_frame = QFrame()
        tip_frame.setObjectName("previewCalloutBox")
        tip_layout = QVBoxLayout(tip_frame)
        tip_layout.setContentsMargins(12, 8, 12, 8)
        lbl_tip = QLabel(
            "สามารถระบุตัวแปรได้ เช่น [วันนัด:วันที่:เต็ม], [เวลานัด:เวลา], [จำนวนเงิน:ตัวเลข] "
            "— กด Backspace หลังตัวแปรเพื่อเข้าไปแก้ไขชื่อด้านใน"
        )
        lbl_tip.setObjectName("helperText")
        lbl_tip.setWordWrap(True)
        tip_layout.addWidget(lbl_tip)
        body.addWidget(tip_frame)

        root.addLayout(body, 1)

        footer, btn_bar = self.build_footer()
        btn_bar.addStretch()

        btn_cancel = QPushButton("ยกเลิก")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(btn_cancel)

        self.btn_save = QPushButton("บันทึกแม่แบบ")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=15))
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.save)
        btn_bar.addWidget(self.btn_save)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_save)

    def save(self):
        title = self.txt_title.text().strip()
        cat = self.txt_category.text().strip() or "ส่วนตัว"
        content = self.txt_content.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อแม่แบบย่อหน้า")
            self.txt_title.setFocus()
            return
        if not content:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุเนื้อหาข้อความ")
            self.txt_content.setFocus()
            return

        if content.count("{{") != content.count("}}") or content.count("[") != content.count("]"):
            QMessageBox.warning(
                self,
                "ไวยากรณ์ตัวแปรไม่สมบูรณ์",
                "พบเครื่องหมายวงเล็บตัวแปรไม่ครบคู่ในเนื้อหา\nกรุณาตรวจสอบและปิดวงเล็บให้สมบูรณ์ก่อนบันทึก",
            )
            self.txt_content.setFocus()
            return

        matches = re.findall(
            r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
            content,
        )
        for m1, m2, m3 in matches:
            tag = (m1 or m2 or m3).strip()
            tag = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", tag).strip()
            if not tag:
                QMessageBox.warning(
                    self,
                    "ไวยากรณ์ตัวแปรไม่ถูกต้อง",
                    "พบวงเล็บตัวแปรว่างเปล่าในเนื้อหา\nกรุณาระบุชื่อตัวแปรหรือลบวงเล็บออกก่อนบันทึก",
                )
                self.txt_content.setFocus()
                return
            is_valid, err_msg = validate_template_variable(tag)
            if not is_valid:
                QMessageBox.warning(
                    self,
                    "ชื่อตัวแปรไม่ถูกต้อง",
                    f"ไม่สามารถบันทึกแม่แบบได้เนื่องจากพบปัญหาในตัวแปร:\n\n• {err_msg}\n\nกรุณาแก้ไขก่อนบันทึก",
                )
                self.txt_content.setFocus()
                return

        storage_service.add_template(title, content, cat)
        QMessageBox.information(self, "บันทึกสำเร็จ", f"บันทึกแม่แบบย่อหน้า '{title}' เรียบร้อยแล้ว")
        self.accept()
