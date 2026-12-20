"""
CODS Tutorial Spotlight Overlay
Interactive spotlight tour and contextual onboarding widget for PySide6.
Darkens background, cuts out a focused viewport around the target widget,
and displays a clean popover card guiding the user through features.
"""

from typing import List, Optional, Callable, Union
from dataclasses import dataclass

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QFrame
)
from PySide6.QtCore import Qt, QPoint, QRect, QRectF, Signal, QEvent
from PySide6.QtGui import QPainter, QPainterPath, QColor, QPen

from services import storage_service, icon_service
from ui.components.judicial_card import JudicialAccentCard
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_BORDER_STANDARD,
    COLOR_BORDER_SUBTLE,
    COLOR_CARD_SURFACE,
    COLOR_TEXT_SUBTLE,
)


@dataclass
class TutorialStep:
    """Defines a single step in a tutorial tour."""
    target: Union[QWidget, Callable[[], Optional[QWidget]]]
    title: str
    description: str
    preferred_position: str = "auto"  # "auto", "bottom", "top", "left", "right"


class TutorialOverlay(QWidget):
    """
    Full-window translucent overlay that creates a spotlight cutout around
    target widgets and displays guided step-by-step instructions.
    """
    tour_finished = Signal(bool)  # emits True if completed, False if skipped

    def __init__(self, parent: QWidget, tutorial_key: str, steps: List[TutorialStep]):
        super().__init__(parent)
        self.tutorial_key = tutorial_key
        self.steps = steps
        self.current_step_idx = 0

        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        if parent:
            self.setGeometry(parent.rect())
            parent.installEventFilter(self)

        self._init_ui()
        self.show_step(0)

    def showEvent(self, event):
        super().showEvent(event)
        # Ensure Esc / arrow keys work immediately without clicking the overlay first
        self.setFocus(Qt.FocusReason.PopupFocusReason)

    def _init_ui(self):
        self.card = JudicialAccentCard(
            stripe_color=COLOR_PRIMARY,
            border_color=COLOR_BORDER_STANDARD,
            bg_color=COLOR_CARD_SURFACE,
            stripe_width=5,
            radius=10,
            parent=self,
        )
        self.card.setMinimumWidth(340)
        self.card.setMaximumWidth(420)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(20, 16, 18, 16)
        card_layout.setSpacing(10)

        # Header Row: Step counter + Close (X)
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        self.step_badge = QLabel("คำแนะนำ 1/1", self.card)
        self.step_badge.setObjectName("docTypeBadge")
        header_layout.addWidget(self.step_badge)
        header_layout.addStretch()

        self.btn_close = QPushButton("", self.card)
        self.btn_close.setIcon(icon_service.get_icon("x", color=COLOR_TEXT_SUBTLE, size=14))
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.setToolTip("ปิดคำแนะนำ (Esc)")
        self.btn_close.clicked.connect(self.skip_tour)
        header_layout.addWidget(self.btn_close)
        card_layout.addLayout(header_layout)

        # Title
        self.lbl_title = QLabel("หัวข้อแนะนำ", self.card)
        self.lbl_title.setObjectName("cardSubTitle")
        self.lbl_title.setWordWrap(True)
        card_layout.addWidget(self.lbl_title)

        # Description
        self.lbl_desc = QLabel("คำอธิบายขั้นตอน...", self.card)
        self.lbl_desc.setObjectName("cardDesc")
        self.lbl_desc.setWordWrap(True)
        card_layout.addWidget(self.lbl_desc)

        # Divider
        divider = QFrame(self.card)
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet(f"border: none; border-top: 1px solid {COLOR_BORDER_SUBTLE}; max-height: 1px;")
        card_layout.addWidget(divider)

        # Bottom Row: Checkbox (default unchecked so closing X doesn't permanently hide tour) + Nav buttons
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 2, 0, 0)
        bottom_layout.setSpacing(8)

        self.chk_dont_show = QCheckBox("ไม่ต้องแสดงอีก", self.card)
        self.chk_dont_show.setChecked(False)
        self.chk_dont_show.setCursor(Qt.CursorShape.PointingHandCursor)
        bottom_layout.addWidget(self.chk_dont_show)
        bottom_layout.addStretch()

        self.btn_back = QPushButton("ย้อนกลับ", self.card)
        self.btn_back.setObjectName("secondaryButtonSmall")
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.clicked.connect(self.prev_step)
        bottom_layout.addWidget(self.btn_back)

        self.btn_next = QPushButton("ถัดไป", self.card)
        self.btn_next.setObjectName("primaryButtonSmall")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(self.next_step)
        bottom_layout.addWidget(self.btn_next)

        card_layout.addLayout(bottom_layout)

    def _get_target_widget(self, step: TutorialStep) -> Optional[QWidget]:
        """Resolve target widget from either a QWidget reference or a callable."""
        if callable(step.target):
            try:
                return step.target()
            except Exception:
                return None
        return step.target

    def show_step(self, idx: int):
        if not self.steps:
            self.skip_tour()
            return

        if idx < 0:
            idx = 0
        if idx >= len(self.steps):
            self.complete_tour()
            return

        self.current_step_idx = idx
        step = self.steps[idx]

        total = len(self.steps)
        self.step_badge.setText(f"คำแนะนำ {idx + 1}/{total}")
        self.lbl_title.setText(step.title)
        self.lbl_desc.setText(step.description)

        self.btn_back.setEnabled(idx > 0)
        if idx == total - 1:
            self.btn_next.setText("เข้าใจแล้ว")
        else:
            self.btn_next.setText("ถัดไป")

        self.update_card_position()
        self.update()

    def update_card_position(self):
        """Position the card smartly relative to the target spotlight cutout without overlapping it."""
        if not self.parent():
            return

        self.setGeometry(self.parent().rect())
        step = self.steps[self.current_step_idx]
        target = self._get_target_widget(step)

        overlay_w = self.width()
        overlay_h = self.height()
        card_w = min(420, max(320, overlay_w - 40))
        self.card.setFixedWidth(card_w)
        self.card.layout().activate()
        card_h = self.card.sizeHint().height()
        self.card.resize(card_w, card_h)

        if not target or not target.isVisible():
            cx = max(20, (overlay_w - card_w) // 2)
            cy = max(20, (overlay_h - card_h) // 2)
            self.card.move(cx, cy)
            return

        target_tl = target.mapToGlobal(QPoint(0, 0))
        overlay_tl = self.mapFromGlobal(target_tl)
        target_rect = QRect(overlay_tl, target.size())

        margin = 16
        pos_pref = step.preferred_position

        space_below = overlay_h - target_rect.bottom() - 20
        space_above = target_rect.top() - 20
        space_right = overlay_w - target_rect.right() - 20
        space_left = target_rect.left() - 20

        candidates = []
        if pos_pref in ("bottom", "top", "right", "left"):
            candidates.append(pos_pref)
        for p in ("bottom", "top", "right", "left"):
            if p not in candidates:
                candidates.append(p)

        chosen = None
        for pos in candidates:
            if pos == "bottom" and space_below >= card_h + margin:
                chosen = ("bottom", target_rect.center().x() - card_w // 2, target_rect.bottom() + margin)
                break
            elif pos == "top" and space_above >= card_h + margin:
                chosen = ("top", target_rect.center().x() - card_w // 2, target_rect.top() - card_h - margin)
                break
            elif pos == "right" and space_right >= card_w + margin:
                chosen = ("right", target_rect.right() + margin, target_rect.center().y() - card_h // 2)
                break
            elif pos == "left" and space_left >= card_w + margin:
                chosen = ("left", target_rect.left() - card_w - margin, target_rect.center().y() - card_h // 2)
                break

        if chosen is not None:
            _, x, y = chosen
        else:
            # Fallback to largest available side
            if space_below >= space_above:
                x = target_rect.center().x() - (card_w // 2)
                y = target_rect.bottom() + margin
            else:
                x = target_rect.center().x() - (card_w // 2)
                y = target_rect.top() - card_h - margin

        x = max(20, min(x, overlay_w - card_w - 20))
        y = max(20, min(y, overlay_h - card_h - 20))
        self.card.move(x, y)

    def paintEvent(self, event):
        """Draw darkened backdrop with rounded rectangular cutout over target."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        full_path = QPainterPath()
        full_path.addRect(QRectF(self.rect()))

        target_rect: Optional[QRect] = None
        if self.steps and self.current_step_idx < len(self.steps):
            step = self.steps[self.current_step_idx]
            target = self._get_target_widget(step)
            if target and target.isVisible():
                target_tl = target.mapToGlobal(QPoint(0, 0))
                overlay_tl = self.mapFromGlobal(target_tl)
                target_rect = QRect(overlay_tl, target.size())

        if target_rect and target_rect.isValid():
            pad = 6
            cutout_rect = target_rect.adjusted(-pad, -pad, pad, pad)
            cutout_path = QPainterPath()
            cutout_path.addRoundedRect(QRectF(cutout_rect), 8, 8)
            full_path = full_path.subtracted(cutout_path)

        painter.fillPath(full_path, QColor(15, 23, 42, 180))

        if target_rect and target_rect.isValid():
            pad = 6
            cutout_rect = target_rect.adjusted(-pad, -pad, pad, pad)
            highlight_pen = QPen(QColor(147, 197, 253, 240), 2)
            highlight_pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(highlight_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(cutout_rect), 8, 8)

        painter.end()

    def next_step(self):
        if self.current_step_idx < len(self.steps) - 1:
            self.show_step(self.current_step_idx + 1)
        else:
            self.complete_tour()

    def prev_step(self):
        if self.current_step_idx > 0:
            self.show_step(self.current_step_idx - 1)

    def skip_tour(self):
        if self.chk_dont_show.isChecked():
            storage_service.mark_tutorial_completed(self.tutorial_key, True)
        self.tour_finished.emit(False)
        self.close_and_cleanup()

    def complete_tour(self):
        # Completing the full tour marks it seen automatically (or when checked)
        storage_service.mark_tutorial_completed(self.tutorial_key, True)
        self.tour_finished.emit(True)
        self.close_and_cleanup()

    def close_and_cleanup(self):
        if self.parent():
            self.parent().removeEventFilter(self)
        self.hide()
        self.deleteLater()

    def eventFilter(self, watched, event):
        if watched == self.parent():
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
                self.setGeometry(self.parent().rect())
                self.update_card_position()
                self.update()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.skip_tour()
            event.accept()
        elif key in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.next_step()
            event.accept()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Backspace):
            self.prev_step()
            event.accept()
        else:
            super().keyPressEvent(event)
