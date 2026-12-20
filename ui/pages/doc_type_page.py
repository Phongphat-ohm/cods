"""
Page 3: Document Type Selection Page
Allows user to choose document type (รายงานกระบวนพิจารณา ปกติ/ออนไลน์, คำพิพากษาตามยอม, หรือ รายงานเจ้าหน้าที่ แบบพิมพ์ ๒๓).
"""

import html
from typing import List, Dict, Any, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from services.icon_service import get_icon, get_pixmap
from ui.components.clickable_checkbox import ClickableOnlineCheckBox
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_CARD_SURFACE


class SelectableDocTypeCard(QFrame):
    """Interactive selectable card for document type selection."""
    chosen = Signal()
    card_clicked = Signal()

    def __init__(
        self,
        title: str,
        badge_text: str,
        icon_name: str,
        desc: str,
        features: List[str],
        btn_text: str,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("selectableDocCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        # Header
        header_lay = QHBoxLayout()
        header_lay.setSpacing(12)

        lbl_icon = QLabel()
        lbl_icon.setPixmap(get_pixmap(icon_name, color=COLOR_PRIMARY, size=28))
        lbl_icon.setFixedSize(36, 36)
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_lay.addWidget(lbl_icon, 0, Qt.AlignmentFlag.AlignTop)

        v_titles = QVBoxLayout()
        v_titles.setSpacing(4)
        lbl_badge = QLabel(badge_text)
        lbl_badge.setObjectName("docTypeBadge")
        lbl_badge.setFixedHeight(22)
        h_badge = QHBoxLayout()
        h_badge.addWidget(lbl_badge)
        h_badge.addStretch()
        v_titles.addLayout(h_badge)

        lbl_t = QLabel(title)
        lbl_t.setObjectName("cardTitle")
        lbl_t.setWordWrap(True)
        v_titles.addWidget(lbl_t)
        header_lay.addLayout(v_titles, 1)
        lay.addLayout(header_lay)

        # Description
        lbl_desc = QLabel(desc)
        lbl_desc.setObjectName("cardDesc")
        lbl_desc.setWordWrap(True)
        lay.addWidget(lbl_desc)

        # Features List
        v_feats = QVBoxLayout()
        v_feats.setSpacing(6)
        for feat in features:
            h_f = QHBoxLayout()
            h_f.setSpacing(8)
            f_icon = QLabel()
            f_icon.setPixmap(get_pixmap("check", color=COLOR_SUCCESS, size=14))
            f_lbl = QLabel(feat)
            f_lbl.setObjectName("helperText")
            f_lbl.setWordWrap(True)
            h_f.addWidget(f_icon, 0, Qt.AlignmentFlag.AlignTop)
            h_f.addWidget(f_lbl, 1)
            v_feats.addLayout(h_f)
        lay.addLayout(v_feats)
        lay.addStretch()

        self.chk_online = None

        # Action Button (style toggles between primaryButton when active and secondaryButton when inactive)
        self.btn_action = QPushButton(btn_text)
        self.btn_action.setObjectName("secondaryButton")
        self.btn_action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_action.setIcon(get_icon("arrow-right", color=COLOR_PRIMARY, size=15))
        self.btn_action.clicked.connect(self.chosen.emit)
        lay.addWidget(self.btn_action)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.card_clicked.emit()
        super().mousePressEvent(event)

    def add_online_checkbox(self, text: str = "พิจารณาออนไลน์ (ผ่านจอภาพ)") -> QCheckBox:
        chk = ClickableOnlineCheckBox(text)
        chk.setCursor(Qt.CursorShape.PointingHandCursor)
        self.layout().insertWidget(self.layout().count() - 1, chk)
        self.chk_online = chk
        return chk

    def set_active(self, is_active: bool):
        self.setProperty("active", is_active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.btn_action.setObjectName("primaryButton" if is_active else "secondaryButton")
        self.btn_action.setIcon(
            get_icon("arrow-right", color=COLOR_CARD_SURFACE if is_active else COLOR_PRIMARY, size=15)
        )
        self.btn_action.style().unpolish(self.btn_action)
        self.btn_action.style().polish(self.btn_action)


class DocTypePage(QWidget):
    """Step 3: Choose document type for the selected case."""

    back_requested = Signal()
    doc_type_selected = Signal(str, bool)  # (doc_type, is_online)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.selected_type: str = "report"
        self.is_online_report: bool = False
        self.init_ui()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll_area = QScrollArea(self)
        scroll_area.setObjectName("borderlessScrollArea")
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(36, 24, 36, 24)
        layout.setSpacing(16)

        # Header Bar
        header_layout = QHBoxLayout()
        title = QLabel("ขั้นตอนที่ 3: เลือกประเภทเอกสารที่ต้องการจัดทำ")
        title.setObjectName("stepPageTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()

        btn_back = QPushButton("กลับตารางเลือกคดี")
        btn_back.setObjectName("secondaryButton")
        btn_back.setIcon(get_icon("arrow-left", color=COLOR_PRIMARY, size=15))
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.setToolTip("ย้อนกลับไปยังตารางเลือกคดี")
        btn_back.clicked.connect(self.back_requested.emit)
        header_layout.addWidget(btn_back)
        layout.addLayout(header_layout)

        # Selected Case Info Banner
        self.info_banner = QFrame()
        self.info_banner.setObjectName("previewCalloutBox")
        banner_layout = QVBoxLayout(self.info_banner)
        banner_layout.setContentsMargins(18, 14, 18, 14)
        banner_layout.setSpacing(6)

        b_top = QHBoxLayout()
        b_top.setSpacing(8)
        icon_case = QLabel()
        icon_case.setPixmap(get_pixmap("folder", color=COLOR_PRIMARY, size=18))
        b_top.addWidget(icon_case)

        lbl_lead = QLabel("ข้อมูลคดีที่เลือก")
        lbl_lead.setObjectName("fieldLabel")
        b_top.addWidget(lbl_lead)
        b_top.addStretch()
        banner_layout.addLayout(b_top)

        self.lbl_case_summary = QLabel("ยังไม่ได้เลือกคดี")
        self.lbl_case_summary.setObjectName("cardDesc")
        self.lbl_case_summary.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_case_summary.setWordWrap(True)
        banner_layout.addWidget(self.lbl_case_summary)

        self.lbl_parties_summary = QLabel("")
        self.lbl_parties_summary.setObjectName("helperText")
        self.lbl_parties_summary.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_parties_summary.setWordWrap(True)
        banner_layout.addWidget(self.lbl_parties_summary)

        layout.addWidget(self.info_banner)

        # 3 Document Option Cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(18)

        self.card_report = SelectableDocTypeCard(
            title="รายงานกระบวนพิจารณา",
            badge_text="แบบพิมพ์ ๒๒",
            icon_name="file-text",
            desc="บันทึกรายละเอียดนัดพิจารณา รายชื่อผู้มาศาล องค์คณะ และกระบวนพิจารณา",
            features=[
                "จัดการรายชื่อผู้มาศาลและเรียงตามธรรมเนียมศาล",
                "รองรับแม่แบบย่อหน้าและตัวแปรอัตโนมัติ",
            ],
            btn_text="สร้างรายงานกระบวนฯ",
        )
        self.chk_online = self.card_report.add_online_checkbox("พิจารณาออนไลน์ (ผ่านจอภาพ)")
        self.chk_online.toggled.connect(self._on_online_toggled)
        self.card_report.card_clicked.connect(lambda: self.set_selected_type("report"))
        self.card_report.chosen.connect(lambda: self.select_doc_type("report"))
        cards_layout.addWidget(self.card_report, 1)

        self.card_comp = SelectableDocTypeCard(
            title="คำพิพากษาตามยอม",
            badge_text="แบบพิมพ์ ๓๐",
            icon_name="scale",
            desc="จัดทำคำพิพากษาตามสัญญาประนีประนอมยอมความ ข้อหาแห่งคดี และคืนค่าขึ้นศาล",
            features=[
                "ระบุข้อหา วันที่สัญญา และยอดคืนค่าขึ้นศาล",
                "แปลงตัวเลขไทย / อารบิกได้ทันที",
            ],
            btn_text="สร้างคำพิพากษาตามยอม",
        )
        self.card_comp.card_clicked.connect(lambda: self.set_selected_type("compromise"))
        self.card_comp.chosen.connect(lambda: self.select_doc_type("compromise"))
        cards_layout.addWidget(self.card_comp, 1)

        self.card_officer = SelectableDocTypeCard(
            title="รายงานเจ้าหน้าที่",
            badge_text="แบบพิมพ์ ๒๓",
            icon_name="clipboard-list",
            desc="จัดทำรายงานเจ้าหน้าที่ (ตกลงกันได้) พร้อมชื่อ-ตำแหน่งผู้รายงานและตัวเลือกช่องลายเซ็น",
            features=[
                "ดึงชื่อและตำแหน่งเจ้าหน้าที่เริ่มต้นอัตโนมัติ",
                "เปิดหรือปิดการแสดงช่องลายเซ็นด้านล่างได้",
            ],
            btn_text="สร้างรายงานเจ้าหน้าที่",
        )
        self.card_officer.card_clicked.connect(lambda: self.set_selected_type("officer_report"))
        self.card_officer.chosen.connect(lambda: self.select_doc_type("officer_report"))
        cards_layout.addWidget(self.card_officer, 1)

        layout.addLayout(cards_layout, 1)
        layout.addStretch()

        scroll_area.setWidget(content)
        root_layout.addWidget(scroll_area)

        self.set_selected_type("report")

    def _on_online_toggled(self, checked: bool):
        self.is_online_report = checked

    def set_case_info(self, case_data: Dict[str, Any], mapping: Dict[str, str]):
        if not case_data:
            self.lbl_case_summary.setText("ยังไม่ได้เลือกคดี")
            self.lbl_parties_summary.setText("")
            return

        black_col = mapping.get("case_black_no") or mapping.get("case_black", "")
        red_col = mapping.get("case_red_no") or mapping.get("case_red", "")
        plaintiff_col = mapping.get("plaintiff_name") or mapping.get("plaintiff", "")
        defendant_col = mapping.get("defendant_name") or mapping.get("defendant", "")
        case_type_col = mapping.get("case_type", "")
        hearing_col = mapping.get("hearing_purpose", "")

        black_no = str(case_data.get(black_col, "")).strip() if black_col else ""
        red_no = str(case_data.get(red_col, "")).strip() if red_col else ""
        plaintiff = str(case_data.get(plaintiff_col, "")).strip() if plaintiff_col else ""
        defendant = str(case_data.get(defendant_col, "")).strip() if defendant_col else ""
        case_type = str(case_data.get(case_type_col, "")).strip() if case_type_col else ""
        hearing = str(case_data.get(hearing_col, "")).strip() if hearing_col else ""

        if not black_no:
            for k, v in case_data.items():
                if "ดำ" in k and v:
                    black_no = str(v).strip()
                    break
        if not plaintiff:
            for k, v in case_data.items():
                if "โจทก์" in k and v:
                    plaintiff = str(v).strip()
                    break
        if not defendant:
            for k, v in case_data.items():
                if "จำเลย" in k and v:
                    defendant = str(v).strip()
                    break

        case_parts = []
        if black_no:
            case_parts.append(f"<b>คดีดำ:</b> {html.escape(black_no)}")
        if red_no:
            case_parts.append(f"<b>คดีแดง:</b> {html.escape(red_no)}")
        if case_type:
            case_parts.append(f"<b>ประเภทคดี:</b> {html.escape(case_type)}")
        if hearing:
            case_parts.append(f"<b>เหตุที่นัด:</b> {html.escape(hearing)}")

        self.lbl_case_summary.setText(" &nbsp;|&nbsp; ".join(case_parts) if case_parts else "คดีความที่เลือก")

        parties = []
        if plaintiff:
            parties.append(f"<b>โจทก์:</b> {html.escape(plaintiff)}")
        if defendant:
            parties.append(f"<b>จำเลย:</b> {html.escape(defendant)}")
        self.lbl_parties_summary.setText(" &nbsp;|&nbsp; ".join(parties))

    def set_selected_type(self, doc_type: str, is_online: Optional[bool] = None):
        self.selected_type = doc_type
        if is_online is not None and hasattr(self, "chk_online"):
            self.chk_online.blockSignals(True)
            self.chk_online.setChecked(is_online)
            self.chk_online.blockSignals(False)
            self.is_online_report = is_online

        self.card_report.set_active(doc_type == "report")
        self.card_comp.set_active(doc_type == "compromise")
        self.card_officer.set_active(doc_type == "officer_report")

    def cycle_doc_type(self, delta: int = 1) -> str:
        order = ["report", "compromise", "officer_report"]
        curr = self.selected_type if self.selected_type in order else "report"
        nxt = order[(order.index(curr) + delta) % len(order)]
        self.set_selected_type(nxt)
        return nxt

    def select_doc_type(self, doc_type: str):
        self.set_selected_type(doc_type)
        is_online = self.is_online_report if doc_type == "report" else False
        self.doc_type_selected.emit(doc_type, is_online)

    def get_tutorial_steps(self):
        from ui.components.tutorial_overlay import TutorialStep
        return [
            TutorialStep(
                target=self.card_report,
                title="รายงานกระบวนพิจารณา",
                description="สำหรับบันทึกกระบวนพิจารณาคดีทั่วไป พร้อมผู้มาศาลและองค์คณะ",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.chk_online,
                title="รายงานกระบวนพิจารณาออนไลน์",
                description="เลือกช่องนี้หากคดีดำเนินกระบวนพิจารณาผ่านจอภาพ",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.card_comp,
                title="คำพิพากษาตามยอม",
                description="สำหรับคดีที่มีสัญญาประนีประนอมยอมความและคำสั่งคืนค่าขึ้นศาล",
                preferred_position="bottom",
            ),
            TutorialStep(
                target=self.card_officer,
                title="รายงานเจ้าหน้าที่ (แบบพิมพ์ ๒๓)",
                description="ดึงชื่อและตำแหน่งเจ้าหน้าที่เริ่มต้นอัตโนมัติ และเลือกเปิด/ปิดช่องลายเซ็นได้",
                preferred_position="bottom",
            ),
        ]
