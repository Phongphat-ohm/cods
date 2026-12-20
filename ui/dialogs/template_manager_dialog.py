"""
Template Manager Dialog Component
Full management dialog to Add, Edit, Delete paragraph templates,
complete with Lucide chip toolbar, syntax validation, and unsaved-edit guards.
"""
import re
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QListWidgetItem, QFrame,
    QMessageBox, QSplitter, QSizePolicy
)
from PySide6.QtCore import Qt
from services import storage_service
from services.docx_service import validate_template_variable, SYSTEM_RESERVED_VARIABLES
from services.template_variable_service import parse_variable_tag
from services.icon_service import get_icon
from ui.components.draggable_list import DraggableListWidget
from ui.components.template_chip_highlighter import TemplateChipHighlighter
from ui.components.signatories_manager import FlowLayout
from ui.components.template_chip_menu import (
    show_date_chip_menu,
    show_time_chip_menu,
    show_money_chip_menu,
    show_select_chip_menu,
    show_text_chip_menu,
    prompt_custom_variable_define,
)
from ui.dialogs.base_dialog import BaseModalDialog, confirm_destructive, confirm_action
from ui.theme import COLOR_PRIMARY, COLOR_DANGER, COLOR_TEXT_SUBTLE, COLOR_CARD_SURFACE


