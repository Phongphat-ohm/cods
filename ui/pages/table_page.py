"""
Page 2: Case Selection Table
"""

from typing import List, Dict, Any, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QStackedLayout
)
from PySide6.QtCore import Qt, Signal
from services.icon_service import get_icon, get_pixmap
from services import storage_service
from ui.theme import COLOR_PRIMARY, COLOR_CARD_SURFACE


class TablePage(QWidget):
    """Step 2: Table view showing imported cases from Excel with real-time filtering."""

    change_file_requested = Signal()
    proceed_to_form_requested = Signal()
    doc_type_changed = Signal(str)
    row_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.excel_rows: List[Dict[str, Any]] = []
        self.doc_type: str = "report"
        self._base_status_text: str = "รายการคดีทั้งหมด"
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 22, 32, 22)
        layout.setSpacing(14)

        header_layout = QHBoxLayout()
        title = QLabel("ขั้นตอนที่ 2: เลือกคดีความที่ต้องการสร้างเอกสาร")
        title.setObjectName("stepPageTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()

        btn_back = QPushButton("เปลี่ยนไฟล์ Excel")
        btn_back.setObjectName("secondaryButton")
        btn_back.setIcon(get_icon("arrow-left", color=COLOR_PRIMARY, size=15))
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.setToolTip("กลับไปเลือกไฟล์ Excel อื่น (Ctrl+O)")
        btn_back.clicked.connect(self.change_file_requested.emit)
        header_layout.addWidget(btn_back)

        self.btn_next_to_form = QPushButton("เลือกประเภทเอกสาร")
        self.btn_next_to_form.setObjectName("primaryButton")
        self.btn_next_to_form.setIcon(get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=15))
        self.btn_next_to_form.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next_to_form.setToolTip("ไปยังขั้นตอนเลือกประเภทเอกสาร (Enter)")
        self.btn_next_to_form.clicked.connect(self.proceed_to_form_requested.emit)
        self.btn_next_to_form.setEnabled(False)
        header_layout.addWidget(self.btn_next_to_form)
        layout.addLayout(header_layout)

        # Filter and status bar
        sub_bar = QHBoxLayout()
        sub_bar.setSpacing(12)
        self.lbl_table_status = QLabel("รายการคดีทั้งหมด")
        self.lbl_table_status.setObjectName("fieldLabel")
        self.lbl_table_status.setWordWrap(True)
        sub_bar.addWidget(self.lbl_table_status, 1)

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("ค้นหาเลขคดีดำ/แดง, โจทก์, จำเลย...")
        self.filter_input.setClearButtonEnabled(True)
        self.filter_input.setToolTip("ค้นหาคดี (Ctrl+F) • กด Esc เพื่อล้างคำค้นหา")
        self.filter_input.setMinimumWidth(260)
        self.filter_input.setMaximumWidth(340)
        self.filter_input.textChanged.connect(self.handle_filter_table)
        sub_bar.addWidget(self.filter_input)
        layout.addLayout(sub_bar)

        # Clean StackOne container switching between table and empty state
        table_container = QWidget()
        self.table_stack = QStackedLayout(table_container)
        self.table_stack.setStackingMode(QStackedLayout.StackingMode.StackOne)

        self.table_widget = QTableWidget()
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table_widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.verticalHeader().setDefaultSectionSize(34)
        self.table_widget.itemSelectionChanged.connect(self.handle_selection_changed)
        self.table_widget.cellDoubleClicked.connect(lambda _r, _c: self.proceed_to_form_requested.emit())
        self.table_stack.addWidget(self.table_widget)

        # Empty State View
        self.empty_state_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_state_widget)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(10)

        icon_empty = QLabel()
        icon_empty.setPixmap(get_pixmap("search", color=COLOR_PRIMARY, size=42))
        icon_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(icon_empty)

        self.lbl_empty_title = QLabel("ไม่พบคดีที่ตรงกับคำค้นหา")
        self.lbl_empty_title.setObjectName("cardSubTitle")
        self.lbl_empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.lbl_empty_title)

        self.lbl_empty_hint = QLabel("ตรวจสอบคำสะกด หรือล้างคำค้นหาเพื่อแสดงรายการคดีทั้งหมด")
        self.lbl_empty_hint.setObjectName("helperText")
        self.lbl_empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.lbl_empty_hint)

        self.btn_clear_search = QPushButton("ล้างคำค้นหา")
        self.btn_clear_search.setObjectName("secondaryButton")
        self.btn_clear_search.setIcon(get_icon("rotate-ccw", color=COLOR_PRIMARY, size=14))
        self.btn_clear_search.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_search.clicked.connect(self.clear_search)
        empty_layout.addWidget(self.btn_clear_search, alignment=Qt.AlignmentFlag.AlignCenter)

        self.table_stack.addWidget(self.empty_state_widget)
        self.table_stack.setCurrentWidget(self.table_widget)
        layout.addWidget(table_container, 1)

        lbl_hint = QLabel("ดับเบิลคลิกที่แถวคดี หรือกดปุ่ม \"เลือกประเภทเอกสาร\" เพื่อไปยังขั้นตอนถัดไป")
        lbl_hint.setObjectName("helperText")
        layout.addWidget(lbl_hint)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.filter_input.text():
            self.clear_search()
            event.accept()
            return
        super().keyPressEvent(event)

    def clear_search(self):
        self.filter_input.clear()
        self.filter_input.setFocus()

    def set_table_data(self, headers: List[str], rows: List[Dict[str, Any]], filename: str, mapping: Dict[str, str]):
        self.excel_rows = rows
        # Always reset previous search filter when loading a new file
        self.filter_input.blockSignals(True)
        self.filter_input.clear()
        self.filter_input.blockSignals(False)

        self.table_widget.setUpdatesEnabled(False)
        self.table_widget.blockSignals(True)
        try:
            self.table_widget.clear()
            if not rows:
                self.lbl_table_status.setText(f"ไฟล์: {filename} — ไม่พบรายการคดี")
                self.lbl_empty_title.setText("ไม่พบรายการคดีในไฟล์ Excel")
                self.lbl_empty_hint.setText("กรุณาตรวจสอบว่าแผ่นงานมีแถวข้อมูลและหัวตารางครบถ้วน")
                self.btn_clear_search.setVisible(False)
                self.table_stack.setCurrentWidget(self.empty_state_widget)
                self.btn_next_to_form.setEnabled(False)
                return

            self.table_stack.setCurrentWidget(self.table_widget)
            self.btn_clear_search.setVisible(True)

            cols = list(rows[0].keys())
            self.table_widget.setColumnCount(len(cols))
            self.table_widget.setRowCount(len(rows))
            self.table_widget.setHorizontalHeaderLabels(cols)
            self.table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
            self.table_widget.horizontalHeader().setStretchLastSection(True)

            for r_idx, r_data in enumerate(rows):
                for c_idx, col_name in enumerate(cols):
                    val = r_data.get(col_name, "")
                    item = QTableWidgetItem(str(val) if val is not None else "")
                    item.setData(Qt.ItemDataRole.UserRole, r_idx)
                    self.table_widget.setItem(r_idx, c_idx, item)

            for c in range(len(cols)):
                col_w = max(100, min(320, self.table_widget.sizeHintForColumn(c)))
                self.table_widget.setColumnWidth(c, col_w)

            status_text = f"ไฟล์: {filename} • พบทั้งหมด {len(rows)} คดี"
            default_court = storage_service.get_default_court_name()
            if default_court:
                status_text += f" • ศาล: {default_court}"
            self._base_status_text = status_text
            self.lbl_table_status.setText(status_text)
            self.table_widget.selectRow(0)
            self.btn_next_to_form.setEnabled(True)
        finally:
            self.table_widget.blockSignals(False)
            self.table_widget.setUpdatesEnabled(True)

    def handle_filter_table(self, query: str):
        q = query.strip().lower()
        total_rows = self.table_widget.rowCount()
        if total_rows == 0:
            self.btn_next_to_form.setEnabled(False)
            return

        self.table_widget.setUpdatesEnabled(False)
        try:
            if not q:
                for r in range(total_rows):
                    self.table_widget.setRowHidden(r, False)
                self.lbl_table_status.setText(self._base_status_text)
                self.table_stack.setCurrentWidget(self.table_widget)
                if not self.table_widget.selectionModel().selectedRows():
                    self.table_widget.selectRow(0)
                self.btn_next_to_form.setEnabled(True)
                return

            visible_count = 0
            first_visible_row = -1
            for r in range(total_rows):
                match = False
                for c in range(self.table_widget.columnCount()):
                    item = self.table_widget.item(r, c)
                    if item and q in item.text().lower():
                        match = True
                        break
                self.table_widget.setRowHidden(r, not match)
                if match:
                    visible_count += 1
                    if first_visible_row == -1:
                        first_visible_row = r

            if first_visible_row != -1:
                self.table_widget.selectRow(first_visible_row)
                self.table_stack.setCurrentWidget(self.table_widget)
                self.btn_next_to_form.setEnabled(True)
            else:
                self.table_widget.clearSelection()
                self.lbl_empty_title.setText("ไม่พบคดีที่ตรงกับคำค้นหา")
                self.lbl_empty_hint.setText("ตรวจสอบคำสะกด หรือกดปุ่มด้านล่างเพื่อแสดงรายการคดีทั้งหมด")
                self.btn_clear_search.setVisible(True)
                self.table_stack.setCurrentWidget(self.empty_state_widget)
                self.btn_next_to_form.setEnabled(False)

            self.lbl_table_status.setText(
                f"แสดงผล {visible_count} จากทั้งหมด {total_rows} คดี (คำค้นหา: '{query.strip()}')"
            )
        finally:
            self.table_widget.setUpdatesEnabled(True)

    def handle_selection_changed(self):
        selected_indexes = self.table_widget.selectionModel().selectedRows()
        if not selected_indexes:
            self.btn_next_to_form.setEnabled(False)
            return

        self.btn_next_to_form.setEnabled(True)
        visual_row = selected_indexes[0].row()
        item0 = self.table_widget.item(visual_row, 0)
        orig_idx = item0.data(Qt.ItemDataRole.UserRole) if item0 else visual_row
        if orig_idx is None or orig_idx >= len(self.excel_rows):
            orig_idx = visual_row

        self.row_selected.emit(orig_idx)

    def get_selected_original_index(self) -> Optional[int]:
        selected_indexes = self.table_widget.selectionModel().selectedRows()
        if not selected_indexes:
            return None
        visual_row = selected_indexes[0].row()
        item0 = self.table_widget.item(visual_row, 0)
        orig_idx = item0.data(Qt.ItemDataRole.UserRole) if item0 else visual_row
        return orig_idx

    def showEvent(self, event):
        super().showEvent(event)
        if self.excel_rows:
            self.table_widget.setFocus()
        else:
            self.filter_input.setFocus()

    def focus_search(self):
        self.filter_input.setFocus()
        self.filter_input.selectAll()

    def set_doc_type(self, doc_type: str):
        self.doc_type = doc_type

    def get_tutorial_steps(self):
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.filter_input,
                title="ค้นหากรองรายการคดี (Ctrl+F)",
                description="พิมพ์เลขคดีดำ คดีแดง ชื่อโจทก์ หรือจำเลย เพื่อกรองหาคดีที่ต้องการ",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.table_widget,
                title="ตารางแสดงรายการคดี",
                description="คลิกเลือกคดีที่ต้องการ หรือดับเบิลคลิกแถวคดีเพื่อไปยังขั้นตอนถัดไป",
                preferred_position="top",
            ),
            TutorialStep(
                target=self.btn_next_to_form,
                title="เลือกประเภทเอกสาร",
                description="เมื่อเลือกแถวคดีแล้ว กดปุ่มนี้หรือกด Enter เพื่อไปขั้นตอนถัดไป",
                preferred_position="bottom",
            ),
        ]
