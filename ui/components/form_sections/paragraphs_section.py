"""
Paragraphs Management Section Component.
Encapsulates ordered judicial proceeding paragraph cards, empty state display,
card reordering, additions from templates, synchronized variable extraction,
and optional 3-button quick preset bar for Onsite/Online Proceedings Reports.
"""

from typing import List, Optional, Dict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QTextEdit, QLineEdit
)
from PySide6.QtCore import Qt, Signal

from constants import SYSTEM_PRESET_BY_KEY
from services import storage_service
from services.icon_service import get_icon, get_pixmap
from ui.components.paragraph_card import ParagraphCard
from ui.theme import COLOR_PRIMARY, COLOR_TEXT_DISABLED, COLOR_CARD_SURFACE, COLOR_INFO


class ParagraphsSectionWidget(QWidget):
    """Component for managing list of ParagraphCard widgets, quick presets, and empty state."""

    template_select_requested = Signal()
    paragraphs_changed = Signal()
    chip_value_changed = Signal(str, str)  # var_name, new_val

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        doc_action_label: str = "สร้างเอกสาร (.docx)",
        enable_report_presets: bool = False,
    ):
        super().__init__(parent)
        self.doc_action_label = doc_action_label
        self.enable_report_presets = enable_report_presets
        self.paragraph_cards: List[ParagraphCard] = []
        self._preset_buttons: Dict[str, QPushButton] = {}
        self._syncing_presets: bool = False
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(14)

        group_para = QFrame()
        group_para.setObjectName("innerGroupFrame")
        self.group_para_layout = QVBoxLayout(group_para)
        self.group_para_layout.setContentsMargins(20, 18, 20, 20)
        self.group_para_layout.setSpacing(14)

        # Header Toolbar
        para_top_bar = QHBoxLayout()
        v_para_title = QVBoxLayout()
        v_para_title.setSpacing(2)
        lbl_sec3 = QLabel("เนื้อหาข้อความเพิ่มเติม (ไม่บังคับ)")
        lbl_sec3.setObjectName("sectionHeaderTitle")
        self.lbl_para_count = QLabel("ยังไม่มีข้อความเพิ่มเติม")
        self.lbl_para_count.setObjectName("helperText")
        v_para_title.addWidget(lbl_sec3)
        v_para_title.addWidget(self.lbl_para_count)
        para_top_bar.addLayout(v_para_title)
        para_top_bar.addStretch()

        self.btn_add_from_tpl = QPushButton("เพิ่มจากแม่แบบย่อหน้า")
        self.btn_add_from_tpl.setObjectName("primaryButtonSmall")
        self.btn_add_from_tpl.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_add_from_tpl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_from_tpl.setIcon(get_icon("clipboard-list", color=COLOR_CARD_SURFACE, size=14))
        self.btn_add_from_tpl.setToolTip("เลือกข้อความสำเร็จรูปจากคลังแม่แบบย่อหน้า (Ctrl+T)")
        self.btn_add_from_tpl.clicked.connect(self.template_select_requested.emit)
        self.btn_add_from_tpl.setVisible(False)
        para_top_bar.addWidget(self.btn_add_from_tpl)

        self.btn_add_para = QPushButton("เพิ่มย่อหน้าเปล่า")
        self.btn_add_para.setObjectName("secondaryButtonSmall")
        self.btn_add_para.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_add_para.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_para.setIcon(get_icon("plus", color=COLOR_PRIMARY, size=14))
        self.btn_add_para.setToolTip("เพิ่มกล่องข้อความย่อหน้าเปล่าใหม่")
        self.btn_add_para.clicked.connect(lambda: self.add_paragraph_card())
        self.btn_add_para.setVisible(False)
        para_top_bar.addWidget(self.btn_add_para)

        self.group_para_layout.addLayout(para_top_bar)

        # Quick Preset 3-Button Bar (Onsite & Online Proceedings Reports only)
        self.preset_bar_widget = QWidget(self)
        preset_bar_layout = QHBoxLayout(self.preset_bar_widget)
        preset_bar_layout.setContentsMargins(0, 0, 0, 0)
        preset_bar_layout.setSpacing(10)

        self.btn_preset_attorney = self._create_preset_button(
            "reduce_attorney_fee",
            "ลดค่าทนาย",
            "scale",
            "แทรกย่อหน้าขอลดค่าทนายความหลังย่อหน้า 'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้...'",
        )
        self.btn_preset_attorney_cost = self._create_preset_button(
            "reduce_attorney_and_cost",
            "ลดค่าทนายและค่าใช้จ่ายในการดำเนินคดี",
            "scale",
            "แทรกย่อหน้าขอลดค่าทนายความและค่าใช้จ่ายในการดำเนินคดีหลังย่อหน้า 'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้...'",
        )
        self.btn_preset_early_comp = self._create_preset_button(
            "compromise_before_hearing",
            "ทำยอมก่อนวันนัด",
            "calendar",
            "แทนที่ย่อหน้าแรกและเพิ่มย่อหน้าสุดท้าย 'ยกเลิกวันนัดเดิม./ อ่านแล้ว'",
        )

        preset_bar_layout.addWidget(self.btn_preset_attorney, 1)
        preset_bar_layout.addWidget(self.btn_preset_attorney_cost, 2)
        preset_bar_layout.addWidget(self.btn_preset_early_comp, 1)
        self.preset_bar_widget.setVisible(self.enable_report_presets)
        self.group_para_layout.addWidget(self.preset_bar_widget)

        # Editable status banner shown when "ทำยอมก่อนวันนัด" is toggled ON
        self.early_comp_panel = QFrame(self)
        self.early_comp_panel.setObjectName("statusBannerInfo")
        ec_lay = QVBoxLayout(self.early_comp_panel)
        ec_lay.setContentsMargins(14, 12, 14, 12)
        ec_lay.setSpacing(8)

        ec_head = QHBoxLayout()
        ec_head.setSpacing(8)
        ec_icon = QLabel()
        ec_icon.setFixedSize(20, 20)
        ec_icon.setPixmap(get_pixmap("info", color=COLOR_INFO, size=18))
        ec_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ec_head.addWidget(ec_icon)

        ec_title = QLabel("เปิดใช้โหมด: ทำยอมก่อนวันนัด (แทนที่ย่อหน้าแรกและย่อหน้าสุดท้ายในไฟล์ Word)")
        ec_title.setObjectName("cardSubTitle")
        ec_head.addWidget(ec_title, 1)
        ec_lay.addLayout(ec_head)

        lbl_open = QLabel("ข้อความย่อหน้าแรก (ระบบแทนค่า {{attendees_summary}} จากรายชื่อผู้มาศาลอัตโนมัติ):")
        lbl_open.setObjectName("helperText")
        ec_lay.addWidget(lbl_open)

        self.txt_early_opening = QTextEdit()
        self.txt_early_opening.setObjectName("formInput")
        self.txt_early_opening.setFixedHeight(64)
        self.txt_early_opening.setAcceptRichText(False)
        self.txt_early_opening.textChanged.connect(self.paragraphs_changed.emit)
        ec_lay.addWidget(self.txt_early_opening)

        ec_close_row = QHBoxLayout()
        ec_close_row.setSpacing(8)
        lbl_close = QLabel("ย่อหน้าสุดท้าย:")
        lbl_close.setObjectName("fieldLabel")
        ec_close_row.addWidget(lbl_close)

        self.txt_early_closing = QLineEdit()
        self.txt_early_closing.setObjectName("formInput")
        self.txt_early_closing.setText(
            SYSTEM_PRESET_BY_KEY["compromise_before_hearing"].get("closing_text", "ยกเลิกวันนัดเดิม./ อ่านแล้ว")
        )
        self.txt_early_closing.textChanged.connect(self.paragraphs_changed.emit)
        ec_close_row.addWidget(self.txt_early_closing, 1)
        ec_lay.addLayout(ec_close_row)

        self.early_comp_panel.setVisible(False)
        self.group_para_layout.addWidget(self.early_comp_panel)

        # Placeholder box when 0 paragraphs exist
        self.para_placeholder = QFrame()
        self.para_placeholder.setObjectName("paraPlaceholderBox")
        place_layout = QVBoxLayout(self.para_placeholder)
        place_layout.setContentsMargins(24, 24, 24, 24)
        place_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        place_layout.setSpacing(10)

        place_icon = QLabel()
        place_icon.setFixedSize(44, 44)
        place_icon.setPixmap(get_pixmap("file-text", color=COLOR_TEXT_DISABLED, size=38))
        place_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        place_layout.addWidget(place_icon, alignment=Qt.AlignmentFlag.AlignCenter)

        place_lbl_main = QLabel("ยังไม่มีข้อความเพิ่มเติม")
        place_lbl_main.setObjectName("cardSubTitle")
        place_lbl_main.setAlignment(Qt.AlignmentFlag.AlignCenter)
        place_layout.addWidget(place_lbl_main)

        self.place_lbl_sub = QLabel(
            f'ส่วนนี้เป็นตัวเลือกเสริม ท่านสามารถกด "{self.doc_action_label}" ได้ทันที '
            f"หรือเลือกเพิ่มข้อความจากคลังแม่แบบย่อหน้าด้านล่าง"
        )
        self.place_lbl_sub.setObjectName("helperText")
        self.place_lbl_sub.setWordWrap(True)
        self.place_lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        place_layout.addWidget(self.place_lbl_sub)

        place_btn_row = QHBoxLayout()
        place_btn_row.setSpacing(10)
        place_btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_place_add_tpl = QPushButton("เพิ่มจากแม่แบบย่อหน้า")
        btn_place_add_tpl.setObjectName("primaryButton")
        btn_place_add_tpl.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        btn_place_add_tpl.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_place_add_tpl.setIcon(get_icon("clipboard-list", color=COLOR_CARD_SURFACE, size=15))
        btn_place_add_tpl.setToolTip("เลือกข้อความสำเร็จรูปจากคลังแม่แบบย่อหน้า (Ctrl+T)")
        btn_place_add_tpl.clicked.connect(self.template_select_requested.emit)
        place_btn_row.addWidget(btn_place_add_tpl)

        btn_place_add = QPushButton("เพิ่มย่อหน้าเปล่า")
        btn_place_add.setObjectName("secondaryButton")
        btn_place_add.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        btn_place_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_place_add.setIcon(get_icon("plus", color=COLOR_PRIMARY, size=15))
        btn_place_add.setToolTip("สร้างกล่องข้อความย่อหน้าเปล่าเพื่อพิมพ์เอง")
        btn_place_add.clicked.connect(lambda: self.add_paragraph_card())
        place_btn_row.addWidget(btn_place_add)

        place_layout.addLayout(place_btn_row)
        self.group_para_layout.addWidget(self.para_placeholder)

        # Container for paragraph cards
        self.para_cards_container = QVBoxLayout()
        self.para_cards_container.setSpacing(12)
        self.group_para_layout.addLayout(self.para_cards_container)

        # Bottom Add Paragraph Buttons (visible only when cards > 0)
        self.bottom_add_container = QHBoxLayout()
        self.bottom_add_container.setSpacing(10)

        self.btn_bottom_add_tpl = QPushButton("เพิ่มจากแม่แบบย่อหน้า")
        self.btn_bottom_add_tpl.setObjectName("secondaryButton")
        self.btn_bottom_add_tpl.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_bottom_add_tpl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bottom_add_tpl.setIcon(get_icon("clipboard-list", color=COLOR_PRIMARY, size=15))
        self.btn_bottom_add_tpl.setToolTip("เลือกข้อความสำเร็จรูปจากคลังแม่แบบย่อหน้าต่อท้าย (Ctrl+T)")
        self.btn_bottom_add_tpl.clicked.connect(self.template_select_requested.emit)
        self.btn_bottom_add_tpl.setVisible(False)
        self.bottom_add_container.addWidget(self.btn_bottom_add_tpl)

        self.btn_bottom_add_para = QPushButton("เพิ่มย่อหน้าเปล่า")
        self.btn_bottom_add_para.setObjectName("secondaryButton")
        self.btn_bottom_add_para.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_bottom_add_para.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bottom_add_para.setIcon(get_icon("plus", color=COLOR_PRIMARY, size=15))
        self.btn_bottom_add_para.setToolTip("เพิ่มกล่องข้อความย่อหน้าเปล่าต่อท้าย")
        self.btn_bottom_add_para.clicked.connect(lambda: self.add_paragraph_card())
        self.btn_bottom_add_para.setVisible(False)
        self.bottom_add_container.addWidget(self.btn_bottom_add_para)
        self.bottom_add_container.addStretch()

        self.group_para_layout.addLayout(self.bottom_add_container)
        main_layout.addWidget(group_para)

    def _create_preset_button(self, preset_key: str, label: str, icon_name: str, tooltip: str) -> QPushButton:
        btn = QPushButton(label)
        btn.setObjectName("quickPresetButton")
        btn.setCheckable(True)
        btn.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setIcon(get_icon(icon_name, color=COLOR_PRIMARY, size=15))
        btn.setToolTip(tooltip)
        btn.toggled.connect(lambda checked, k=preset_key: self._on_preset_toggled(k, checked))
        self._preset_buttons[preset_key] = btn
        return btn

    def set_report_presets_visible(self, visible: bool):
        """Show or hide the 3 quick preset buttons (hidden in compromise / officer report modes)."""
        self.enable_report_presets = visible
        self.preset_bar_widget.setVisible(visible)
        if not visible:
            self.early_comp_panel.setVisible(False)

    def _on_preset_toggled(self, preset_key: str, checked: bool):
        if self._syncing_presets:
            return
        preset = SYSTEM_PRESET_BY_KEY.get(preset_key)
        if not preset:
            return

        if preset_key == "compromise_before_hearing":
            if checked:
                content = storage_service.get_system_preset_content(preset["id"])
                if not self.txt_early_opening.toPlainText().strip():
                    self.txt_early_opening.setPlainText(content)
                if not self.txt_early_closing.text().strip():
                    self.txt_early_closing.setText(preset.get("closing_text", "ยกเลิกวันนัดเดิม./ อ่านแล้ว"))
                self.early_comp_panel.setVisible(True)
            else:
                self.early_comp_panel.setVisible(False)
            self.paragraphs_changed.emit()
            return

        # Button 1 & Button 2: toggle corresponding ParagraphCard
        if checked:
            existing = next((c for c in self.paragraph_cards if getattr(c, "preset_key", None) == preset_key), None)
            if existing is None:
                content = storage_service.get_system_preset_content(preset["id"])
                self.add_paragraph_card(
                    initial_text=content,
                    preset_key=preset_key,
                    placement_badge=preset.get("placement_badge", "แทรกหลังย่อหน้าตกลงกันได้"),
                    default_var_values=preset.get("default_vars", {}),
                )
        else:
            to_remove = [c for c in self.paragraph_cards if getattr(c, "preset_key", None) == preset_key]
            for card in to_remove:
                self.delete_paragraph_card(card)

    def _sync_preset_button_states(self):
        self._syncing_presets = True
        try:
            active_keys = {getattr(c, "preset_key", None) for c in self.paragraph_cards}
            for key in ("reduce_attorney_fee", "reduce_attorney_and_cost"):
                btn = self._preset_buttons.get(key)
                if btn is not None:
                    btn.setChecked(key in active_keys)
        finally:
            self._syncing_presets = False

    def is_early_compromise_enabled(self) -> bool:
        btn = self._preset_buttons.get("compromise_before_hearing")
        return bool(self.enable_report_presets and btn is not None and btn.isChecked())

    def get_active_preset_labels(self) -> List[str]:
        """Return display labels for all currently active quick-preset options."""
        labels: List[str] = []
        active_keys = {getattr(c, "preset_key", None) for c in self.paragraph_cards}
        for key, title in (
            ("reduce_attorney_fee", "ลดค่าทนาย"),
            ("reduce_attorney_and_cost", "ลดค่าทนายและค่าใช้จ่ายในการดำเนินคดี"),
        ):
            if key in active_keys:
                labels.append(title)
        if self.is_early_compromise_enabled():
            labels.append("ทำยอมก่อนวันนัด")
        return labels

    def get_early_compromise_config(self) -> Optional[Dict[str, str]]:
        """Return early-compromise opening & closing text if toggled ON, else None."""
        if not self.is_early_compromise_enabled():
            return None
        preset = SYSTEM_PRESET_BY_KEY["compromise_before_hearing"]
        return {
            "enabled": "1",
            "opening_text": self.txt_early_opening.toPlainText().strip() or preset["content"],
            "closing_text": self.txt_early_closing.text().strip() or preset.get("closing_text", "ยกเลิกวันนัดเดิม./ อ่านแล้ว"),
        }

    def reset_presets(self):
        """Reset all 3 quick preset toggle buttons and clear early compromise panel."""
        self._syncing_presets = True
        try:
            for btn in self._preset_buttons.values():
                btn.setChecked(False)
            self.early_comp_panel.setVisible(False)
            self.txt_early_opening.clear()
            self.txt_early_closing.setText(
                SYSTEM_PRESET_BY_KEY["compromise_before_hearing"].get("closing_text", "ยกเลิกวันนัดเดิม./ อ่านแล้ว")
            )
        finally:
            self._syncing_presets = False

    def _sync_empty_state_visibility(self):
        has_cards = bool(self.paragraph_cards)
        self.para_placeholder.setVisible(not has_cards)
        self.btn_add_from_tpl.setVisible(has_cards)
        self.btn_add_para.setVisible(has_cards)
        self.btn_bottom_add_para.setVisible(has_cards)
        self.btn_bottom_add_tpl.setVisible(has_cards)

    def add_paragraph_card(
        self,
        initial_text: str = "",
        preset_key: Optional[str] = None,
        placement_badge: str = "",
        default_var_values: Optional[Dict[str, str]] = None,
    ) -> ParagraphCard:
        idx = len(self.paragraph_cards) + 1
        card = ParagraphCard(
            index=idx,
            text=initial_text,
            parent=self,
            preset_key=preset_key,
            placement_badge=placement_badge,
            default_var_values=default_var_values,
        )
        card.move_up_requested.connect(self.move_paragraph_up)
        card.move_down_requested.connect(self.move_paragraph_down)
        card.delete_requested.connect(self.delete_paragraph_card)
        card.reorder_requested.connect(self.reorder_paragraph_cards)
        card.text_changed.connect(self.paragraphs_changed.emit)
        card.chip_value_changed.connect(self.chip_value_changed.emit)

        if hasattr(card, "chip_components"):
            for existing_card in self.paragraph_cards:
                if existing_card is not card and hasattr(existing_card, "chip_components"):
                    for v_name, comp in existing_card.chip_components.items():
                        val = comp.get_value()
                        if val and v_name in card.chip_components and not card.chip_components[v_name].get_value():
                            card.chip_components[v_name].set_value(val)

        self.paragraph_cards.append(card)
        self.para_cards_container.addWidget(card)
        self._sync_empty_state_visibility()
        self._sync_preset_button_states()
        self.refresh_paragraph_indices()
        self.paragraphs_changed.emit()
        card.txt_editor.setFocus()
        return card

    def reorder_paragraph_cards(self, src_idx: int, target_idx: int):
        s = src_idx - 1
        t = target_idx - 1
        if 0 <= s < len(self.paragraph_cards) and 0 <= t < len(self.paragraph_cards):
            card = self.paragraph_cards.pop(s)
            self.paragraph_cards.insert(t, card)
            self.rebuild_paragraph_layout()
            self.paragraphs_changed.emit()

    def move_paragraph_up(self, card: ParagraphCard):
        try:
            idx = self.paragraph_cards.index(card)
            if idx > 0:
                self.paragraph_cards[idx], self.paragraph_cards[idx - 1] = self.paragraph_cards[idx - 1], self.paragraph_cards[idx]
                self.rebuild_paragraph_layout()
                self.paragraphs_changed.emit()
        except ValueError:
            pass

    def move_paragraph_down(self, card: ParagraphCard):
        try:
            idx = self.paragraph_cards.index(card)
            if idx < len(self.paragraph_cards) - 1:
                self.paragraph_cards[idx], self.paragraph_cards[idx + 1] = self.paragraph_cards[idx + 1], self.paragraph_cards[idx]
                self.rebuild_paragraph_layout()
                self.paragraphs_changed.emit()
        except ValueError:
            pass

    def delete_paragraph_card(self, card: ParagraphCard):
        try:
            self.paragraph_cards.remove(card)
            self.para_cards_container.removeWidget(card)
            card.deleteLater()
            self._sync_empty_state_visibility()
            self._sync_preset_button_states()
            self.refresh_paragraph_indices()
            self.paragraphs_changed.emit()
        except ValueError:
            pass

    def rebuild_paragraph_layout(self):
        for card in self.paragraph_cards:
            self.para_cards_container.removeWidget(card)
        for card in self.paragraph_cards:
            self.para_cards_container.addWidget(card)
        self.refresh_paragraph_indices()

    def refresh_paragraph_indices(self):
        total = len(self.paragraph_cards)
        if total == 0:
            self.lbl_para_count.setText("ยังไม่มีข้อความเพิ่มเติม")
        else:
            self.lbl_para_count.setText(f"ทั้งหมด {total} ย่อหน้า")
        for i, card in enumerate(self.paragraph_cards, start=1):
            card.set_index(i)
            card.btn_up.setEnabled(i > 1)
            card.btn_down.setEnabled(i < total)

    def get_paragraph_texts(self) -> List[str]:
        """Return list of non-empty text strings from all paragraph cards in order."""
        return [card.get_text() for card in self.paragraph_cards if card.get_text()]

    def clear_paragraphs(self):
        while self.paragraph_cards:
            card = self.paragraph_cards.pop()
            self.para_cards_container.removeWidget(card)
            card.deleteLater()
        self.reset_presets()
        self._sync_empty_state_visibility()
        self.refresh_paragraph_indices()
        self.paragraphs_changed.emit()
