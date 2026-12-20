"""
Online Signatories Manager Widget Component
Specialized for electronic / online court proceedings (รายงานกระบวนพิจารณาออนไลน์).
Inherits shared structure from BaseSignatoriesManager and adds online platform selector
and per-attendee online status toggle.
"""
from typing import List, Dict, Any, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidgetItem, QFrame, QMessageBox,
    QInputDialog
)
from PySide6.QtCore import Qt, Signal, QSize, QTimer
import shiboken6
from services.docx_service import format_online_attendees_summary
from services.icon_service import get_icon
from services import storage_service
from ui.components.autocomplete_input import JudicialAutocompleteInput
from ui.components.base_signatories_manager import (
    BaseSignatoriesManager,
    get_court_tradition_weight,
)
from ui.components.clickable_checkbox import ClickableOnlineCheckBox
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS


class OnlineAttendeeRowWidget(QWidget):
    """Row widget for each attendee in the online list with an inline 'ออนไลน์' checkbox."""
    online_toggled = Signal(int, bool)

    def __init__(self, index: int, position: str, is_online: bool, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.index = index
        self.position = position

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setSpacing(10)

        self.lbl_text = QLabel(f"ลำดับที่ {index + 1}: {position}")
        layout.addWidget(self.lbl_text, 1)

        self.chk_online = ClickableOnlineCheckBox("ออนไลน์")
        self.chk_online.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_online.setToolTip("เลือกหากบุคคลนี้ปรากฏตัวผ่านระบบการประชุมทางจอภาพ (หากไม่เลือกจะถือว่ามาศาล)")
        self.chk_online.setChecked(is_online)
        self.chk_online.toggled.connect(self._on_toggled)
        layout.addWidget(self.chk_online)

    def _on_toggled(self, checked: bool):
        self.online_toggled.emit(self.index, checked)


class OnlineSignatoriesManagerWidget(BaseSignatoriesManager):
    """Dedicated manager component for online court hearings."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

    def _get_section_title(self) -> str:
        return "รายชื่อผู้มาศาลและผู้ลงลายมือชื่อท้ายรายงาน (พิจารณาออนไลน์)"

    def _get_preview_title(self) -> str:
        return "ตัวอย่างข้อความสรุปผู้มาศาล (จะปรากฏในรายงานกระบวนพิจารณาออนไลน์)"

    def _get_drag_tip(self) -> str:
        return "คลิกค้างแล้วลากเพื่อสลับลำดับ หรือเลือกช่อง 'ออนไลน์' ท้ายรายชื่อเพื่อสลับสถานะ"

    def _build_extra_top_widgets(self, parent_layout: QVBoxLayout):
        platform_box = QFrame()
        platform_box.setObjectName("previewCalloutBox")
        plat_lay = QHBoxLayout(platform_box)
        plat_lay.setContentsMargins(12, 8, 12, 8)
        plat_lay.setSpacing(10)

        lbl_plat = QLabel("ระบบการประชุมทางจอภาพ:")
        lbl_plat.setObjectName("fieldLabel")
        plat_lay.addWidget(lbl_plat)

        platforms = storage_service.get_online_platforms()
        default_platform = storage_service.get_default_online_platform()

        self.txt_platform = JudicialAutocompleteInput(
            items=platforms,
            placeholder="เช่น Google Meet, Zoom, Cisco Webex, Microsoft Teams",
        )
        self.txt_platform.setText(default_platform)
        self.txt_platform.textChanged.connect(self._on_platform_changed)
        plat_lay.addWidget(self.txt_platform, 1)

        self.btn_set_default_platform = QPushButton("ตั้งเป็นค่าเริ่มต้น")
        self.btn_set_default_platform.setObjectName("secondaryButtonSmall")
        self.btn_set_default_platform.setIcon(get_icon("check", color=COLOR_PRIMARY, size=13))
        self.btn_set_default_platform.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_set_default_platform.setToolTip("บันทึกระบบการประชุมนี้เป็นค่าเริ่มต้นของศาล")
        self.btn_set_default_platform.clicked.connect(self.save_current_platform_as_default)
        plat_lay.addWidget(self.btn_set_default_platform)

        parent_layout.addWidget(platform_box)

    def _build_custom_bar_extra(self, custom_bar: QHBoxLayout):
        self.chk_new_online = ClickableOnlineCheckBox("ออนไลน์")
        self.chk_new_online.setChecked(True)
        self.chk_new_online.setToolTip("เลือกหากต้องการให้รายชื่อใหม่ที่เพิ่มมีสถานะออนไลน์ทันที")
        self.chk_new_online.setCursor(Qt.CursorShape.PointingHandCursor)
        custom_bar.addWidget(self.chk_new_online)

    def _on_preset_chip_clicked(self, role: str):
        self.add_signatory(role, is_online=self.chk_new_online.isChecked())

    def _populate_list_items(self):
        item_h = self.list_widget.fontMetrics().height() + 26
        for idx, entry in enumerate(self.signatories):
            pos = entry.get("position", "")
            is_on = entry.get("is_online", False)

            # Set transparent/display fallback text so drag-and-drop ghost is not blank
            item = QListWidgetItem(f"ลำดับที่ {idx + 1}: {pos}")
            item.setForeground(Qt.GlobalColor.transparent)
            item.setData(Qt.ItemDataRole.UserRole, {"position": pos, "is_online": is_on})
            item.setSizeHint(QSize(0, item_h))
            self.list_widget.addItem(item)

            row_widget = OnlineAttendeeRowWidget(idx, pos, is_on, self.list_widget)
            row_widget.online_toggled.connect(self._on_row_online_toggled)
            self.list_widget.setItemWidget(item, row_widget)

    def _update_preview_text(self):
        self.update_preview()

    def get_platform(self) -> str:
        plat = self.txt_platform.text().strip()
        return plat if plat else "Google Meet"

    def _on_platform_changed(self, text: str):
        self.update_preview()
        self.changed.emit()

    def save_current_platform_as_default(self):
        plat = self.get_platform()
        if storage_service.set_default_online_platform(plat):
            self.btn_set_default_platform.setText("บันทึกแล้ว")
            self.btn_set_default_platform.setIcon(get_icon("check", color=COLOR_SUCCESS, size=13))
            QTimer.singleShot(1800, self._restore_platform_btn)
        else:
            QMessageBox.warning(self, "บันทึกไม่สำเร็จ", "ไม่สามารถบันทึกระบบการประชุมเริ่มต้นลงฐานข้อมูลได้")

    def _restore_platform_btn(self):
        if shiboken6.isValid(self) and shiboken6.isValid(self.btn_set_default_platform):
            self.btn_set_default_platform.setText("ตั้งเป็นค่าเริ่มต้น")
            self.btn_set_default_platform.setIcon(get_icon("check", color=COLOR_PRIMARY, size=13))

    def sync_from_list(self):
        new_items = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            data = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(data, dict):
                new_items.append(data)
            elif isinstance(data, str):
                new_items.append({"position": data, "is_online": False})
        self.signatories = new_items
        self.refresh_ui()

    def _on_row_online_toggled(self, row_idx: int, is_online: bool):
        if 0 <= row_idx < len(self.signatories):
            self.signatories[row_idx]["is_online"] = is_online
            item = self.list_widget.item(row_idx)
            if item:
                item.setData(Qt.ItemDataRole.UserRole, self.signatories[row_idx])
            self.update_preview()
            self.changed.emit()

    def update_preview(self):
        plat = self.get_platform()
        summary = format_online_attendees_summary(self.signatories, plat)
        if summary:
            self.lbl_preview_sentence.setText(f'"วันนี้ {summary}"')
        else:
            self.lbl_preview_sentence.setText("(ยังไม่ได้ระบุรายชื่อผู้มาศาล — เลือกจากปุ่มเพิ่มด่วนหรือพิมพ์เพิ่มเติมด้านบน)")

    def edit_selected(self):
        r = self.list_widget.currentRow()
        if 0 <= r < len(self.signatories):
            current_val = self.signatories[r].get("position", "")
            text, ok = QInputDialog.getText(
                self,
                "แก้ไขรายชื่อผู้มาศาล",
                f"แก้ไขรายชื่อ / ตำแหน่ง ลำดับที่ {r + 1}:",
                QLineEdit.EchoMode.Normal,
                current_val,
            )
            if ok and text.strip():
                self.signatories[r]["position"] = text.strip()
                self.refresh_ui()
                self.list_widget.setCurrentRow(r)

    def update_custom_role(self):
        r = self.list_widget.currentRow()
        text = self.txt_custom_role.text().strip()
        if 0 <= r < len(self.signatories) and text:
            self.signatories[r]["position"] = text
            self.signatories[r]["is_online"] = self.chk_new_online.isChecked()
            self.txt_custom_role.clear()
            self.refresh_ui()
            self.list_widget.setCurrentRow(r)

    def add_signatory(self, role: str, is_online: bool = True):
        role_clean = role.strip()
        if not role_clean:
            return
        self.signatories.append({"position": role_clean, "is_online": is_online})
        self.refresh_ui()
        self.list_widget.setCurrentRow(len(self.signatories) - 1)

    def add_custom_role(self):
        txt = self.txt_custom_role.text().strip()
        if not txt:
            return
        self.add_signatory(txt, is_online=self.chk_new_online.isChecked())
        self.txt_custom_role.clear()

    def sort_by_court_tradition(self):
        self.signatories.sort(key=lambda x: get_court_tradition_weight(x.get("position", "")))
        self.refresh_ui()

    def get_signatories(self) -> List[Dict[str, Any]]:
        return list(self.signatories)

    def get_signatories_positions(self) -> List[str]:
        return [s.get("position", "") for s in self.signatories if s.get("position")]

    def get_attendees_summary(self) -> str:
        return format_online_attendees_summary(self.signatories, self.get_platform())

    def set_signatories(self, items: List[Any]):
        res = []
        for x in items:
            if isinstance(x, dict):
                p = str(x.get("position", "")).strip()
                if p:
                    res.append({"position": p, "is_online": bool(x.get("is_online", False))})
            elif isinstance(x, str):
                p = x.strip()
                if p:
                    res.append({"position": p, "is_online": False})
        self.signatories = res
        self.refresh_ui()
