"""
Variable Definition Dialog Component
Interactive modal dialog to define and insert template variables
with input type selection and rich date format choices (zero emojis).
"""

import re
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QComboBox, QRadioButton, QButtonGroup, QFrame, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt
from services.icon_service import get_icon
from services.template_variable_service import DATE_FORMAT_STYLES
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_PRIMARY, COLOR_WARNING, COLOR_CARD_SURFACE


class VariableDefineDialog(BaseModalDialog):
    """Interactive modal dialog to define and insert typed template variables."""

    def __init__(self, initial_name: str = "", initial_type: str = "date", parent=None):
        super().__init__(parent)
        self.setWindowTitle("กำหนดตัวแปรและประเภทการกรอกข้อมูล - CODS")
        self.generated_tag: str = ""
        self.clamp_to_screen(540, 520, min_w=460, min_h=420)
        self.init_ui(initial_name, initial_type)

    def init_ui(self, initial_name: str, initial_type: str = "date"):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = self.build_header(
            "กำหนดตัวแปรและประเภทข้อมูล",
            "เลือกประเภทตัวแปรเพื่อให้ระบบแสดงช่องกรอกที่เหมาะสม เช่น ปฏิทิน พ.ศ., เวลา หรือรายการตัวเลือก",
            icon_name="tag",
        )
        root.addWidget(header)

        scroll = QScrollArea()
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        body_widget = QWidget()
        layout = QVBoxLayout(body_widget)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(12)

        # 1. Variable Name
        v_name = QVBoxLayout()
        v_name.setSpacing(4)
        lbl_n = QLabel("1. ชื่อตัวแปร *")
        lbl_n.setObjectName("fieldLabel")
        self.txt_var_name = QLineEdit()
        self.txt_var_name.setPlaceholderText("ตัวอย่าง: วันนัดชี้สองสถาน, ดอกเบี้ยร้อยละ, ผลการเจรจา")
        self.txt_var_name.setText(initial_name)
        self.txt_var_name.textChanged.connect(self._update_preview)
        self.txt_var_name.returnPressed.connect(self.confirm_insert)
        v_name.addWidget(lbl_n)
        v_name.addWidget(self.txt_var_name)

        self.lbl_sanitize_hint = QLabel("")
        self.lbl_sanitize_hint.setStyleSheet(f"font-size: 12px; color: {COLOR_WARNING};")
        self.lbl_sanitize_hint.setWordWrap(True)
        self.lbl_sanitize_hint.setVisible(False)
        v_name.addWidget(self.lbl_sanitize_hint)
        layout.addLayout(v_name)

        # 2. Input Type Selector (Lucide icons instead of raw emojis)
        lbl_t = QLabel("2. ประเภทการกรอกข้อมูล")
        lbl_t.setObjectName("fieldLabel")
        layout.addWidget(lbl_t)

        self.btn_group_type = QButtonGroup(self)
        type_grid = QVBoxLayout()
        type_grid.setSpacing(8)

        types = [
            ("date", "calendar", "วันที่ — ปฏิทิน พ.ศ., ปุ่มนัดด่วน และแปลงรูปแบบวันที่อัตโนมัติ"),
            ("time", "clock", "เวลา — เวลานัดพิจารณาทางการและแบบย่อ"),
            ("number", "scale", "ตัวเลข / จำนวนเงิน — ใส่เครื่องหมายจุลภาคและปุ่มเติมคำว่า บาท"),
            ("select", "clipboard-list", "รายการตัวเลือก — สร้างตัวเลือกให้ค้นหาและคลิกเลือกได้"),
            ("text", "edit", "ข้อความทั่วไป — ช่องพิมพ์ข้อความธรรมดา"),
        ]

        self.radio_types = {}
        for idx, (t_id, icon_name, t_label) in enumerate(types):
            rb = QRadioButton(t_label)
            rb.setIcon(get_icon(icon_name, color=COLOR_PRIMARY, size=15))
            rb.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_group_type.addButton(rb, idx)
            self.radio_types[t_id] = rb
            type_grid.addWidget(rb)

        target_rb = self.radio_types.get(initial_type, self.radio_types["date"])
        target_rb.setChecked(True)
        self.btn_group_type.buttonClicked.connect(self._on_type_changed)
        layout.addLayout(type_grid)

        # 3. Dynamic Sub-options frame
        self.opt_frame = QFrame()
        self.opt_frame.setObjectName("previewCalloutBox")
        self.opt_layout = QVBoxLayout(self.opt_frame)
        self.opt_layout.setContentsMargins(14, 12, 14, 12)
        self.opt_layout.setSpacing(8)

        # 3.1 Date format controls
        self.date_opt_widget = QWidget()
        date_lay = QVBoxLayout(self.date_opt_widget)
        date_lay.setContentsMargins(0, 0, 0, 0)
        date_lay.setSpacing(6)
        lbl_df = QLabel("รูปแบบวันที่ต้องการแสดงในเอกสาร:")
        lbl_df.setObjectName("fieldLabel")
        date_lay.addWidget(lbl_df)

        self.cmb_date_format = QComboBox()
        for s_id, s_meta in DATE_FORMAT_STYLES.items():
            self.cmb_date_format.addItem(f"{s_meta['label']} : {s_meta['example']}", s_id)
        self.cmb_date_format.currentIndexChanged.connect(self._update_preview)
        date_lay.addWidget(self.cmb_date_format)
        self.opt_layout.addWidget(self.date_opt_widget)

        # 3.2 Select options controls
        self.select_opt_widget = QWidget()
        select_lay = QVBoxLayout(self.select_opt_widget)
        select_lay.setContentsMargins(0, 0, 0, 0)
        select_lay.setSpacing(6)
        lbl_so = QLabel("รายการตัวเลือก (คั่นด้วยเครื่องหมายจุลภาค ','):")
        lbl_so.setObjectName("fieldLabel")
        select_lay.addWidget(lbl_so)

        self.txt_select_options = QLineEdit()
        self.txt_select_options.setPlaceholderText("ตัวอย่าง: เลื่อนนัด, นัดสืบพยาน, ไกล่เกลี่ยสำเร็จ")
        self.txt_select_options.setText("เลื่อนนัด, นัดสืบพยาน, ไกล่เกลี่ยสำเร็จ")
        self.txt_select_options.textChanged.connect(self._update_preview)
        self.txt_select_options.returnPressed.connect(self.confirm_insert)
        select_lay.addWidget(self.txt_select_options)
        self.opt_layout.addWidget(self.select_opt_widget)
        self.select_opt_widget.setVisible(False)

        layout.addWidget(self.opt_frame)

        # 4. Live Preview Box (with wordWrap)
        preview_box = QHBoxLayout()
        preview_box.setSpacing(8)
        lbl_prv_title = QLabel("รหัสตัวแปรที่จะแทรก:")
        lbl_prv_title.setObjectName("helperText")
        preview_box.addWidget(lbl_prv_title)

        self.lbl_preview_tag = QLabel("[วันนัด:วันที่:เต็ม]")
        self.lbl_preview_tag.setObjectName("paragraphBadge")
        self.lbl_preview_tag.setWordWrap(True)
        preview_box.addWidget(self.lbl_preview_tag, 1)
        layout.addLayout(preview_box)
        layout.addStretch()

        scroll.setWidget(body_widget)
        root.addWidget(scroll, 1)

        # Footer Bar
        footer, btn_bar = self.build_footer()
        btn_bar.addStretch()

        btn_cancel = QPushButton("ยกเลิก")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(btn_cancel)

        self.btn_insert = QPushButton("แทรกตัวแปรนี้")
        self.btn_insert.setObjectName("primaryButton")
        self.btn_insert.setIcon(get_icon("check", color=COLOR_CARD_SURFACE, size=14))
        self.btn_insert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_insert.clicked.connect(self.confirm_insert)
        btn_bar.addWidget(self.btn_insert)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_insert)

        self._on_type_changed()
        self._update_preview()

    def _on_type_changed(self):
        is_date = self.radio_types["date"].isChecked()
        is_select = self.radio_types["select"].isChecked()

        self.date_opt_widget.setVisible(is_date)
        self.select_opt_widget.setVisible(is_select)
        self.opt_frame.setVisible(is_date or is_select)
        self._update_preview()

    def _get_current_type_key(self) -> str:
        for t_id, rb in self.radio_types.items():
            if rb.isChecked():
                return t_id
        return "text"

    def _update_preview(self):
        raw_name = self.txt_var_name.text().strip()
        clean_name = re.sub(r"[^a-zA-Z0-9_\u0e00-\u0e7f]", "", raw_name)

        if raw_name and clean_name != raw_name:
            self.lbl_sanitize_hint.setText(f"หมายเหตุ: ชื่อตัวแปรไม่อนุญาตเว้นวรรคหรือสัญลักษณ์พิเศษ ระบบจะใช้ชื่อ '{clean_name}'")
            self.lbl_sanitize_hint.setVisible(True)
        else:
            self.lbl_sanitize_hint.setVisible(False)

        if not clean_name:
            clean_name = "ชื่อตัวแปร"

        t_key = self._get_current_type_key()
        if t_key == "date":
            fmt_id = self.cmb_date_format.currentData() or "full"
            tag = f"[{clean_name}:วันที่:{fmt_id}]"
        elif t_key == "time":
            tag = f"[{clean_name}:เวลา]"
        elif t_key == "number":
            tag = f"[{clean_name}:ตัวเลข]"
        elif t_key == "select":
            opts = self.txt_select_options.text().strip()
            clean_opts = re.sub(r"\s*,\s*", ",", opts) if opts else "ตัวเลือก1,ตัวเลือก2"
            tag = f"[{clean_name}:เลือก:{clean_opts}]"
        else:
            tag = f"[{clean_name}]"

        self.lbl_preview_tag.setText(tag)
        self.generated_tag = tag

    def confirm_insert(self):
        raw_name = self.txt_var_name.text().strip()
        clean_name = re.sub(r"[^a-zA-Z0-9_\u0e00-\u0e7f]", "", raw_name)
        if not clean_name:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อตัวแปร (ภาษาไทย อังกฤษ หรือตัวเลข)")
            self.txt_var_name.setFocus()
            return

        self._update_preview()
        self.accept()
