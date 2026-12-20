"""
Template Recovery and Diagnostics Dialog Component
Inspects Word (.docx) templates for missing variables, loop blocks, and syntax errors,
and safely restores pristine default templates bundled with CODS.
"""

import os
from typing import Optional, Tuple, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QComboBox, QTextBrowser, QMessageBox
)
from PySide6.QtCore import Qt

from services import storage_service
from services.icon_service import get_icon, get_pixmap
from services.template_recovery_service import (
    TEMPLATE_DEFINITIONS,
    validate_word_template,
    restore_word_template,
    restore_all_word_templates,
)
from ui.dialogs.base_dialog import BaseModalDialog, confirm_destructive
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_SURFACE_TINT,
    COLOR_LIGHT_BORDER,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_WARNING_DARK,
    COLOR_WARNING_TEXT,
    COLOR_WARNING_BG,
    COLOR_WARNING_SUBTLE,
    COLOR_WARNING_BORDER,
    COLOR_DANGER,
    COLOR_DANGER_HOVER,
    COLOR_DANGER_DARK,
    COLOR_DANGER_BG,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_SUBTLE,
    COLOR_SLATE_MUTED,
    COLOR_BORDER_SUBTLE,
    COLOR_CARD_SURFACE,
    FONT_FAMILY_CSS,
)


