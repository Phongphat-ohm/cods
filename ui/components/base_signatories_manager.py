"""
Base Signatories Manager & Shared FlowLayout Component
Consolidates shared UI structure, preset chips, drag-and-drop list, CRUD controls,
and court-tradition sorting for SignatoriesManagerWidget and OnlineSignatoriesManagerWidget.
"""
from typing import List, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QMessageBox, QAbstractItemView, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize, QRect, QPoint
from services.icon_service import get_icon
from services import storage_service
from constants import ROLE_WEIGHTS
from ui.components.draggable_list import DraggableListWidget
from ui.theme import COLOR_PRIMARY, COLOR_DANGER, COLOR_TEXT_SUBTLE


class FlowLayout(QLayout):
    """Left-to-right layout that wraps widgets to the next row like CSS flex-wrap."""

    def __init__(self, parent=None, margin: int = 0, h_spacing: int = 6, v_spacing: int = 6):
        super().__init__(parent)
        self._items = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        parent_w = self.parentWidget().width() if self.parentWidget() and self.parentWidget().width() > 0 else 600
        h = self.heightForWidth(parent_w)
        min_s = self.minimumSize()
        return QSize(max(min_s.width(), parent_w), max(min_s.height(), h))

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        effective = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0
        for item in self._items:
            hint = item.sizeHint()
            nx = x + hint.width() + self._h_spacing
            if nx - self._h_spacing > effective.right() + 1 and line_height > 0:
                x = effective.x()
                y = y + line_height + self._v_spacing
                nx = x + hint.width() + self._h_spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = nx
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y() + m.bottom()


SORTED_ROLE_WEIGHT_KEYS = sorted(ROLE_WEIGHTS.keys(), key=len, reverse=True)


def get_court_tradition_weight(role_name: str) -> int:
    """Calculate sorting weight according to Thai Court tradition (longest key first)."""
    cleaned = role_name.strip()
    if cleaned in ROLE_WEIGHTS:
        return ROLE_WEIGHTS[cleaned]
    for key in SORTED_ROLE_WEIGHT_KEYS:
        if key in cleaned:
            return ROLE_WEIGHTS[key]
    return 99


