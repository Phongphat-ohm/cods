"""
CODSSplashScreen - Clean Judicial Splash & Startup Loading Screen
Displays instantaneous visual feedback, branding, and initialization progress
with DPI-safe pixel sizing and accessible contrast.
"""

import os
import sys

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QFrame, QGraphicsDropShadowEffect, QApplication
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPixmap

from constants import APP_NAME, APP_VERSION
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_SUBTLE,
    COLOR_CARD_SURFACE,
    COLOR_BORDER_STANDARD,
    COLOR_SLATE_HOVER,
    FONT_FAMILY_CSS,
)


def _get_splash_logo_pixmap(size: int = 60) -> QPixmap:
    """Fast direct PNG loader without initializing vector SVG rendering engines."""
    bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    candidates = [
        os.path.join(bundle_dir, "logo.png"),
        os.path.join(os.getcwd(), "logo.png"),
        os.path.join(os.path.dirname(__file__), "..", "..", "logo.png"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            pix = QPixmap(p)
            if not pix.isNull():
                return pix.scaled(
                    size, size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
    return QPixmap()


class CODSSplashScreen(QWidget):
    """Frameless, DPI-safe judicial splash screen."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, False)

        self.setMinimumSize(520, 290)
        self.init_ui()
        self.adjustSize()
        self.center_on_screen()

    def center_on_screen(self):
        """Center the splash window on the primary screen."""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geom = screen.availableGeometry()
            x = (screen_geom.width() - self.width()) // 2 + screen_geom.x()
            y = (screen_geom.height() - self.height()) // 2 + screen_geom.y()
            self.move(x, y)

    def init_ui(self):
        # Generous margins prevent drop-shadow clipping on all sides
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(24, 20, 24, 32)

        self.card = QFrame()
        self.card.setObjectName("SplashCard")
        self.card.setStyleSheet(f"""
            QFrame#SplashCard {{
                background-color: {COLOR_CARD_SURFACE};
                border: 1px solid {COLOR_BORDER_STANDARD};
                border-radius: 14px;
                font-family: {FONT_FAMILY_CSS};
            }}
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setColor(QColor(15, 23, 42, 38))
        shadow.setOffset(0, 6)
        self.card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(26, 22, 26, 20)
        card_layout.setSpacing(12)

        # Top Section: Logo & Identity
        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        logo_lbl = QLabel()
        logo_pix = _get_splash_logo_pixmap(60)
        if not logo_pix.isNull():
            logo_lbl.setPixmap(logo_pix)
        logo_lbl.setFixedSize(60, 60)
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_row.addWidget(logo_lbl)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(3)

        title_row = QHBoxLayout()
        title_lbl = QLabel(APP_NAME)
        title_lbl.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {COLOR_PRIMARY};")
        ver_lbl = QLabel(f"รุ่น {APP_VERSION}")
        ver_lbl.setStyleSheet(f"color: {COLOR_TEXT_SUBTLE}; font-size: 13px; font-weight: 500;")
        title_row.addWidget(title_lbl)
        title_row.addSpacing(8)
        title_row.addWidget(ver_lbl)
        title_row.addStretch()

        subtitle_th = QLabel("ระบบจัดทำรายงานกระบวนพิจารณา คำพิพากษาตามยอม และรายงานเจ้าหน้าที่")
        subtitle_th.setStyleSheet(f"font-size: 13px; color: {COLOR_TEXT_MUTED};")
        subtitle_th.setWordWrap(True)

        text_layout.addLayout(title_row)
        text_layout.addWidget(subtitle_th)
        top_row.addLayout(text_layout, 1)

        card_layout.addLayout(top_row)
        card_layout.addSpacing(4)

        # Progress Status Row
        status_row = QHBoxLayout()
        self.status_lbl = QLabel("กำลังเตรียมความพร้อมของระบบ...")
        self.status_lbl.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-size: 13px; font-weight: 500;")

        self.percent_lbl = QLabel("0%")
        self.percent_lbl.setStyleSheet(f"color: {COLOR_PRIMARY}; font-size: 13px; font-weight: 600;")

        status_row.addWidget(self.status_lbl)
        status_row.addStretch()
        status_row.addWidget(self.percent_lbl)
        card_layout.addLayout(status_row)

        # Clean flat Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {COLOR_SLATE_HOVER};
                border: none;
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background-color: {COLOR_PRIMARY};
                border-radius: 4px;
            }}
        """)
        card_layout.addWidget(self.progress_bar)

        # Real-time detail line (shows actual counts / active page / template health)
        self.detail_lbl = QLabel("กำลังเตรียมระบบ...")
        self.detail_lbl.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 12px;")
        self.detail_lbl.setWordWrap(True)
        card_layout.addWidget(self.detail_lbl)

        # Accessible Footer Notice (WCAG AA contrast)
        footer_lbl = QLabel("ระบบสนับสนุนงานห้องพิจารณาคดี ศาลยุติธรรม • ทำงานแบบออฟไลน์ภายในเครื่อง")
        footer_lbl.setStyleSheet(f"color: {COLOR_TEXT_SUBTLE}; font-size: 12px;")
        footer_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(footer_lbl)

        outer_layout.addWidget(self.card)

    def set_progress(self, percent: int, message: str = "", detail: str = ""):
        """Update progress percentage (0-100), main step message, and real detail summary."""
        clamped = max(0, min(100, int(percent)))
        self.progress_bar.setValue(clamped)
        self.percent_lbl.setText(f"{clamped}%")
        if message:
            self.status_lbl.setText(message)
        if detail:
            self.detail_lbl.setText(detail)
        self.repaint()
        QApplication.processEvents()

    def finish(self, main_window=None):
        """Immediately hide, close, and dispose the splash screen before raising main window."""
        self.hide()
        self.close()
        self.deleteLater()
        if main_window is not None:
            if not main_window.isVisible():
                main_window.showMaximized()
            elif main_window.isMinimized():
                main_window.showNormal()
            main_window.raise_()
            main_window.activateWindow()