class TemplateRecoveryDialog(BaseModalDialog):
    """Dialog to inspect, diagnose, and restore judicial Word document templates."""

    def __init__(self, parent: Optional[QWidget] = None, initial_tpl_key: Optional[str] = None):
        super().__init__(parent)
        self.setWindowTitle("ตรวจสอบและกู้คืนแม่แบบเอกสาร Word - CODS")
        self.initial_tpl_key = initial_tpl_key or "report"
        self.clamp_to_screen(760, 620, min_w=600, min_h=460)
        self.init_ui()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        header = self.build_header(
            "ตรวจสอบและกู้คืนแม่แบบเอกสาร Word (.docx)",
            "ตรวจสอบโครงสร้างตัวแปรและกู้คืนไฟล์แม่แบบต้นฉบับของระบบ (สำรองไฟล์เดิมให้อัตโนมัติ)",
            icon_name="file-text",
        )
        root_layout.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(22, 16, 22, 16)
        body.setSpacing(12)

        # Template Selection Row
        sel_box = QFrame()
        sel_box.setObjectName("previewCalloutBox")
        sel_layout = QHBoxLayout(sel_box)
        sel_layout.setContentsMargins(14, 10, 14, 10)
        sel_layout.setSpacing(10)

        lbl_pick = QLabel("แม่แบบ:")
        lbl_pick.setObjectName("fieldLabel")
        sel_layout.addWidget(lbl_pick)

        self.cb_templates = QComboBox()
        for k, v in TEMPLATE_DEFINITIONS.items():
            self.cb_templates.addItem(f"{v['display_name']} ({v['filename']})", k)

        idx = 0
        for i, k in enumerate(TEMPLATE_DEFINITIONS.keys()):
            if k == self.initial_tpl_key:
                idx = i
                break
        self.cb_templates.setCurrentIndex(idx)
        self.cb_templates.currentIndexChanged.connect(self.run_validation)
        sel_layout.addWidget(self.cb_templates, 1)

        btn_refresh = QPushButton("ตรวจสอบอีกครั้ง")
        btn_refresh.setObjectName("secondaryButtonSmall")
        btn_refresh.setIcon(get_icon("search", color=COLOR_PRIMARY, size=14))
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.clicked.connect(self.run_validation)
        sel_layout.addWidget(btn_refresh)

        btn_open_folder = QPushButton("เปิดโฟลเดอร์แม่แบบ")
        btn_open_folder.setObjectName("secondaryButtonSmall")
        btn_open_folder.setIcon(get_icon("folder-open", color=COLOR_TEXT_SUBTLE, size=14))
        btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open_folder.clicked.connect(self.open_template_folder)
        sel_layout.addWidget(btn_open_folder)

        body.addWidget(sel_box)

        # Status Summary Card
        self.status_card = QFrame()
        self.status_card.setObjectName("statusBannerInfo")
        status_card_layout = QHBoxLayout(self.status_card)
        status_card_layout.setContentsMargins(14, 10, 14, 10)
        status_card_layout.setSpacing(12)

        self.lbl_status_icon = QLabel()
        status_card_layout.addWidget(self.lbl_status_icon)

        v_st = QVBoxLayout()
        v_st.setSpacing(2)
        self.lbl_status_title = QLabel()
        self.lbl_status_title.setObjectName("cardSubTitle")
        self.lbl_status_desc = QLabel()
        self.lbl_status_desc.setObjectName("helperText")
        self.lbl_status_desc.setWordWrap(True)
        v_st.addWidget(self.lbl_status_title)
        v_st.addWidget(self.lbl_status_desc)
        status_card_layout.addLayout(v_st, 1)
        body.addWidget(self.status_card)

        # Detailed Diagnostic Browser
        lbl_detail_head = QLabel("ผลการวิเคราะห์ตัวแปรและโครงสร้างเอกสาร")
        lbl_detail_head.setObjectName("fieldLabel")
        body.addWidget(lbl_detail_head)

        self.txt_details = QTextBrowser()
        self.txt_details.setOpenExternalLinks(False)
        body.addWidget(self.txt_details, 1)

        root_layout.addLayout(body, 1)

        # Standardized Footer Bar
        footer, bottom_bar = self.build_footer()

        total_tpls = len(TEMPLATE_DEFINITIONS)
        self.btn_restore_all = QPushButton(f"กู้คืนแม่แบบทั้งหมด ({total_tpls} ไฟล์)")
        self.btn_restore_all.setObjectName("secondaryButton")
        self.btn_restore_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_restore_all.clicked.connect(self.handle_restore_all)
        bottom_bar.addWidget(self.btn_restore_all)

        bottom_bar.addStretch()

        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.reject)
        bottom_bar.addWidget(btn_close)

        self.btn_restore_current = QPushButton("กู้คืนแม่แบบนี้")
        self.btn_restore_current.setObjectName("primaryButton")
        self.btn_restore_current.setIcon(get_icon("shield", color=COLOR_CARD_SURFACE, size=15))
        self.btn_restore_current.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_restore_current.clicked.connect(self.handle_restore_current)
        bottom_bar.addWidget(self.btn_restore_current)

        root_layout.addWidget(footer)

        self.configure_dialog_buttons(primary_btn=None)
        self.run_validation()

    def get_selected_template_info(self) -> Tuple[str, Dict[str, Any], str]:
        tpl_key = self.cb_templates.currentData()
        tpl_def = TEMPLATE_DEFINITIONS.get(tpl_key, TEMPLATE_DEFINITIONS["report"])
        fname = tpl_def["filename"]
        tpl_dir = storage_service.get_templates_dir()
        file_path = os.path.join(tpl_dir, fname)
        return tpl_key, tpl_def, file_path

    def run_validation(self):
        tpl_key, tpl_def, file_path = self.get_selected_template_info()
        res = validate_word_template(file_path, tpl_key)

        level = res.get("status_level", "error")
        if level == "success":
            self.status_card.setObjectName("statusBannerSuccess")
            self.lbl_status_icon.setPixmap(get_pixmap("check", color=COLOR_SUCCESS, size=18))
            self.lbl_status_title.setText("แม่แบบสมบูรณ์ พร้อมใช้งาน")
            self.lbl_status_title.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {COLOR_SUCCESS};")
            self.lbl_status_desc.setText(f"ไฟล์ '{res['filename']}' มีโครงสร้างและตัวแปรหลักครบถ้วน")
        elif level == "warning":
            self.status_card.setObjectName("statusBannerWarning")
            self.lbl_status_icon.setPixmap(get_pixmap("info", color=COLOR_WARNING, size=18))
            self.lbl_status_title.setText(f"แม่แบบขาดตัวแปรแนะนำ ({len(res['missing_required'])} ตัวแปร)")
            self.lbl_status_title.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {COLOR_WARNING};")
            self.lbl_status_desc.setText("สามารถสร้างเอกสารได้ แต่อาจมีข้อมูลบางส่วนไม่ปรากฏในเอกสาร Word")
        else:
            self.status_card.setObjectName("statusBannerDanger")
            self.lbl_status_icon.setPixmap(get_pixmap("x", color=COLOR_DANGER, size=18))
            self.lbl_status_title.setText("ตรวจพบข้อผิดพลาดในแม่แบบ (ไม่สามารถสร้างเอกสารได้)")
            self.lbl_status_title.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {COLOR_DANGER};")
            self.lbl_status_desc.setText(res.get("status_message", "กรุณากู้คืนไฟล์แม่แบบต้นฉบับเพื่อแก้ไขปัญหา"))

        self.status_card.style().unpolish(self.status_card)
        self.status_card.style().polish(self.status_card)

        html_parts = [
            f"<div style='font-family: {FONT_FAMILY_CSS}; font-size: 13px;'>",
            f"<p><b>ตำแหน่งไฟล์ปัจจุบัน:</b> <code>{file_path}</code></p>",
        ]

        if res["missing_loops"]:
            html_parts.append(
                f"<div style='background-color: {COLOR_DANGER_BG}; border-left: 4px solid {COLOR_DANGER}; padding: 10px 14px; margin-bottom: 12px; border-radius: 4px;'>"
                f"<b style='color: {COLOR_DANGER_HOVER}; font-size: 14px;'>โครงสร้างวนซ้ำหลักที่ขาดหายไป:</b>"
                f"<p style='margin: 4px 0; color: {COLOR_DANGER_DARK};'>แม่แบบจำเป็นต้องมีบล็อกเหล่านี้เพื่อให้ระบบเขียนเนื้อหาลงในไฟล์ Word:</p>"
                f"<ul style='margin: 6px 0; padding-left: 20px; color: {COLOR_DANGER_HOVER};'>"
            )
            for loop in res["missing_loops"]:
                html_parts.append(
                    f"<li><b>{loop['start_tag']} ... {loop['end_tag']}</b> — {loop['issue']}<br>"
                    f"<span style='color: {COLOR_TEXT_SUBTLE}; font-size: 12px;'>ผลกระทบ: {loop['description']}</span></li>"
                )
            html_parts.append("</ul></div>")

        if res["syntax_errors"]:
            html_parts.append(
                f"<div style='background-color: {COLOR_DANGER_BG}; border-left: 4px solid {COLOR_DANGER}; padding: 10px 14px; margin-bottom: 12px; border-radius: 4px;'>"
                f"<b style='color: {COLOR_DANGER_HOVER}; font-size: 14px;'>ข้อผิดพลาดทางไวยากรณ์:</b>"
                f"<ul style='margin: 6px 0; padding-left: 20px; color: {COLOR_DANGER_HOVER};'>"
            )
            for err in res["syntax_errors"]:
                html_parts.append(f"<li>{err}</li>")
            html_parts.append("</ul></div>")

        if res["missing_required"]:
            html_parts.append(
                f"<div style='background-color: {COLOR_WARNING_BG}; border-left: 4px solid {COLOR_WARNING}; padding: 10px 14px; margin-bottom: 12px; border-radius: 4px;'>"
                f"<b style='color: {COLOR_WARNING}; font-size: 14px;'>ตัวแปรที่ขาดหายไปในแม่แบบ ({len(res['missing_required'])} ตัวแปร):</b>"
                "<table style='width: 100%; border-collapse: collapse; margin-top: 8px;'>"
                f"<tr style='background-color: {COLOR_WARNING_SUBTLE}; color: {COLOR_WARNING_DARK};'>"
                "<th style='text-align: left; padding: 6px 8px;'>ชื่อตัวแปรที่ขาด</th>"
                "<th style='text-align: left; padding: 6px 8px;'>หน้าที่ / ข้อมูลที่ใช้</th></tr>"
            )
            for var in res["missing_required"]:
                html_parts.append(
                    f"<tr style='border-bottom: 1px solid {COLOR_WARNING_BORDER};'>"
                    f"<td style='padding: 6px 8px; font-weight: bold; color: {COLOR_WARNING};'><code>{var['tag']}</code></td>"
                    f"<td style='padding: 6px 8px; color: {COLOR_WARNING_TEXT};'>{var['description']}</td></tr>"
                )
            html_parts.append("</table></div>")

        if res["detected_tags"]:
            html_parts.append(
                f"<div style='background-color: {COLOR_SLATE_MUTED}; border: 1px solid {COLOR_BORDER_SUBTLE}; padding: 10px 14px; border-radius: 6px;'>"
                f"<b style='color: {COLOR_TEXT_MUTED};'>ตัวแปรและคำสั่งที่ตรวจพบ ({len(res['detected_tags'])} รายการ):</b><br>"
            )
            tags_html = " ".join(
                f"<span style='display: inline-block; background-color: {COLOR_SURFACE_TINT}; color: {COLOR_PRIMARY}; "
                f"border: 1px solid {COLOR_LIGHT_BORDER}; padding: 2px 7px; border-radius: 4px; margin: 3px 2px; font-size: 12px;'>"
                f"<code>[{t}]</code></span>"
                for t in res["detected_tags"]
            )
            html_parts.append(f"<div style='margin-top: 6px;'>{tags_html}</div></div>")

        html_parts.append("</div>")
        self.txt_details.setHtml("".join(html_parts))

    def handle_restore_current(self):
        _, tpl_def, _ = self.get_selected_template_info()
        fname = tpl_def["filename"]

        confirmed = confirm_destructive(
            self,
            "ยืนยันการกู้คืนแม่แบบ",
            f"ท่านต้องการกู้คืนแม่แบบ '{fname}' กลับสู่ค่าเริ่มต้นของระบบหรือไม่?\n\n"
            f"• ระบบจะสำรองไฟล์ปัจจุบันไว้ในโฟลเดอร์ templates/backup/\n"
            f"• นำไฟล์แม่แบบต้นฉบับของระบบมาเขียนแทนที่",
            confirm_label="กู้คืนแม่แบบนี้",
            cancel_label="ยกเลิก",
        )
        if not confirmed:
            return

        ok, msg, bkp = restore_word_template(fname)
        if ok:
            bkp_info = f"\n\nสำรองไฟล์เดิมไว้ที่: {os.path.basename(bkp)}" if bkp else ""
            QMessageBox.information(self, "กู้คืนสำเร็จ", msg + bkp_info)
            self.run_validation()
        else:
            QMessageBox.critical(self, "กู้คืนไม่สำเร็จ", msg)

    def handle_restore_all(self):
        total = len(TEMPLATE_DEFINITIONS)
        confirmed = confirm_destructive(
            self,
            "ยืนยันการกู้คืนแม่แบบทั้งหมด",
            f"ท่านต้องการกู้คืนแม่แบบ Word ทั้งหมด ({total} ไฟล์) กลับสู่ค่าเริ่มต้นของระบบหรือไม่?\n\n"
            f"ระบบจะสำรองไฟล์เดิมไว้ในโฟลเดอร์ templates/backup/ ก่อนดำเนินการ",
            confirm_label="กู้คืนทั้งหมด",
            cancel_label="ยกเลิก",
        )
        if not confirmed:
            return

        res = restore_all_word_templates()
        success_list = [f for f, (ok, _, _) in res.items() if ok]
        fail_list = [f for f, (ok, _, _) in res.items() if not ok]

        msg_lines = [f"กู้คืนสำเร็จ {len(success_list)} ไฟล์"]
        if fail_list:
            msg_lines.append(f"ไม่สำเร็จ {len(fail_list)} ไฟล์: {', '.join(fail_list)}")

        QMessageBox.information(self, "ผลการกู้คืนแม่แบบ", "\n".join(msg_lines))
        self.run_validation()

    def open_template_folder(self):
        tpl_dir = storage_service.get_templates_dir()
        if os.path.exists(tpl_dir):
            storage_service.open_folder_in_explorer(tpl_dir)
        else:
            QMessageBox.warning(self, "ไม่พบโฟลเดอร์", f"ไม่พบโฟลเดอร์แม่แบบที่ตำแหน่ง:\n{tpl_dir}")
