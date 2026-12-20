"""
Base Modal Dialog Component for CODS
Provides unified header/footer structure, screen-safe sizing (1366x768 @ 125% DPI),
Enter-key autoDefault protection, and consistent Thai judicial confirmation helpers.
"""

from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QMessageBox, QApplication
)
from PySide6.QtCore import Qt
from services.icon_service import get_app_logo_icon, get_pixmap
from ui.theme import COLOR_PRIMARY


def confirm_destructive(
    parent: Optional[QWidget],
    title: str,
    message: str,
    confirm_label: str = "ยืนยันการลบ",
    cancel_label: str = "ยกเลิก",
) -> bool:
    """Display a Thai confirmation dialog with Cancel as the safe default button."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(title)
    box.setText(message)
    btn_confirm = box.addButton(confirm_label, QMessageBox.ButtonRole.DestructiveRole)
    btn_cancel = box.addButton(cancel_label, QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(btn_cancel)
    box.exec()
    return box.clickedButton() == btn_confirm


def confirm_action(
    parent: Optional[QWidget],
    title: str,
    message: str,
    confirm_label: str = "ยืนยัน",
    cancel_label: str = "ยกเลิก",
    default_cancel: bool = False,
) -> bool:
    """Display a standard Thai question dialog with explicit action buttons."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(title)
    box.setText(message)
    btn_confirm = box.addButton(confirm_label, QMessageBox.ButtonRole.AcceptRole)
    btn_cancel = box.addButton(cancel_label, QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(btn_cancel if default_cancel else btn_confirm)
    box.exec()
    return box.clickedButton() == btn_confirm


class BaseModalDialog(QDialog):
    """
    Standardized modal dialog base class:
    - Applies official CODS window icon automatically
    - Provides build_header() and build_footer() using theme.py objectNames
    - Prevents QDialog autoDefault trap where Enter triggers Cancel/Skip/Chip buttons
    - Clamps window dimensions to available screen geometry (safe for 1366x768 @ 125% DPI)
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowIcon(get_app_logo_icon())
        self.setSizeGripEnabled(True)

    def build_header(
        self,
        title: str,
        subtitle: str = "",
        icon_name: Optional[str] = None,
        right_widget: Optional[QWidget] = None,
    ) -> QFrame:
        header = QFrame(self)
        header.setObjectName("dialogHeader")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(22, 14, 22, 14)
        h_lay.setSpacing(12)

        if icon_name:
            ic_lbl = QLabel()
            ic_lbl.setPixmap(get_pixmap(icon_name, color=COLOR_PRIMARY, size=22))
            ic_lbl.setFixedSize(26, 26)
            ic_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            h_lay.addWidget(ic_lbl)

        v_text = QVBoxLayout()
        v_text.setSpacing(2)
        lbl_title = QLabel(title)
        lbl_title.setObjectName("dialogTitle")
        lbl_title.setWordWrap(True)
        v_text.addWidget(lbl_title)

        if subtitle:
            lbl_sub = QLabel(subtitle)
            lbl_sub.setObjectName("dialogSubtitle")
            lbl_sub.setWordWrap(True)
            v_text.addWidget(lbl_sub)

        h_lay.addLayout(v_text, 1)

        if right_widget is not None:
            h_lay.addWidget(right_widget, 0, Qt.AlignmentFlag.AlignVCenter)

        return header

    def build_footer(self) -> tuple[QFrame, QHBoxLayout]:
        footer = QFrame(self)
        footer.setObjectName("dialogFooter")
        f_lay = QHBoxLayout(footer)
        f_lay.setContentsMargins(22, 12, 22, 12)
        f_lay.setSpacing(10)
        return footer, f_lay

    def configure_dialog_buttons(self, primary_btn: Optional[QPushButton] = None):
        """Disable autoDefault on all non-primary buttons so pressing Enter never triggers Cancel/Skip/Chips."""
        for btn in self.findChildren(QPushButton):
            if btn is primary_btn:
                btn.setAutoDefault(True)
                btn.setDefault(True)
            else:
                btn.setAutoDefault(False)
                btn.setDefault(False)

    def clamp_to_screen(self, pref_w: int, pref_h: int, min_w: int = 440, min_h: int = 340):
        """Resize dialog safely within the active screen's available geometry."""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            max_w = max(min_w, avail.width() - 48)
            max_h = max(min_h, avail.height() - 48)
            w = min(pref_w, max_w)
            h = min(pref_h, max_h)
            self.setMinimumSize(min(min_w, max_w), min(min_h, max_h))
            self.resize(w, h)
        else:
            self.setMinimumSize(min_w, min_h)
            self.resize(pref_w, pref_h)
