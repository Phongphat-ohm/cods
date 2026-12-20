"""
Clickable CheckBox Component
QCheckBox where clicking anywhere inside its bounding area toggles state and emits clicked(bool).
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox


class ClickableOnlineCheckBox(QCheckBox):
    """QCheckBox where clicking anywhere inside its area toggles state and emits clicked(bool)."""

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setDown(True)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.isDown():
                self.setDown(False)
                pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
                if self.rect().contains(pos):
                    self.click()
            event.accept()
            return
        super().mouseReleaseEvent(event)
