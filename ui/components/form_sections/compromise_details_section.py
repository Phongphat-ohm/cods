"""
Compromise Agreement Details Section Component.
Encapsulates compromise case subjects, settlement agreement dates, court fee refunds,
Thai currency formatting, and real-time case settlement summary generation.
"""

import re
from datetime import datetime
from typing import Dict, Tuple, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox, QSizePolicy
)
from PySide6.QtCore import Qt, Signal

from services.excel_service import to_full_buddhist_year, THAI_MONTHS
from services.icon_service import get_icon, get_pixmap
from services import storage_service
from ui.components.autocomplete_input import JudicialAutocompleteInput
from ui.components.variable_inputs.date_picker import open_thai_calendar_popup
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_SUBTLE,
    COLOR_TEXT_DISABLED,
    COLOR_SUCCESS,
    COLOR_DANGER,
    COLOR_WARNING,
    COLOR_BORDER_SUBTLE,
)

COMMON_COMPROMISE_SUBJECTS = [
    "กู้ยืม", "ผิดสัญญา", "ละเมิด", "บัตรเครดิต", "สินเชื่อบุคคล",
    "ซื้อขาย", "จ้างทำของ", "เช่าซื้อ", "ค้ำประกัน", "จำนอง", "มรดก",
]


class CompromiseDetailsWidget(QWidget):
    """Component for Compromise Settlement details & Court Fee Refund calculations."""

    summary_updated = Signal()
    compromise_date_changed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._suppress_date_signal: bool = False
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(14)

        group_comp = QFrame()
        group_comp.setObjectName("innerGroupFrame")
        group_comp_lay = QVBoxLayout(group_comp)
        group_comp_lay.setContentsMargins(20, 18, 20, 20)
        group_comp_lay.setSpacing(14)

        # Title bar
        h_comp_title = QHBoxLayout()
        lbl_comp_title = QLabel("รายละเอียดสัญญาประนีประนอมยอมความและคำพิพากษาตามยอม")
        lbl_comp_title.setObjectName("sectionHeaderTitle")
        h_comp_title.addWidget(lbl_comp_title)
        h_comp_title.addStretch()

        badge_req = QLabel("* จำเป็นต้องกรอกครบทุกช่อง")
        badge_req.setObjectName("docTypeStatusBadgeDanger")
        h_comp_title.addWidget(badge_req)
        group_comp_lay.addLayout(h_comp_title)

        # Field 1: Subject (case_subject)
        v_subj = QVBoxLayout()
        v_subj.setSpacing(5)
        lbl_subj = QLabel("เรื่อง (ข้อหา / ข้อพิพาทแห่งคดี) *")
        lbl_subj.setObjectName("fieldLabel")
        v_subj.addWidget(lbl_subj)

        self.txt_compromise_subject = JudicialAutocompleteInput(
            items=COMMON_COMPROMISE_SUBJECTS,
            placeholder="พิมพ์หรือเลือกข้อหาแห่งคดี เช่น กู้ยืม, บัตรเครดิต, ซื้อขาย, เช่าซื้อ...",
        )
        v_subj.addWidget(self.txt_compromise_subject)
        group_comp_lay.addLayout(v_subj)

        # Field 2: Compromise Agreement Date
        v_date = QVBoxLayout()
        v_date.setSpacing(5)
        h_date_lbl = QHBoxLayout()
        h_date_lbl.setSpacing(6)
        lbl_c_date = QLabel("สัญญาประนีประนอมยอมความ ฉบับลงวันที่ *")
        lbl_c_date.setObjectName("fieldLabel")
        h_date_lbl.addWidget(lbl_c_date)
        h_date_lbl.addStretch()

        self.btn_pick_comp_calendar = QPushButton("เลือกจากปฏิทิน")
        self.btn_pick_comp_calendar.setObjectName("secondaryButtonSmall")
        self.btn_pick_comp_calendar.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_pick_comp_calendar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pick_comp_calendar.setIcon(get_icon("calendar", color=COLOR_PRIMARY, size=13))
        self.btn_pick_comp_calendar.setToolTip("เปิดปฏิทิน พ.ศ. เพื่อเลือกวันที่")
        self.btn_pick_comp_calendar.clicked.connect(self.open_compromise_date_calendar)
        h_date_lbl.addWidget(self.btn_pick_comp_calendar)

        self.btn_fill_excel_date = QPushButton("ใช้วันนัดจากคดี")
        self.btn_fill_excel_date.setObjectName("secondaryButtonSmall")
        self.btn_fill_excel_date.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_excel_date.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fill_excel_date.setIcon(get_icon("calendar", color=COLOR_PRIMARY, size=13))
        self.btn_fill_excel_date.setToolTip("ใช้วันที่นัดพิจารณาจากข้อมูลคดี")
        h_date_lbl.addWidget(self.btn_fill_excel_date)

        self.btn_fill_today_date = QPushButton("ใช้วันนี้")
        self.btn_fill_today_date.setObjectName("secondaryButtonSmall")
        self.btn_fill_today_date.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_today_date.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_fill_today_date.setIcon(get_icon("clock", color=COLOR_PRIMARY, size=13))
        self.btn_fill_today_date.setToolTip("กรอกวันที่ปัจจุบัน (พ.ศ.)")
        self.btn_fill_today_date.clicked.connect(self.fill_compromise_date_today)
        h_date_lbl.addWidget(self.btn_fill_today_date)
        v_date.addLayout(h_date_lbl)

        self.txt_compromise_date = QLineEdit()
        self.txt_compromise_date.setPlaceholderText("ตัวอย่าง: 18 ธันวาคม 2569, 18 ธ.ค. 69 หรือ 18/12/2569")
        self.txt_compromise_date.textChanged.connect(self._on_compromise_date_text_changed)
        v_date.addWidget(self.txt_compromise_date)
        group_comp_lay.addLayout(v_date)

        # Field 3: Court Fee Refund (refund_total)
        v_refund = QVBoxLayout()
        v_refund.setSpacing(5)
        h_refund_lbl = QHBoxLayout()
        h_refund_lbl.setSpacing(6)
        lbl_refund = QLabel("คืนค่าขึ้นศาลเป็นกรณีพิเศษ (บาท) *")
        lbl_refund.setObjectName("fieldLabel")
        h_refund_lbl.addWidget(lbl_refund)
        h_refund_lbl.addStretch()

        self.btn_convert_thai_num = QPushButton("สลับเลขไทย / อารบิก")
        self.btn_convert_thai_num.setObjectName("secondaryButtonSmall")
        self.btn_convert_thai_num.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_convert_thai_num.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_convert_thai_num.setIcon(get_icon("hash", color=COLOR_PRIMARY, size=13))
        self.btn_convert_thai_num.setToolTip("สลับรูปแบบตัวเลขระหว่างเลขอารบิกและเลขไทย")
        self.btn_convert_thai_num.clicked.connect(self.convert_refund_to_thai_digits)
        h_refund_lbl.addWidget(self.btn_convert_thai_num)
        v_refund.addLayout(h_refund_lbl)

        self.txt_refund_total = QLineEdit()
        self.txt_refund_total.setPlaceholderText("ตัวอย่าง: 2,500 หรือ ๒,๕๐๐ (ระบบใส่เครื่องหมายจุลภาคให้อัตโนมัติ)")
        self.txt_refund_total.textEdited.connect(self.handle_refund_total_edited)
        v_refund.addWidget(self.txt_refund_total)
        group_comp_lay.addLayout(v_refund)

        main_layout.addWidget(group_comp)

        # Summary Card (parented to self until reparented into Section 3 by FormPage)
        self.summary_card = QFrame(self)
        self.summary_card.setObjectName("innerGroupFrame")
        self.summary_card.setVisible(False)
        sum_layout = QVBoxLayout(self.summary_card)
        sum_layout.setContentsMargins(22, 20, 22, 20)
        sum_layout.setSpacing(16)

        # Header Row
        h_sum_header = QHBoxLayout()
        h_sum_header.setSpacing(12)

        icon_box = QLabel()
        icon_box.setFixedSize(38, 38)
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_box.setPixmap(get_pixmap("scale", color=COLOR_PRIMARY, size=20))
        h_sum_header.addWidget(icon_box)

        v_sum_title = QVBoxLayout()
        v_sum_title.setSpacing(2)
        lbl_sum_head = QLabel("สรุปข้อมูลคำพิพากษาตามยอม")
        lbl_sum_head.setObjectName("cardTitle")
        v_sum_title.addWidget(lbl_sum_head)

        lbl_sum_sub = QLabel("ตรวจสอบความถูกต้องของข้อมูลทั้งหมดก่อนสร้างไฟล์เอกสาร Word (.docx)")
        lbl_sum_sub.setObjectName("helperText")
        v_sum_title.addWidget(lbl_sum_sub)
        h_sum_header.addLayout(v_sum_title, 1)

        self.lbl_summary_status_badge = QLabel("ข้อมูลครบถ้วน")
        self.lbl_summary_status_badge.setObjectName("docTypeStatusBadge")
        h_sum_header.addWidget(self.lbl_summary_status_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        sum_layout.addLayout(h_sum_header)

        # Hero Case Strip (Neutral Slate)
        hero_strip = QFrame()
        hero_strip.setObjectName("previewCalloutBox")
        hero_lay = QHBoxLayout(hero_strip)
        hero_lay.setContentsMargins(16, 12, 16, 12)
        hero_lay.setSpacing(14)

        def _make_hero_col(caption: str, value_style: str) -> Tuple[QVBoxLayout, QLabel]:
            col = QVBoxLayout()
            col.setSpacing(2)
            lbl_cap = QLabel(caption)
            lbl_cap.setObjectName("helperText")
            lbl_val = QLabel("-")
            lbl_val.setStyleSheet(value_style)
            lbl_val.setWordWrap(True)
            col.addWidget(lbl_cap)
            col.addWidget(lbl_val)
            return col, lbl_val

        def _make_v_divider() -> QFrame:
            div = QFrame()
            div.setFixedWidth(1)
            div.setStyleSheet(f"background-color: {COLOR_BORDER_SUBTLE}; border: none;")
            return div

        col_black, self.lbl_sum_black = _make_hero_col(
            "คดีหมายเลขดำที่", f"font-size: 16px; font-weight: 700; color: {COLOR_PRIMARY};"
        )
        col_red, self.lbl_sum_red = _make_hero_col(
            "คดีหมายเลขแดงที่", f"font-size: 16px; font-weight: 700; color: {COLOR_DANGER};"
        )
        col_court, self.lbl_sum_court = _make_hero_col(
            "ศาล", f"font-size: 14px; font-weight: 600; color: {COLOR_TEXT_MAIN};"
        )
        col_type, self.lbl_sum_case_type = _make_hero_col(
            "ประเภทคดี (ความ)", f"font-size: 14px; font-weight: 600; color: {COLOR_TEXT_MAIN};"
        )

        hero_lay.addLayout(col_black, 1)
        hero_lay.addWidget(_make_v_divider())
        hero_lay.addLayout(col_red, 1)
        hero_lay.addWidget(_make_v_divider())
        hero_lay.addLayout(col_court, 2)
        hero_lay.addWidget(_make_v_divider())
        hero_lay.addLayout(col_type, 1)
        sum_layout.addWidget(hero_strip)

        # 2-Column Structured Info Grid
        h_cards = QHBoxLayout()
        h_cards.setSpacing(16)

        # Left Card: Single unified QGridLayout so all columns align cleanly
        left_card = QFrame()
        left_card.setObjectName("previewCalloutBox")
        left_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        left_lay = QVBoxLayout(left_card)
        left_lay.setContentsMargins(16, 14, 16, 14)
        left_lay.setSpacing(10)

        h_left_head = QHBoxLayout()
        h_left_head.setSpacing(8)
        ic_left = QLabel()
        ic_left.setPixmap(get_pixmap("users", color=COLOR_PRIMARY, size=16))
        lbl_left_head = QLabel("ข้อมูลคู่ความและองค์คณะ")
        lbl_left_head.setObjectName("fieldLabel")
        h_left_head.addWidget(ic_left)
        h_left_head.addWidget(lbl_left_head)
        h_left_head.addStretch()
        left_lay.addLayout(h_left_head)

        grid_left = QGridLayout()
        grid_left.setHorizontalSpacing(14)
        grid_left.setVerticalSpacing(8)
        grid_left.setColumnStretch(1, 1)

        def _add_kv_row(grid: QGridLayout, row_idx: int, label_txt: str, bold_val: bool = False) -> QLabel:
            lbl_k = QLabel(label_txt)
            lbl_k.setObjectName("helperText")
            lbl_k.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            lbl_v = QLabel("-")
            weight = "600" if bold_val else "500"
            lbl_v.setStyleSheet(f"font-size: 14px; font-weight: {weight}; color: {COLOR_TEXT_MAIN};")
            lbl_v.setWordWrap(True)
            lbl_v.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            grid.addWidget(lbl_k, row_idx, 0)
            grid.addWidget(lbl_v, row_idx, 1)
            return lbl_v

        self.lbl_sum_doc_date = _add_kv_row(grid_left, 0, "วันที่ในเอกสาร")
        self.lbl_sum_plaintiff = _add_kv_row(grid_left, 1, "โจทก์ / ผู้ร้อง", bold_val=True)
        self.lbl_sum_defendant = _add_kv_row(grid_left, 2, "จำเลย / ผู้คัดค้าน", bold_val=True)

        h_div_left = QFrame()
        h_div_left.setFixedHeight(1)
        h_div_left.setStyleSheet(f"background-color: {COLOR_BORDER_SUBTLE}; border: none;")
        grid_left.addWidget(h_div_left, 3, 0, 1, 2)

        self.lbl_sum_judge1 = _add_kv_row(grid_left, 4, "เจ้าของสำนวน", bold_val=True)
        self.lbl_sum_judge2 = _add_kv_row(grid_left, 5, "องค์คณะ")
        left_lay.addLayout(grid_left)
        left_lay.addStretch()

        # Right Card: Compromise Settlement Details & Refund
        right_card = QFrame()
        right_card.setObjectName("innerGroupFrame")
        right_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_lay = QVBoxLayout(right_card)
        right_lay.setContentsMargins(16, 14, 16, 14)
        right_lay.setSpacing(12)

        h_right_head = QHBoxLayout()
        h_right_head.setSpacing(8)
        ic_right = QLabel()
        ic_right.setPixmap(get_pixmap("file-text", color=COLOR_PRIMARY, size=16))
        lbl_right_head = QLabel("รายละเอียดสัญญาประนีประนอมยอมความ")
        lbl_right_head.setObjectName("fieldLabel")
        h_right_head.addWidget(ic_right)
        h_right_head.addWidget(lbl_right_head)
        h_right_head.addStretch()
        right_lay.addLayout(h_right_head)

        v_sum_subj = QVBoxLayout()
        v_sum_subj.setSpacing(2)
        lbl_k_subj = QLabel("เรื่อง (ข้อหา / ข้อพิพาทแห่งคดี)")
        lbl_k_subj.setObjectName("helperText")
        self.lbl_sum_subject = QLabel("(ยังไม่ระบุ)")
        self.lbl_sum_subject.setWordWrap(True)
        v_sum_subj.addWidget(lbl_k_subj)
        v_sum_subj.addWidget(self.lbl_sum_subject)
        right_lay.addLayout(v_sum_subj)

        v_sum_cdate = QVBoxLayout()
        v_sum_cdate.setSpacing(2)
        lbl_k_cdate = QLabel("สัญญาประนีประนอมยอมความ ฉบับลงวันที่")
        lbl_k_cdate.setObjectName("helperText")
        self.lbl_sum_comp_date = QLabel("(ยังไม่ระบุ)")
        self.lbl_sum_comp_date.setWordWrap(True)
        v_sum_cdate.addWidget(lbl_k_cdate)
        v_sum_cdate.addWidget(self.lbl_sum_comp_date)
        right_lay.addLayout(v_sum_cdate)

        right_lay.addStretch()

        self.refund_summary_box = QFrame()
        self.refund_summary_box.setObjectName("statusBannerSuccess")
        ref_lay = QVBoxLayout(self.refund_summary_box)
        ref_lay.setContentsMargins(12, 10, 12, 10)
        ref_lay.setSpacing(2)

        lbl_k_ref = QLabel("คืนค่าขึ้นศาลเป็นกรณีพิเศษ")
        lbl_k_ref.setObjectName("helperText")
        self.lbl_sum_refund = QLabel("(ยังไม่ระบุ)")
        self.lbl_sum_refund.setWordWrap(True)
        ref_lay.addWidget(lbl_k_ref)
        ref_lay.addWidget(self.lbl_sum_refund)
        right_lay.addWidget(self.refund_summary_box)

        h_cards.addWidget(left_card, 1)
        h_cards.addWidget(right_card, 1)
        sum_layout.addLayout(h_cards)

        # Hidden legacy label kept synced for backward compatibility
        self.lbl_comp_summary_text = QLabel()
        self.lbl_comp_summary_text.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_comp_summary_text.setWordWrap(True)
        self.lbl_comp_summary_text.setVisible(False)
        sum_layout.addWidget(self.lbl_comp_summary_text)

    def _on_compromise_date_text_changed(self, text: str):
        if not self._suppress_date_signal:
            self.compromise_date_changed.emit(text)

    def set_compromise_date(self, text: str, emit_signal: bool = True):
        prev = self._suppress_date_signal
        self._suppress_date_signal = not emit_signal
        try:
            if self.txt_compromise_date.text() != text:
                self.txt_compromise_date.setText(text)
        finally:
            self._suppress_date_signal = prev

    def open_compromise_date_calendar(self):
        open_thai_calendar_popup(
            parent=self,
            anchor_widget=self.btn_pick_comp_calendar,
            current_text=self.txt_compromise_date.text().strip(),
            on_selected=lambda formatted: self.set_compromise_date(formatted, emit_signal=True),
            format_style="full",
        )

    def connect_case_date_button(self, callback):
        self.btn_fill_excel_date.clicked.connect(callback)

    def fill_compromise_date_from_values(self, d: str, m: str, y: str):
        if not (d or m or y):
            QMessageBox.information(self, "ไม่พบข้อมูลวันที่", "ยังไม่มีข้อมูลวันที่ในฟอร์ม กรุณาระบุวันที่นัดพิจารณาในแท็บข้อมูลคดีก่อน")
            return
        full_y = to_full_buddhist_year(y) if y else ""
        parts = [p for p in [d, m, full_y] if p]
        self.txt_compromise_date.setText(" ".join(parts))

    def fill_compromise_date_today(self):
        now = datetime.now()
        d_val = str(now.day)
        m_val = THAI_MONTHS[now.month - 1] if 1 <= now.month <= 12 else ""
        y_val = str(now.year + 543)
        parts = [p for p in [d_val, m_val, y_val] if p]
        self.txt_compromise_date.setText(" ".join(parts))

    @staticmethod
    def format_thai_currency(text: str) -> str:
        """Format number string with comma thousands separators, supporting Arabic and Thai numerals."""
        if not text:
            return ""
        has_dot = "." in text
        parts = text.split(".", 1)
        int_part = parts[0]
        dec_part = parts[1] if has_dot else ""

        clean_int = re.sub(r"[^0-9\u0e50-\u0e59]", "", int_part)
        if not clean_int:
            if has_dot:
                clean_dec = re.sub(r"[^0-9\u0e50-\u0e59]", "", dec_part)[:2]
                return f"0.{clean_dec}" if clean_dec else ""
            return ""

        reversed_digits = clean_int[::-1]
        chunks = [reversed_digits[i : i + 3] for i in range(0, len(reversed_digits), 3)]
        formatted_int = ",".join(chunks)[::-1]

        if has_dot:
            clean_dec = re.sub(r"[^0-9\u0e50-\u0e59]", "", dec_part)[:2]
            return f"{formatted_int}.{clean_dec}"
        return formatted_int

    def handle_refund_total_edited(self, raw_text: str):
        """Auto-format currency with commas as user types while preserving cursor and updating listeners."""
        cursor_pos = self.txt_refund_total.cursorPosition()
        chars_before = raw_text[:cursor_pos]
        significant_before = len(re.findall(r"[0-9\u0e50-\u0e59.]", chars_before))

        formatted = self.format_thai_currency(raw_text)
        if formatted != raw_text:
            self.txt_refund_total.blockSignals(True)
            self.txt_refund_total.setText(formatted)
            self.txt_refund_total.blockSignals(False)

            if significant_before == 0:
                new_cursor = 0
            else:
                count = 0
                new_cursor = len(formatted)
                for idx, ch in enumerate(formatted):
                    if ch in "0123456789๐๑๒๓๔๕๖๗๘๙.":
                        count += 1
                    if count == significant_before:
                        new_cursor = idx + 1
                        break
            self.txt_refund_total.setCursorPosition(new_cursor)
            # Emit textChanged with the formatted value so summary stays in sync
            self.txt_refund_total.textChanged.emit(formatted)

    def convert_refund_to_thai_digits(self):
        val = self.txt_refund_total.text().strip()
        if not val:
            self.txt_refund_total.setFocus()
            return
        arabic_to_thai = str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")
        thai_to_arabic = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

        if any(c in "0123456789" for c in val):
            new_val = val.translate(arabic_to_thai)
        else:
            new_val = val.translate(thai_to_arabic)

        formatted = self.format_thai_currency(new_val)
        self.txt_refund_total.setText(formatted)

    def get_missing_required_fields(self, case_data: Dict[str, str]):
        missing = []
        if not (case_data.get("case_black_no", "") or "").strip():
            missing.append("คดีหมายเลขดำที่")
        if not self.txt_compromise_subject.text().strip():
            missing.append("เรื่อง (ข้อหา / ข้อพิพาทแห่งคดี)")
        if not self.txt_compromise_date.text().strip():
            missing.append("สัญญาประนีประนอมยอมความ ฉบับลงวันที่")
        if not self.txt_refund_total.text().strip():
            missing.append("คืนค่าขึ้นศาลเป็นกรณีพิเศษ")
        return missing

    def update_summary(self, case_data: Dict[str, str], j1: str, j2: str):
        default_court = storage_service.get_default_court_name()
        court = case_data.get("court_name", "") or default_court or "-"
        court_display = court if (court.startswith("ศาล") or court == "-") else f"ศาล{court}"

        black = case_data.get("case_black_no", "") or "-"
        red = case_data.get("case_red_no", "") or "-"
        d = case_data.get("day", "")
        m = case_data.get("month", "")
        y = case_data.get("year", "")
        doc_date_display = f"วันที่ {d} เดือน {m} พ.ศ. {y}" if (d and m and y) else "-"

        c_type = case_data.get("case_type", "") or "-"
        plaintiff = case_data.get("plaintiff_name", "") or "-"
        defendant = case_data.get("defendant_name", "") or "-"

        raw_subj = self.txt_compromise_subject.text().strip()
        raw_c_date = self.txt_compromise_date.text().strip()
        raw_refund = self.txt_refund_total.text().strip()

        subj = raw_subj or "(ยังไม่ระบุ)"
        c_date = raw_c_date or "(ยังไม่ระบุ)"
        refund = raw_refund or "(ยังไม่ระบุ)"
        j1_display = j1 or "-"
        j2_display = j2 or "(ไม่มีองค์คณะคนที่ 2)"

        self.lbl_sum_black.setText(black)
        self.lbl_sum_red.setText(red)
        self.lbl_sum_court.setText(court_display)
        self.lbl_sum_case_type.setText(c_type)

        self.lbl_sum_doc_date.setText(doc_date_display)
        self.lbl_sum_plaintiff.setText(plaintiff)
        self.lbl_sum_defendant.setText(defendant)
        self.lbl_sum_judge1.setText(j1_display)
        self.lbl_sum_judge2.setText(j2_display)
        self.lbl_sum_judge2.setStyleSheet(
            f"font-size: 14px; font-weight: 500; color: {COLOR_TEXT_MAIN};"
            if j2
            else f"font-size: 14px; font-weight: 400; color: {COLOR_TEXT_DISABLED};"
        )

        if raw_subj:
            self.lbl_sum_subject.setText(raw_subj)
            self.lbl_sum_subject.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {COLOR_TEXT_MAIN};")
        else:
            self.lbl_sum_subject.setText("ยังไม่ได้ระบุ (จำเป็นต้องกรอก)")
            self.lbl_sum_subject.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {COLOR_DANGER};")

        if raw_c_date:
            self.lbl_sum_comp_date.setText(raw_c_date)
            self.lbl_sum_comp_date.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {COLOR_TEXT_MAIN};")
        else:
            self.lbl_sum_comp_date.setText("ยังไม่ได้ระบุ (จำเป็นต้องกรอก)")
            self.lbl_sum_comp_date.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {COLOR_DANGER};")

        if raw_refund:
            self.lbl_sum_refund.setText(f"{raw_refund} บาท")
            self.lbl_sum_refund.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {COLOR_SUCCESS};")
            self.refund_summary_box.setObjectName("statusBannerSuccess")
        else:
            self.lbl_sum_refund.setText("ยังไม่ได้ระบุ (จำเป็นต้องกรอก)")
            self.lbl_sum_refund.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {COLOR_DANGER};")
            self.refund_summary_box.setObjectName("statusBannerDanger")
        self.refund_summary_box.style().unpolish(self.refund_summary_box)
        self.refund_summary_box.style().polish(self.refund_summary_box)

        missing = self.get_missing_required_fields(case_data)
        if not missing:
            self.lbl_summary_status_badge.setText("ข้อมูลครบถ้วน พร้อมสร้างเอกสาร")
            self.lbl_summary_status_badge.setObjectName("docTypeStatusBadge")
        else:
            self.lbl_summary_status_badge.setText(f"ยังกรอกไม่ครบ ({len(missing)} รายการ)")
            self.lbl_summary_status_badge.setObjectName("docTypeStatusBadgePending")
        self.lbl_summary_status_badge.style().unpolish(self.lbl_summary_status_badge)
        self.lbl_summary_status_badge.style().polish(self.lbl_summary_status_badge)

        summary_html = (
            f"<b>ข้อมูลคดี:</b> คดีหมายเลขดำที่ <b>{black}</b> &nbsp;|&nbsp; คดีหมายเลขแดงที่ <b>{red}</b><br/>"
            f"<b>ศาล:</b> {court_display} &nbsp;|&nbsp; <b>ความ:</b> {c_type}<br/>"
            f"<b>วันที่ในเอกสาร:</b> {doc_date_display}<br/>"
            f"<b>คู่ความ:</b> โจทก์: <b>{plaintiff}</b> &nbsp;|&nbsp; จำเลย: <b>{defendant}</b><br/>"
            f"<b>เรื่อง:</b> <b>{subj}</b><br/>"
            f"<b>สัญญาประนีประนอมยอมความ:</b> ฉบับลงวันที่ <b>{c_date}</b><br/>"
            f"<b>คืนค่าขึ้นศาลเป็นกรณีพิเศษ:</b> <span style='color: {COLOR_SUCCESS}; font-weight: bold;'>{refund} บาท</span><br/>"
            f"<b>องค์คณะผู้พิพากษา:</b> เจ้าของสำนวน: {j1_display} &nbsp;|&nbsp; องค์คณะ: {j2_display}"
        )
        self.lbl_comp_summary_text.setText(summary_html)
        self.summary_updated.emit()

    def get_compromise_data(self) -> Dict[str, str]:
        return {
            "case_subject": self.txt_compromise_subject.text().strip(),
            "compromise_date": self.txt_compromise_date.text().strip(),
            "refund_total": self.txt_refund_total.text().strip(),
        }

    def load_compromise_data(self, row: dict, mapping: dict, d: str = "", m: str = "", y: str = ""):
        """Reset and populate compromise fields cleanly when switching cases."""
        # Always reset refund total when switching to a new case row
        self.txt_refund_total.clear()

        if d and m and y:
            full_y = to_full_buddhist_year(y)
            parts = [p for p in [d, m, full_y] if p]
            self.set_compromise_date(" ".join(parts), emit_signal=False)
        else:
            self.set_compromise_date("", emit_signal=False)

        subj_col = mapping.get("case_subject") or mapping.get("เรื่อง")
        if not subj_col:
            for c in row.keys():
                if "เรื่อง" in c or "ข้อหา" in c:
                    subj_col = c
                    break
        v_subj = str(row.get(subj_col, "")).strip() if (subj_col and row.get(subj_col) is not None) else ""
        self.txt_compromise_subject.setText(v_subj)
