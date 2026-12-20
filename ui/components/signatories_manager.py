"""
Signatories Manager Widget Component
Manages court attendees and signatories with Drag & Drop reordering,
court tradition auto-sort, preset chips, and live preview.
"""
import re
from typing import List, Optional
from PySide6.QtWidgets import QWidget, QLineEdit, QListWidgetItem, QInputDialog
from PySide6.QtCore import Qt, QSize
from services.docx_service import format_attendees_summary
from ui.components.base_signatories_manager import (
    BaseSignatoriesManager,
    FlowLayout,
    get_court_tradition_weight,
)

__all__ = ["SignatoriesManagerWidget", "FlowLayout", "get_court_tradition_weight"]


class SignatoriesManagerWidget(BaseSignatoriesManager):
    """Standard court attendees and signatories manager."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

    def _on_preset_chip_clicked(self, role: str):
        self.add_signatory(role)

    def _populate_list_items(self):
        item_h = self.list_widget.fontMetrics().height() + 26
        for idx, role in enumerate(self.signatories, start=1):
            item = QListWidgetItem(f"ลำดับที่ {idx}: {role}")
            item.setData(Qt.ItemDataRole.UserRole, role)
            item.setSizeHint(QSize(0, item_h))
            self.list_widget.addItem(item)

    def _update_preview_text(self):
        summary = format_attendees_summary(self.signatories)
        if summary:
            self.lbl_preview_sentence.setText(f'"วันนี้ {summary} มาศาล"')
        else:
            self.lbl_preview_sentence.setText("(ยังไม่ได้ระบุรายชื่อผู้มาศาล — เลือกจากปุ่มเพิ่มด่วนหรือพิมพ์เพิ่มเติมด้านบน)")

    def sync_from_list(self):
        new_roles = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            role = item.data(Qt.ItemDataRole.UserRole)
            if not role:
                role = re.sub(r"^ลำดับที่\s*\d+:\s*", "", item.text()).strip()
            new_roles.append(role)
        self.signatories = new_roles
        self.refresh_ui()

    def edit_selected(self):
        r = self.list_widget.currentRow()
        if 0 <= r < len(self.signatories):
            current_val = self.signatories[r]
            text, ok = QInputDialog.getText(
                self,
                "แก้ไขรายชื่อผู้มาศาล",
                f"แก้ไขรายชื่อ / ตำแหน่ง ลำดับที่ {r + 1}:",
                QLineEdit.EchoMode.Normal,
                current_val,
            )
            if ok and text.strip():
                self.signatories[r] = text.strip()
                self.refresh_ui()
                self.list_widget.setCurrentRow(r)

    def update_custom_role(self):
        r = self.list_widget.currentRow()
        text = self.txt_custom_role.text().strip()
        if 0 <= r < len(self.signatories) and text:
            self.signatories[r] = text
            self.txt_custom_role.clear()
            self.refresh_ui()
            self.list_widget.setCurrentRow(r)

    def add_signatory(self, role: str):
        role_clean = role.strip()
        if not role_clean:
            return
        self.signatories.append(role_clean)
        self.refresh_ui()
        self.list_widget.setCurrentRow(len(self.signatories) - 1)

    def add_custom_role(self):
        txt = self.txt_custom_role.text().strip()
        if not txt:
            return
        self.add_signatory(txt)
        self.txt_custom_role.clear()

    def sort_by_court_tradition(self):
        self.signatories.sort(key=get_court_tradition_weight)
        self.refresh_ui()

    def get_signatories(self) -> List[str]:
        return list(self.signatories)

    def set_signatories(self, roles: List[str]):
        self.signatories = [r.strip() for r in roles if r and r.strip()]
        self.refresh_ui()
