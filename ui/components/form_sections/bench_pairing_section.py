"""
Bench Pairing Section Component.
Encapsulates judicial bench assignment (primary presiding judge and associate judge),
automatic pair discovery, pairing persistence, and bench management triggers.
"""

from typing import Tuple, Optional, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from services import storage_service
from services.icon_service import get_icon
from ui.components.judicial_card import JudicialAccentCard
from ui.components.autocomplete_input import JudicialAutocompleteInput
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_BORDER_STANDARD,
    COLOR_SLATE_MUTED,
    COLOR_SUCCESS,
    COLOR_TEXT_SUBTLE,
)


class BenchPairingWidget(QWidget):
    """Component for judicial bench pairing and management."""

    bench_manager_requested = Signal()
    pairing_saved = Signal(str, str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._auto_filled_j2: str = ""
        self._suppress_j2_change: bool = False
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(10)

        self.bench_frame = JudicialAccentCard(
            stripe_color=COLOR_PRIMARY,
            border_color=COLOR_BORDER_STANDARD,
            bg_color=COLOR_SLATE_MUTED,
            stripe_width=4,
            radius=8,
        )
        self.bench_frame.setObjectName("benchContainer")
        bench_layout = QVBoxLayout(self.bench_frame)
        bench_layout.setContentsMargins(18, 14, 16, 16)
        bench_layout.setSpacing(10)

        # Compact Header Bar
        bench_header_bar = QHBoxLayout()
        bench_header_bar.setSpacing(8)
        lbl_bench_title = QLabel("องค์คณะผู้พิพากษา")
        lbl_bench_title.setObjectName("sectionHeaderTitle")
        lbl_bench_title.setWordWrap(True)
        bench_header_bar.addWidget(lbl_bench_title)
        bench_header_bar.addStretch()

        self.btn_save_pairing = QPushButton("บันทึกคู่องค์คณะ")
        self.btn_save_pairing.setObjectName("secondaryButtonSmall")
        self.btn_save_pairing.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_save_pairing.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_pairing.setIcon(get_icon("link", color=COLOR_PRIMARY, size=14))
        self.btn_save_pairing.setToolTip("บันทึกการจับคู่ผู้พิพากษาเจ้าของสำนวนและองค์คณะไว้ใช้ครั้งต่อไป")
        self.btn_save_pairing.clicked.connect(self.handle_save_current_pairing)
        bench_header_bar.addWidget(self.btn_save_pairing)

        self.btn_bench_config = QPushButton("จัดการคู่องค์คณะ")
        self.btn_bench_config.setObjectName("secondaryButtonSmall")
        self.btn_bench_config.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_bench_config.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bench_config.setIcon(get_icon("settings", color=COLOR_PRIMARY, size=14))
        self.btn_bench_config.setToolTip("เปิดหน้าต่างจัดการคู่องค์คณะผู้พิพากษาทั้งหมด (Ctrl+B)")
        self.btn_bench_config.clicked.connect(self.bench_manager_requested.emit)
        bench_header_bar.addWidget(self.btn_bench_config)

        bench_layout.addLayout(bench_header_bar)

        # Row: Judge 1 & Judge 2
        row_judges = QHBoxLayout()
        row_judges.setSpacing(14)

        v_j1 = QVBoxLayout()
        v_j1.setSpacing(5)
        lbl_j1 = QLabel("ผู้พิพากษาเจ้าของสำนวน")
        lbl_j1.setObjectName("fieldLabel")
        self.txt_judge1 = JudicialAutocompleteInput(items=[], placeholder="พิมพ์หรือเลือกชื่อผู้พิพากษาเจ้าของสำนวน...")
        self.txt_judge1.textChanged.connect(self.handle_judge1_changed)
        v_j1.addWidget(lbl_j1)
        v_j1.addWidget(self.txt_judge1)
        row_judges.addLayout(v_j1, 1)

        v_j2 = QVBoxLayout()
        v_j2.setSpacing(5)
        lbl_j2 = QLabel("ผู้พิพากษาองค์คณะ")
        lbl_j2.setObjectName("fieldLabel")
        self.txt_judge2 = JudicialAutocompleteInput(items=[], placeholder="ขึ้นอัตโนมัติตามที่จับคู่ไว้ หรือพิมพ์เลือกได้...")
        self.txt_judge2.textChanged.connect(self._handle_judge2_edited)
        v_j2.addWidget(lbl_j2)
        v_j2.addWidget(self.txt_judge2)
        row_judges.addLayout(v_j2, 1)

        bench_layout.addLayout(row_judges)

        # Bench Status Label (wrapped, accessible contrast)
        self.lbl_bench_status = QLabel("")
        self.lbl_bench_status.setObjectName("helperText")
        self.lbl_bench_status.setWordWrap(True)
        self.lbl_bench_status.setVisible(False)
        bench_layout.addWidget(self.lbl_bench_status)

        main_layout.addWidget(self.bench_frame)

    @property
    def cmb_judge1(self):
        """Compatibility adapter for code referencing cmb_judge1."""
        return self.txt_judge1

    def refresh_completers(self):
        pairs = storage_service.load_bench_pairs()
        current_j1 = self.txt_judge1.text()
        current_j2 = self.txt_judge2.text()

        judge1_names: List[str] = []
        judge2_names: List[str] = []
        for p in pairs:
            j1 = p.get("judge1", "").strip()
            j2 = p.get("judge2", "").strip()
            if j1 and j1 not in judge1_names:
                judge1_names.append(j1)
            if j2 and j2 not in judge2_names:
                judge2_names.append(j2)

        self.txt_judge1.set_items(judge1_names)
        self.txt_judge2.set_items(judge2_names)

        if current_j1 and self.txt_judge1.text() != current_j1:
            self.txt_judge1.setText(current_j1)
        if current_j2 and self.txt_judge2.text() != current_j2:
            self.txt_judge2.setText(current_j2)

    def refresh_judge1_completer(self):
        self.refresh_completers()

    def _set_j2_programmatic(self, val: str, is_auto: bool = False):
        self._suppress_j2_change = True
        self.txt_judge2.setText(val)
        self._auto_filled_j2 = val if is_auto else ""
        self._suppress_j2_change = False

    def _handle_judge2_edited(self, text: str):
        if self._suppress_j2_change:
            return
        # User manually edited Judge 2: clear stale auto-paired message
        if self._auto_filled_j2 and text.strip() != self._auto_filled_j2:
            self._auto_filled_j2 = ""
            self.update_bench_status(
                "แก้ไขชื่อองค์คณะแล้ว — กด 'บันทึกคู่องค์คณะ' หากต้องการจำคู่นี้ไว้ใช้ครั้งต่อไป",
                f"font-size: 13px; color: {COLOR_TEXT_SUBTLE};",
            )

    def handle_judge1_changed(self, text: str):
        j1_clean = text.strip()
        if not j1_clean:
            if self._auto_filled_j2 and self.txt_judge2.text().strip() == self._auto_filled_j2:
                self._set_j2_programmatic("", is_auto=False)
            self.update_bench_status("")
            return

        paired_j2 = storage_service.find_paired_judge(j1_clean)
        if paired_j2:
            self._set_j2_programmatic(paired_j2, is_auto=True)
            self.update_bench_status(
                f"เติมชื่อองค์คณะอัตโนมัติ: {paired_j2}",
                f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 600;",
            )
        else:
            # Clear stale auto-filled Judge 2 when switching to an unpaired Judge 1
            if self._auto_filled_j2 and self.txt_judge2.text().strip() == self._auto_filled_j2:
                self._set_j2_programmatic("", is_auto=False)
            self.update_bench_status(
                "ยังไม่มีการจับคู่สำหรับผู้พิพากษาท่านนี้ (พิมพ์ชื่อองค์คณะแล้วกด 'บันทึกคู่องค์คณะ' ได้)",
                f"font-size: 13px; color: {COLOR_TEXT_SUBTLE};",
            )

    def update_bench_status(self, text: str, style: str = ""):
        if not text:
            self.lbl_bench_status.setVisible(False)
            self.lbl_bench_status.setText("")
        else:
            self.lbl_bench_status.setVisible(True)
            self.lbl_bench_status.setText(text)
            if style:
                self.lbl_bench_status.setStyleSheet(style)

    def handle_save_current_pairing(self):
        j1 = self.txt_judge1.text().strip()
        j2 = self.txt_judge2.text().strip()
        if not j1:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อผู้พิพากษาเจ้าของสำนวน")
            self.txt_judge1.setFocus()
            return
        if not j2:
            QMessageBox.warning(self, "ข้อมูลไม่ครบถ้วน", "กรุณาระบุชื่อผู้พิพากษาองค์คณะ")
            self.txt_judge2.setFocus()
            return

        storage_service.save_or_update_pair(j1, j2)
        self.refresh_completers()
        self._auto_filled_j2 = j2
        self.update_bench_status(
            f"บันทึกคู่องค์คณะ '{j1}' คู่กับ '{j2}' เรียบร้อยแล้ว",
            f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 600;",
        )
        self.pairing_saved.emit(j1, j2)

    def confirm_bench_pair_if_needed(self) -> bool:
        j1 = self.txt_judge1.text().strip()
        j2 = self.txt_judge2.text().strip()

        if not j2 and j1:
            paired = storage_service.find_paired_judge(j1)
            if paired:
                self._set_j2_programmatic(paired, is_auto=True)
                self.update_bench_status(
                    f"เติมชื่อองค์คณะอัตโนมัติ: {paired}",
                    f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 600;",
                )
            return True

        if j1 and j2:
            paired = storage_service.find_paired_judge(j1)
            if not paired or paired != j2:
                box = QMessageBox(self)
                box.setIcon(QMessageBox.Icon.Question)
                box.setWindowTitle("บันทึกการจับคู่องค์คณะ")
                box.setText(
                    f"ยังไม่มีการบันทึกการจับคู่ระหว่าง:\n"
                    f"• เจ้าของสำนวน: {j1}\n"
                    f"• องค์คณะ: {j2}\n\n"
                    f"ท่านต้องการบันทึกคู่องค์คณะนี้ไว้ใช้ในคดีต่อไปหรือไม่?"
                )
                btn_save = box.addButton("บันทึกคู่องค์คณะ", QMessageBox.ButtonRole.AcceptRole)
                btn_skip = box.addButton("ไม่บันทึก", QMessageBox.ButtonRole.RejectRole)
                box.setDefaultButton(btn_save)
                box.exec()
                if box.clickedButton() == btn_save:
                    storage_service.save_or_update_pair(j1, j2)
                    self.refresh_completers()
                    self._auto_filled_j2 = j2
                    self.update_bench_status(
                        f"บันทึกคู่องค์คณะ '{j1}' คู่กับ '{j2}' เรียบร้อยแล้ว",
                        f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 600;",
                    )
                    self.pairing_saved.emit(j1, j2)
        return True

    def get_judges(self) -> Tuple[str, str]:
        return self.txt_judge1.text().strip(), self.txt_judge2.text().strip()

    def set_judges(self, j1: str, j2: str):
        self.txt_judge1.blockSignals(True)
        self.txt_judge1.setText(j1)
        self.txt_judge1.blockSignals(False)
        self._set_j2_programmatic(j2, is_auto=False)

    def load_bench_data(self, row: dict, mapping: dict):
        judge1_col = mapping.get("judge_1_name") or mapping.get("judge_name")
        judge2_col = mapping.get("judge_2_name")

        judge1_val = str(row.get(judge1_col, "")).strip() if (judge1_col and judge1_col in row and row[judge1_col] is not None) else ""
        judge2_val = str(row.get(judge2_col, "")).strip() if (judge2_col and judge2_col in row and row[judge2_col] is not None) else ""

        if not judge1_val:
            for k, v in row.items():
                if v and any(kw in str(k) for kw in ("เจ้าของสำนวน", "ผู้พิพากษา 1", "ผู้พิพากษาคนที่ 1", "ผู้พิพากษา")):
                    judge1_val = str(v).strip()
                    break

        if not judge2_val:
            for k, v in row.items():
                if v and any(kw in str(k) for kw in ("องค์คณะ", "ผู้พิพากษา 2", "ผู้พิพากษาคนที่ 2")):
                    judge2_val = str(v).strip()
                    break

        self.txt_judge1.blockSignals(True)
        self.txt_judge1.setText(judge1_val)
        self.txt_judge1.blockSignals(False)

        if judge2_val:
            self._set_j2_programmatic(judge2_val, is_auto=False)
            self.update_bench_status(
                f"ข้อมูลองค์คณะจากตาราง Excel: {judge2_val}",
                f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 600;",
            )
        elif judge1_val:
            paired = storage_service.find_paired_judge(judge1_val)
            if paired:
                self._set_j2_programmatic(paired, is_auto=True)
                self.update_bench_status(
                    f"เติมชื่อองค์คณะอัตโนมัติ: {paired}",
                    f"font-size: 13px; color: {COLOR_SUCCESS}; font-weight: 600;",
                )
            else:
                self._set_j2_programmatic("", is_auto=False)
                self.update_bench_status(
                    "ยังไม่มีการจับคู่สำหรับผู้พิพากษาท่านนี้ (พิมพ์ชื่อองค์คณะแล้วกด 'บันทึกคู่องค์คณะ' ได้)",
                    f"font-size: 13px; color: {COLOR_TEXT_SUBTLE};",
                )
        else:
            self._set_j2_programmatic("", is_auto=False)
            self.update_bench_status("")