class BaseSignatoriesManager(QFrame):
    """Shared base widget for managing court attendees and signatories."""

    changed = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("signatoriesBox")
        self.signatories: List = []
        self.init_ui()

    # Subclass hooks
    def _get_section_title(self) -> str:
        return "รายชื่อผู้มาศาลและผู้ลงลายมือชื่อท้ายรายงาน"

    def _get_preview_title(self) -> str:
        return "ตัวอย่างข้อความสรุปผู้มาศาล (จะปรากฏในรายงานกระบวนพิจารณา)"

    def _get_drag_tip(self) -> str:
        return "คลิกค้างแล้วลากเพื่อสลับลำดับ หรือใช้ปุ่มเลื่อนขึ้น / เลื่อนลง (กด Alt+↑/↓ ได้)"

    def _build_extra_top_widgets(self, parent_layout: QVBoxLayout):
        """Optional hook for extra top widgets (e.g. online meeting platform selector)."""
        pass

    def _build_custom_bar_extra(self, custom_bar: QHBoxLayout):
        """Optional hook for extra controls in the custom input bar (e.g. online checkbox)."""
        pass

    def _on_preset_chip_clicked(self, role: str):
        raise NotImplementedError

    def _populate_list_items(self):
        raise NotImplementedError

    def _update_preview_text(self):
        raise NotImplementedError

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Title & Controls
        top_row = QHBoxLayout()
        lbl_title = QLabel(self._get_section_title())
        lbl_title.setObjectName("sectionHeaderTitle")
        top_row.addWidget(lbl_title)
        top_row.addStretch()

        btn_sort = QPushButton("เรียงตามธรรมเนียมศาล")
        btn_sort.setObjectName("secondaryButtonSmall")
        btn_sort.setIcon(get_icon("scale", color=COLOR_PRIMARY, size=14))
        btn_sort.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_sort.setToolTip("จัดลำดับ: โจทก์ › ทนายโจทก์ › จำเลย › ทนายจำเลย")
        btn_sort.clicked.connect(self.sort_by_court_tradition)
        top_row.addWidget(btn_sort)

        btn_clear = QPushButton("ล้างทั้งหมด")
        btn_clear.setObjectName("secondaryButtonSmall")
        btn_clear.setIcon(get_icon("trash", color=COLOR_TEXT_SUBTLE, size=14))
        btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_clear.clicked.connect(self.clear_all)
        top_row.addWidget(btn_clear)

        layout.addLayout(top_row)

        # Optional subclass section (e.g., online platform box)
        self._build_extra_top_widgets(layout)

        # Preset Role Chips
        v_chips = QVBoxLayout()
        v_chips.setSpacing(6)

        chips_head = QHBoxLayout()
        lbl_chips_title = QLabel("ปุ่มเพิ่มด่วน (บทบาทผู้มาศาลที่ใช้ประจำ)")
        lbl_chips_title.setObjectName("fieldLabel")
        chips_head.addWidget(lbl_chips_title)
        chips_head.addStretch()

        btn_manage_roles = QPushButton("จัดการบทบาท")
        btn_manage_roles.setObjectName("secondaryButtonSmall")
        btn_manage_roles.setIcon(get_icon("settings", color=COLOR_PRIMARY, size=14))
        btn_manage_roles.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manage_roles.setToolTip("เพิ่ม แก้ไข ลบ หรือจัดเรียงปุ่มบทบาทผู้มาศาล")
        btn_manage_roles.clicked.connect(self.open_role_manager)
        chips_head.addWidget(btn_manage_roles)
        v_chips.addLayout(chips_head)

        self.chips_container = QWidget()
        sp = self.chips_container.sizePolicy()
        sp.setHeightForWidth(True)
        self.chips_container.setSizePolicy(sp)
        self.chips_layout = FlowLayout(self.chips_container, margin=0, h_spacing=6, v_spacing=6)
        v_chips.addWidget(self.chips_container)
        layout.addLayout(v_chips)

        # Custom Role Input Bar
        custom_bar = QHBoxLayout()
        custom_bar.setSpacing(8)
        self.txt_custom_role = QLineEdit()
        self.txt_custom_role.setPlaceholderText("พิมพ์ตำแหน่งหรือชื่อผู้มาศาลเพิ่มเติม เช่น นายสมหวัง (พยานโจทก์)...")
        self.txt_custom_role.returnPressed.connect(self.add_custom_role)
        custom_bar.addWidget(self.txt_custom_role, 1)

        self._build_custom_bar_extra(custom_bar)

        btn_add_custom = QPushButton("เพิ่มเข้าลำดับ")
        btn_add_custom.setObjectName("primaryButtonSmall")
        btn_add_custom.setIcon(get_icon("plus", color="#ffffff", size=14))
        btn_add_custom.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add_custom.clicked.connect(self.add_custom_role)
        custom_bar.addWidget(btn_add_custom)

        self.btn_update_custom = QPushButton("แทนที่รายการที่เลือก")
        self.btn_update_custom.setObjectName("secondaryButtonSmall")
        self.btn_update_custom.setIcon(get_icon("check", color=COLOR_PRIMARY, size=14))
        self.btn_update_custom.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_update_custom.setToolTip("นำข้อความในช่องกรอกไปแทนที่รายการที่เลือกอยู่ในขณะนี้")
        self.btn_update_custom.setEnabled(False)
        self.btn_update_custom.clicked.connect(self.update_custom_role)
        custom_bar.addWidget(self.btn_update_custom)
        layout.addLayout(custom_bar)

        # List & Action Controls
        list_container = QHBoxLayout()
        list_container.setSpacing(10)

        self.list_widget = DraggableListWidget()
        self.list_widget.setObjectName("signatoriesList")
        self.list_widget.setMinimumHeight(200)
        self.list_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_widget.currentRowChanged.connect(self.update_control_buttons)
        self.list_widget.itemDoubleClicked.connect(self.edit_selected)
        self.list_widget.order_changed.connect(self.sync_from_list)
        self.list_widget.edit_requested.connect(self.edit_selected)
        self.list_widget.delete_requested.connect(self.delete_selected)
        list_container.addWidget(self.list_widget, 1)

        actions_vbox = QVBoxLayout()
        actions_vbox.setSpacing(6)
        actions_vbox.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.btn_edit = QPushButton("แก้ไขรายการ")
        self.btn_edit.setObjectName("secondaryButtonSmall")
        self.btn_edit.setIcon(get_icon("edit", color=COLOR_PRIMARY, size=14))
        self.btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_edit.setToolTip("แก้ไขข้อความในรายการที่เลือก (Enter / F2 / ดับเบิลคลิก)")
        self.btn_edit.clicked.connect(self.edit_selected)
        actions_vbox.addWidget(self.btn_edit)

        self.btn_up = QPushButton("เลื่อนขึ้น")
        self.btn_up.setObjectName("secondaryButtonSmall")
        self.btn_up.setIcon(get_icon("chevron-up", color=COLOR_PRIMARY, size=14))
        self.btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_up.setToolTip("เลื่อนลำดับขึ้น (Alt+↑)")
        self.btn_up.clicked.connect(self.move_up)
        actions_vbox.addWidget(self.btn_up)

        self.btn_down = QPushButton("เลื่อนลง")
        self.btn_down.setObjectName("secondaryButtonSmall")
        self.btn_down.setIcon(get_icon("chevron-down", color=COLOR_PRIMARY, size=14))
        self.btn_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_down.setToolTip("เลื่อนลำดับลง (Alt+↓)")
        self.btn_down.clicked.connect(self.move_down)
        actions_vbox.addWidget(self.btn_down)

        self.btn_del = QPushButton("ลบรายการ")
        self.btn_del.setObjectName("dangerButtonSmall")
        self.btn_del.setIcon(get_icon("trash", color=COLOR_DANGER, size=14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.setToolTip("ลบรายการที่เลือก (Delete)")
        self.btn_del.clicked.connect(self.delete_selected)
        actions_vbox.addWidget(self.btn_del)

        list_container.addLayout(actions_vbox)
        layout.addLayout(list_container, 1)

        lbl_drag_tip = QLabel(self._get_drag_tip())
        lbl_drag_tip.setObjectName("helperText")
        lbl_drag_tip.setWordWrap(True)
        layout.addWidget(lbl_drag_tip)

        # Real-time preview callout
        preview_box = QFrame()
        preview_box.setObjectName("previewCalloutBox")
        preview_layout = QVBoxLayout(preview_box)
        preview_layout.setContentsMargins(12, 8, 12, 8)
        preview_layout.setSpacing(3)

        lbl_pv_title = QLabel(self._get_preview_title())
        lbl_pv_title.setObjectName("fieldLabel")
        preview_layout.addWidget(lbl_pv_title)

        self.lbl_preview_sentence = QLabel("")
        self.lbl_preview_sentence.setObjectName("cardDesc")
        self.lbl_preview_sentence.setWordWrap(True)
        preview_layout.addWidget(self.lbl_preview_sentence)
        layout.addWidget(preview_box)

        self.txt_custom_role.textChanged.connect(lambda _t: self.update_control_buttons())

        self.refresh_chips()
        self.refresh_ui()

    def refresh_chips(self):
        """Rebuild quick-add role chips from SQLite."""
        while self.chips_layout.count():
            item = self.chips_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        roles = [r.get("role", "") for r in storage_service.load_preset_roles() if r.get("role")]
        if not roles:
            lbl_empty = QLabel("ยังไม่มีปุ่มบทบาทด่วน กด 'จัดการบทบาท' เพื่อเพิ่มบทบาทที่ใช้ประจำ")
            lbl_empty.setObjectName("helperText")
            self.chips_layout.addWidget(lbl_empty)
            return

        for role in roles:
            btn_role = QPushButton(role)
            btn_role.setObjectName("tagButton")
            btn_role.setIcon(get_icon("plus", color=COLOR_PRIMARY, size=12))
            btn_role.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_role.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            btn_role.clicked.connect(lambda _, r=role: self._on_preset_chip_clicked(r))
            self.chips_layout.addWidget(btn_role)

    def open_role_manager(self):
        from ui.dialogs.signatory_role_manager_dialog import SignatoryRoleManagerDialog
        dlg = SignatoryRoleManagerDialog(self)
        dlg.exec()
        self.refresh_chips()

    def refresh_ui(self):
        curr_row = self.list_widget.currentRow()
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        self._populate_list_items()
        self.list_widget.blockSignals(False)

        if 0 <= curr_row < len(self.signatories):
            self.list_widget.setCurrentRow(curr_row)
        elif self.signatories:
            self.list_widget.setCurrentRow(0)

        self._update_preview_text()
        self.update_control_buttons()
        self.changed.emit()

    def update_control_buttons(self):
        """Update button enabled states WITHOUT overwriting txt_custom_role or chk_new_online."""
        r = self.list_widget.currentRow()
        has_sel = 0 <= r < len(self.signatories)
        self.btn_up.setEnabled(has_sel and r > 0)
        self.btn_down.setEnabled(has_sel and r < len(self.signatories) - 1)
        self.btn_edit.setEnabled(has_sel)
        self.btn_del.setEnabled(has_sel)
        self.btn_update_custom.setEnabled(has_sel and bool(self.txt_custom_role.text().strip()))

    def move_up(self):
        r = self.list_widget.currentRow()
        if r > 0:
            self.signatories[r], self.signatories[r - 1] = self.signatories[r - 1], self.signatories[r]
            self.refresh_ui()
            self.list_widget.setCurrentRow(r - 1)

    def move_down(self):
        r = self.list_widget.currentRow()
        if 0 <= r < len(self.signatories) - 1:
            self.signatories[r], self.signatories[r + 1] = self.signatories[r + 1], self.signatories[r]
            self.refresh_ui()
            self.list_widget.setCurrentRow(r + 1)

    def delete_selected(self):
        r = self.list_widget.currentRow()
        if 0 <= r < len(self.signatories):
            self.signatories.pop(r)
            self.refresh_ui()

    def clear_all(self):
        if not self.signatories:
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("ยืนยันการล้างรายชื่อ")
        box.setText("ท่านต้องการล้างรายชื่อผู้มาศาลทั้งหมดหรือไม่?")
        btn_confirm = box.addButton("ล้างทั้งหมด", QMessageBox.ButtonRole.DestructiveRole)
        btn_cancel = box.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(btn_cancel)
        box.exec()
        if box.clickedButton() == btn_confirm:
            self.signatories = []
            self.refresh_ui()
