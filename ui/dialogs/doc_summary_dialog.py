"""
Pre-Generation Document Summary & Completeness Validation Dialog.
Works uniformly across all 4 CODS document types:
  - report (รายงานกระบวนพิจารณา)
  - online_report (รายงานกระบวนพิจารณาออนไลน์)
  - compromise (คำพิพากษาตามยอม)
  - officer_report (รายงานเจ้าหน้าที่ แบบพิมพ์ ๒๓)
"""

from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QFrame, QScrollArea
)
from PySide6.QtCore import Qt

from services.doc_summary_service import (
    DOC_TYPE_META,
    find_unfilled_tags,
    build_summary_sections,
)
from services.icon_service import get_icon
from ui.components.summary_cards import (
    build_summary_status_banner,
    build_summary_section_card,
    build_summary_preview_card,
)
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_CARD_SURFACE,
)

__all__ = [
    "DOC_TYPE_META",
    "find_unfilled_tags",
    "build_summary_sections",
    "DocumentSummaryDialog",
]


class DocumentSummaryDialog(BaseModalDialog):
    """Modal summary & completeness check displayed before generating any Word (.docx) file."""

    def __init__(self, doc_type: str, payload: Dict[str, Any], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.doc_type = doc_type
        self.payload = payload
        self.jump_to_section: Optional[int] = None
        self.sections, self.errors, self.warnings = build_summary_sections(doc_type, payload)

        title_text, _icon = DOC_TYPE_META.get(doc_type, ("เอกสารราชการ", "file-text"))
        self.setWindowTitle(f"สรุปและตรวจสอบข้อมูลก่อนสร้างเอกสาร — {title_text}")
        self.init_ui()
        self.clamp_to_screen(760, 640, min_w=580, min_h=460)

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        title_text, icon_name = DOC_TYPE_META.get(self.doc_type, ("เอกสารราชการ", "file-text"))
        root.addWidget(self.build_header(
            f"สรุปข้อมูลก่อนสร้างเอกสาร: {title_text}",
            "ตรวจสอบความครบถ้วนของข้อมูลทั้งหมดก่อนบันทึกเป็นไฟล์ Word (.docx)",
            icon_name=icon_name,
        ))

        content_wrap = QVBoxLayout()
        content_wrap.setContentsMargins(22, 16, 22, 14)
        content_wrap.setSpacing(12)

        # Top Readiness Banner
        content_wrap.addWidget(self._build_status_banner())

        # Scrollable Summary Sections
        scroll = QScrollArea(self)
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_body = QWidget()
        s_lay = QVBoxLayout(scroll_body)
        s_lay.setContentsMargins(0, 0, 6, 0)
        s_lay.setSpacing(12)

        for sec in self.sections:
            s_lay.addWidget(self._build_section_card(sec))
        preview_card = build_summary_preview_card(self.payload, parent=self)
        if preview_card is not None:
            s_lay.addWidget(preview_card)
        s_lay.addStretch()

        scroll.setWidget(scroll_body)
        content_wrap.addWidget(scroll, 1)
        root.addLayout(content_wrap, 1)

        # Footer Actions
        footer, f_lay = self.build_footer()

        btn_back = QPushButton("กลับไปแก้ไข")
        btn_back.setObjectName("secondaryButton")
        btn_back.setIcon(get_icon("arrow-left", color=COLOR_PRIMARY, size=15))
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(self._on_back_to_edit)
        f_lay.addWidget(btn_back)
        f_lay.addStretch()

        if self.errors:
            first_err_sec = self.errors[0][1]
            btn_fix = QPushButton("ไปยังส่วนที่ต้องกรอก")
            btn_fix.setObjectName("primaryButton")
            btn_fix.setIcon(get_icon("edit", color=COLOR_CARD_SURFACE, size=15))
            btn_fix.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_fix.clicked.connect(lambda: self._jump_and_close(first_err_sec))
            f_lay.addWidget(btn_fix)

        self.btn_confirm = QPushButton("ยืนยันและสร้างไฟล์ Word (.docx)")
        self.btn_confirm.setObjectName("generateButton")
        self.btn_confirm.setIcon(get_icon("file-text", color=COLOR_CARD_SURFACE, size=16))
        self.btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_confirm.setEnabled(not self.errors)
        if self.errors:
            self.btn_confirm.setToolTip("กรุณากรอกข้อมูลจำเป็นที่ขาดให้ครบถ้วนก่อนสร้างไฟล์")
        self.btn_confirm.clicked.connect(self.accept)
        f_lay.addWidget(self.btn_confirm)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_confirm if not self.errors else None)

    def _build_status_banner(self) -> QFrame:
        return build_summary_status_banner(self.errors, self.warnings, parent=self)

    def _build_section_card(self, sec: Dict[str, Any]) -> QFrame:
        return build_summary_section_card(
            sec,
            parent=self,
            on_edit=self._jump_and_close,
            edit_button_text="แก้ไข",
            card_object_name="innerGroupFrame",
            margins=(16, 12, 16, 12),
            spacing=8,
            grid_vertical_spacing=6,
        )

    def _jump_and_close(self, sec_idx: int):
        self.jump_to_section = sec_idx
        self.reject()

    def _on_back_to_edit(self):
        self.jump_to_section = None
        self.reject()
