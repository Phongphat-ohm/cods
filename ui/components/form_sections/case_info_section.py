"""
Case Information Section Component.
Encapsulates case numbers, court name, case type, hearing purpose, date/time, and parties.
"""

import re
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QTimer
import shiboken6

from constants import DEFAULT_CASE_TYPES
from services.excel_service import format_thai_date, to_full_buddhist_year, THAI_MONTHS
from services.template_variable_service import parse_thai_date_components
from services import storage_service
from services.icon_service import get_icon
from ui.components.autocomplete_input import JudicialAutocompleteInput
from ui.components.variable_inputs.date_picker import open_thai_calendar_popup
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS

COMMON_HEARING_PURPOSES = [
    "ชี้สองสถาน", "นัดพร้อม", "สืบพยานโจทก์", "สืบพยานจำเลย",
    "ฟังคำพิพากษา", "ฟังคำสั่ง", "ไกล่เกลี่ย", "ตรวจพยานหลักฐาน",
    "สอบคำให้การ", "สืบพยานโจทก์นัดแรก", "นัดกำหนดวันสืบพยาน",
]

COMMON_COURTS = [
    "ศาลแพ่ง", "ศาลแพ่งกรุงเทพใต้", "ศาลแพ่งธนบุรี", "ศาลอาญา",
    "ศาลจังหวัดนนทบุรี", "ศาลจังหวัดนางรอง", "ศาลจังหวัดเชียงใหม่",
    "ศาลแขวงดอนเมือง", "ศาลแขวงพระนครเหนือ", "ศาลแขวงพระนครใต้",
]


