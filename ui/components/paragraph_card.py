"""
Paragraph Card Component
Card representing one discrete paragraph with text box,
Drag & Drop reordering, template insertion, variable chip sync, and template saving.
"""
import re
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QEvent, QMimeData, QTimer
from PySide6.QtGui import QDrag
import shiboken6
from services.icon_service import get_icon, get_pixmap
from ui.dialogs.template_select_dialog import TemplateSelectDialog
from ui.components.template_chip_highlighter import TemplateChipHighlighter
from ui.components.variable_chip_widget import VariableChipComponent
from services.template_variable_service import get_variable_replace_pattern, parse_variable_tag, format_number_comma
from ui.components.template_chip_menu import show_combined_chip_menu, prompt_custom_variable_define
from ui.theme import COLOR_PRIMARY, COLOR_DANGER, COLOR_SUCCESS, COLOR_TEXT_SUBTLE, COLOR_CARD_SURFACE


class ParagraphCard(QFrame):
    """
    Card representing one discrete paragraph with text box,
    Drag & Drop reordering, template insertion, and template saving.
    """
    move_up_requested = Signal(object)
    move_down_requested = Signal(object)
    delete_requested = Signal(object)
    reorder_requested = Signal(int, int)  # (source_1based_index, target_1based_index)
    text_changed = Signal()
    chip_value_changed = Signal(str, str)  # (var_name, new_val)

    def __init__(
        self,
        index: int = 1,
        text: str = "",
        parent: Optional[QWidget] = None,
        preset_key: Optional[str] = None,
        placement_badge: str = "",
        default_var_values: Optional[dict] = None,
    ):
        super().__init__(parent)
        self.index = index
        self.preset_key: Optional[str] = preset_key
        self.placement_badge: str = placement_badge
        self.default_var_values: dict[str, str] = dict(default_var_values or {})
        self.setObjectName("paragraphCard")
        self.setAcceptDrops(True)
        self.drag_start_pos = None
        self._current_var_keys: list[str] = []
        self.init_ui(text)

    def init_ui(self, initial_text: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(10)

        # Compact Header Row (fits cleanly on 1280-1366px displays)
        header_bar = QHBoxLayout()
        header_bar.setSpacing(6)

        self.drag_grip = QFrame()
        self.drag_grip.setObjectName("dragGripHandle")
        self.drag_grip.setToolTip("คลิกค้างแล้วลากเพื่อสลับลำดับย่อหน้านี้")
        self.drag_grip.setCursor(Qt.CursorShape.OpenHandCursor)
        grip_l = QHBoxLayout(self.drag_grip)
        grip_l.setContentsMargins(6, 4, 6, 4)
        grip_l.setSpacing(4)
        lbl_grip_icon = QLabel()
        lbl_grip_icon.setPixmap(get_pixmap("grip-vertical", color=COLOR_TEXT_SUBTLE, size=15))
        grip_l.addWidget(lbl_grip_icon)
        self.drag_grip.installEventFilter(self)
        header_bar.addWidget(self.drag_grip)

        self.lbl_badge = QLabel(f"ย่อหน้าที่ {self.index}")
        self.lbl_badge.setObjectName("paragraphBadge")
        header_bar.addWidget(self.lbl_badge)

        if self.placement_badge:
            self.lbl_placement = QLabel(self.placement_badge)
            self.lbl_placement.setObjectName("docTypeBadge")
            header_bar.addWidget(self.lbl_placement)
        else:
            self.lbl_placement = None

        header_bar.addStretch()

        self.btn_insert_chip = QPushButton("+ ตัวแปร")
        self.btn_insert_chip.setObjectName("cardMiniButton")
        self.btn_insert_chip.setIcon(get_icon("tag", color=COLOR_PRIMARY, size=14))
        self.btn_insert_chip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_insert_chip.setToolTip("แทรกตัวแปร [ชื่อตัวแปร] ลงในข้อความเพื่อให้กรอกข้อมูลอัตโนมัติ")
        self.btn_insert_chip.clicked.connect(self.show_chip_menu)
        header_bar.addWidget(self.btn_insert_chip)

        self.btn_insert_tpl = QPushButton("แทรกแม่แบบ")
        self.btn_insert_tpl.setObjectName("cardMiniButton")
        self.btn_insert_tpl.setIcon(get_icon("clipboard-list", color=COLOR_PRIMARY, size=14))
        self.btn_insert_tpl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_insert_tpl.setToolTip("เลือกข้อความสำเร็จรูปจากคลังแม่แบบย่อหน้า")
        self.btn_insert_tpl.clicked.connect(self.handle_insert_template)
        header_bar.addWidget(self.btn_insert_tpl)

        self.btn_save_tpl = QPushButton("บันทึกแม่แบบ")
        self.btn_save_tpl.setObjectName("cardMiniButton")
        self.btn_save_tpl.setIcon(get_icon("save", color=COLOR_PRIMARY, size=14))
        self.btn_save_tpl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_tpl.setToolTip("บันทึกข้อความในย่อหน้านี้เก็บไว้ในคลังแม่แบบส่วนตัว")
        self.btn_save_tpl.clicked.connect(self.handle_save_template)
        header_bar.addWidget(self.btn_save_tpl)

        self.btn_up = QPushButton()
        self.btn_up.setObjectName("cardMiniButton")
        self.btn_up.setIcon(get_icon("chevron-up", color=COLOR_PRIMARY, size=14))
        self.btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_up.setToolTip("เลื่อนย่อหน้าขึ้น")
        self.btn_up.setFixedWidth(32)
        self.btn_up.clicked.connect(lambda: self.move_up_requested.emit(self))
        header_bar.addWidget(self.btn_up)

        self.btn_down = QPushButton()
        self.btn_down.setObjectName("cardMiniButton")
        self.btn_down.setIcon(get_icon("chevron-down", color=COLOR_PRIMARY, size=14))
        self.btn_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_down.setToolTip("เลื่อนย่อหน้าลง")
        self.btn_down.setFixedWidth(32)
        self.btn_down.clicked.connect(lambda: self.move_down_requested.emit(self))
        header_bar.addWidget(self.btn_down)

        self.btn_del = QPushButton("ลบ")
        self.btn_del.setObjectName("cardMiniButtonDanger")
        self.btn_del.setIcon(get_icon("trash", color=COLOR_DANGER, size=14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.setToolTip("ลบย่อหน้านี้")
        self.btn_del.clicked.connect(self.handle_delete)
        header_bar.addWidget(self.btn_del)

        layout.addLayout(header_bar)

        # Paragraph Text Editor
        self.txt_editor = QTextEdit()
        self.txt_editor.setPlaceholderText(
            f"ระบุข้อความสำหรับย่อหน้าที่ {self.index}... (กดปุ่ม '+ ตัวแปร' เพื่อแทรกตัวแปรอัตโนมัติ)"
        )
        cleaned_init = self._normalize_tags(initial_text)
        self.txt_editor.setPlainText(cleaned_init)
        self.txt_editor.textChanged.connect(self._on_internal_text_changed)

        self.highlighter = TemplateChipHighlighter(self.txt_editor)
        layout.addWidget(self.txt_editor)

        # Interactive Variable Chips Panel
        self.var_panel = QFrame()
        self.var_panel.setObjectName("previewCalloutBox")
        self.var_panel_layout = QVBoxLayout(self.var_panel)
        self.var_panel_layout.setContentsMargins(12, 10, 12, 10)
        self.var_panel_layout.setSpacing(8)

        var_head = QHBoxLayout()
        var_head.setSpacing(6)
        lbl_chip_icon = QLabel()
        lbl_chip_icon.setPixmap(get_pixmap("tag", color=COLOR_PRIMARY, size=15))
        lbl_var_title = QLabel("ตัวแปรในย่อหน้านี้ (กรอกข้อมูลเพื่อแทนที่อัตโนมัติ)")
        lbl_var_title.setObjectName("fieldLabel")
        var_head.addWidget(lbl_chip_icon)
        var_head.addWidget(lbl_var_title)
        var_head.addStretch()

        self.btn_apply_chips = QPushButton("แทนที่ทั้งหมด")
        self.btn_apply_chips.setObjectName("primaryButtonSmall")
        self.btn_apply_chips.setIcon(get_icon("check", color=COLOR_CARD_SURFACE, size=13))
        self.btn_apply_chips.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply_chips.setToolTip("นำค่าที่กรอกในกล่องตัวแปรทั้งหมดไปแทนที่ในย่อหน้านี้ทันที")
        self.btn_apply_chips.clicked.connect(self.apply_variable_values)
        var_head.addWidget(self.btn_apply_chips)
        self.var_panel_layout.addLayout(var_head)

        self.chips_container = QVBoxLayout()
        self.chips_container.setSpacing(6)
        self.var_panel_layout.addLayout(self.chips_container)

        self.chip_components: dict[str, VariableChipComponent] = {}
        self.var_inputs: dict[str, QWidget] = {}
        layout.addWidget(self.var_panel)
        self._update_vars_badge()

    @staticmethod
    def _normalize_tags(text: str) -> str:
        cleaned = re.sub(r"\{\{\s*([^}]+?)\s*\}\}", r"[\1]", text or "")
        cleaned = re.sub(r"\{([^{}\n]+?)\}", r"[\1]", cleaned)
        cleaned = re.sub(r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]", r"[\1]", cleaned)
        return cleaned

    def show_chip_menu(self):
        show_combined_chip_menu(self.btn_insert_chip, self, self.insert_variable_chip)

    def prompt_custom_chip(self, initial_type: str = "date"):
        prompt_custom_variable_define(self, self.insert_variable_chip, initial_type)

    def insert_variable_chip(self, var_name: str):
        chip_text = f"[{var_name}]"
        cursor = self.txt_editor.textCursor()
        cursor.insertText(chip_text)
        self.txt_editor.setTextCursor(cursor)
        self.txt_editor.setFocus()

    def apply_single_chip_value(self, var_name: str, value: str):
        val = value.strip()
        if not val:
            return
        meta = parse_variable_tag(var_name)
        if meta.get("type") == "number" or any(
            k in var_name for k in ("เงิน", "บาท", "จำนวน", "ยอด", "ราคา", "ทุนทรัพย์", "ดอกเบี้ย")
        ):
            val = format_number_comma(val)
        current_text = self.get_text()
        base_name = meta["name"]
        pattern = get_variable_replace_pattern(base_name)
        if pattern.search(current_text):
            current_text = pattern.sub(val, current_text)
            self.set_text(current_text)
            self._update_vars_badge()
            self.text_changed.emit()

    def apply_variable_values(self):
        current_text = self.get_text()
        replaced = False
        seen_comps = set()
        for var_name, comp in list(self.chip_components.items()):
            if id(comp) in seen_comps:
                continue
            seen_comps.add(id(comp))
            val = comp.get_value()
            if val:
                meta = parse_variable_tag(var_name)
                if meta.get("type") == "number" or any(
                    k in var_name for k in ("เงิน", "บาท", "จำนวน", "ยอด", "ราคา", "ทุนทรัพย์", "ดอกเบี้ย")
                ):
                    val = format_number_comma(val)
                base_name = getattr(comp, "base_name", meta["name"])
                pattern = get_variable_replace_pattern(base_name)
                if pattern.search(current_text):
                    current_text = pattern.sub(val, current_text)
                    replaced = True

        if replaced:
            self.set_text(current_text)
            self._update_vars_badge()
            self.text_changed.emit()
            if shiboken6.isValid(self) and shiboken6.isValid(self.btn_apply_chips):
                self.btn_apply_chips.setText("แทนที่เรียบร้อย")
                self.btn_apply_chips.setStyleSheet(
                    f"background-color: {COLOR_SUCCESS}; color: {COLOR_CARD_SURFACE}; "
                    f"border: 2px solid {COLOR_SUCCESS}; border-radius: 5px; padding: 5px 12px; font-weight: 600;"
                )
                QTimer.singleShot(1500, self._restore_apply_all_btn)

    def _restore_apply_all_btn(self):
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.btn_apply_chips):
            return
        self.btn_apply_chips.setStyleSheet("")
        self.btn_apply_chips.setText("แทนที่ทั้งหมด")

    def _on_internal_text_changed(self):
        self._update_vars_badge()
        self.text_changed.emit()

    def _clear_chips_layout(self):
        while self.chips_container.count():
            item = self.chips_container.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
            elif item.layout() is not None:
                sub_l = item.layout()
                while sub_l.count():
                    sub = sub_l.takeAt(0)
                    if sub.widget() is not None:
                        sub.widget().hide()
                        sub.widget().deleteLater()
        self.chip_components.clear()
        self.var_inputs.clear()

    def _update_vars_badge(self):
        txt = self.get_text()
        matches = re.findall(
            r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
            txt,
        )
        vars_found = []
        for m1, m2, m3 in matches:
            t = (m1 or m2 or m3).strip()
            t = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", t).strip()
            if t and not t.startswith(("#", "/")):
                vars_found.append(t)

        unique_vars = sorted(list(set(vars_found)))

        # Avoid tearing down & rebuilding child widgets on every keystroke when variable set is unchanged
        if unique_vars == self._current_var_keys:
            self.var_panel.setVisible(bool(unique_vars))
            return

        self._current_var_keys = unique_vars

        if not unique_vars:
            self.var_panel.setVisible(False)
            self._clear_chips_layout()
            return

        # Preserve existing typed values before rebuilding
        saved_values = {}
        for k, comp in self.chip_components.items():
            if shiboken6.isValid(comp):
                saved_values[k] = comp.get_value()

        self._clear_chips_layout()

        p = self.parent()
        for v in unique_vars:
            base_v = parse_variable_tag(v)["name"]
            val = saved_values.get(v, "") or saved_values.get(base_v, "")
            if not val and self.default_var_values:
                val = self.default_var_values.get(base_v, "") or self.default_var_values.get(v, "")
            if not val and p and hasattr(p, "paragraph_cards"):
                for other_card in p.paragraph_cards:
                    if other_card is not self and hasattr(other_card, "chip_components"):
                        for c_key, c_comp in other_card.chip_components.items():
                            if not shiboken6.isValid(c_comp):
                                continue
                            c_base = parse_variable_tag(c_key)["name"]
                            if c_key == v or c_base == base_v:
                                cand = c_comp.get_value()
                                if cand:
                                    val = cand
                                    break
            if not val and p and hasattr(p, "dynamic_inputs"):
                target_inp = p.dynamic_inputs.get(v) or p.dynamic_inputs.get(base_v)
                if target_inp and shiboken6.isValid(target_inp):
                    val = (
                        target_inp.get_value()
                        if hasattr(target_inp, "get_value")
                        else target_inp.text()
                    )

            chip_comp = VariableChipComponent(v, val, parent=self.var_panel)
            chip_comp.apply_requested.connect(self.apply_single_chip_value)
            chip_comp.value_changed.connect(lambda var_n, v_val: self.chip_value_changed.emit(var_n, v_val))
            self.chip_components[v] = chip_comp
            if base_v and base_v not in self.chip_components:
                self.chip_components[base_v] = chip_comp
            self.var_inputs[v] = chip_comp.txt_value
            self.chips_container.addWidget(chip_comp)

        self.var_panel.setVisible(True)

    def eventFilter(self, source, event):
        if source == self.drag_grip:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self.drag_start_pos = event.pos()
                self.drag_grip.setCursor(Qt.CursorShape.ClosedHandCursor)
            elif event.type() == QEvent.Type.MouseMove and event.buttons() == Qt.MouseButton.LeftButton:
                if self.drag_start_pos and (event.pos() - self.drag_start_pos).manhattanLength() > 4:
                    drag = QDrag(self)
                    mime_data = QMimeData()
                    mime_data.setData("application/x-cods-paragraph", str(self.index).encode("utf-8"))
                    mime_data.setData("application/x-jads-paragraph", str(self.index).encode("utf-8"))
                    drag.setMimeData(mime_data)
                    drag.exec(Qt.DropAction.MoveAction)
                    self.drag_grip.setCursor(Qt.CursorShape.OpenHandCursor)
                    self.drag_start_pos = None
                    return True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self.drag_grip.setCursor(Qt.CursorShape.OpenHandCursor)
                self.drag_start_pos = None
        return super().eventFilter(source, event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat("application/x-cods-paragraph") or event.mimeData().hasFormat("application/x-jads-paragraph"):
            event.acceptProposedAction()
            self.setProperty("dropTarget", True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setProperty("dropTarget", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        self.setProperty("dropTarget", False)
        self.style().unpolish(self)
        self.style().polish(self)
        mime = event.mimeData()
        if mime.hasFormat("application/x-cods-paragraph") or mime.hasFormat("application/x-jads-paragraph"):
            try:
                tag = "application/x-cods-paragraph" if mime.hasFormat("application/x-cods-paragraph") else "application/x-jads-paragraph"
                src_str = mime.data(tag).data().decode("utf-8")
                src_idx = int(src_str)
                target_idx = self.index
                if src_idx != target_idx:
                    self.reorder_requested.emit(src_idx, target_idx)
                event.acceptProposedAction()
            except Exception:
                pass

    def set_index(self, index: int, is_first: bool = False, is_last: bool = False):
        self.index = index
        self.lbl_badge.setText(f"ย่อหน้าที่ {self.index}")
        self.txt_editor.setPlaceholderText(
            f"ระบุข้อความสำหรับย่อหน้าที่ {self.index}... (กดปุ่ม '+ ตัวแปร' เพื่อแทรกตัวแปรอัตโนมัติ)"
        )
        self.btn_up.setEnabled(not is_first)
        self.btn_down.setEnabled(not is_last)

    @property
    def txt_content(self):
        """Backward compatibility alias for txt_editor."""
        return self.txt_editor

    def get_text(self) -> str:
        return self.txt_editor.toPlainText().strip()

    def set_text(self, text: str):
        self.txt_editor.setPlainText(self._normalize_tags(text))

    def handle_insert_template(self):
        dlg = TemplateSelectDialog(self)
        if dlg.exec() and dlg.selected_content:
            existing = self.get_text()
            if existing:
                box = QMessageBox(self)
                box.setIcon(QMessageBox.Icon.Question)
                box.setWindowTitle("ยืนยันการแทรกแม่แบบย่อหน้า")
                box.setText("ย่อหน้านี้มีข้อความอยู่แล้ว ท่านต้องการนำข้อความแม่แบบไปแทนที่หรือต่อท้าย?")
                btn_replace = box.addButton("แทนที่ข้อความเดิม", QMessageBox.ButtonRole.AcceptRole)
                btn_append = box.addButton("ต่อท้ายข้อความเดิม", QMessageBox.ButtonRole.ActionRole)
                btn_cancel = box.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
                box.setDefaultButton(btn_append)
                box.exec()
                clicked = box.clickedButton()
                if clicked == btn_replace:
                    self.set_text(dlg.selected_content)
                elif clicked == btn_append:
                    self.set_text(existing + "\n" + dlg.selected_content)
                elif clicked == btn_cancel:
                    return
            else:
                self.set_text(dlg.selected_content)

    def handle_save_template(self):
        text = self.get_text()
        if not text:
            QMessageBox.warning(self, "ยังไม่มีข้อความ", "กรุณาพิมพ์ข้อความในย่อหน้านี้ก่อนบันทึกเป็นแม่แบบย่อหน้า")
            return
        from ui.dialogs.save_template_modal import SaveTemplateModal
        dlg = SaveTemplateModal(text, self)
        dlg.exec()

    def handle_delete(self):
        text = self.get_text()
        if text:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle("ยืนยันการลบย่อหน้า")
            box.setText(f"ท่านต้องการลบย่อหน้าที่ {self.index} หรือไม่?")
            btn_delete = box.addButton("ลบย่อหน้า", QMessageBox.ButtonRole.DestructiveRole)
            btn_cancel = box.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_cancel)
            box.exec()
            if box.clickedButton() != btn_delete:
                return
        self.delete_requested.emit(self)
