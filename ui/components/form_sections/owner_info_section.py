"""
Reporting Officer Information Section Component.
Encapsulates owner_name and owner_position inputs for Form 23 (รายงานเจ้าหน้าที่),
auto-populated from default settings with quick-save and missing-value hints.
"""

from typing import Dict, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from constants import COMMON_OWNER_POSITIONS
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.components.autocomplete_input import JudicialAutocompleteInput


class OwnerInfoSectionWidget(QWidget):
    """Component for Reporting Officer (owner_name & owner_position) details."""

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

        # Header row with "ตั้งเป็นค่าเริ่มต้น" button
        header_row = QHBoxLayout()
        header_row.setSpacing(8)
        lbl_title = QLabel("ข้อมูลเจ้าหน้าที่ผู้รายงาน (แบบพิมพ์ ๒๓)")
        lbl_title.setObjectName("sectionHeaderTitle")
        header_row.addWidget(lbl_title)
        header_row.addStretch()

        self.btn_save_default = QPushButton("ตั้งเป็นค่าเริ่มต้น")
        self.btn_save_default.setObjectName("secondaryButtonSmall")
        self.btn_save_default.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_save_default.setIcon(get_icon("save", color="#4c1d95", size=14))
        self.btn_save_default.setStyleSheet(
            "QPushButton { background-color: #f3e8ff; color: #4c1d95; border: 1px solid #d8b4fe; border-radius: 5px; padding: 5px 12px; font-size: 13px; font-weight: 500; } "
            "QPushButton:hover { background-color: #e9d5ff; border-color: #c084fc; }"
        )
        self.btn_save_default.setToolTip("บันทึกชื่อและตำแหน่งเจ้าหน้าที่นี้เป็นค่าเริ่มต้นประจำเครื่อง")
        self.btn_save_default.clicked.connect(self.save_current_as_default)
        header_row.addWidget(self.btn_save_default)
        group_layout.addLayout(header_row)

        # Warning banner shown when owner_name or owner_position is empty
        self.missing_hint_banner = QFrame()
        self.missing_hint_banner.setObjectName("ownerMissingBanner")
        self.missing_hint_banner.setStyleSheet("""
            QFrame#ownerMissingBanner {
                background-color: #fef3c7;
                border: 1px solid #fcd34d;
                border-radius: 6px;
            }
        """)
        hint_lay = QHBoxLayout(self.missing_hint_banner)
        hint_lay.setContentsMargins(12, 8, 12, 8)
        hint_lay.setSpacing(8)
        hint_icon = QLabel()
        hint_icon.setPixmap(get_pixmap("info", color="#92400e", size=16))
        hint_lay.addWidget(hint_icon)
        lbl_hint = QLabel(
            "ยังไม่ได้กำหนดชื่อหรือตำแหน่งเจ้าหน้าที่ผู้รายงาน — สามารถกรอกด้านล่างและกด 'ตั้งเป็นค่าเริ่มต้น' "
            "หรือไปตั้งค่าไว้ล่วงหน้าในหน้า 'ตั้งค่าข้อมูลพื้นฐาน'"
        )
        lbl_hint.setWordWrap(True)
        lbl_hint.setStyleSheet("font-size: 12.5px; color: #92400e; font-weight: 500;")
        hint_lay.addWidget(lbl_hint, 1)
        group_layout.addWidget(self.missing_hint_banner)

        # Row: owner_name & owner_position
        fields_row = QHBoxLayout()
        fields_row.setSpacing(14)

        v_name = QVBoxLayout()
        v_name.setSpacing(5)
        lbl_name = QLabel("ชื่อ-สกุลเจ้าหน้าที่ (owner_name)")
        lbl_name.setObjectName("fieldLabel")
        v_name.addWidget(lbl_name)
        self.txt_owner_name = QLineEdit()
        self.txt_owner_name.setPlaceholderText("เช่น นายสมชาย ใจดี")
        self.txt_owner_name.textChanged.connect(self._update_missing_hint)
        v_name.addWidget(self.txt_owner_name)
        fields_row.addLayout(v_name, 1)

        v_pos = QVBoxLayout()
        v_pos.setSpacing(5)
        lbl_pos = QLabel("ตำแหน่ง (owner_position)")
        lbl_pos.setObjectName("fieldLabel")
        v_pos.addWidget(lbl_pos)
        self.txt_owner_position = JudicialAutocompleteInput(
            items=list(COMMON_OWNER_POSITIONS),
            placeholder="พิมพ์หรือเลือกตำแหน่งเจ้าหน้าที่..."
        )
        self.txt_owner_position.textChanged.connect(self._update_missing_hint)
        v_pos.addWidget(self.txt_owner_position)
        fields_row.addLayout(v_pos, 1)

        group_layout.addLayout(fields_row)
        main_layout.addWidget(group_owner)

    def load_defaults(self):
        """Load default owner_name and owner_position from SQLite config."""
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
            QMessageBox.warning(self, "แจ้งเตือน", "กรุณากรอกชื่อ-สกุล หรือตำแหน่งเจ้าหน้าที่ก่อนบันทึกเป็นค่าเริ่มต้น")
            return
        storage_service.set_default_owner_name(o_name)
        storage_service.set_default_owner_position(o_pos)
        self.owner_saved_as_default.emit(o_name, o_pos)
        QMessageBox.information(
            self, "บันทึกสำเร็จ",
            f"บันทึกข้อมูลเจ้าหน้าที่เริ่มต้นเรียบร้อยแล้ว:\n"
            f"• ชื่อ-สกุล: {o_name or '(ค่าว่าง)'}\n"
            f"• ตำแหน่ง: {o_pos or '(ค่าว่าง)'}\n\n"
            f"ระบบจะนำข้อมูลนี้มาเติมให้อัตโนมัติทุกครั้ง"
        )
