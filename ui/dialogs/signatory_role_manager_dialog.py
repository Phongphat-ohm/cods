"""
Signatory Role Manager Dialog Component
Dialog to manage the quick-add role chips for court attendees (ผู้มาศาล).
"""
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
    QMessageBox, QAbstractItemView
)
from PySide6.QtCore import Qt
from services import storage_service
from services.icon_service import get_icon
from ui.dialogs.base_dialog import BaseModalDialog, confirm_destructive
from ui.theme import COLOR_PRIMARY, COLOR_DANGER, COLOR_CARD_SURFACE


class SignatoryRoleManagerDialog(BaseModalDialog):
    """Dialog to manage the quick-add role chips used by the attendee list."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("จัดการบทบาทผู้มาศาล - CODS")
        self.clamp_to_screen(720, 540, min_w=580, min_h=420)
        self.selected_role_id: Optional[int] = None
        self.roles: List[Dict[str, Any]] = storage_service.load_preset_roles()
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.btn_add_top = QPushButton("เพิ่มบทบาทใหม่")
        self.btn_add_top.setObjectName("primaryButtonSmall")
        self.btn_add_top.setIcon(get_icon("plus", color=COLOR_CARD_SURFACE, size=14))
        self.btn_add_top.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_top.clicked.connect(self.prepare_new_role)

        header = self.build_header(
            "บทบาทผู้มาศาล (ปุ่มเพิ่มด่วน)",
            "บทบาทในรายการนี้จะแสดงเป็นปุ่มลัดเหนือรายชื่อผู้มาศาลในหน้าฟอร์มเอกสาร",
            icon_name="user",
            right_widget=self.btn_add_top,
        )
        root.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 14)
        body.setSpacing(12)

        # Table + vertical move buttons beside table (declutters footer bar)
        table_row = QHBoxLayout()
        table_row.setSpacing(10)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["ลำดับ", "ชื่อบทบาทผู้มาศาล"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.itemSelectionChanged.connect(self.on_row_selected)
        table_row.addWidget(self.table, 1)

        v_move = QVBoxLayout()
        v_move.setSpacing(6)
        v_move.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.btn_move_up = QPushButton("เลื่อนขึ้น")
        self.btn_move_up.setObjectName("secondaryButtonSmall")
        self.btn_move_up.setIcon(get_icon("chevron-up", color=COLOR_PRIMARY, size=14))
        self.btn_move_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_move_up.setToolTip("เลื่อนบทบาทที่เลือกขึ้นหนึ่งอันดับ")
        self.btn_move_up.clicked.connect(self.move_up)
        v_move.addWidget(self.btn_move_up)

        self.btn_move_down = QPushButton("เลื่อนลง")
        self.btn_move_down.setObjectName("secondaryButtonSmall")
        self.btn_move_down.setIcon(get_icon("chevron-down", color=COLOR_PRIMARY, size=14))
        self.btn_move_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_move_down.setToolTip("เลื่อนบทบาทที่เลือกลงหนึ่งอันดับ")
        self.btn_move_down.clicked.connect(self.move_down)
        v_move.addWidget(self.btn_move_down)

        table_row.addLayout(v_move)
        body.addLayout(table_row, 1)

        self.lbl_empty = QLabel("ยังไม่มีบทบาทผู้มาศาล กรอกชื่อบทบาทด้านล่างแล้วกด 'บันทึกบทบาท'")
        self.lbl_empty.setObjectName("helperText")
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setVisible(False)
        body.addWidget(self.lbl_empty)

        # Edit form box
        form_frame = QFrame()
        form_frame.setObjectName("previewCalloutBox")
        v_form_outer = QVBoxLayout(form_frame)
        v_form_outer.setContentsMargins(14, 12, 14, 12)
        v_form_outer.setSpacing(6)

        self.lbl_form_mode = QLabel("เพิ่มบทบาทผู้มาศาลใหม่")
        self.lbl_form_mode.setObjectName("fieldLabel")
        v_form_outer.addWidget(self.lbl_form_mode)

        self.edt_role = QLineEdit()
        self.edt_role.setPlaceholderText("ตัวอย่าง: ผู้รับมอบอำนาจโจทก์, ทนายโจทก์, พยานจำเลย...")
        self.edt_role.returnPressed.connect(self.save_role)
        v_form_outer.addWidget(self.edt_role)
        body.addWidget(form_frame)

        root.addLayout(body, 1)

        # Clean 4-button Footer Bar
        footer, btn_bar = self.build_footer()

        self.btn_del = QPushButton("ลบบทบาทนี้")
        self.btn_del.setObjectName("dangerButton")
        self.btn_del.setEnabled(False)
        self.btn_del.setIcon(get_icon("trash", color=COLOR_DANGER, size=14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.clicked.connect(self.delete_role)
        btn_bar.addWidget(self.btn_del)

        self.btn_clear_all = QPushButton("ลบทั้งหมด")
        self.btn_clear_all.setObjectName("dangerButton")
        self.btn_clear_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_all.clicked.connect(self.delete_all_roles)
        btn_bar.addWidget(self.btn_clear_all)

        btn_bar.addStretch()

        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.reject)
        btn_bar.addWidget(btn_close)

        self.btn_save = QPushButton("บันทึกบทบาท")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=14))
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_role)
        btn_bar.addWidget(self.btn_save)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_save)
        self.refresh_table()

    def prepare_new_role(self):
        self.selected_role_id = None
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.blockSignals(False)
        self.edt_role.clear()
        self.edt_role.setFocus()
        self.lbl_form_mode.setText("เพิ่มบทบาทผู้มาศาลใหม่")
        self.btn_del.setEnabled(False)
        self._update_move_buttons()

    def on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            r = rows[0].row()
            if 0 <= r < len(self.roles):
                role = self.roles[r]
                self.selected_role_id = role.get("id")
                self.edt_role.setText(role.get("role", ""))
                self.lbl_form_mode.setText(f"แก้ไขบทบาท: {role.get('role', '')}")
                self.btn_del.setEnabled(True)
        else:
            self.selected_role_id = None
            self.btn_del.setEnabled(False)
        self._update_move_buttons()

    def _update_move_buttons(self):
        rows = self.table.selectionModel().selectedRows() if self.table.selectionModel() else []
        has_sel = bool(rows) and self.selected_role_id is not None
        r = rows[0].row() if rows else -1
        self.btn_move_up.setEnabled(has_sel and r > 0)
        self.btn_move_down.setEnabled(has_sel and 0 <= r < len(self.roles) - 1)

    def refresh_table(self, select_id: Optional[int] = None):
        self.roles = storage_service.load_preset_roles()
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.roles))
        selected_row = -1
        for idx, role in enumerate(self.roles):
            item_order = QTableWidgetItem(str(idx + 1))
            item_order.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_role = QTableWidgetItem(role.get("role", ""))
            item_role.setData(Qt.ItemDataRole.UserRole, role.get("id"))
            self.table.setItem(idx, 0, item_order)
            self.table.setItem(idx, 1, item_role)
            if select_id is not None and role.get("id") == select_id:
                selected_row = idx
        self.table.blockSignals(False)

        has_items = len(self.roles) > 0
        self.lbl_empty.setVisible(not has_items)
        self.btn_clear_all.setEnabled(has_items)

        if selected_row >= 0:
            self.table.selectRow(selected_row)
        elif self.roles:
            self.table.selectRow(0)
        else:
            self.prepare_new_role()

    def save_role(self):
        text = self.edt_role.text().strip()
        if not text:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อบทบาทผู้มาศาลก่อนบันทึก")
            self.edt_role.setFocus()
            return

        if self.selected_role_id is not None:
            storage_service.update_preset_role(self.selected_role_id, text)
            self.refresh_table(select_id=self.selected_role_id)
        else:
            if not storage_service.add_preset_role(text):
                QMessageBox.information(self, "มีข้อมูลอยู่แล้ว", f"บทบาท '{text}' มีอยู่ในรายการแล้ว")
            new_id = None
            for r in storage_service.load_preset_roles():
                if r.get("role") == text:
                    new_id = r.get("id")
            self.refresh_table(select_id=new_id)

    def delete_role(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        r = rows[0].row()
        if 0 <= r < len(self.roles):
            role = self.roles[r]
            name = role.get("role", "")
            if confirm_destructive(
                self,
                "ยืนยันการลบบทบาท",
                f"ท่านต้องการลบบทบาท '{name}' ออกจากรายการปุ่มเพิ่มด่วนหรือไม่?",
                confirm_label="ลบบทบาทนี้",
            ):
                storage_service.delete_preset_role(role.get("id"))
                self.refresh_table()

    def delete_all_roles(self):
        if not self.roles:
            return
        if confirm_destructive(
            self,
            "ยืนยันการลบทั้งหมด",
            f"ท่านต้องการลบบทบาทผู้มาศาลทั้งหมด {len(self.roles)} รายการหรือไม่?",
            confirm_label="ลบทั้งหมด",
        ):
            storage_service.clear_all_preset_roles()
            self.refresh_table()

    def _swap_move(self, delta: int):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        r = rows[0].row()
        target = r + delta
        if not (0 <= r < len(self.roles) and 0 <= target < len(self.roles)):
            return
        moved_id = self.roles[r].get("id")
        ids = [role.get("id") for role in self.roles]
        ids[r], ids[target] = ids[target], ids[r]
        storage_service.reorder_preset_roles(ids)
        # Keep selection on the item that was actually moved
        self.refresh_table(select_id=moved_id)

    def move_up(self):
        self._swap_move(-1)

    def move_down(self):
        self._swap_move(1)