class TemplateManagerDialog(BaseModalDialog):
    """Full management dialog to Add, Edit, Delete paragraph templates."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("จัดการคลังแม่แบบย่อหน้า - CODS")
        self.clamp_to_screen(980, 680, min_w=780, min_h=520)
        self.templates = storage_service.load_templates()
        self.displayed_templates = []
        self.current_tpl_id = None
        self._dirty = False
        self._loading_form = False
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header right actions
        top_actions = QWidget()
        h_top_actions = QHBoxLayout(top_actions)
        h_top_actions.setContentsMargins(0, 0, 0, 0)
        h_top_actions.setSpacing(8)

        btn_share_pkg = QPushButton("ส่งออก / นำเข้า...")
        btn_share_pkg.setObjectName("secondaryButtonSmall")
        btn_share_pkg.setIcon(get_icon("save", color=COLOR_PRIMARY, size=14))
        btn_share_pkg.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_share_pkg.setToolTip("ส่งออกหรือนำเข้าชุดแม่แบบเพื่อแชร์ไปยังเครื่องอื่น (.cods)")
        btn_share_pkg.clicked.connect(self.open_template_share_dialog)
        h_top_actions.addWidget(btn_share_pkg)

        btn_word_recovery = QPushButton("กู้คืนแม่แบบ Word...")
        btn_word_recovery.setObjectName("secondaryButtonSmall")
        btn_word_recovery.setIcon(get_icon("file-text", color=COLOR_PRIMARY, size=14))
        btn_word_recovery.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_word_recovery.clicked.connect(self.open_word_template_recovery)
        h_top_actions.addWidget(btn_word_recovery)

        btn_reset_defaults = QPushButton("กู้คืนแม่แบบเริ่มต้น")
        btn_reset_defaults.setObjectName("secondaryButtonSmall")
        btn_reset_defaults.setIcon(get_icon("rotate-ccw", color=COLOR_TEXT_SUBTLE, size=14))
        btn_reset_defaults.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset_defaults.clicked.connect(self.handle_restore_default_paragraphs)
        h_top_actions.addWidget(btn_reset_defaults)

        self.btn_new = QPushButton("สร้างแม่แบบใหม่")
        self.btn_new.setObjectName("primaryButtonSmall")
        self.btn_new.setIcon(get_icon("plus", color=COLOR_CARD_SURFACE, size=14))
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new.clicked.connect(self.prepare_new_template)
        h_top_actions.addWidget(self.btn_new)

        header = self.build_header(
            "คลังแม่แบบย่อหน้า",
            "เพิ่ม แก้ไข หรือลบข้อความสำเร็จรูป พร้อมแทรกตัวแปร [ชื่อตัวแปร] เพื่อให้ระบบสร้างช่องกรอกอัตโนมัติ",
            icon_name="clipboard-list",
            right_widget=top_actions,
        )
        root.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 14)
        body.setSpacing(12)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Column: List of templates
        left_box = QFrame()
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(8)

        self.txt_filter = QLineEdit()
        self.txt_filter.setPlaceholderText("ค้นหาแม่แบบย่อหน้า...")
        self.txt_filter.setClearButtonEnabled(True)
        self.txt_filter.addAction(
            get_icon("search", color=COLOR_TEXT_SUBTLE, size=14),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.txt_filter.textChanged.connect(self.filter_list)
        left_layout.addWidget(self.txt_filter)

        self.list_widget = DraggableListWidget()
        self.list_widget.setToolTip("คลิกค้างแล้วลากเพื่อสลับลำดับ ระบบบันทึกอัตโนมัติ")
        self.list_widget.currentRowChanged.connect(self.on_select_template)
        self.list_widget.order_changed.connect(self.on_order_changed)
        left_layout.addWidget(self.list_widget, 1)
        splitter.addWidget(left_box)

        # Right Column: Editor Form
        right_box = QFrame()
        right_box.setObjectName("innerGroupFrame")
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(16, 14, 16, 14)
        right_layout.setSpacing(10)

        lbl_edit_title = QLabel("รายละเอียดแม่แบบย่อหน้า")
        lbl_edit_title.setObjectName("cardSubTitle")
        right_layout.addWidget(lbl_edit_title)

        form_meta = QHBoxLayout()
        form_meta.setSpacing(10)

        v_name = QVBoxLayout()
        v_name.setSpacing(4)
        lbl_t = QLabel("ชื่อแม่แบบย่อหน้า *")
        lbl_t.setObjectName("fieldLabel")
        self.edt_title = QLineEdit()
        self.edt_title.setPlaceholderText("ตัวอย่าง: ไกล่เกลี่ยสำเร็จ, เลื่อนนัดพร้อม")
        self.edt_title.textChanged.connect(self._mark_dirty)
        v_name.addWidget(lbl_t)
        v_name.addWidget(self.edt_title)
        form_meta.addLayout(v_name, 2)

        v_cat = QVBoxLayout()
        v_cat.setSpacing(4)
        lbl_c = QLabel("หมวดหมู่")
        lbl_c.setObjectName("fieldLabel")
        self.edt_category = QLineEdit()
        self.edt_category.setPlaceholderText("ตัวอย่าง: ทั่วไป, นัดพร้อม")
        self.edt_category.textChanged.connect(self._mark_dirty)
        v_cat.addWidget(lbl_c)
        v_cat.addWidget(self.edt_category)
        form_meta.addLayout(v_cat, 1)
        right_layout.addLayout(form_meta)

        lbl_body = QLabel("เนื้อหาข้อความ *")
        lbl_body.setObjectName("fieldLabel")
        right_layout.addWidget(lbl_body)

        # Wrapping Lucide Chip Toolbar (zero raw emojis)
        chips_wrap = QWidget()
        sp = chips_wrap.sizePolicy()
        sp.setHeightForWidth(True)
        chips_wrap.setSizePolicy(sp)
        h_chip_bar = FlowLayout(chips_wrap, margin=0, h_spacing=6, v_spacing=6)

        lbl_chip_hint = QLabel("แทรกตัวแปร:")
        lbl_chip_hint.setObjectName("helperText")
        h_chip_bar.addWidget(lbl_chip_hint)

        chip_specs = [
            ("วันที่", "calendar", show_date_chip_menu),
            ("เวลา", "clock", show_time_chip_menu),
            ("จำนวนเงิน", "scale", show_money_chip_menu),
            ("ตัวเลือก", "clipboard-list", show_select_chip_menu),
            ("ข้อความ", "edit", show_text_chip_menu),
        ]
        for label, icon_name, menu_fn in chip_specs:
            btn = QPushButton(label)
            btn.setObjectName("tagButton")
            btn.setIcon(get_icon(icon_name, color=COLOR_PRIMARY, size=13))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, b=btn, fn=menu_fn: fn(b, self, self.insert_chip_to_editor))
            h_chip_bar.addWidget(btn)

        btn_chip_custom = QPushButton("กำหนดเอง...")
        btn_chip_custom.setObjectName("tagButton")
        btn_chip_custom.setIcon(get_icon("settings", color=COLOR_PRIMARY, size=13))
        btn_chip_custom.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_chip_custom.setToolTip("เปิดหน้าต่างกำหนดชื่อและประเภทตัวแปรเอง")
        btn_chip_custom.clicked.connect(lambda: self.prompt_custom_chip_to_editor())
        h_chip_bar.addWidget(btn_chip_custom)

        right_layout.addWidget(chips_wrap)

        self.edt_content = QTextEdit()
        self.edt_content.setPlaceholderText("พิมพ์เนื้อหาข้อความ หรือกดปุ่มด้านบนเพื่อแทรกตัวแปร...")
        self.edt_content.setMinimumHeight(110)
        self.highlighter = TemplateChipHighlighter(self.edt_content)
        self.edt_content.textChanged.connect(self._on_content_changed)
        right_layout.addWidget(self.edt_content, 1)

        # Real-time Variable Validation Banner (objectName swap preserves padding/radius)
        self.lbl_var_validation = QLabel()
        self.lbl_var_validation.setObjectName("statusBannerInfo")
        self.lbl_var_validation.setWordWrap(True)
        self.lbl_var_validation.setVisible(False)
        right_layout.addWidget(self.lbl_var_validation)

        # Compact Tip Label
        lbl_tip = QLabel(
            "คำแนะนำ: พิมพ์ [ชื่อ:ประเภท] เช่น วันที่, เวลา, ตัวเลือก — กด Backspace หลังตัวแปรเพื่อแก้ไขชื่อด้านใน"
        )
        lbl_tip.setObjectName("helperText")
        lbl_tip.setWordWrap(True)
        right_layout.addWidget(lbl_tip)

        # Editor Action Bar
        action_bar = QHBoxLayout()
        self.btn_delete = QPushButton("ลบแม่แบบนี้")
        self.btn_delete.setObjectName("dangerButton")
        self.btn_delete.setIcon(get_icon("trash", color=COLOR_DANGER, size=14))
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self.delete_current)
        action_bar.addWidget(self.btn_delete)

        action_bar.addStretch()

        self.btn_save = QPushButton("บันทึกการแก้ไข")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=14))
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_current)
        action_bar.addWidget(self.btn_save)

        right_layout.addLayout(action_bar)
        splitter.addWidget(right_box)
        splitter.setSizes([300, 640])
        body.addWidget(splitter, 1)
        root.addLayout(body, 1)

        # Footer Bar
        footer, btm_bar = self.build_footer()
        btm_bar.addStretch()
        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.reject)
        btm_bar.addWidget(btn_close)
        root.addWidget(footer)

        self.configure_dialog_buttons(primary_btn=self.btn_save)
        self.refresh_list()

    def _mark_dirty(self):
        if not self._loading_form:
            self._dirty = True

    def _on_content_changed(self):
        self._mark_dirty()
        self.validate_content_variables()

    def _confirm_discard_if_dirty(self) -> bool:
        if not self._dirty:
            return True
        return confirm_action(
            self,
            "มีการแก้ไขที่ยังไม่ได้บันทึก",
            "ท่านมีข้อมูลที่ยังไม่ได้บันทึก หากดำเนินการต่อการเปลี่ยนแปลงจะถูกยกเลิก\nท่านต้องการดำเนินการต่อหรือไม่?",
            confirm_label="ละทิ้งการแก้ไข",
            cancel_label="กลับไปแก้ไข",
            default_cancel=True,
        )

    def reject(self):
        if not self._confirm_discard_if_dirty():
            return
        super().reject()

    def closeEvent(self, event):
        if not self._confirm_discard_if_dirty():
            event.ignore()
            return
        super().closeEvent(event)

    def refresh_list(self, select_id=None):
        target_id = select_id if select_id is not None else self.current_tpl_id
        self.templates = storage_service.load_templates()
        self.filter_list(select_id=target_id)

    def filter_list(self, _text=None, select_id=None):
        q = self.txt_filter.text().strip().lower()
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        self.displayed_templates = []
        selected_row = -1

        for tpl in self.templates:
            title = tpl.get("title", "")
            cat = tpl.get("category", "ทั่วไป")
            content = tpl.get("content", "")
            if q and (q not in title.lower() and q not in content.lower()):
                continue
            self.displayed_templates.append(tpl)
            is_sys = bool(tpl.get("is_system")) or storage_service.is_system_template(tpl.get("id", ""))
            prefix = "[ระบบ]" if is_sys else f"[{cat}]"
            item = QListWidgetItem(f"{prefix} {title}")
            item.setData(Qt.ItemDataRole.UserRole, tpl.get("id"))
            if is_sys:
                item.setToolTip("แม่แบบระบบ — สามารถแก้ไขข้อความได้ แต่ไม่สามารถลบออกได้")
            self.list_widget.addItem(item)
            if select_id is not None and tpl.get("id") == select_id:
                selected_row = len(self.displayed_templates) - 1

        self.list_widget.blockSignals(False)

        if selected_row >= 0:
            self.list_widget.setCurrentRow(selected_row)
            self._load_template_at_row(selected_row)
        elif self.displayed_templates:
            self.list_widget.setCurrentRow(0)
            self._load_template_at_row(0)
        else:
            self.clear_form()
            empty_msg = (
                "ยังไม่มีแม่แบบย่อหน้าในระบบ\nกรอกข้อมูลด้านขวาแล้วกด 'บันทึกแม่แบบใหม่'"
                if not self.templates
                else f"ไม่พบแม่แบบที่ตรงกับ '{self.txt_filter.text().strip()}'"
            )
            empty_item = QListWidgetItem(empty_msg)
            empty_item.setFlags(Qt.ItemFlag.NoItemFlags)
            empty_item.setForeground(Qt.GlobalColor.darkGray)
            self.list_widget.addItem(empty_item)

    def on_order_changed(self):
        if self.list_widget.count() == 0:
            return
        new_displayed_ids = []
        for i in range(self.list_widget.count()):
            tid = self.list_widget.item(i).data(Qt.ItemDataRole.UserRole)
            if tid is not None:
                new_displayed_ids.append(tid)

        id_to_tpl = {t.get("id"): t for t in self.templates}
        new_displayed_ids = [i for i in new_displayed_ids if i in id_to_tpl]
        if not new_displayed_ids:
            return

        displayed_set = set(new_displayed_ids)
        reordered_displayed = [id_to_tpl[i] for i in new_displayed_ids]

        result = []
        di = 0
        for t in self.templates:
            if t.get("id") in displayed_set:
                result.append(reordered_displayed[di])
                di += 1
            else:
                result.append(t)
        self.templates = result
        storage_service.save_templates(self.templates)
        self.displayed_templates = reordered_displayed

    def on_select_template(self, row: int):
        if 0 <= row < len(self.displayed_templates):
            tpl = self.displayed_templates[row]
            if tpl.get("id") == self.current_tpl_id:
                return
            if not self._confirm_discard_if_dirty():
                # Restore previous selection
                self.list_widget.blockSignals(True)
                for idx, t in enumerate(self.displayed_templates):
                    if t.get("id") == self.current_tpl_id:
                        self.list_widget.setCurrentRow(idx)
                        break
                self.list_widget.blockSignals(False)
                return
            self._load_template_at_row(row)
        else:
            self.clear_form()

    def _load_template_at_row(self, row: int):
        if not (0 <= row < len(self.displayed_templates)):
            self.clear_form()
            return
        tpl = self.displayed_templates[row]
        self._loading_form = True
        try:
            self.current_tpl_id = tpl.get("id")
            self.edt_title.setText(tpl.get("title", ""))
            self.edt_category.setText(tpl.get("category", "ส่วนตัว"))
            raw_cnt = tpl.get("content", "")
            cleaned_cnt = re.sub(r"\{\{\s*([^}]+?)\s*\}\}", r"[\1]", raw_cnt)
            cleaned_cnt = re.sub(r"\{([^{}\n]+?)\}", r"[\1]", cleaned_cnt)
            cleaned_cnt = re.sub(r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]", r"[\1]", cleaned_cnt)
            self.edt_content.setPlainText(cleaned_cnt)
            is_sys = bool(tpl.get("is_system")) or storage_service.is_system_template(self.current_tpl_id or "")
            self.btn_delete.setEnabled(not is_sys)
            if is_sys:
                self.btn_delete.setToolTip("แม่แบบระบบไม่สามารถลบได้ แต่ท่านสามารถแก้ไขข้อความได้")
            else:
                self.btn_delete.setToolTip("ลบแม่แบบย่อหน้านี้ออกจากคลัง")
            self.btn_save.setText("บันทึกการแก้ไข")
            self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=14))
            self._dirty = False
        finally:
            self._loading_form = False
        self.validate_content_variables()

    def clear_form(self):
        self._loading_form = True
        try:
            self.current_tpl_id = None
            self.edt_title.clear()
            self.edt_category.setText("ส่วนตัว")
            self.edt_content.clear()
            self.btn_delete.setEnabled(False)
            self.btn_save.setText("บันทึกแม่แบบใหม่")
            self.btn_save.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=14))
            self.lbl_var_validation.setVisible(False)
            self._dirty = False
        finally:
            self._loading_form = False

    def insert_chip_to_editor(self, var_name: str):
        chip_text = f"[{var_name}]"
        cursor = self.edt_content.textCursor()
        cursor.insertText(chip_text)
        self.edt_content.setTextCursor(cursor)
        self.edt_content.setFocus()

    def prompt_custom_chip_to_editor(self, initial_type: str = "date"):
        prompt_custom_variable_define(self, self.insert_chip_to_editor, initial_type)

    def validate_content_variables(self):
        txt = self.edt_content.toPlainText()
        if "[" not in txt and "{" not in txt:
            self.lbl_var_validation.setVisible(False)
            return

        matches = re.findall(
            r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
            txt,
        )
        detected_custom = []
        detected_system = []
        errors = []

        for m1, m2, m3 in matches:
            tag = (m1 or m2 or m3).strip()
            tag = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", tag).strip()
            if not tag:
                errors.append("พบวงเล็บตัวแปรว่างเปล่า")
                continue
            is_valid, err = validate_template_variable(tag)
            if not is_valid:
                errors.append(err)
            elif tag in SYSTEM_RESERVED_VARIABLES or tag.split(":")[0].strip() in SYSTEM_RESERVED_VARIABLES:
                detected_system.append(tag)
            else:
                detected_custom.append(tag)

        if errors:
            self.lbl_var_validation.setText(errors[0])
            self.lbl_var_validation.setObjectName("statusBannerDanger")
            self.lbl_var_validation.setVisible(True)
        elif detected_custom:
            unique_custom = sorted(list(set(detected_custom)))
            chips_str = "   ".join(f"[{parse_variable_tag(v)['name']}]" for v in unique_custom)
            self.lbl_var_validation.setText(f"ตัวแปรที่จะสร้างเป็นช่องกรอกข้อมูล: {chips_str}")
            self.lbl_var_validation.setObjectName("statusBannerInfo")
            self.lbl_var_validation.setVisible(True)
        elif detected_system:
            unique_sys = sorted(list(set(detected_system)))
            chips_str = "   ".join(f"[{v}]" for v in unique_sys)
            self.lbl_var_validation.setText(f"ตัวแปรระบบ (ดึงข้อมูลอัตโนมัติ): {chips_str}")
            self.lbl_var_validation.setObjectName("statusBannerInfo")
            self.lbl_var_validation.setVisible(True)
        else:
            self.lbl_var_validation.setVisible(False)
            return

        self.lbl_var_validation.style().unpolish(self.lbl_var_validation)
        self.lbl_var_validation.style().polish(self.lbl_var_validation)

    def prepare_new_template(self):
        if not self._confirm_discard_if_dirty():
            return
        self.list_widget.blockSignals(True)
        self.list_widget.clearSelection()
        self.list_widget.blockSignals(False)
        self.clear_form()
        self.edt_title.setFocus()

    def save_current(self):
        title = self.edt_title.text().strip()
        category = self.edt_category.text().strip() or "ส่วนตัว"
        content = self.edt_content.toPlainText().strip()

        if not title:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อแม่แบบย่อหน้า")
            self.edt_title.setFocus()
            return
        if not content:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุเนื้อหาข้อความ")
            self.edt_content.setFocus()
            return

        if content.count("{{") != content.count("}}") or content.count("[") != content.count("]"):
            QMessageBox.warning(
                self,
                "ไวยากรณ์ตัวแปรไม่สมบูรณ์",
                "พบเครื่องหมายวงเล็บตัวแปรไม่ครบคู่ในเนื้อหา\nกรุณาตรวจสอบและปิดวงเล็บให้สมบูรณ์ก่อนบันทึก",
            )
            self.edt_content.setFocus()
            return

        matches = re.findall(
            r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
            content,
        )
        for m1, m2, m3 in matches:
            tag = (m1 or m2 or m3).strip()
            tag = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", tag).strip()
            if not tag:
                QMessageBox.warning(
                    self,
                    "ไวยากรณ์ตัวแปรไม่ถูกต้อง",
                    "พบวงเล็บตัวแปรว่างเปล่าในเนื้อหา\nกรุณาระบุชื่อตัวแปรหรือลบวงเล็บออกก่อนบันทึก",
                )
                self.edt_content.setFocus()
                return
            is_valid, err_msg = validate_template_variable(tag)
            if not is_valid:
                QMessageBox.warning(
                    self,
                    "ชื่อตัวแปรไม่ถูกต้อง",
                    f"ไม่สามารถบันทึกแม่แบบได้เนื่องจากพบปัญหาในตัวแปร:\n\n• {err_msg}\n\nกรุณาแก้ไขก่อนบันทึก",
                )
                self.edt_content.setFocus()
                return

        if self.current_tpl_id:
            storage_service.update_template(self.current_tpl_id, title, content, category)
            saved_id = self.current_tpl_id
        else:
            new_tpl = storage_service.add_template(title, content, category)
            saved_id = new_tpl.get("id")
            self.current_tpl_id = saved_id

        self._dirty = False
        self.refresh_list(select_id=saved_id)
        QMessageBox.information(self, "บันทึกสำเร็จ", f"บันทึกแม่แบบย่อหน้า '{title}' เรียบร้อยแล้ว")

    def delete_current(self):
        if not self.current_tpl_id:
            return
        if storage_service.is_system_template(self.current_tpl_id):
            QMessageBox.information(
                self,
                "ไม่สามารถลบแม่แบบระบบได้",
                "แม่แบบย่อหน้านี้เป็นแม่แบบระบบสำหรับปุ่มแทรกข้อความด่วน\n"
                "ไม่สามารถลบออกได้ แต่ท่านสามารถแก้ไขข้อความและบันทึกได้ตามต้องการ",
            )
            return
        confirmed = confirm_destructive(
            self,
            "ยืนยันการลบแม่แบบ",
            f"ท่านต้องการลบแม่แบบย่อหน้า '{self.edt_title.text()}' หรือไม่?",
            confirm_label="ลบแม่แบบ",
            cancel_label="ยกเลิก",
        )
        if confirmed:
            storage_service.delete_template(self.current_tpl_id)
            self._dirty = False
            self.current_tpl_id = None
            self.refresh_list()

    def open_template_share_dialog(self):
        from ui.dialogs.template_share_dialog import TemplateShareDialog
        dlg = TemplateShareDialog(self)
        dlg.exec()
        if dlg.import_completed:
            self.refresh_list()

    def open_word_template_recovery(self):
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog(self)
        dlg.exec()

    def handle_restore_default_paragraphs(self):
        confirmed = confirm_action(
            self,
            "ยืนยันการกู้คืนแม่แบบเริ่มต้น",
            "ท่านต้องการกู้คืนแม่แบบย่อหน้ามาตรฐานของระบบหรือไม่?\n\n"
            "ระบบจะเพิ่มแบบข้อความมาตรฐานที่ขาดหายกลับคืนสู่คลัง (แม่แบบส่วนตัวของท่านยังคงอยู่)",
            confirm_label="กู้คืนแม่แบบเริ่มต้น",
            cancel_label="ยกเลิก",
            default_cancel=True,
        )
        if not confirmed:
            return

        from services.template_recovery_service import restore_default_paragraph_templates
        storage_service.restore_system_preset_defaults()
        ok, msg = restore_default_paragraph_templates()
        if ok:
            QMessageBox.information(self, "กู้คืนสำเร็จ", f"{msg}\n(รีเซ็ตแม่แบบระบบทั้ง 3 รายการเป็นค่าเริ่มต้นเรียบร้อยแล้ว)")
            self.refresh_list()
        else:
            QMessageBox.warning(self, "ไม่สามารถกู้คืนได้", msg)
