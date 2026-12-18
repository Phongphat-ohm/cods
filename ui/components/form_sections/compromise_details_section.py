"""
Compromise Agreement Details Section Component.
Encapsulates compromise case subjects, settlement agreement dates, court fee refunds,
Thai currency formatting, and real-time case settlement summary generation.
"""

import re
from datetime import datetime
from typing import Dict, Any, Tuple, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox, QSizePolicy
)
from PySide6.QtCore import Qt, Signal

from services.excel_service import to_full_buddhist_year, THAI_MONTHS
from services.template_variable_service import parse_thai_date_components
from services.icon_service import get_icon, get_pixmap
from services import storage_service
from ui.components.autocomplete_input import JudicialAutocompleteInput
from ui.components.variable_inputs.date_picker import open_thai_calendar_popup

COMMON_COMPROMISE_SUBJECTS = [
    "กู้ยืม", "ผิดสัญญา", "ละเมิด", "บัตรเครดิต", "สินเชื่อบุคคล",
    "ซื้อขาย", "จ้างทำของ", "เช่าซื้อ", "ค้ำประกัน", "จำนอง", "มรดก"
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

        badge_req = QLabel("* จำเป็นต้องกรอกทุกช่อง")
        badge_req.setStyleSheet("font-size: 13px; font-weight: 600; color: #dc2626; background: #fee2e2; border-radius: 6px; padding: 4px 10px;")
        h_comp_title.addWidget(badge_req)
        group_comp_lay.addLayout(h_comp_title)

        # Field 1: Subject (case_subject)
        v_subj = QVBoxLayout()
        v_subj.setSpacing(5)
        h_subj_lbl = QHBoxLayout()
        lbl_subj = QLabel("เรื่อง (ข้อหา / ข้อพิพาทแห่งคดี)")
        lbl_subj.setObjectName("fieldLabel")
        lbl_req1 = QLabel("* (จำเป็นต้องกรอก)")
        lbl_req1.setStyleSheet("color: #dc2626; font-size: 12px; font-weight: 600;")
        h_subj_lbl.addWidget(lbl_subj)
        h_subj_lbl.addWidget(lbl_req1)
        h_subj_lbl.addStretch()
        v_subj.addLayout(h_subj_lbl)

        self.txt_compromise_subject = JudicialAutocompleteInput(
            items=COMMON_COMPROMISE_SUBJECTS,
            placeholder="พิมพ์หรือเลือกข้อหาแห่งคดี เช่น กู้ยืม, บัตรเครดิต, ซื้อขาย, เช่าซื้อ..."
        )
        v_subj.addWidget(self.txt_compromise_subject)
        group_comp_lay.addLayout(v_subj)

        # Field 2: Compromise Agreement Date
        v_date = QVBoxLayout()
        v_date.setSpacing(5)
        h_date_lbl = QHBoxLayout()
        lbl_c_date = QLabel("สัญญาประนีประนอมยอมความ ฉบับลงวันที่")
        lbl_c_date.setObjectName("fieldLabel")
        lbl_req2 = QLabel("* (จำเป็นต้องกรอก)")
        lbl_req2.setStyleSheet("color: #dc2626; font-size: 12px; font-weight: 600;")
        h_date_lbl.addWidget(lbl_c_date)
        h_date_lbl.addWidget(lbl_req2)
        h_date_lbl.addStretch()

        self.btn_pick_comp_calendar = QPushButton("เลือกจากปฏิทิน")
        self.btn_pick_comp_calendar.setObjectName("secondaryButtonSmall")
        self.btn_pick_comp_calendar.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_pick_comp_calendar.setIcon(get_icon("calendar", color="#4c1d95", size=13))
        self.btn_pick_comp_calendar.setStyleSheet(
            "QPushButton { background-color: #f8fafc; color: #334155; border: 1px solid #cbd5e1; border-radius: 5px; padding: 4px 10px; font-size: 13px; font-weight: 500; } "
            "QPushButton:hover { background-color: #f1f5f9; }"
        )
        self.btn_pick_comp_calendar.setToolTip("เปิดปฏิทิน พ.ศ. เพื่อเลือกวันที่")
        self.btn_pick_comp_calendar.clicked.connect(self.open_compromise_date_calendar)
        h_date_lbl.addWidget(self.btn_pick_comp_calendar)

        self.btn_fill_excel_date = QPushButton("ใช้วันนัดจากข้อมูลคดี")
        self.btn_fill_excel_date.setObjectName("secondaryButtonSmall")
        self.btn_fill_excel_date.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_excel_date.setIcon(get_icon("calendar", color="#4c1d95", size=13))
        self.btn_fill_excel_date.setStyleSheet(
            "QPushButton { background-color: #f3e8ff; color: #4c1d95; border: 1px solid #d8b4fe; border-radius: 5px; padding: 4px 10px; font-size: 13px; font-weight: 500; } "
            "QPushButton:hover { background-color: #e9d5ff; }"
        )
        h_date_lbl.addWidget(self.btn_fill_excel_date)

        self.btn_fill_today_date = QPushButton("ใช้วันนี้")
        self.btn_fill_today_date.setObjectName("secondaryButtonSmall")
        self.btn_fill_today_date.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_fill_today_date.setIcon(get_icon("clock", color="#4c1d95", size=13))
        self.btn_fill_today_date.setStyleSheet(
            "QPushButton { background-color: #f8fafc; color: #334155; border: 1px solid #cbd5e1; border-radius: 5px; padding: 4px 10px; font-size: 13px; font-weight: 500; } "
            "QPushButton:hover { background-color: #f1f5f9; }"
        )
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
        lbl_refund = QLabel("คืนค่าขึ้นศาลเป็นกรณีพิเศษ (บาท)")
        lbl_refund.setObjectName("fieldLabel")
        lbl_req3 = QLabel("* (จำเป็นต้องกรอก)")
        lbl_req3.setStyleSheet("color: #dc2626; font-size: 12px; font-weight: 600;")
        h_refund_lbl.addWidget(lbl_refund)
        h_refund_lbl.addWidget(lbl_req3)
        h_refund_lbl.addStretch()

        self.btn_convert_thai_num = QPushButton("แปลงเป็นเลขไทย / อารบิก")
        self.btn_convert_thai_num.setObjectName("secondaryButtonSmall")
        self.btn_convert_thai_num.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_convert_thai_num.setIcon(get_icon("hash", color="#4c1d95", size=13))
        self.btn_convert_thai_num.setStyleSheet(
            "QPushButton { background-color: #f3e8ff; color: #4c1d95; border: 1px solid #d8b4fe; border-radius: 5px; padding: 4px 10px; font-size: 13px; font-weight: 500; } "
            "QPushButton:hover { background-color: #e9d5ff; }"
        )
        self.btn_convert_thai_num.clicked.connect(self.convert_refund_to_thai_digits)
        h_refund_lbl.addWidget(self.btn_convert_thai_num)
        v_refund.addLayout(h_refund_lbl)

        self.txt_refund_total = QLineEdit()
        self.txt_refund_total.setPlaceholderText("ระบุจำนวนเงินที่สั่งคืน เช่น 2,500 หรือ ๒,๕๐๐ (ระบบใส่ลูกน้ำให้อัตโนมัติ)")
        self.txt_refund_total.textEdited.connect(self.handle_refund_total_edited)
        v_refund.addWidget(self.txt_refund_total)
        group_comp_lay.addLayout(v_refund)

        main_layout.addWidget(group_comp)

        # Summary Frame (created here, but placed in Section 3 summary page)
        self.summary_card = QFrame()
        self.summary_card.setObjectName("innerGroupFrame")
        self.summary_card.setStyleSheet(
            "QFrame#innerGroupFrame { background-color: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 12px; }"
        )
        sum_layout = QVBoxLayout(self.summary_card)
        sum_layout.setContentsMargins(24, 22, 24, 22)
        sum_layout.setSpacing(18)

        # --- Header Row ---
        h_sum_header = QHBoxLayout()
        h_sum_header.setSpacing(12)

        icon_box = QLabel()
        icon_box.setFixedSize(40, 40)
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_box.setPixmap(get_pixmap("scale", color="#4c1d95", size=20))
        icon_box.setStyleSheet(
            "background-color: #f5f3ff; border: 1px solid #ddd6fe; border-radius: 10px;"
        )
        h_sum_header.addWidget(icon_box)

        v_sum_title = QVBoxLayout()
        v_sum_title.setSpacing(2)
        lbl_sum_head = QLabel("สรุปข้อมูลคำพิพากษาตามยอม")
        lbl_sum_head.setStyleSheet("font-size: 17px; font-weight: 700; color: #0f172a;")
        v_sum_title.addWidget(lbl_sum_head)

        lbl_sum_sub = QLabel("ตรวจสอบความถูกต้องของข้อมูลทั้งหมดก่อนสั่งสร้างไฟล์เอกสาร Word (.docx)")
        lbl_sum_sub.setStyleSheet("font-size: 13px; color: #64748b;")
        v_sum_title.addWidget(lbl_sum_sub)
        h_sum_header.addLayout(v_sum_title, 1)

        self.lbl_summary_status_badge = QLabel("ข้อมูลครบถ้วน")
        self.lbl_summary_status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_summary_status_badge.setStyleSheet(
            "font-size: 13px; font-weight: 600; color: #15803d; background-color: #dcfce7; "
            "border: 1px solid #bbf7d0; border-radius: 14px; padding: 5px 14px;"
        )
        h_sum_header.addWidget(self.lbl_summary_status_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        sum_layout.addLayout(h_sum_header)

        # --- Hero Case Strip (Black No, Red No, Court, Case Type) ---
        hero_strip = QFrame()
        hero_strip.setStyleSheet(
            "QFrame { background-color: #f5f3ff; border: 1px solid #ddd6fe; border-radius: 10px; }"
        )
        hero_lay = QHBoxLayout(hero_strip)
        hero_lay.setContentsMargins(18, 14, 18, 14)
        hero_lay.setSpacing(16)

        def _make_hero_col(caption: str, value_style: str) -> Tuple[QVBoxLayout, QLabel]:
            col = QVBoxLayout()
            col.setSpacing(3)
            lbl_cap = QLabel(caption)
            lbl_cap.setStyleSheet("font-size: 12px; font-weight: 500; color: #64748b; background: transparent; border: none;")
            lbl_val = QLabel("-")
            lbl_val.setStyleSheet(f"{value_style} background: transparent; border: none;")
            lbl_val.setWordWrap(True)
            col.addWidget(lbl_cap)
            col.addWidget(lbl_val)
            return col, lbl_val

        def _make_v_divider() -> QFrame:
            div = QFrame()
            div.setFixedWidth(1)
            div.setStyleSheet("background-color: #ddd6fe; border: none;")
            return div

        col_black, self.lbl_sum_black = _make_hero_col(
            "คดีหมายเลขดำที่", "font-size: 16px; font-weight: 700; color: #4c1d95;"
        )
        col_red, self.lbl_sum_red = _make_hero_col(
            "คดีหมายเลขแดงที่", "font-size: 16px; font-weight: 700; color: #b91c1c;"
        )
        col_court, self.lbl_sum_court = _make_hero_col(
            "ศาล", "font-size: 14.5px; font-weight: 600; color: #0f172a;"
        )
        col_type, self.lbl_sum_case_type = _make_hero_col(
            "ประเภทคดี (ความ)", "font-size: 14.5px; font-weight: 600; color: #0f172a;"
        )

        hero_lay.addLayout(col_black, 1)
        hero_lay.addWidget(_make_v_divider())
        hero_lay.addLayout(col_red, 1)
        hero_lay.addWidget(_make_v_divider())
        hero_lay.addLayout(col_court, 2)
        hero_lay.addWidget(_make_v_divider())
        hero_lay.addLayout(col_type, 1)
        sum_layout.addWidget(hero_strip)

        # --- 2-Column Structured Info Grid ---
        h_cards = QHBoxLayout()
        h_cards.setSpacing(16)

        # Left Card: Parties, Document Date & Bench
        left_card = QFrame()
        left_card.setStyleSheet(
            "QFrame { background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; }"
        )
        left_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        left_lay = QVBoxLayout(left_card)
        left_lay.setContentsMargins(18, 16, 18, 16)
        left_lay.setSpacing(12)

        h_left_head = QHBoxLayout()
        h_left_head.setSpacing(8)
        ic_left = QLabel()
        ic_left.setPixmap(get_pixmap("users", color="#4c1d95", size=16))
        ic_left.setStyleSheet("background: transparent; border: none;")
        lbl_left_head = QLabel("ข้อมูลคู่ความและองค์คณะ")
        lbl_left_head.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #1e293b; background: transparent; border: none;")
        h_left_head.addWidget(ic_left)
        h_left_head.addWidget(lbl_left_head)
        h_left_head.addStretch()
        left_lay.addLayout(h_left_head)

        grid_parties = QGridLayout()
        grid_parties.setHorizontalSpacing(14)
        grid_parties.setVerticalSpacing(10)
        grid_parties.setColumnStretch(1, 1)

        def _add_kv_row(grid: QGridLayout, row_idx: int, label_txt: str, bold_val: bool = False) -> QLabel:
            lbl_k = QLabel(label_txt)
            lbl_k.setStyleSheet("font-size: 13px; font-weight: 500; color: #64748b; background: transparent; border: none;")
            lbl_k.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            lbl_v = QLabel("-")
            weight = "600" if bold_val else "500"
            lbl_v.setStyleSheet(f"font-size: 13.5px; font-weight: {weight}; color: #0f172a; background: transparent; border: none;")
            lbl_v.setWordWrap(True)
            lbl_v.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            grid.addWidget(lbl_k, row_idx, 0)
            grid.addWidget(lbl_v, row_idx, 1)
            return lbl_v

        self.lbl_sum_doc_date = _add_kv_row(grid_parties, 0, "วันที่ในเอกสาร")
        self.lbl_sum_plaintiff = _add_kv_row(grid_parties, 1, "โจทก์ / ผู้ร้อง", bold_val=True)
        self.lbl_sum_defendant = _add_kv_row(grid_parties, 2, "จำเลย / ผู้คัดค้าน", bold_val=True)
        left_lay.addLayout(grid_parties)

        h_div_left = QFrame()
        h_div_left.setFixedHeight(1)
        h_div_left.setStyleSheet("background-color: #e2e8f0; border: none;")
        left_lay.addWidget(h_div_left)

        grid_bench = QGridLayout()
        grid_bench.setHorizontalSpacing(14)
        grid_bench.setVerticalSpacing(8)
        grid_bench.setColumnStretch(1, 1)
        self.lbl_sum_judge1 = _add_kv_row(grid_bench, 0, "เจ้าของสำนวน", bold_val=True)
        self.lbl_sum_judge2 = _add_kv_row(grid_bench, 1, "องค์คณะ")
        left_lay.addLayout(grid_bench)
        left_lay.addStretch()

        # Right Card: Compromise Settlement Details & Refund
        right_card = QFrame()
        right_card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1.5px solid #ddd6fe; border-radius: 10px; }"
        )
        right_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        right_lay = QVBoxLayout(right_card)
        right_lay.setContentsMargins(18, 16, 18, 16)
        right_lay.setSpacing(14)

        h_right_head = QHBoxLayout()
        h_right_head.setSpacing(8)
        ic_right = QLabel()
        ic_right.setPixmap(get_pixmap("file-text", color="#4c1d95", size=16))
        ic_right.setStyleSheet("background: transparent; border: none;")
        lbl_right_head = QLabel("รายละเอียดสัญญาประนีประนอมยอมความ")
        lbl_right_head.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #4c1d95; background: transparent; border: none;")
        h_right_head.addWidget(ic_right)
        h_right_head.addWidget(lbl_right_head)
        h_right_head.addStretch()
        right_lay.addLayout(h_right_head)

        # Subject block
        v_sum_subj = QVBoxLayout()
        v_sum_subj.setSpacing(3)
        lbl_k_subj = QLabel("เรื่อง (ข้อหา / ข้อพิพาทแห่งคดี)")
        lbl_k_subj.setStyleSheet("font-size: 12.5px; font-weight: 500; color: #64748b; background: transparent; border: none;")
        self.lbl_sum_subject = QLabel("(ยังไม่ระบุ)")
        self.lbl_sum_subject.setStyleSheet("font-size: 15px; font-weight: 700; color: #1e3a8a; background: transparent; border: none;")
        self.lbl_sum_subject.setWordWrap(True)
        v_sum_subj.addWidget(lbl_k_subj)
        v_sum_subj.addWidget(self.lbl_sum_subject)
        right_lay.addLayout(v_sum_subj)

        # Compromise Date block
        v_sum_cdate = QVBoxLayout()
        v_sum_cdate.setSpacing(3)
        lbl_k_cdate = QLabel("สัญญาประนีประนอมยอมความ ฉบับลงวันที่")
        lbl_k_cdate.setStyleSheet("font-size: 12.5px; font-weight: 500; color: #64748b; background: transparent; border: none;")
        self.lbl_sum_comp_date = QLabel("(ยังไม่ระบุ)")
        self.lbl_sum_comp_date.setStyleSheet("font-size: 15px; font-weight: 600; color: #0f172a; background: transparent; border: none;")
        self.lbl_sum_comp_date.setWordWrap(True)
        v_sum_cdate.addWidget(lbl_k_cdate)
        v_sum_cdate.addWidget(self.lbl_sum_comp_date)
        right_lay.addLayout(v_sum_cdate)

        right_lay.addStretch()

        # Highlighted Refund Box
        self.refund_summary_box = QFrame()
        self.refund_summary_box.setStyleSheet(
            "QFrame { background-color: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; }"
        )
        ref_lay = QVBoxLayout(self.refund_summary_box)
        ref_lay.setContentsMargins(14, 12, 14, 12)
        ref_lay.setSpacing(2)

        lbl_k_ref = QLabel("คืนค่าขึ้นศาลเป็นกรณีพิเศษ")
        lbl_k_ref.setStyleSheet("font-size: 12.5px; font-weight: 600; color: #166534; background: transparent; border: none;")
        self.lbl_sum_refund = QLabel("(ยังไม่ระบุ)")
        self.lbl_sum_refund.setStyleSheet("font-size: 19px; font-weight: 700; color: #15803d; background: transparent; border: none;")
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
            QMessageBox.information(self, "แจ้งเตือน", "ไม่พบข้อมูลวันที่ในฟอร์ม กรุณาระบุในแท็บ 'ข้อมูลคดี & องค์คณะ'")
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
        """Format number string with Thai comma thousands separators, supporting both Arabic and Thai numerals."""
        if not text:
            return ""
        has_dot = '.' in text
        parts = text.split('.', 1)
        int_part = parts[0]
        dec_part = parts[1] if has_dot else ""

        clean_int = re.sub(r'[^0-9\u0e50-\u0e59]', '', int_part)
        if not clean_int:
            if has_dot:
                clean_dec = re.sub(r'[^0-9\u0e50-\u0e59]', '', dec_part)[:2]
                return f".{clean_dec}"
            return ""

        reversed_digits = clean_int[::-1]
        chunks = [reversed_digits[i:i+3] for i in range(0, len(reversed_digits), 3)]
        formatted_int = ','.join(chunks)[::-1]

        if has_dot:
            clean_dec = re.sub(r'[^0-9\u0e50-\u0e59]', '', dec_part)[:2]
            return f"{formatted_int}.{clean_dec}"
        return formatted_int

    def handle_refund_total_edited(self, raw_text: str):
        """Auto-formats currency with commas as the user types, preserving cursor position."""
        cursor_pos = self.txt_refund_total.cursorPosition()
        chars_before = raw_text[:cursor_pos]
        significant_before = len(re.findall(r'[0-9\u0e50-\u0e59.]', chars_before))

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
                    if ch in '0123456789๐๑๒๓๔๕๖๗๘๙.':
                        count += 1
                    if count == significant_before:
                        new_cursor = idx + 1
                        break
            self.txt_refund_total.setCursorPosition(new_cursor)

    def convert_refund_to_thai_digits(self):
        val = self.txt_refund_total.text().strip()
        if not val:
            return
        arabic_to_thai = str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")
        thai_to_arabic = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

        has_arabic = any(c in "0123456789" for c in val)
        if has_arabic:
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
            missing.append("เรื่อง (ข้อหาแห่งคดี)")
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
        d = case_data.get("day", "") or "-"
        m = case_data.get("month", "") or "-"
        y = case_data.get("year", "") or "-"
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
        j2_display = j2 or "(ไม่มีองค์คณะคนที่ ๒)"

        # Populate structured hero strip & cards
        self.lbl_sum_black.setText(black)
        self.lbl_sum_red.setText(red)
        self.lbl_sum_court.setText(court_display)
        self.lbl_sum_case_type.setText(c_type)

        self.lbl_sum_doc_date.setText(f"วันที่ {d} เดือน {m} พ.ศ. {y}")
        self.lbl_sum_plaintiff.setText(plaintiff)
        self.lbl_sum_defendant.setText(defendant)
        self.lbl_sum_judge1.setText(j1_display)
        self.lbl_sum_judge2.setText(j2_display)
        self.lbl_sum_judge2.setStyleSheet(
            "font-size: 13.5px; font-weight: 500; color: #0f172a; background: transparent; border: none;"
            if j2 else
            "font-size: 13.5px; font-weight: 400; color: #94a3b8; background: transparent; border: none;"
        )

        if raw_subj:
            self.lbl_sum_subject.setText(raw_subj)
            self.lbl_sum_subject.setStyleSheet("font-size: 15px; font-weight: 700; color: #1e3a8a; background: transparent; border: none;")
        else:
            self.lbl_sum_subject.setText("ยังไม่ได้ระบุ (จำเป็นต้องกรอก)")
            self.lbl_sum_subject.setStyleSheet("font-size: 14px; font-weight: 600; color: #b91c1c; background: transparent; border: none;")

        if raw_c_date:
            self.lbl_sum_comp_date.setText(raw_c_date)
            self.lbl_sum_comp_date.setStyleSheet("font-size: 15px; font-weight: 600; color: #0f172a; background: transparent; border: none;")
        else:
            self.lbl_sum_comp_date.setText("ยังไม่ได้ระบุ (จำเป็นต้องกรอก)")
            self.lbl_sum_comp_date.setStyleSheet("font-size: 14px; font-weight: 600; color: #b91c1c; background: transparent; border: none;")

        if raw_refund:
            self.lbl_sum_refund.setText(f"{raw_refund} บาท")
            self.lbl_sum_refund.setStyleSheet("font-size: 19px; font-weight: 700; color: #15803d; background: transparent; border: none;")
            self.refund_summary_box.setStyleSheet(
                "QFrame { background-color: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; }"
            )
        else:
            self.lbl_sum_refund.setText("ยังไม่ได้ระบุ (จำเป็นต้องกรอก)")
            self.lbl_sum_refund.setStyleSheet("font-size: 14px; font-weight: 600; color: #b91c1c; background: transparent; border: none;")
            self.refund_summary_box.setStyleSheet(
                "QFrame { background-color: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; }"
            )

        missing = self.get_missing_required_fields(case_data)
        if not missing:
            self.lbl_summary_status_badge.setText("ข้อมูลครบถ้วน พร้อมสร้างเอกสาร")
            self.lbl_summary_status_badge.setStyleSheet(
                "font-size: 13px; font-weight: 600; color: #15803d; background-color: #dcfce7; "
                "border: 1px solid #bbf7d0; border-radius: 14px; padding: 5px 14px;"
            )
        else:
            self.lbl_summary_status_badge.setText(f"ยังกรอกข้อมูลไม่ครบ ({len(missing)} รายการ)")
            self.lbl_summary_status_badge.setStyleSheet(
                "font-size: 13px; font-weight: 600; color: #92400e; background-color: #fef3c7; "
                "border: 1px solid #fde68a; border-radius: 14px; padding: 5px 14px;"
            )

        summary_html = f"""
        <b>ข้อมูลคดี:</b> คดีหมายเลขดำที่ <b>{black}</b> &nbsp;|&nbsp; คดีหมายเลขแดงที่ <b>{red}</b><br/>
        <b>ศาล:</b> {court_display} &nbsp;|&nbsp; <b>ความ:</b> {c_type}<br/>
        <b>วันที่ในเอกสาร:</b> วันที่ {d} เดือน {m} พุทธศักราช {y}<br/>
        <b>คู่ความ:</b> โจทก์: <b>{plaintiff}</b> &nbsp;|&nbsp; จำเลย: <b>{defendant}</b><br/>
        <b>เรื่อง (ข้อหาแห่งคดี):</b> <span style='color: #1e3a8a; font-weight: bold;'>{subj}</span><br/>
        <b>สัญญาประนีประนอมยอมความ:</b> ฉบับลงวันที่ <b>{c_date}</b><br/>
        <b>คืนค่าขึ้นศาลเป็นกรณีพิเศษ:</b> <span style='color: #16a34a; font-weight: bold;'>{refund} บาท</span><br/>
        <b>องค์คณะผู้พิพากษา:</b> เจ้าของสำนวน: {j1_display} &nbsp;|&nbsp; องค์คณะ: {j2_display}
        """
        self.lbl_comp_summary_text.setText(summary_html)
        self.summary_updated.emit()

    def get_compromise_data(self) -> Dict[str, str]:
        return {
            "case_subject": self.txt_compromise_subject.text().strip(),
            "compromise_date": self.txt_compromise_date.text().strip(),
            "refund_total": self.txt_refund_total.text().strip()
        }

    def load_compromise_data(self, row: dict, mapping: dict, d: str = "", m: str = "", y: str = ""):
        """Populate compromise subject and auto-suggest date from case information."""
        # Auto-suggest formatted compromise date if empty (e.g. 17 กันยายน 2569)
        if not self.txt_compromise_date.text().strip():
            if d and m and y:
                full_y = to_full_buddhist_year(y) if y else ""
                parts = [p for p in [d, m, full_y] if p]
                self.txt_compromise_date.setText(" ".join(parts))

        # Check if row has subject/matter column
        subj_col = mapping.get('case_subject') or mapping.get('เรื่อง')
        if not subj_col:
            for c in row.keys():
                if 'เรื่อง' in c or 'ข้อหา' in c:
                    subj_col = c
                    break
        if subj_col:
            v_subj = str(row.get(subj_col, '')).strip() if row.get(subj_col) is not None else ""
            if v_subj:
                self.txt_compromise_subject.setText(v_subj)
