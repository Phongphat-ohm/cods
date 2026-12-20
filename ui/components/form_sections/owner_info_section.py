"""
Reporting Officer Information Section Component.
Encapsulates reporting officer name and position inputs for Form 23 (รายงานเจ้าหน้าที่),
auto-populated from default settings with quick-save and missing-value hints.
"""

from typing import Dict, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QTimer
import shiboken6

from constants import COMMON_OWNER_POSITIONS
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.components.autocomplete_input import JudicialAutocompleteInput
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_WARNING


class OwnerInfoSectionWidget(QWidget):
    """Component for Reporting Officer details."""

    owner_saved_as_default = Signal(str, str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.init_ui()
        self.load_defaults()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(10)

        group_owner = QFrame()
        group_owner.setObjectName("innerGroupFrame")
        group_layout = QVBoxLayout(group_owner)
        group_layout.setContentsMargins(20, 18, 20, 20)
        group_layout.setSpacing(12)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)
        lbl_title = QLabel("ข้อมูลเจ้าหน้าที่ผู้รายงาน (แบบพิมพ์ ๒๓)")
        lbl_title.setObjectName("sectionHeaderTitle")
        header_row.addWidget(lbl_title)
        header_row.addStretch()

        self.btn_save_default = QPushButton("ตั้งเป็นค่าเริ่มต้น")
        self.btn_save_default.setObjectName("secondaryButtonSmall")
        self.btn_save_default.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_save_default.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_default.setIcon(get_icon("save", color=COLOR_PRIMARY, size=14))
        self.btn_save_default.setToolTip("บันทึกชื่อและตำแหน่งเจ้าหน้าที่นี้เป็นค่าเริ่มต้นประจำเครื่อง")
        self.btn_save_default.clicked.connect(self.save_current_as_default)
        header_row.addWidget(self.btn_save_default)
        group_layout.addLayout(header_row)

        # Row: owner name & position (placed above hint banner so typing never jumps inputs)
        fields_row = QHBoxLayout()
        fields_row.setSpacing(14)

        v_name = QVBoxLayout()
        v_name.setSpacing(5)
        lbl_name = QLabel("ชื่อ-สกุลเจ้าหน้าที่ผู้รายงาน *")
        lbl_name.setObjectName("fieldLabel")
        v_name.addWidget(lbl_name)
        self.txt_owner_name = QLineEdit()
        self.txt_owner_name.setPlaceholderText("ตัวอย่าง: นายสมชาย ใจดี")
        self.txt_owner_name.textChanged.connect(self._update_missing_hint)
        v_name.addWidget(self.txt_owner_name)
        fields_row.addLayout(v_name, 1)

        v_pos = QVBoxLayout()
        v_pos.setSpacing(5)
        lbl_pos = QLabel("ตำแหน่ง *")
        lbl_pos.setObjectName("fieldLabel")
        v_pos.addWidget(lbl_pos)
        self.txt_owner_position = JudicialAutocompleteInput(
            items=list(COMMON_OWNER_POSITIONS),
            placeholder="พิมพ์หรือเลือกตำแหน่งเจ้าหน้าที่...",
        )
        self.txt_owner_position.textChanged.connect(self._update_missing_hint)
        v_pos.addWidget(self.txt_owner_position)
        fields_row.addLayout(v_pos, 1)

        group_layout.addLayout(fields_row)

        # Warning banner placed below fields (prevents upward layout jump while typing)
        self.missing_hint_banner = QFrame()
        self.missing_hint_banner.setObjectName("statusBannerWarning")
        hint_lay = QHBoxLayout(self.missing_hint_banner)
        hint_lay.setContentsMargins(10, 6, 10, 6)
        hint_lay.setSpacing(8)
        hint_icon = QLabel()
        hint_icon.setPixmap(get_pixmap("info", color=COLOR_WARNING, size=15))
        hint_lay.addWidget(hint_icon)
        lbl_hint = QLabel(
            "กรุณาระบุชื่อ-สกุลและตำแหน่งเจ้าหน้าที่ผู้รายงาน หรือกด 'ตั้งเป็นค่าเริ่มต้น' เพื่อให้ระบบเติมให้อัตโนมัติในครั้งต่อไป"
        )
        lbl_hint.setWordWrap(True)
        lbl_hint.setStyleSheet(f"font-size: 13px; color: {COLOR_WARNING}; font-weight: 500;")
        hint_lay.addWidget(lbl_hint, 1)
        group_layout.addWidget(self.missing_hint_banner)

        main_layout.addWidget(group_owner)

    def load_defaults(self):
        self.txt_owner_name.setText(storage_service.get_default_owner_name())
        self.txt_owner_position.setText(storage_service.get_default_owner_position())
        self._update_missing_hint()

    def _update_missing_hint(self):
        self.missing_hint_banner.setVisible(self.has_missing_fields())

    def has_missing_fields(self) -> bool:
        return not self.txt_owner_name.text().strip() or not self.txt_owner_position.text().strip()

    def get_data(self) -> Dict[str, str]:
        return {
            "owner_name": self.txt_owner_name.text().strip(),
            "owner_position": self.txt_owner_position.text().strip(),
        }

    def save_current_as_default(self):
        o_name = self.txt_owner_name.text().strip()
        o_pos = self.txt_owner_position.text().strip()
        if not o_name and not o_pos:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณากรอกชื่อ-สกุล หรือตำแหน่งเจ้าหน้าที่ก่อนบันทึกเป็นค่าเริ่มต้น")
            self.txt_owner_name.setFocus()
            return
        # Only overwrite fields that have a non-empty value so partial edits don't wipe existing defaults
        if o_name:
            storage_service.set_default_owner_name(o_name)
        if o_pos:
            storage_service.set_default_owner_position(o_pos)
        self.owner_saved_as_default.emit(
            o_name or storage_service.get_default_owner_name(),
            o_pos or storage_service.get_default_owner_position(),
        )
        self.btn_save_default.setText("บันทึกแล้ว")
        self.btn_save_default.setIcon(get_icon("check", color=COLOR_SUCCESS, size=14))
        QTimer.singleShot(1800, self._restore_save_btn)

    def _restore_save_btn(self):
        if shiboken6.isValid(self) and shiboken6.isValid(self.btn_save_default):
            self.btn_save_default.setText("ตั้งเป็นค่าเริ่มต้น")
            self.btn_save_default.setIcon(get_icon("save", color=COLOR_PRIMARY, size=14))
