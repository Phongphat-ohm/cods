"""
Bench Manager Dialog Component
Dialog to manage judge pairings (คู่องค์คณะผู้พิพากษา).
"""
from typing import Optional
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


class BenchManagerDialog(BaseModalDialog):
    """Dialog to manage judge pairings (คู่องค์คณะผู้พิพากษา)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("จัดการคู่องค์คณะผู้พิพากษา - CODS")
        self.clamp_to_screen(820, 560, min_w=660, min_h=440)
        self.selected_pair_id = None
        self.pairs = storage_service.load_bench_pairs()
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.btn_add_top = QPushButton("เพิ่มคู่ใหม่")
        self.btn_add_top.setObjectName("primaryButtonSmall")
        self.btn_add_top.setIcon(get_icon("plus", color=COLOR_CARD_SURFACE, size=14))
        self.btn_add_top.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_top.clicked.connect(self.prepare_new_pair)

        header = self.build_header(
            "คู่องค์คณะผู้พิพากษา",
            "เมื่อเลือกผู้พิพากษาเจ้าของสำนวน ระบบจะเติมชื่อองค์คณะให้อัตโนมัติตามที่บันทึกไว้",
            icon_name="users",
            right_widget=self.btn_add_top,
        )
        root.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 14)
        body.setSpacing(12)

        # Table of pairs (read-only cells prevent fake unpersisted inline edits)
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels([
            "ผู้พิพากษาเจ้าของสำนวน",
            "ผู้พิพากษาองค์คณะ",
            "ห้องพิจารณา / หมายเหตุ",
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self.on_row_selected)
        body.addWidget(self.table, 1)

        # Empty state hint
        self.lbl_empty = QLabel("ยังไม่มีข้อมูลคู่องค์คณะ กรอกชื่อผู้พิพากษาด้านล่างแล้วกด 'บันทึกคู่องค์คณะ'")
        self.lbl_empty.setObjectName("helperText")
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setVisible(False)
        body.addWidget(self.lbl_empty)

        # Edit Form box
        form_frame = QFrame()
        form_frame.setObjectName("previewCalloutBox")
        v_form_outer = QVBoxLayout(form_frame)
        v_form_outer.setContentsMargins(14, 12, 14, 12)
        v_form_outer.setSpacing(10)

        self.lbl_form_mode = QLabel("เพิ่มคู่องค์คณะใหม่")
        self.lbl_form_mode.setObjectName("fieldLabel")
        self.lbl_form_mode.setWordWrap(True)
        v_form_outer.addWidget(self.lbl_form_mode)

        form_layout = QHBoxLayout()
        form_layout.setSpacing(12)

        v1 = QVBoxLayout()
        v1.addWidget(QLabel("เจ้าของสำนวน *"))
        self.edt_j1 = QLineEdit()
        self.edt_j1.setPlaceholderText("ชื่อ-สกุล ผู้พิพากษาเจ้าของสำนวน")
        self.edt_j1.returnPressed.connect(self.save_pair)
        v1.addWidget(self.edt_j1)
        form_layout.addLayout(v1, 1)

        v2 = QVBoxLayout()
        v2.addWidget(QLabel("องค์คณะ *"))
        self.edt_j2 = QLineEdit()
        self.edt_j2.setPlaceholderText("ชื่อ-สกุล ผู้พิพากษาองค์คณะ")
        self.edt_j2.returnPressed.connect(self.save_pair)
        v2.addWidget(self.edt_j2)
        form_layout.addLayout(v2, 1)

        v3 = QVBoxLayout()
        v3.addWidget(QLabel("ห้องพิจารณา / หมายเหตุ"))
        self.edt_note = QLineEdit()
        self.edt_note.setPlaceholderText("ตัวอย่าง: ห้องพิจารณาคดี 5")
        self.edt_note.returnPressed.connect(self.save_pair)
        v3.addWidget(self.edt_note)
        form_layout.addLayout(v3, 1)

        v_form_outer.addLayout(form_layout)
        body.addWidget(form_frame)
        root.addLayout(body, 1)

        # Clean Footer Bar (no duplicate Add New button)
        footer, btn_bar = self.build_footer()

        self.btn_del = QPushButton("ลบคู่นี้")
        self.btn_del.setObjectName("dangerButton")
        self.btn_del.setEnabled(False)
        self.btn_del.setIcon(get_icon("trash", color=COLOR_DANGER, size=14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.clicked.connect(self.delete_pair)
        btn_bar.addWidget(self.btn_del)

        self.btn_clear_all = QPushButton("ลบทั้งหมด")
        self.btn_clear_all.setObjectName("dangerButton")
        self.btn_clear_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_all.clicked.connect(self.delete_all_pairs)
        btn_bar.addWidget(self.btn_clear_all)

        btn_bar.addStretch()

        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.reject)
        btn_bar.addWidget(btn_close)

        self.btn_save = QPushButton("บันทึกคู่องค์คณะ")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=14))
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_pair)
        btn_bar.addWidget(self.btn_save)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_save)
        self.refresh_table()

    def prepare_new_pair(self):
        self.selected_pair_id = None
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.blockSignals(False)
        self.edt_j1.clear()
        self.edt_j2.clear()
        self.edt_note.clear()
        self.edt_j1.setFocus()
        self.lbl_form_mode.setText("เพิ่มคู่องค์คณะใหม่")
        self.btn_del.setEnabled(False)

    def refresh_table(self, select_j1: str = ""):
        self.pairs = storage_service.load_bench_pairs()
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.pairs))
        selected_row = -1
        for r_idx, pair in enumerate(self.pairs):
            j1 = pair.get("judge1", "")
            self.table.setItem(r_idx, 0, QTableWidgetItem(j1))
            self.table.setItem(r_idx, 1, QTableWidgetItem(pair.get("judge2", "")))
            self.table.setItem(r_idx, 2, QTableWidgetItem(pair.get("note", "")))
            if select_j1 and storage_service.is_name_match(j1, select_j1):
                selected_row = r_idx
        self.table.blockSignals(False)

        has_items = len(self.pairs) > 0
        self.lbl_empty.setVisible(not has_items)
        self.btn_clear_all.setEnabled(has_items)

        if selected_row >= 0:
            self.table.selectRow(selected_row)
        elif self.pairs:
            self.table.selectRow(0)
        else:
            self.prepare_new_pair()

    def on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            r = rows[0].row()
            if 0 <= r < len(self.pairs):
                p = self.pairs[r]
                self.selected_pair_id = p.get("id")
                j1 = p.get("judge1", "")
                j2 = p.get("judge2", "")
                note = p.get("note", "")
                self.edt_j1.setText(j1)
                self.edt_j2.setText(j2)
                self.edt_note.setText(note)
                self.lbl_form_mode.setText(f"แก้ไขคู่องค์คณะ: {j1} คู่กับ {j2}")
                self.btn_del.setEnabled(True)
        else:
            self.selected_pair_id = None
            self.btn_del.setEnabled(False)

    def save_pair(self):
        j1 = self.edt_j1.text().strip()
        j2 = self.edt_j2.text().strip()
        note = self.edt_note.text().strip()

        if not j1:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อผู้พิพากษาเจ้าของสำนวน")
            self.edt_j1.setFocus()
            return
        if not j2:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อผู้พิพากษาองค์คณะ")
            self.edt_j2.setFocus()
            return

        storage_service.save_or_update_pair(j1, j2, note, pair_id=self.selected_pair_id)
        self.refresh_table(select_j1=j1)

    def delete_pair(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        if len(rows) == 1:
            r = rows[0].row()
            if 0 <= r < len(self.pairs):
                p = self.pairs[r]
                j1 = p.get("judge1", "")
                j2 = p.get("judge2", "")
                if confirm_destructive(
                    self,
                    "ยืนยันการลบคู่องค์คณะ",
                    f"ท่านต้องการลบคู่ระหว่าง '{j1}' และ '{j2}' หรือไม่?",
                    confirm_label="ลบคู่นี้",
                ):
                    storage_service.delete_bench_pair(judge1=j1, pair_id=p.get("id"))
                    self.refresh_table()
        else:
            if confirm_destructive(
                self,
                "ยืนยันการลบคู่องค์คณะ",
                f"ท่านต้องการลบคู่องค์คณะที่เลือกทั้งหมด {len(rows)} รายการหรือไม่?",
                confirm_label="ลบที่เลือก",
            ):
                for row_item in rows:
                    r = row_item.row()
                    if 0 <= r < len(self.pairs):
                        p = self.pairs[r]
                        storage_service.delete_bench_pair(judge1=p.get("judge1", ""), pair_id=p.get("id"))
                self.refresh_table()

    def delete_all_pairs(self):
        if not self.pairs:
            return
        if confirm_destructive(
            self,
            "ยืนยันการลบทั้งหมด",
            f"ท่านต้องการลบคู่องค์คณะทั้งหมด {len(self.pairs)} รายการออกจากฐานข้อมูลอย่างถาวรหรือไม่?",
            confirm_label="ลบทั้งหมด",
        ):
            storage_service.clear_all_bench_pairs()
            self.refresh_table()
