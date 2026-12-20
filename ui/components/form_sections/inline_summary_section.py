"""
Inline Document Summary & Completeness Validation Section.
Displayed directly on the last tab (Section 3) of ALL 4 Step 4 document forms:
  - report (รายงานกระบวนพิจารณา Onsite)
  - online_report (รายงานกระบวนพิจารณาออนไลน์)
  - compromise (คำพิพากษาตามยอม)
  - officer_report (รายงานเจ้าหน้าที่ แบบพิมพ์ ๒๓)

Reuses build_summary_sections() from services.doc_summary_service and shared card builders
from ui.components.summary_cards so inline and modal summaries always stay consistent.
"""

from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal

from services.doc_summary_service import build_summary_sections
from services.icon_service import get_pixmap
from ui.components.summary_cards import (
    build_summary_status_banner,
    update_summary_status_banner,
    build_summary_section_card,
    build_summary_preview_card,
)
from ui.theme import COLOR_PRIMARY


class InlineDocumentSummaryWidget(QFrame):
    """Live inline summary card with readiness banner, full text summary, and edit links."""

    edit_section_requested = Signal(int)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("innerGroupFrame")
        self.init_ui()

    def init_ui(self):
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(20, 16, 20, 18)
        self._root.setSpacing(12)

        # Header
        head = QHBoxLayout()
        head.setSpacing(10)
        lbl_ico = QLabel()
        lbl_ico.setFixedSize(22, 22)
        lbl_ico.setPixmap(get_pixmap("clipboard-list", color=COLOR_PRIMARY, size=20))
        lbl_ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head.addWidget(lbl_ico)

        v_title = QVBoxLayout()
        v_title.setSpacing(2)
        self.lbl_title = QLabel("สรุปข้อมูลเอกสารและตรวจสอบความครบถ้วน")
        self.lbl_title.setObjectName("sectionHeaderTitle")
        self.lbl_subtitle = QLabel("ตรวจสอบข้อมูลคดี ผู้มาศาล เนื้อหาย่อหน้า และคำแจ้งเตือนก่อนสร้างไฟล์ Word")
        self.lbl_subtitle.setObjectName("helperText")
        v_title.addWidget(self.lbl_title)
        v_title.addWidget(self.lbl_subtitle)
        head.addLayout(v_title, 1)
        self._root.addLayout(head)

        # Readiness Status Banner (shared builder, zero inline QSS)
        self.status_banner = build_summary_status_banner([], [], parent=self, icon_size=20)
        self.lbl_banner_icon = self.status_banner._icon_label
        self.lbl_banner_title = self.status_banner._title_label
        self.lbl_banner_desc = self.status_banner._desc_label
        self._root.addWidget(self.status_banner)

        # Dynamic summary body container
        self.sections_container = QVBoxLayout()
        self.sections_container.setSpacing(10)
        self._root.addLayout(self.sections_container)

    def _clear_sections(self):
        while self.sections_container.count():
            item = self.sections_container.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
            elif item.layout() is not None:
                sub = item.layout()
                while sub.count():
                    si = sub.takeAt(0)
                    if si.widget() is not None:
                        si.widget().hide()
                        si.widget().deleteLater()

    def update_summary(self, doc_type: str, payload: Dict[str, Any]):
        """Re-render status banner and structured summary text from the live form payload."""
        sections, errors, warnings = build_summary_sections(doc_type, payload)

        # Update top banner via shared helper
        update_summary_status_banner(
            self.status_banner,
            errors,
            warnings,
            warning_title=f"มีคำแจ้งเตือน {len(warnings)} รายการ (กรุณาตรวจสอบก่อนสร้างเอกสาร)",
            success_title="ข้อมูลครบถ้วน พร้อมสร้างไฟล์ Word (.docx)",
            success_desc="ข้อมูลทุกส่วนเรียบร้อยดี ท่านสามารถกดปุ่มสร้างเอกสารด้านล่างได้ทันที",
            icon_size=20,
        )

        # Rebuild structured section cards via shared helper
        self._clear_sections()

        for sec in sections:
            box = build_summary_section_card(
                sec,
                parent=self,
                on_edit=self.edit_section_requested.emit,
                edit_button_text="แก้ไขส่วนนี้",
                card_object_name="previewCalloutBox",
                margins=(14, 10, 14, 10),
                spacing=6,
                grid_vertical_spacing=4,
            )
            self.sections_container.addWidget(box)

        # Show concise text preview of active paragraph/preset contents
        prev_box = build_summary_preview_card(payload, parent=self)
        if prev_box is not None:
            self.sections_container.addWidget(prev_box)
