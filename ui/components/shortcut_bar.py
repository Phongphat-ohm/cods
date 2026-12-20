"""
Shortcut Tip Bar Component for CODS
Displays clean, responsive keyboard shortcut hints at the bottom of the workspace.
"""

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, Signal
from services.icon_service import get_icon
from ui.theme import COLOR_PRIMARY


class ShortcutBadge(QFrame):
    """Non-interactive shortcut key + label hint."""

    def __init__(self, key_text: str, desc_text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("shortcutBadgePill")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 4, 2)
        layout.setSpacing(5)

        self.lbl_key = QLabel(key_text)
        self.lbl_key.setObjectName("shortcutKeyBadge")

        self.lbl_desc = QLabel(desc_text)
        self.lbl_desc.setObjectName("shortcutDescText")

        layout.addWidget(self.lbl_key)
        layout.addWidget(self.lbl_desc)


class ShortcutTipBar(QFrame):
    """Bottom persistent status bar presenting workflow keyboard shortcut tips."""

    shortcuts_dialog_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("shortcutTipBar")
        self.setMinimumHeight(36)
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 4, 14, 4)
        layout.setSpacing(10)

        lbl_tip = QLabel("คีย์ลัด:")
        lbl_tip.setObjectName("shortcutLeadLabel")
        layout.addWidget(lbl_tip)

        # Essential shortcuts (always visible)
        self.badge_open = ShortcutBadge("Ctrl+O", "เปิด Excel")
        layout.addWidget(self.badge_open)

        self.badge_find = ShortcutBadge("Ctrl+F", "ค้นหาคดี")
        layout.addWidget(self.badge_find)

        self.badge_tab = ShortcutBadge("Alt+←/→", "สลับแท็บฟอร์ม")
        layout.addWidget(self.badge_tab)

        self.badge_save = ShortcutBadge("Ctrl+S", "สร้าง Word")
        layout.addWidget(self.badge_save)

        # Secondary shortcuts (auto-hide on narrow viewports to prevent horizontal clipping)
        self.badge_tpl = ShortcutBadge("Ctrl+T", "แม่แบบย่อหน้า")
        layout.addWidget(self.badge_tpl)

        self.badge_bench = ShortcutBadge("Ctrl+B", "คู่องค์คณะ")
        layout.addWidget(self.badge_bench)

        self._secondary_badges = [self.badge_tpl, self.badge_bench]

        layout.addStretch()

        btn_all = QPushButton("คีย์ลัดทั้งหมด (F1)")
        btn_all.setObjectName("shortcutHelpButton")
        btn_all.setIcon(get_icon("help-circle", color=COLOR_PRIMARY, size=13))
        btn_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_all.setToolTip("แสดงคู่มือคีย์ลัดทั้งหมด (กด F1)")
        btn_all.clicked.connect(self.shortcuts_dialog_requested.emit)
        layout.addWidget(btn_all)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        show_secondary = self.width() >= 960
        for badge in self._secondary_badges:
            badge.setVisible(show_secondary)