class CaseInfoSectionWidget(QWidget):
    """Component for Case Information & Appointment details."""

    court_saved_as_default = Signal(str)
    hearing_date_changed = Signal(str)

    def __init__(self, case_types_list: Optional[List[str]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.case_types_list: List[str] = list(case_types_list) if case_types_list else list(DEFAULT_CASE_TYPES)
        self._case_excel_time: str = ""
        self._case_excel_date: str = ""
        self._suppress_date_signal: bool = False
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(14)

        group_case = QFrame()
        group_case.setObjectName("innerGroupFrame")
        group_case_layout = QVBoxLayout(group_case)
        group_case_layout.setContentsMargins(20, 18, 20, 20)
        group_case_layout.setSpacing(14)

        lbl_sec1 = QLabel("ข้อมูลคดีความและรายละเอียดนัดพิจารณา")
        lbl_sec1.setObjectName("sectionHeaderTitle")
        group_case_layout.addWidget(lbl_sec1)

        # Row 1: Black No (1), Red No (1), Court (2) — all label headers equal height (30px) for exact vertical alignment
        row1 = QHBoxLayout()
        row1.setSpacing(14)
        self.txt_case_black = self.create_form_field(
            row1, "คดีหมายเลขดำที่ *", "", placeholder="เช่น พ123/2569", stretch=1, header_height=30
        )
        self.txt_case_red = self.create_form_field(
            row1, "คดีหมายเลขแดงที่", "", placeholder="เช่น พ456/2569 (ถ้ามี)", stretch=1, header_height=30
        )

        # Court field with inline default save button
        v_court = QVBoxLayout()
        v_court.setSpacing(5)
        court_head_wrap = QWidget()
        court_head_wrap.setFixedHeight(30)
        h_court_head = QHBoxLayout(court_head_wrap)
        h_court_head.setContentsMargins(0, 0, 0, 0)
        h_court_head.setSpacing(6)
        lbl_court = QLabel("ศาล")
        lbl_court.setObjectName("fieldLabel")
        h_court_head.addWidget(lbl_court)
        h_court_head.addStretch()

        self.btn_save_court = QPushButton("ตั้งเป็นศาลเริ่มต้น")
        self.btn_save_court.setObjectName("secondaryButtonSmall")
        self.btn_save_court.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_save_court.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_court.setIcon(get_icon("save", color=COLOR_PRIMARY, size=13))
        self.btn_save_court.setToolTip("บันทึกชื่อศาลนี้เป็นค่าเริ่มต้น เพื่อให้ระบบเติมให้อัตโนมัติในทุกคดี")
        self.btn_save_court.clicked.connect(self.save_current_court_as_default)
        h_court_head.addWidget(self.btn_save_court)
        v_court.addWidget(court_head_wrap)

        self.txt_court_name = JudicialAutocompleteInput(items=COMMON_COURTS, placeholder="พิมพ์หรือเลือกชื่อศาล...")
        default_court = storage_service.get_default_court_name()
        if default_court:
            self.txt_court_name.setText(default_court)
        v_court.addWidget(self.txt_court_name)
        row1.addLayout(v_court, 2)
        group_case_layout.addLayout(row1)

        # Row 1.5: Case Type and Hearing Purpose
        row_extra = QHBoxLayout()
        row_extra.setSpacing(14)
        self.txt_case_type = JudicialAutocompleteInput(items=self.case_types_list, placeholder="พิมพ์หรือเลือกประเภทคดี...")
        self.create_form_field(row_extra, "ประเภทคดี (ความ)", "", widget=self.txt_case_type, stretch=1)

        self.txt_hearing_purpose = JudicialAutocompleteInput(items=COMMON_HEARING_PURPOSES, placeholder="พิมพ์หรือเลือกเหตุที่นัด...")
        self.create_form_field(row_extra, "เหตุที่นัด", "", widget=self.txt_hearing_purpose, stretch=1)
        group_case_layout.addLayout(row_extra)

        # Row 2: Hearing Date
        v_date = QVBoxLayout()
        v_date.setSpacing(5)
        h_date_head = QHBoxLayout()
        h_date_head.setSpacing(6)
        lbl_date = QLabel("วันที่นัดพิจารณา")
        lbl_date.setObjectName("fieldLabel")
        h_date_head.addWidget(lbl_date)
        h_date_head.addStretch()

        self.btn_pick_hearing_calendar = QPushButton("เลือกจากปฏิทิน")
        self.btn_pick_hearing_calendar.setObjectName("secondaryButtonSmall")
        self.btn_pick_hearing_calendar.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_pick_hearing_calendar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pick_hearing_calendar.setIcon(get_icon("calendar", color=COLOR_PRIMARY, size=13))
        self.btn_pick_hearing_calendar.setToolTip("เปิดปฏิทิน พ.ศ. เพื่อเลือกวันที่")
        self.btn_pick_hearing_calendar.clicked.connect(self.open_hearing_date_calendar)
        h_date_head.addWidget(self.btn_pick_hearing_calendar)

        self.btn_fill_case_date = QPushButton("ใช้วันนัดจากคดี")
        self.btn_fill_case_date.setObjectName("secondaryButtonSmall")
        self.btn_fill_case_date.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_case_date.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fill_case_date.setIcon(get_icon("calendar", color=COLOR_PRIMARY, size=13))
        self.btn_fill_case_date.setToolTip("ดึงวันนัดเดิมจากไฟล์ข้อมูลคดีที่นำเข้า")
        self.btn_fill_case_date.clicked.connect(self.fill_hearing_date_from_case)
        self.btn_fill_case_date.setEnabled(False)
        h_date_head.addWidget(self.btn_fill_case_date)

        self.btn_fill_today_date = QPushButton("ใช้วันนี้")
        self.btn_fill_today_date.setObjectName("secondaryButtonSmall")
        self.btn_fill_today_date.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_today_date.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fill_today_date.setIcon(get_icon("clock", color=COLOR_PRIMARY, size=13))
        self.btn_fill_today_date.setToolTip("กรอกวันที่ปัจจุบัน (พ.ศ.)")
        self.btn_fill_today_date.clicked.connect(self.fill_hearing_date_today)
        h_date_head.addWidget(self.btn_fill_today_date)

        v_date.addLayout(h_date_head)

        self.txt_hearing_date = QLineEdit()
        self.txt_hearing_date.setPlaceholderText("ตัวอย่าง: 18 ธันวาคม 2569, 18 ธ.ค. 69 หรือ 18/12/2569")
        self.txt_hearing_date.textChanged.connect(self._on_hearing_date_text_changed)
        v_date.addWidget(self.txt_hearing_date)
        group_case_layout.addLayout(v_date)

        # Hidden synced split-date proxies preserved for backward compatibility
        self.txt_day = QLineEdit(self)
        self.txt_day.setVisible(False)
        self.txt_month = QLineEdit(self)
        self.txt_month.setVisible(False)
        self.txt_year = QLineEdit(self)
        self.txt_year.setVisible(False)

        # Row 2.5: Hearing Time
        v_time = QVBoxLayout()
        v_time.setSpacing(5)
        h_time_head = QHBoxLayout()
        h_time_head.setSpacing(6)
        lbl_time = QLabel("เวลานัด")
        lbl_time.setObjectName("fieldLabel")
        h_time_head.addWidget(lbl_time)
        h_time_head.addStretch()

        self.btn_time_0900 = QPushButton("09.00")
        self.btn_time_0900.setObjectName("secondaryButtonSmall")
        self.btn_time_0900.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_time_0900.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_time_0900.setToolTip("กรอกเวลานัด 09.00")
        self.btn_time_0900.clicked.connect(lambda: self.set_hearing_time("09.00"))
        h_time_head.addWidget(self.btn_time_0900)

        self.btn_time_1330 = QPushButton("13.30")
        self.btn_time_1330.setObjectName("secondaryButtonSmall")
        self.btn_time_1330.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_time_1330.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_time_1330.setToolTip("กรอกเวลานัด 13.30")
        self.btn_time_1330.clicked.connect(lambda: self.set_hearing_time("13.30"))
        h_time_head.addWidget(self.btn_time_1330)

        self.btn_fill_case_time = QPushButton("ใช้เวลาจากคดี")
        self.btn_fill_case_time.setObjectName("secondaryButtonSmall")
        self.btn_fill_case_time.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_case_time.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fill_case_time.setIcon(get_icon("clock", color=COLOR_PRIMARY, size=13))
        self.btn_fill_case_time.setToolTip("ดึงเวลานัดเดิมจากไฟล์ข้อมูลคดีที่นำเข้า")
        self.btn_fill_case_time.clicked.connect(self.fill_hearing_time_from_case)
        self.btn_fill_case_time.setEnabled(False)
        h_time_head.addWidget(self.btn_fill_case_time)

        self.btn_fill_current_time = QPushButton("ใช้เวลานี้")
        self.btn_fill_current_time.setObjectName("secondaryButtonSmall")
        self.btn_fill_current_time.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_current_time.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fill_current_time.setIcon(get_icon("clock", color=COLOR_PRIMARY, size=13))
        self.btn_fill_current_time.setToolTip("กรอกเวลาปัจจุบันของเครื่อง")
        self.btn_fill_current_time.clicked.connect(self.fill_hearing_time_now)
        h_time_head.addWidget(self.btn_fill_current_time)

        v_time.addLayout(h_time_head)

        self.txt_time = QLineEdit()
        self.txt_time.setPlaceholderText("ตัวอย่าง: 09.00 หรือ 13.30")
        v_time.addWidget(self.txt_time)
        group_case_layout.addLayout(v_time)

        # Row 3: Parties
        row3 = QHBoxLayout()
        row3.setSpacing(14)
        self.txt_plaintiff = self.create_form_field(
            row3, "โจทก์ / ผู้ร้อง", "", placeholder="ระบุชื่อโจทก์หรือผู้ร้อง...", stretch=1
        )
        self.txt_defendant = self.create_form_field(
            row3, "จำเลย / ผู้คัดค้าน", "", placeholder="ระบุชื่อจำเลยหรือผู้คัดค้าน...", stretch=1
        )
        group_case_layout.addLayout(row3)

        main_layout.addWidget(group_case)

    def create_form_field(
        self,
        layout: QHBoxLayout,
        label_text: str,
        default_val: str,
        widget=None,
        placeholder: str = "",
        stretch: int = 1,
        header_height: int = 0,
    ) -> QLineEdit:
        v_box = QVBoxLayout()
        v_box.setSpacing(5)
        lbl = QLabel(label_text)
        lbl.setObjectName("fieldLabel")
        if header_height > 0:
            lbl.setFixedHeight(header_height)
            lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        v_box.addWidget(lbl)
        if widget is None:
            widget = QLineEdit(default_val)
            if placeholder:
                widget.setPlaceholderText(placeholder)
        v_box.addWidget(widget)
        layout.addLayout(v_box, stretch)
        return widget

    def update_case_types(self, new_types: List[str]):
        self.case_types_list = list(new_types)
        if hasattr(self, "txt_case_type"):
            self.txt_case_type.set_items(self.case_types_list)

    def save_current_court_as_default(self):
        c = self.txt_court_name.text().strip()
        if not c:
            QMessageBox.warning(self, "ยังไม่ได้ระบุชื่อศาล", "กรุณาระบุชื่อศาลในช่องข้อความก่อนกดบันทึก")
            self.txt_court_name.setFocus()
            return
        storage_service.set_default_court_name(c)
        self.court_saved_as_default.emit(c)
        self.btn_save_court.setText("บันทึกแล้ว")
        self.btn_save_court.setIcon(get_icon("check", color=COLOR_SUCCESS, size=13))
        QTimer.singleShot(1800, self._restore_save_court_btn)

    def _restore_save_court_btn(self):
        if shiboken6.isValid(self) and shiboken6.isValid(self.btn_save_court):
            self.btn_save_court.setText("ตั้งเป็นศาลเริ่มต้น")
            self.btn_save_court.setIcon(get_icon("save", color=COLOR_PRIMARY, size=13))

    def refresh_default_court(self):
        c = storage_service.get_default_court_name()
        if c:
            self.txt_court_name.setText(c)

    def load_case_row(self, row: Dict[str, Any], mapping: Dict[str, str]) -> Tuple[str, str, str]:
        """Populate form fields with selected row data and guessed column mapping."""
        black_col = mapping.get("case_black_no") or mapping.get("case_black")
        self.txt_case_black.setText(str(row.get(black_col, "")).strip() if (black_col and black_col in row and row[black_col] is not None) else "")

        red_col = mapping.get("case_red_no") or mapping.get("case_red")
        self.txt_case_red.setText(str(row.get(red_col, "")).strip() if (red_col and red_col in row and row[red_col] is not None) else "")

        type_col = mapping.get("case_type")
        type_val = str(row.get(type_col, "")).strip() if (type_col and type_col in row and row[type_col] is not None) else ""
        self.txt_case_type.setText(type_val if type_val else "แพ่ง")

        # Never fall back to appointment_date for hearing_purpose
        purpose_col = (
            mapping.get("hearing_purpose")
            or mapping.get("appointment_reason")
            or mapping.get("appointment_purpose")
            or mapping.get("นัดมาทำไม")
        )
        self.txt_hearing_purpose.setText(str(row.get(purpose_col, "")).strip() if (purpose_col and purpose_col in row and row[purpose_col] is not None) else "")

        court_col = mapping.get("court_name") or mapping.get("court")
        excel_court = str(row.get(court_col, "")).strip() if (court_col and court_col in row and row[court_col] is not None) else ""
        default_court = storage_service.get_default_court_name()

        invalid_court_indicators = {"มาศาล", "ไม่มา", "คำสั่ง", "เลื่อน", "รอนัด", "ส่งหมาย", "เจ้าหน้าที่", "-", "none", "nan", "null"}
        is_genuine_court = False
        if excel_court:
            c_lower = excel_court.lower()
            if c_lower not in invalid_court_indicators and not any(kw in excel_court for kw in ("มาศาล", "คำสั่งศาล", "หมายศาล")):
                if excel_court.startswith("ศาล") or any(kw in excel_court for kw in ("จังหวัด", "แขวง", "แพ่ง", "อาญา", "แรงงาน", "เยาวชน")):
                    is_genuine_court = True

        if is_genuine_court:
            self.txt_court_name.setText(excel_court if excel_court.startswith("ศาล") else f"ศาล{excel_court}")
        elif default_court:
            self.txt_court_name.setText(default_court)
        else:
            self.txt_court_name.setText("")

        plaintiff_col = mapping.get("plaintiff_name") or mapping.get("plaintiff")
        self.txt_plaintiff.setText(str(row.get(plaintiff_col, "")).strip() if (plaintiff_col and plaintiff_col in row and row[plaintiff_col] is not None) else "")

        def_col = mapping.get("defendant_name") or mapping.get("defendant")
        self.txt_defendant.setText(str(row.get(def_col, "")).strip() if (def_col and def_col in row and row[def_col] is not None) else "")

        time_col = mapping.get("hearing_time") or mapping.get("time")
        excel_time = str(row.get(time_col, "")).strip() if (time_col and time_col in row and row[time_col] is not None) else ""
        self._case_excel_time = excel_time
        self.btn_fill_case_time.setEnabled(bool(excel_time))
        self.txt_time.setText(excel_time)

        date_col = mapping.get("hearing_date") or mapping.get("date")
        day_col = mapping.get("hearing_day")
        month_col = mapping.get("hearing_month")
        year_col = mapping.get("hearing_year")

        d, m, y = "", "", ""
        if date_col and date_col in row and row[date_col]:
            res = format_thai_date(row[date_col])
            if isinstance(res, (tuple, list)) and len(res) == 3:
                d, m, y = str(res[0] or ""), str(res[1] or ""), str(res[2] or "")
            elif isinstance(res, str):
                match = re.match(r"^(\d+)\s+([^\s\d]+)\s+(\d+)$", res.strip())
                if match:
                    d, m, y = match.group(1), match.group(2), match.group(3)
                else:
                    d = res.strip()
        if day_col and day_col in row and row[day_col]:
            d = str(row[day_col]).strip()
        if month_col and month_col in row and row[month_col]:
            m = str(row[month_col]).strip()
        if year_col and year_col in row and row[year_col]:
            y = to_full_buddhist_year(row[year_col])

        full_y = to_full_buddhist_year(y) if y else ""
        date_parts = [p for p in [d, m, full_y] if p]
        excel_date_str = " ".join(date_parts)
        self._case_excel_date = excel_date_str
        self.btn_fill_case_date.setEnabled(bool(excel_date_str))
        self.set_hearing_date(excel_date_str, emit_signal=False)
        self.txt_day.setText(d)
        self.txt_month.setText(m)
        self.txt_year.setText(full_y)
        return d, m, full_y

    def _on_hearing_date_text_changed(self, text: str):
        d, m, y = parse_thai_date_components(text)
        self.txt_day.setText(d)
        self.txt_month.setText(m)
        self.txt_year.setText(y)
        if not self._suppress_date_signal:
            self.hearing_date_changed.emit(text)

    def set_hearing_date(self, text: str, emit_signal: bool = True):
        prev = self._suppress_date_signal
        self._suppress_date_signal = not emit_signal
        try:
            if self.txt_hearing_date.text() != text:
                self.txt_hearing_date.setText(text)
            else:
                d, m, y = parse_thai_date_components(text)
                self.txt_day.setText(d)
                self.txt_month.setText(m)
                self.txt_year.setText(y)
        finally:
            self._suppress_date_signal = prev

    def get_hearing_date(self) -> str:
        return self.txt_hearing_date.text().strip()

    def get_parsed_date_parts(self) -> Tuple[str, str, str]:
        raw = self.txt_hearing_date.text().strip()
        d, m, y = parse_thai_date_components(raw)
        if d and m and y:
            return d, m, y
        return self.txt_day.text().strip(), self.txt_month.text().strip(), self.txt_year.text().strip()

    def open_hearing_date_calendar(self):
        open_thai_calendar_popup(
            parent=self,
            anchor_widget=self.btn_pick_hearing_calendar,
            current_text=self.txt_hearing_date.text().strip(),
            on_selected=lambda formatted: self.set_hearing_date(formatted, emit_signal=True),
            format_style="full",
        )

    def fill_hearing_date_from_case(self):
        if not self._case_excel_date:
            QMessageBox.information(self, "ไม่พบข้อมูลวันนัด", "ไม่มีข้อมูลวันนัดพิจารณาในแถวคดีที่นำเข้า")
            return
        self.set_hearing_date(self._case_excel_date, emit_signal=True)

    def fill_hearing_date_today(self):
        now = datetime.now()
        d_val = str(now.day)
        m_val = THAI_MONTHS[now.month - 1] if 1 <= now.month <= 12 else ""
        y_val = str(now.year + 543)
        self.set_hearing_date(" ".join([p for p in [d_val, m_val, y_val] if p]), emit_signal=True)

    def set_hearing_time(self, time_val: str):
        self.txt_time.setText(time_val)

    def fill_hearing_time_now(self):
        self.txt_time.setText(datetime.now().strftime("%H.%M"))

    def fill_hearing_time_from_case(self):
        if not self._case_excel_time:
            QMessageBox.information(self, "ไม่พบข้อมูลเวลานัด", "ไม่มีข้อมูลเวลานัดพิจารณาในแถวคดีที่นำเข้า")
            return
        self.txt_time.setText(self._case_excel_time)

    def get_case_data(self) -> Dict[str, str]:
        d, m, y = self.get_parsed_date_parts()
        return {
            "case_black_no": self.txt_case_black.text().strip(),
            "case_red_no": self.txt_case_red.text().strip(),
            "court_name": self.txt_court_name.text().strip(),
            "case_type": self.txt_case_type.text().strip(),
            "hearing_purpose": self.txt_hearing_purpose.text().strip(),
            "hearing_date": self.txt_hearing_date.text().strip(),
            "day": d,
            "month": m,
            "year": y,
            "hearing_time": self.txt_time.text().strip(),
            "plaintiff_name": self.txt_plaintiff.text().strip(),
            "defendant_name": self.txt_defendant.text().strip(),
        }

    def apply_case_data(self, data: Dict[str, str]):
        if not data:
            return
        if "case_black_no" in data:
            self.txt_case_black.setText(data.get("case_black_no", ""))
        if "case_red_no" in data:
            self.txt_case_red.setText(data.get("case_red_no", ""))
        if "court_name" in data:
            self.txt_court_name.setText(data.get("court_name", ""))
        if "case_type" in data:
            self.txt_case_type.setText(data.get("case_type", ""))
        if "hearing_purpose" in data:
            self.txt_hearing_purpose.setText(data.get("hearing_purpose", ""))
        if "hearing_date" in data:
            self.set_hearing_date(data.get("hearing_date", ""), emit_signal=False)
        if "hearing_time" in data:
            self.txt_time.setText(data.get("hearing_time", ""))
        if "plaintiff_name" in data:
            self.txt_plaintiff.setText(data.get("plaintiff_name", ""))
        if "defendant_name" in data:
            self.txt_defendant.setText(data.get("defendant_name", ""))

    def focus_first_empty_field(self):
        for field in (
            self.txt_case_black,
            self.txt_court_name,
            self.txt_case_type,
            self.txt_hearing_date,
            self.txt_plaintiff,
        ):
            if not field.text().strip():
                field.setFocus()
                field.selectAll()
                return
        self.txt_case_black.setFocus()
