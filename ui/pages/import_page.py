"""
Page 1: Excel File Import with Drag & Drop, Click-to-Browse, and Recent Files History
"""

import os
from datetime import datetime, timezone
from typing import Dict, Any

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QFileDialog, QScrollArea, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent

from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.dialogs.base_dialog import confirm_destructive
from ui.theme import COLOR_PRIMARY, COLOR_CARD_SURFACE, COLOR_DANGER, COLOR_TEXT_MUTED

_THAI_SHORT_MONTHS = [
    "", "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
    "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.",
]


def _format_file_size(size_bytes: int) -> str:
    """Format byte size into a compact Thai-friendly label."""
    if not size_bytes or size_bytes <= 0:
        return ""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.0f} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


def _format_thai_timestamp(raw_ts: str) -> str:
    """Convert SQLite UTC timestamp ('YYYY-MM-DD HH:MM:SS') into local Buddhist Era display."""
    if not raw_ts:
        return ""
    try:
        dt_utc = datetime.strptime(str(raw_ts)[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        dt_local = dt_utc.astimezone()
        be_year = dt_local.year + 543
        month_abbr = _THAI_SHORT_MONTHS[dt_local.month]
        return f"{dt_local.day} {month_abbr} {be_year} {dt_local.strftime('%H:%M')} น."
    except Exception:
        return str(raw_ts)


class DragDropUploadFrame(QFrame):
    """Interactive upload frame supporting drag & drop, click-to-browse, and rejection feedback."""

    file_dropped = Signal(str)
    invalid_file_dropped = Signal(str)
    browse_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("uploadCardFrame")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.browse_requested.emit()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                fn = url.toLocalFile()
                if fn.lower().endswith((".xlsx", ".xls")):
                    self.setProperty("dragOver", True)
                    self.style().unpolish(self)
                    self.style().polish(self)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)
        event.accept()

    def dropEvent(self, event: QDropEvent):
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                fn = url.toLocalFile()
                if fn.lower().endswith((".xlsx", ".xls")) and os.path.exists(fn):
                    event.acceptProposedAction()
                    self.file_dropped.emit(fn)
                    return
                elif fn:
                    self.invalid_file_dropped.emit(os.path.basename(fn))
                    event.ignore()
                    return
        event.ignore()


class ImportPage(QWidget):
    """Step 1: Excel file selection with Drag & Drop and one-click Recent Files History."""

    back_requested = Signal()
    file_selected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.refresh_recent_files()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 24, 40, 24)
        layout.setSpacing(16)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("ขั้นตอนที่ 1: นำเข้าไฟล์ตารางนัดพิจารณาคดี")
        title.setObjectName("stepPageTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()

        btn_back = QPushButton("กลับหน้าหลัก")
        btn_back.setObjectName("secondaryButton")
        btn_back.setIcon(get_icon("arrow-left", color=COLOR_PRIMARY, size=15))
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.setToolTip("กลับหน้าหลัก (Ctrl+H)")
        btn_back.clicked.connect(self.back_requested.emit)
        header_layout.addWidget(btn_back)
        layout.addLayout(header_layout)

        # Drag & Drop Upload Box
        self.upload_box = DragDropUploadFrame(self)
        self.upload_box.file_dropped.connect(self._on_valid_file)
        self.upload_box.invalid_file_dropped.connect(self._on_invalid_file)
        self.upload_box.browse_requested.connect(self.handle_browse_file)

        box_layout = QVBoxLayout(self.upload_box)
        box_layout.setContentsMargins(40, 32, 40, 32)
        box_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box_layout.setSpacing(12)

        icon = QLabel()
        icon.setFixedSize(64, 64)
        icon.setContentsMargins(0, 0, 0, 0)
        icon.setScaledContents(False)
        icon.setPixmap(get_pixmap("file-spreadsheet", color=COLOR_PRIMARY, size=56, stroke_width=1.75))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box_layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignCenter)

        lbl_instruct = QLabel("นำเข้าไฟล์ตารางนัดพิจารณาของศาล")
        lbl_instruct.setObjectName("uploadInstructTitle")
        lbl_instruct.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box_layout.addWidget(lbl_instruct)

        lbl_sub = QLabel(
            "ลากไฟล์ Microsoft Excel (.xlsx หรือ .xls) มาวางในกรอบนี้ หรือคลิกเพื่อเลือกไฟล์จากเครื่อง"
        )
        lbl_sub.setObjectName("helperText")
        lbl_sub.setWordWrap(True)
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box_layout.addWidget(lbl_sub)

        self.btn_browse = QPushButton("เลือกไฟล์ Excel")
        self.btn_browse.setObjectName("primaryButtonLarge")
        self.btn_browse.setIcon(get_icon("folder-open", color=COLOR_CARD_SURFACE, size=18))
        self.btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_browse.setToolTip("เลือกไฟล์ตารางนัด Excel จากเครื่อง (Ctrl+O)")
        self.btn_browse.clicked.connect(self.handle_browse_file)
        box_layout.addWidget(self.btn_browse, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lbl_error = QLabel("")
        self.lbl_error.setStyleSheet(f"font-size: 13px; color: {COLOR_DANGER}; font-weight: 500;")
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_error.setVisible(False)
        box_layout.addWidget(self.lbl_error)

        layout.addWidget(self.upload_box)

        # Recent Files History Section
        self.recent_section = QFrame(self)
        self.recent_section.setObjectName("innerGroupFrame")
        recent_root = QVBoxLayout(self.recent_section)
        recent_root.setContentsMargins(18, 14, 18, 14)
        recent_root.setSpacing(10)

        recent_header = QHBoxLayout()
        recent_header.setSpacing(8)

        lbl_clock = QLabel()
        lbl_clock.setFixedSize(20, 20)
        lbl_clock.setPixmap(get_pixmap("clock", color=COLOR_PRIMARY, size=18))
        lbl_clock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        recent_header.addWidget(lbl_clock)

        lbl_recent_title = QLabel("ประวัติการเปิดไฟล์ล่าสุด")
        lbl_recent_title.setObjectName("sectionHeaderTitle")
        recent_header.addWidget(lbl_recent_title)

        self.lbl_recent_count = QLabel("")
        self.lbl_recent_count.setObjectName("helperText")
        recent_header.addWidget(self.lbl_recent_count)
        recent_header.addStretch()

        self.btn_clear_recent = QPushButton("ล้างประวัติทั้งหมด")
        self.btn_clear_recent.setObjectName("dangerButtonSmall")
        self.btn_clear_recent.setIcon(get_icon("trash", color=COLOR_DANGER, size=13))
        self.btn_clear_recent.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_recent.clicked.connect(self._handle_clear_recent)
        recent_header.addWidget(self.btn_clear_recent)
        recent_root.addLayout(recent_header)

        self.recent_scroll = QScrollArea(self.recent_section)
        self.recent_scroll.setObjectName("borderlessScrollArea")
        self.recent_scroll.setWidgetResizable(True)
        self.recent_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recent_scroll.setMinimumHeight(90)

        self.recent_list_container = QWidget()
        self.recent_list_layout = QVBoxLayout(self.recent_list_container)
        self.recent_list_layout.setContentsMargins(0, 0, 4, 0)
        self.recent_list_layout.setSpacing(8)
        self.recent_scroll.setWidget(self.recent_list_container)

        recent_root.addWidget(self.recent_scroll, 1)
        layout.addWidget(self.recent_section, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_recent_files()
        self.btn_browse.setFocus()

    def refresh_recent_files(self):
        """Reload recent Excel files from SQLite and rebuild the one-click open list."""
        while self.recent_list_layout.count():
            item = self.recent_list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()

        try:
            recent_files = storage_service.get_recent_files()
        except Exception:
            recent_files = []

        if not recent_files:
            self.lbl_recent_count.setText("")
            self.btn_clear_recent.setVisible(False)
            lbl_empty = QLabel(
                "ยังไม่มีประวัติการเปิดไฟล์ เมื่อท่านเปิดไฟล์ตารางนัด ระบบจะบันทึกไว้ที่นี่เพื่อให้กดเปิดซ้ำได้ทันที"
            )
            lbl_empty.setObjectName("helperText")
            lbl_empty.setWordWrap(True)
            lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_empty.setContentsMargins(12, 20, 12, 20)
            self.recent_list_layout.addWidget(lbl_empty)
            self.recent_list_layout.addStretch()
            return

        self.lbl_recent_count.setText(f"({len(recent_files)} ไฟล์)")
        self.btn_clear_recent.setVisible(True)

        for entry in recent_files:
            self.recent_list_layout.addWidget(self._build_recent_file_row(entry))
        self.recent_list_layout.addStretch()

    def _build_recent_file_row(self, entry: Dict[str, Any]) -> QFrame:
        """Create a compact, one-click row widget for a recently opened Excel file."""
        file_path = str(entry.get("file_path", "")).strip()
        file_name = str(entry.get("file_name", "")).strip() or os.path.basename(file_path)
        case_count = int(entry.get("case_count") or 0)
        file_size = int(entry.get("file_size") or 0)
        last_opened = _format_thai_timestamp(str(entry.get("last_opened", "")))

        row = QFrame(self.recent_list_container)
        row.setObjectName("previewCalloutBox")
        row.setToolTip(file_path)

        r_lay = QHBoxLayout(row)
        r_lay.setContentsMargins(12, 8, 12, 8)
        r_lay.setSpacing(10)

        ic = QLabel()
        ic.setFixedSize(26, 26)
        ic.setPixmap(get_pixmap("file-spreadsheet", color=COLOR_PRIMARY, size=22, stroke_width=1.75))
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        r_lay.addWidget(ic)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)

        lbl_name = QLabel(file_name)
        lbl_name.setObjectName("cardSubTitle")
        lbl_name.setWordWrap(False)
        info_col.addWidget(lbl_name)

        meta_parts = []
        if case_count > 0:
            meta_parts.append(f"{case_count:,} คดี")
        size_text = _format_file_size(file_size)
        if size_text:
            meta_parts.append(size_text)
        if last_opened:
            meta_parts.append(f"เปิดล่าสุด {last_opened}")
        lbl_meta = QLabel(" • ".join(meta_parts) if meta_parts else file_path)
        lbl_meta.setObjectName("helperText")
        info_col.addWidget(lbl_meta)

        r_lay.addLayout(info_col, 1)

        btn_open = QPushButton("เปิดไฟล์")
        btn_open.setObjectName("primaryButtonSmall")
        btn_open.setIcon(get_icon("arrow-right", color=COLOR_CARD_SURFACE, size=14))
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.setToolTip(f"เปิดไฟล์นี้ทันทีโดยไม่ต้องเลือกผ่าน File Explorer\n{file_path}")
        btn_open.clicked.connect(lambda _checked=False, p=file_path: self._open_recent_file(p))
        r_lay.addWidget(btn_open)

        btn_remove = QPushButton()
        btn_remove.setObjectName("cardMiniButtonDanger")
        btn_remove.setIcon(get_icon("x", color=COLOR_DANGER, size=14))
        btn_remove.setFixedSize(30, 30)
        btn_remove.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_remove.setToolTip("ลบรายการนี้ออกจากประวัติ")
        btn_remove.clicked.connect(lambda _checked=False, p=file_path: self._handle_remove_recent(p))
        r_lay.addWidget(btn_remove)

        return row

    def _open_recent_file(self, path: str):
        """Open a recent Excel file directly without launching File Explorer."""
        if not path or not os.path.exists(path):
            QMessageBox.warning(
                self,
                "ไม่พบไฟล์",
                f"ไม่พบไฟล์นี้ในเครื่องแล้ว (อาจถูกย้ายหรือลบ):\n{path}\n\nระบบจะนำรายการนี้ออกจากประวัติ",
            )
            storage_service.remove_recent_file(path)
            self.refresh_recent_files()
            return
        self._on_valid_file(path)

    def _handle_remove_recent(self, path: str):
        storage_service.remove_recent_file(path)
        self.refresh_recent_files()

    def _handle_clear_recent(self):
        if not confirm_destructive(
            self,
            "ยืนยันการล้างประวัติ",
            "ท่านต้องการล้างประวัติการเปิดไฟล์ทั้งหมดหรือไม่?\n(ไฟล์ Excel ต้นฉบับในเครื่องจะไม่ถูกลบ)",
            confirm_label="ล้างประวัติ",
        ):
            return
        storage_service.clear_recent_files()
        self.refresh_recent_files()

    def _on_valid_file(self, path: str):
        self.lbl_error.setVisible(False)
        self.file_selected.emit(path)

    def _on_invalid_file(self, filename: str):
        self.lbl_error.setText(
            f"ไม่รองรับไฟล์ '{filename}' — กรุณาเลือกไฟล์ Microsoft Excel นามสกุล .xlsx หรือ .xls เท่านั้น"
        )
        self.lbl_error.setVisible(True)

    def get_tutorial_steps(self):
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.upload_box,
                title="พื้นที่ลากวางไฟล์ตารางนัด",
                description="ลากไฟล์ Excel (.xlsx หรือ .xls) มาปล่อยในกรอบนี้ หรือคลิกเพื่อเปิดหน้าต่างเลือกไฟล์",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.recent_section,
                title="ประวัติการเปิดไฟล์ล่าสุด",
                description="กดปุ่ม \"เปิดไฟล์\" ข้างรายการเพื่อโหลดไฟล์ที่เคยเปิดได้ทันทีโดยไม่ต้องเลือกผ่าน File Explorer",
                preferred_position="top",
            ),
        ]

    def trigger_file_dialog(self):
        self.handle_browse_file()

    def handle_browse_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "เลือกไฟล์ตารางนัดพิจารณา", "", "Excel Files (*.xlsx *.xls)"
        )
        if file_path:
            self._on_valid_file(file_path)
