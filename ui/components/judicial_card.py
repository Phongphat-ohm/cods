"""
Judicial Accent Card Component
Dignified Court Card Frame with an antialiased vertical accent stripe on the left edge.
"""
from typing import Optional
from PySide6.QtWidgets import QWidget, QFrame
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter, QPainterPath, QColor, QPen, QBrush
from ui.theme import COLOR_PRIMARY, COLOR_BORDER_STANDARD, COLOR_SLATE_MUTED


class JudicialAccentCard(QFrame):
    """
    Dignified Court Card Frame with an antialiased vertical accent stripe on the left edge.
    Eliminates Qt's asymmetric border-radius QSS rendering glitches by drawing via QPainter.
    """
    def __init__(
        self,
        stripe_color: str = COLOR_PRIMARY,
        border_color: str = COLOR_BORDER_STANDARD,
        bg_color: str = COLOR_SLATE_MUTED,
        stripe_width: int = 4,
        radius: int = 8,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.stripe_color = QColor(stripe_color)
        self.border_color = QColor(border_color)
        self.bg_color = QColor(bg_color)
        self.stripe_width = stripe_width
        self.radius = radius

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        if w < 4 or h < 4:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)

        # 1. Fill card background
        painter.fillPath(path, QBrush(self.bg_color))

        # 2. Draw outer rounded border first so left stripe sits cleanly inside
        pen = QPen(self.border_color, 1.0)
        painter.setPen(pen)
        painter.drawPath(path)

        # 3. Paint left accent stripe clipped cleanly within rounded card corners
        painter.save()
        painter.setClipPath(path)
        stripe_rect = QRectF(rect.x(), rect.y(), float(self.stripe_width), rect.height())
        painter.fillRect(stripe_rect, self.stripe_color)
        painter.restore()
        painter.end()
