"""
Theme and Styling Module for CODS (Court Official Document System)
Font: Kanit (Loaded natively for high legibility across all Windows displays)
Refined Judicial Slate & Deep Amethyst Design System (WCAG 2.1 AA Compliant)
"""

import os
from PySide6.QtGui import QFont, QFontDatabase

# ==============================================================================
# Design Tokens: Refined Judicial Slate & Deep Amethyst
# ==============================================================================
# Primary Brand (Disciplined Deep Amethyst for CTAs & Active States)
COLOR_PRIMARY = "#4c1d95"           # Amethyst Deep
COLOR_PRIMARY_HOVER = "#5b21b6"     # Amethyst Royal (Hover)
COLOR_PRIMARY_PRESSED = "#3b0764"   # Amethyst Night (Pressed)
COLOR_SURFACE_TINT = "#f5f3ff"      # Subtle Amethyst Tint (Active items only)
COLOR_LIGHT_BORDER = "#ddd6fe"      # Light Amethyst Border

# High-Contrast Accessible Focus Rings (WCAG 2.1 >= 3:1 Non-Text Contrast)
COLOR_FOCUS_RING = "#2563eb"        # Royal Blue ring on light surfaces (5.1:1)
COLOR_FOCUS_ON_DARK = "#93c5fd"     # Sky Blue ring on #4c1d95 buttons (9.4:1)

# Neutral / Slate Surfaces (WCAG 2.1 AA/AAA Compliant)
COLOR_TEXT_MAIN = "#0f172a"         # Slate 900 (Main text, 16.1:1 AAA)
COLOR_TEXT_MUTED = "#334155"        # Slate 700 (Secondary text, 9.6:1 AAA)
COLOR_TEXT_SUBTLE = "#475569"       # Slate 600 (Captions/Hints, 7.0:1 AA)
COLOR_TEXT_DISABLED = "#94a3b8"     # Slate 400 (Disabled controls)
COLOR_BORDER_STANDARD = "#cbd5e1"   # Slate 300 (Standard borders, gridlines)
COLOR_BORDER_HOVER = "#94a3b8"      # Slate 400 (Hover borders)
COLOR_SCROLLBAR_HANDLE = "#64748b"  # Slate 500 (Scrollbar handle, >= 3.8:1 WCAG 2.1 AA)
COLOR_CARD_SURFACE = "#ffffff"      # Pure white surface
COLOR_SLATE_MUTED = "#f8fafc"       # Slate 50 (Sidebar, subtle surfaces)
COLOR_BORDER_SUBTLE = "#e2e8f0"     # Slate 200 (Dividers, card outlines)
COLOR_SLATE_HOVER = "#f1f5f9"       # Slate 100 (Hover fills, table headers)

# Semantic Status (WCAG 2.1 AA Compliant)
COLOR_SUCCESS = "#15803d"           # Forest Green (>= 4.5:1)
COLOR_SUCCESS_BG = "#f0fdf4"        # Green 50
COLOR_SUCCESS_BORDER = "#bbf7d0"    # Green 200
COLOR_DANGER = "#b91c1c"            # Crimson Red (>= 4.5:1)
COLOR_DANGER_HOVER = "#991b1b"      # Red 800
COLOR_DANGER_DARK = "#7f1d1d"       # Red 900 (Deep error body text)
COLOR_DANGER_BG = "#fef2f2"         # Red 50
COLOR_DANGER_BORDER = "#fecaca"     # Red 200
COLOR_WARNING = "#b45309"           # Amber 700 (>= 4.5:1)
COLOR_WARNING_DARK = "#92400e"      # Amber 800 (Warning headings)
COLOR_WARNING_TEXT = "#78350f"      # Amber 900 (Warning body text)
COLOR_WARNING_BG = "#fffbeb"        # Amber 50
COLOR_WARNING_SUBTLE = "#fef3c7"    # Amber 100 (Warning table headers)
COLOR_WARNING_BORDER = "#fde68a"    # Amber 200
COLOR_INFO = "#0369a1"              # Judicial Sky Blue (>= 4.7:1)
COLOR_INFO_BG = "#f0f9ff"           # Sky 50
COLOR_INFO_BORDER = "#bae6fd"       # Sky 200

FONT_FAMILY_CSS = "'Kanit', 'Sarabun', 'Segoe UI', 'Tahoma', sans-serif"


def load_application_fonts() -> bool:
    """
    Load bundled Kanit font weights into Qt Font Database with Regular priority.
    Loads only the weights used by the UI for faster startup.
    Returns True if at least one font file was loaded successfully.
    """
    from services.storage_service import get_fonts_dir
    fonts_dir = get_fonts_dir()
    loaded_any = False
    if fonts_dir and os.path.exists(fonts_dir):
        # Regular MUST be loaded first so Qt uses Regular (400) as default weight
        core_files = [
            "Kanit-Regular.ttf",
            "Kanit-Medium.ttf",
            "Kanit-SemiBold.ttf",
            "Kanit-Bold.ttf",
            "Kanit-Italic.ttf",
        ]
        for fname in core_files:
            fpath = os.path.join(fonts_dir, fname)
            if os.path.exists(fpath):
                font_id = QFontDatabase.addApplicationFont(fpath)
                if font_id != -1:
                    loaded_any = True
    return loaded_any


def get_default_font(size: int = 11) -> QFont:
    """Return default application font with Kanit family and Thai fallback chain."""
    font = QFont()
    font.setFamilies(["Kanit", "Sarabun", "Segoe UI", "Tahoma"])
    font.setPointSize(size)
    font.setWeight(QFont.Weight.Normal)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    return font


def _get_checkbox_check_icon_url() -> str:
    """Resolve forward-slash path to white checkmark SVG for QCheckBox indicator QSS."""
    import sys
    import tempfile

    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidate = os.path.join(base_dir, "assets", "icons", "check-white.svg")
    if os.path.exists(candidate):
        return candidate.replace("\\", "/")

    # Fallback: write into temp dir so QSS always renders a crisp check icon offline
    fallback = os.path.join(tempfile.gettempdir(), "cods_check_white.svg")
    if not os.path.exists(fallback):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
            'fill="none" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round">'
            '<polyline points="20 6 9 17 4 12"></polyline></svg>'
        )
        try:
            with open(fallback, "w", encoding="utf-8") as f:
                f.write(svg)
        except OSError:
            return ""
    return fallback.replace("\\", "/")


def get_application_stylesheet() -> str:
    """
    Return the Refined Judicial Slate & Deep Amethyst QSS stylesheet
    interpolated directly from COLOR_* design tokens.
    """
    check_icon_url = _get_checkbox_check_icon_url()
    check_image_rule = f'image: url("{check_icon_url}");' if check_icon_url else ""
    return f"""
        QWidget {{
            font-family: {FONT_FAMILY_CSS};
            font-size: 14px;
            color: {COLOR_TEXT_MAIN};
        }}

        QMainWindow, #contentArea, QDialog {{
            background-color: {COLOR_CARD_SURFACE};
        }}

        QLabel {{
            background-color: transparent;
        }}

        /* Tooltips (Windows 11 Dark Mode Safe) */
        QToolTip {{
            background-color: {COLOR_TEXT_MAIN};
            color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_TEXT_MUTED};
            border-radius: 5px;
            padding: 6px 10px;
            font-size: 13px;
        }}

        /* Menus */
        QMenu {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 4px;
        }}
        QMenu::item {{
            padding: 7px 14px;
            border-radius: 4px;
            font-size: 13px;
            color: {COLOR_TEXT_MAIN};
        }}
        QMenu::item:selected {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
        }}
        QMenu::item:disabled {{
            color: {COLOR_TEXT_DISABLED};
        }}
        QMenu::separator {{
            height: 1px;
            background: {COLOR_BORDER_SUBTLE};
            margin: 4px 8px;
        }}

        /* CheckBox & RadioButton (Windows 11 Dark Mode Safe) */
        QCheckBox, QRadioButton {{
            color: {COLOR_TEXT_MAIN};
            font-size: 14px;
            spacing: 8px;
            background-color: transparent;
        }}
        QCheckBox:disabled, QRadioButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
        }}
        QCheckBox::indicator {{
            width: 18px;
            height: 18px;
            border-radius: 4px;
            border: 2px solid {COLOR_BORDER_HOVER};
            background-color: {COLOR_CARD_SURFACE};
        }}
        QCheckBox::indicator:hover {{
            border-color: {COLOR_PRIMARY};
        }}
        QCheckBox::indicator:checked {{
            background-color: {COLOR_PRIMARY};
            border-color: {COLOR_PRIMARY};
            {check_image_rule}
        }}
        QCheckBox::indicator:disabled {{
            background-color: {COLOR_SLATE_MUTED};
            border-color: {COLOR_BORDER_SUBTLE};
        }}
        QCheckBox::indicator:checked:disabled {{
            background-color: {COLOR_TEXT_DISABLED};
            border-color: {COLOR_TEXT_DISABLED};
            {check_image_rule}
        }}
        QCheckBox:focus, QRadioButton:focus {{
            color: {COLOR_PRIMARY};
        }}
        QRadioButton::indicator {{
            width: 18px;
            height: 18px;
            border-radius: 11px;
            border: 2px solid {COLOR_BORDER_HOVER};
            background-color: {COLOR_CARD_SURFACE};
        }}
        QRadioButton::indicator:hover {{
            border-color: {COLOR_PRIMARY};
        }}
        QRadioButton::indicator:checked {{
            width: 12px;
            height: 12px;
            border: 5px solid {COLOR_PRIMARY};
            border-radius: 11px;
            background-color: {COLOR_CARD_SURFACE};
        }}
        QRadioButton::indicator:disabled {{
            background-color: {COLOR_SLATE_MUTED};
            border-color: {COLOR_BORDER_SUBTLE};
        }}
        QListWidget::indicator {{
            width: 16px;
            height: 16px;
            border-radius: 4px;
            border: 2px solid {COLOR_BORDER_HOVER};
            background-color: {COLOR_CARD_SURFACE};
            margin-right: 6px;
        }}
        QListWidget::indicator:hover {{
            border-color: {COLOR_PRIMARY};
        }}
        QListWidget::indicator:checked {{
            background-color: {COLOR_PRIMARY};
            border-color: {COLOR_PRIMARY};
            {check_image_rule}
        }}
        QListWidget::indicator:disabled {{
            background-color: {COLOR_SLATE_MUTED};
            border-color: {COLOR_BORDER_SUBTLE};
        }}

        /* Tabs (QTabWidget / QTabBar) */
        QTabWidget::pane {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_SUBTLE};
            border-radius: 8px;
            top: -1px;
        }}
        QTabBar::tab {{
            background-color: {COLOR_SLATE_MUTED};
            color: {COLOR_TEXT_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
            border-bottom: none;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            padding: 8px 18px;
            margin-right: 4px;
            font-size: 14px;
            font-weight: 500;
        }}
        QTabBar::tab:hover {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MAIN};
        }}
        QTabBar::tab:selected {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_PRIMARY};
            border-color: {COLOR_BORDER_STANDARD};
            font-weight: 600;
        }}

        /* Progress Bar */
        QProgressBar {{
            background-color: {COLOR_SLATE_HOVER};
            border: none;
            border-radius: 4px;
            text-align: center;
            color: {COLOR_TEXT_MAIN};
            font-size: 12px;
        }}
        QProgressBar::chunk {{
            background-color: {COLOR_PRIMARY};
            border-radius: 4px;
        }}

        /* Sidebar Navigation */
        #sidebarFrame {{
            background-color: {COLOR_SLATE_MUTED};
            border-right: 1px solid {COLOR_BORDER_STANDARD};
        }}
        #brandLabel {{
            font-size: 18px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
            padding-bottom: 2px;
        }}
        #brandSubLabel {{
            font-size: 12px;
            color: {COLOR_TEXT_SUBTLE};
            font-weight: 400;
        }}
        #menuSectionTitle {{
            font-size: 12px;
            font-weight: 600;
            color: {COLOR_TEXT_SUBTLE};
            padding-top: 12px;
            padding-bottom: 4px;
        }}
        #sidebarButton {{
            background-color: transparent;
            color: {COLOR_TEXT_MUTED};
            text-align: left;
            padding: 9px 14px;
            border: 2px solid transparent;
            border-radius: 6px;
            font-weight: 500;
            font-size: 14px;
        }}
        #sidebarButton:hover {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MAIN};
        }}
        #sidebarButton:pressed {{
            background-color: {COLOR_BORDER_SUBTLE};
        }}
        #sidebarButton[active="true"] {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
            border: 2px solid {COLOR_LIGHT_BORDER};
            font-weight: 600;
        }}
        #sidebarButton:focus, #sidebarButton[active="true"]:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            outline: none;
        }}

        /* Sidebar Court Badge & Status Box */
        #sidebarCourtBadge {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
        }}
        #sidebarCourtName {{
            font-size: 13px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #statusBox {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_SUBTLE};
            border-radius: 6px;
        }}
        #statusDot {{
            font-size: 13px;
            font-weight: 600;
            color: {COLOR_SUCCESS};
        }}
        #statusDesc {{
            font-size: 12px;
            color: {COLOR_TEXT_SUBTLE};
        }}
        #sidebarVersionBtn {{
            background-color: transparent;
            color: {COLOR_TEXT_SUBTLE};
            border: 1px solid transparent;
            border-radius: 5px;
            padding: 4px 8px;
            font-size: 12px;
            font-weight: 500;
            text-align: left;
        }}
        #sidebarVersionBtn:hover {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_PRIMARY};
            border-color: {COLOR_BORDER_SUBTLE};
        }}
        #sidebarVersionBtn:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            outline: none;
        }}

        /* Page Titles & Section Headers */
        #welcomeTitle {{
            font-size: 24px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #welcomeSubtitle {{
            font-size: 15px;
            color: {COLOR_TEXT_MUTED};
        }}
        #stepPageTitle {{
            font-size: 20px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #sectionHeaderTitle {{
            font-size: 16px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}

        /* Dialog Standard Header & Footer */
        #dialogHeader {{
            background-color: {COLOR_CARD_SURFACE};
            border-bottom: 1px solid {COLOR_BORDER_SUBTLE};
        }}
        #dialogFooter {{
            background-color: {COLOR_SLATE_MUTED};
            border-top: 1px solid {COLOR_BORDER_SUBTLE};
        }}
        #dialogTitle {{
            font-size: 18px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #dialogSubtitle {{
            font-size: 13px;
            color: {COLOR_TEXT_SUBTLE};
        }}

        /* Cards (Clean Slate Surfaces) */
        #menuCardFrame {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 10px;
        }}
        #menuCardFrame:hover {{
            border-color: {COLOR_PRIMARY};
        }}
        #menuSubCardFrame {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_SUBTLE};
            border-radius: 10px;
        }}
        #menuSubCardFrame:hover {{
            border-color: {COLOR_BORDER_HOVER};
            background-color: {COLOR_SLATE_MUTED};
        }}
        #cardTitle {{
            font-size: 18px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #cardSubTitle {{
            font-size: 15px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #cardDesc {{
            font-size: 14px;
            color: {COLOR_TEXT_MUTED};
        }}

        /* Selectable Document Type Cards (Step 3) */
        #selectableDocCard {{
            background-color: {COLOR_CARD_SURFACE};
            border: 2px solid {COLOR_BORDER_SUBTLE};
            border-radius: 12px;
        }}
        #selectableDocCard:hover {{
            border-color: {COLOR_BORDER_HOVER};
            background-color: {COLOR_SLATE_MUTED};
        }}
        #selectableDocCard[active="true"] {{
            background-color: {COLOR_CARD_SURFACE};
            border: 2px solid {COLOR_PRIMARY};
        }}

        /* Upload Box (Drag and Drop Target) */
        #uploadCardFrame {{
            background-color: {COLOR_SLATE_MUTED};
            border: 2px dashed {COLOR_BORDER_HOVER};
            border-radius: 12px;
        }}
        #uploadCardFrame:hover {{
            border-color: {COLOR_PRIMARY};
        }}
        #uploadCardFrame[dragOver="true"] {{
            border: 2px dashed {COLOR_PRIMARY};
            background-color: {COLOR_SURFACE_TINT};
        }}
        #uploadInstructTitle {{
            font-size: 19px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}

        /* Form Groups & Containers */
        #innerGroupFrame, #signatoriesBox {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 8px;
        }}
        #benchContainer {{
            background-color: transparent;
            border: none;
        }}
        #paragraphCard {{
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 8px;
        }}
        #paragraphCard[dropTarget="true"] {{
            border: 2px dashed {COLOR_PRIMARY};
            background-color: {COLOR_SURFACE_TINT};
        }}
        #dragGripHandle {{
            color: {COLOR_TEXT_MUTED};
            background-color: {COLOR_BORDER_SUBTLE};
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 500;
        }}
        #dragGripHandle:hover {{
            background-color: {COLOR_BORDER_STANDARD};
            color: {COLOR_TEXT_MAIN};
        }}
        #paragraphBadge {{
            font-size: 13px;
            font-weight: 600;
            color: {COLOR_PRIMARY};
            background-color: {COLOR_SURFACE_TINT};
            border: 1px solid {COLOR_LIGHT_BORDER};
            padding: 3px 10px;
            border-radius: 4px;
        }}
        #fieldLabel {{
            font-size: 14px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #helperText {{
            font-size: 13px;
            color: {COLOR_TEXT_SUBTLE};
        }}

        /* Semantic Status Banners */
        #statusBannerSuccess {{
            background-color: {COLOR_SUCCESS_BG};
            border: 1px solid {COLOR_SUCCESS_BORDER};
            border-radius: 6px;
            color: {COLOR_SUCCESS};
            padding: 8px 12px;
        }}
        #statusBannerWarning {{
            background-color: {COLOR_WARNING_BG};
            border: 1px solid {COLOR_WARNING_BORDER};
            border-radius: 6px;
            color: {COLOR_WARNING};
            padding: 8px 12px;
        }}
        #statusBannerDanger {{
            background-color: {COLOR_DANGER_BG};
            border: 1px solid {COLOR_DANGER_BORDER};
            border-radius: 6px;
            color: {COLOR_DANGER};
            padding: 8px 12px;
        }}
        #statusBannerInfo {{
            background-color: {COLOR_INFO_BG};
            border: 1px solid {COLOR_INFO_BORDER};
            border-radius: 6px;
            color: {COLOR_INFO};
            padding: 8px 12px;
        }}

        /* Document Summary Cards & Status Row Values */
        QLabel#summaryBannerTitle {{
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        QLabel#summaryBannerTitle[status="success"] {{
            color: {COLOR_SUCCESS};
        }}
        QLabel#summaryBannerTitle[status="warning"] {{
            color: {COLOR_WARNING};
        }}
        QLabel#summaryBannerTitle[status="danger"] {{
            color: {COLOR_DANGER};
        }}
        QLabel#summaryBannerTitle[status="info"] {{
            color: {COLOR_INFO};
        }}
        QLabel#summaryBannerDesc {{
            color: {COLOR_TEXT_MAIN};
        }}
        QLabel#summaryRowValue,
        QLabel#summaryRowValue[status="ok"] {{
            color: {COLOR_TEXT_MAIN};
        }}
        QLabel#summaryRowValue[status="missing_required"] {{
            color: {COLOR_DANGER};
            font-weight: 600;
        }}
        QLabel#summaryRowValue[status="missing_optional"] {{
            color: {COLOR_TEXT_SUBTLE};
        }}
        QLabel#summaryRowValue[status="info"] {{
            color: {COLOR_PRIMARY};
            font-weight: 500;
        }}
        QLabel#summaryPreviewItem {{
            color: {COLOR_TEXT_MAIN};
        }}

        /* Inputs & Text Editing (Consistent 2px transparent/border box prevents focus jitter) */
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QListWidget {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 7px 11px;
            color: {COLOR_TEXT_MAIN};
            font-size: 14px;
        }}
        QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QComboBox:hover, QSpinBox:hover, QListWidget:hover {{
            border: 1px solid {COLOR_BORDER_HOVER};
        }}
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QListWidget:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 6px 10px;
            background-color: {COLOR_CARD_SURFACE};
            outline: none;
        }}
        QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QListWidget:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Compact Variable / Form Inputs */
        #formInput {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 6px 10px;
            color: {COLOR_TEXT_MAIN};
            font-size: 14px;
        }}
        #formInput:hover {{
            border: 1px solid {COLOR_BORDER_HOVER};
        }}
        #formInput:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 5px 9px;
            background-color: {COLOR_CARD_SURFACE};
            outline: none;
        }}
        #formInput:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* QComboBox Dropdown & Popup */
        QComboBox::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 28px;
            border-left: 1px solid {COLOR_BORDER_SUBTLE};
            border-top-right-radius: 5px;
            border-bottom-right-radius: 5px;
            background-color: {COLOR_SLATE_MUTED};
        }}
        QComboBox::drop-down:hover {{
            background-color: {COLOR_SLATE_HOVER};
        }}
        QComboBox QAbstractItemView {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            selection-background-color: {COLOR_SURFACE_TINT};
            selection-color: {COLOR_PRIMARY};
            color: {COLOR_TEXT_MAIN};
            padding: 4px;
            outline: none;
        }}

        /* Signatories List */
        #signatoriesList {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 8px;
            padding: 6px;
            font-size: 14px;
        }}
        #signatoriesList::item {{
            padding: 8px 12px;
            margin: 2px 1px;
            border-radius: 6px;
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
            color: {COLOR_TEXT_MAIN};
            font-size: 14px;
        }}
        #signatoriesList::item:hover {{
            background-color: {COLOR_SLATE_HOVER};
            border-color: {COLOR_BORDER_HOVER};
        }}
        #signatoriesList::item:selected {{
            background-color: {COLOR_SURFACE_TINT};
            border: 1px solid {COLOR_PRIMARY};
            color: {COLOR_PRIMARY};
            font-weight: 600;
        }}

        /* Tables */
        QTableWidget {{
            background-color: {COLOR_CARD_SURFACE};
            alternate-background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            gridline-color: {COLOR_BORDER_SUBTLE};
            selection-background-color: {COLOR_SURFACE_TINT};
            selection-color: {COLOR_PRIMARY};
            font-size: 14px;
            outline: none;
        }}
        QTableWidget:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
        }}
        QHeaderView::section {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MAIN};
            padding: 9px 12px;
            border: none;
            border-right: 1px solid {COLOR_BORDER_STANDARD};
            border-bottom: 1px solid {COLOR_BORDER_STANDARD};
            font-weight: 600;
            font-size: 14px;
        }}
        QTableCornerButton::section {{
            background-color: {COLOR_SLATE_HOVER};
            border: none;
            border-right: 1px solid {COLOR_BORDER_STANDARD};
            border-bottom: 1px solid {COLOR_BORDER_STANDARD};
        }}

        /* Base QPushButton */
        QPushButton {{
            font-size: 14px;
            font-weight: 500;
            color: {COLOR_TEXT_MAIN};
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 8px 16px;
            min-height: 22px;
            outline: none;
        }}
        QPushButton:hover {{
            background-color: {COLOR_SLATE_MUTED};
            border-color: {COLOR_BORDER_HOVER};
            color: {COLOR_TEXT_MAIN};
        }}
        QPushButton:pressed {{
            background-color: {COLOR_SLATE_HOVER};
            border-color: {COLOR_TEXT_SUBTLE};
        }}
        QPushButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 7px 15px;
            outline: none;
        }}
        QPushButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Action Buttons: Primary (Consolidated) */
        #primaryButton, #primaryButtonSmall, #primaryButtonLarge, #generateButton {{
            background-color: {COLOR_PRIMARY};
            color: {COLOR_CARD_SURFACE};
            border: 2px solid {COLOR_PRIMARY};
            font-weight: 600;
            outline: none;
        }}
        #primaryButton {{
            padding: 9px 20px;
            font-size: 14.5px;
            border-radius: 6px;
            min-height: 22px;
        }}
        #primaryButtonSmall {{
            padding: 6px 14px;
            font-size: 13.5px;
            border-radius: 6px;
            min-height: 20px;
        }}
        #primaryButtonLarge {{
            padding: 12px 28px;
            font-size: 15.5px;
            border-radius: 8px;
            min-height: 24px;
        }}
        #generateButton {{
            padding: 11px 26px;
            font-size: 15.5px;
            border-radius: 7px;
            min-height: 24px;
        }}
        #primaryButton:hover, #primaryButtonSmall:hover, #primaryButtonLarge:hover, #generateButton:hover {{
            background-color: {COLOR_PRIMARY_HOVER};
            border-color: {COLOR_PRIMARY_HOVER};
            color: {COLOR_CARD_SURFACE};
        }}
        #primaryButton:pressed, #primaryButtonSmall:pressed, #primaryButtonLarge:pressed, #generateButton:pressed {{
            background-color: {COLOR_PRIMARY_PRESSED};
            border-color: {COLOR_PRIMARY_PRESSED};
            color: {COLOR_CARD_SURFACE};
        }}
        #primaryButton:focus, #primaryButtonSmall:focus, #primaryButtonLarge:focus, #generateButton:focus {{
            border: 2px solid {COLOR_FOCUS_ON_DARK};
            outline: none;
        }}
        #primaryButton:disabled, #primaryButtonSmall:disabled, #primaryButtonLarge:disabled, #generateButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 2px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Action Buttons: Secondary */
        #secondaryButton {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 9px 18px;
            font-weight: 500;
            font-size: 14px;
            min-height: 22px;
        }}
        #secondaryButtonSmall {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 6px 13px;
            font-size: 13.5px;
            font-weight: 500;
            min-height: 20px;
        }}
        #secondaryButton:hover, #secondaryButtonSmall:hover {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MAIN};
            border-color: {COLOR_BORDER_HOVER};
        }}
        #secondaryButton:pressed, #secondaryButtonSmall:pressed {{
            background-color: {COLOR_BORDER_SUBTLE};
        }}
        #secondaryButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 8px 17px;
            outline: none;
        }}
        #secondaryButtonSmall:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 5px 12px;
            outline: none;
        }}
        #secondaryButton:disabled, #secondaryButtonSmall:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Action Buttons: Danger */
        #dangerButton {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_DANGER};
            border: 1px solid {COLOR_DANGER_BORDER};
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: 500;
            font-size: 14px;
        }}
        #dangerButtonSmall, #cardMiniButtonDanger {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_DANGER};
            border: 1px solid {COLOR_DANGER_BORDER};
            border-radius: 5px;
            padding: 4px 10px;
            font-size: 13px;
            font-weight: 500;
        }}
        #dangerButton:hover, #dangerButtonSmall:hover, #cardMiniButtonDanger:hover {{
            background-color: {COLOR_DANGER_BG};
            border-color: {COLOR_DANGER};
            color: {COLOR_DANGER_HOVER};
        }}
        #dangerButton:pressed, #dangerButtonSmall:pressed, #cardMiniButtonDanger:pressed {{
            background-color: {COLOR_DANGER_BORDER};
        }}
        #dangerButton:focus {{
            border: 2px solid {COLOR_DANGER};
            padding: 7px 15px;
            outline: none;
        }}
        #dangerButtonSmall:focus, #cardMiniButtonDanger:focus {{
            border: 2px solid {COLOR_DANGER};
            padding: 3px 9px;
            outline: none;
        }}
        #dangerButton:disabled, #dangerButtonSmall:disabled, #cardMiniButtonDanger:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Quick Preset Toggle Buttons (Step 4 Report Paragraphs) */
        #quickPresetButton {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            border: 1.5px solid {COLOR_BORDER_STANDARD};
            border-radius: 8px;
            padding: 11px 18px;
            font-size: 14px;
            font-weight: 500;
            min-height: 24px;
            text-align: center;
        }}
        #quickPresetButton:hover {{
            background-color: {COLOR_SLATE_MUTED};
            border-color: {COLOR_BORDER_HOVER};
            color: {COLOR_PRIMARY};
        }}
        #quickPresetButton:checked {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
            border: 2px solid {COLOR_PRIMARY};
            padding: 10px 17px;
            font-weight: 600;
        }}
        #quickPresetButton:checked:hover {{
            background-color: {COLOR_SURFACE_TINT};
            border-color: {COLOR_PRIMARY_HOVER};
        }}
        #quickPresetButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 10px 17px;
            outline: none;
        }}

        /* Action Buttons: Mini & Contextual */
        #cardMiniButton {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 5px;
            padding: 4px 10px;
            font-size: 13px;
            font-weight: 500;
        }}
        #cardMiniButton:hover {{
            background-color: {COLOR_SLATE_HOVER};
            border-color: {COLOR_BORDER_HOVER};
        }}
        #cardMiniButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 3px 9px;
            outline: none;
        }}
        #cardMiniButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Quick Switch Bar Buttons (Step 4 Header) */
        #quickSwitchButton {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MUTED};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 5px;
            padding: 5px 10px;
            font-size: 13px;
            font-weight: 500;
        }}
        #quickSwitchButton:hover {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
            border-color: {COLOR_PRIMARY};
        }}
        #quickSwitchButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 4px 9px;
            outline: none;
        }}
        #quickSwitchButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        #tagButton {{
            background-color: {COLOR_SLATE_MUTED};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 5px;
            padding: 4px 10px;
            font-size: 13px;
            font-weight: 500;
        }}
        #tagButton:hover {{
            background-color: {COLOR_SURFACE_TINT};
            border-color: {COLOR_PRIMARY};
            color: {COLOR_PRIMARY};
        }}
        #tagButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 3px 9px;
            outline: none;
        }}
        #tagButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        /* Document Types & Feature Cards */
        #docTypeCard {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 10px;
        }}
        #docTypeCard:hover {{
            border-color: {COLOR_PRIMARY};
            background-color: {COLOR_SLATE_MUTED};
        }}
        #docTypeTitle {{
            font-size: 18px;
            font-weight: 600;
            color: {COLOR_TEXT_MAIN};
        }}
        #docTypeBadge {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
            border: 1px solid {COLOR_LIGHT_BORDER};
            font-size: 12px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
        }}
        #docTypeStatusBadge {{
            background-color: {COLOR_SUCCESS_BG};
            color: {COLOR_SUCCESS};
            font-size: 12px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
            border: 1px solid {COLOR_SUCCESS_BORDER};
        }}
        #docTypeStatusBadgePending {{
            background-color: {COLOR_WARNING_BG};
            color: {COLOR_WARNING};
            font-size: 12px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
            border: 1px solid {COLOR_WARNING_BORDER};
        }}
        #docTypeStatusBadgeInfo {{
            background-color: {COLOR_INFO_BG};
            color: {COLOR_INFO};
            font-size: 12px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
            border: 1px solid {COLOR_INFO_BORDER};
        }}
        #docTypeStatusBadgeDanger {{
            background-color: {COLOR_DANGER_BG};
            color: {COLOR_DANGER};
            font-size: 12px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
            border: 1px solid {COLOR_DANGER_BORDER};
        }}
        #docTypeFeaturePill {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MUTED};
            font-size: 12px;
            font-weight: 500;
            padding: 3px 8px;
            border-radius: 4px;
            border: 1px solid {COLOR_BORDER_SUBTLE};
        }}

        #previewCalloutBox {{
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
        }}
        #previewCalloutBoxInfo {{
            background-color: {COLOR_INFO_BG};
            border: 1px solid {COLOR_INFO_BORDER};
            border-radius: 6px;
        }}

        /* Sub-stepper tabs in Step 4 Forms */
        #stepperTabButton {{
            background-color: {COLOR_SLATE_MUTED};
            color: {COLOR_TEXT_MUTED};
            border: 2px solid {COLOR_BORDER_SUBTLE};
            border-radius: 6px;
            padding: 8px 16px;
            font-size: 14px;
            font-weight: 500;
        }}
        #stepperTabButton:hover {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MAIN};
            border-color: {COLOR_BORDER_STANDARD};
        }}
        #stepperTabButton[active="true"] {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
            border: 2px solid {COLOR_PRIMARY};
            font-weight: 600;
        }}
        #stepperTabButton:focus, #stepperTabButton[active="true"]:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            outline: none;
        }}

        /* Paragraph Empty Placeholder */
        #paraPlaceholderBox {{
            background-color: {COLOR_SLATE_MUTED};
            border: 2px dashed {COLOR_BORDER_STANDARD};
            border-radius: 8px;
        }}

        /* Scrollbars (Accessible Desktop Width 12px) */
        QScrollBar:vertical {{
            border: none;
            background: {COLOR_SLATE_HOVER};
            width: 12px;
            margin: 0px;
            border-radius: 6px;
        }}
        QScrollBar::handle:vertical {{
            background: {COLOR_SCROLLBAR_HANDLE};
            min-height: 28px;
            border-radius: 6px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {COLOR_TEXT_MUTED};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
            height: 0px;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
        }}

        QScrollBar:horizontal {{
            border: none;
            background: {COLOR_SLATE_HOVER};
            height: 12px;
            margin: 0px;
            border-radius: 6px;
        }}
        QScrollBar::handle:horizontal {{
            background: {COLOR_SCROLLBAR_HANDLE};
            min-width: 28px;
            border-radius: 6px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background: {COLOR_TEXT_MUTED};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            border: none;
            background: none;
            width: 0px;
        }}
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
            background: none;
        }}

        /* Scroll Areas */
        QScrollArea {{
            border: 1px solid {COLOR_BORDER_SUBTLE};
            border-radius: 8px;
            background-color: {COLOR_CARD_SURFACE};
        }}
        QScrollArea > QWidget > QWidget {{
            background-color: {COLOR_CARD_SURFACE};
        }}
        #borderlessScrollArea {{
            border: none;
            border-radius: 0px;
            background-color: transparent;
        }}
        #borderlessScrollArea > QWidget > QWidget {{
            background-color: transparent;
        }}

        /* Custom Judicial Autocomplete Popup */
        #autocompletePopup {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_PRIMARY};
            border-radius: 6px;
        }}
        #autocompleteList {{
            background-color: {COLOR_CARD_SURFACE};
            border: none;
            outline: none;
            padding: 4px;
        }}
        #autocompleteList::item {{
            padding: 7px 12px;
            border-radius: 4px;
            color: {COLOR_TEXT_MAIN};
            font-size: 14px;
        }}
        #autocompleteList::item:hover {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
        }}
        #autocompleteList::item:selected {{
            background-color: {COLOR_PRIMARY};
            color: {COLOR_CARD_SURFACE};
            font-weight: 500;
        }}

        /* Shortcut Tip Bar */
        #shortcutTipBar {{
            background-color: {COLOR_SLATE_MUTED};
            border-top: 1px solid {COLOR_BORDER_SUBTLE};
        }}
        #shortcutLeadLabel {{
            font-size: 12px;
            font-weight: 600;
            color: {COLOR_TEXT_SUBTLE};
        }}
        #shortcutBadgePill {{
            background-color: transparent;
            border: none;
        }}
        #shortcutKeyBadge {{
            background-color: {COLOR_SLATE_HOVER};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            font-size: 12px;
            font-weight: 600;
            padding: 1px 6px;
            border-radius: 4px;
        }}
        #shortcutDescText {{
            font-size: 12px;
            color: {COLOR_TEXT_MUTED};
            font-weight: 500;
        }}
        #shortcutHelpButton {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            color: {COLOR_TEXT_MAIN};
            font-size: 12px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 4px;
        }}
        #shortcutHelpButton:hover {{
            background-color: {COLOR_SURFACE_TINT};
            border-color: {COLOR_PRIMARY};
            color: {COLOR_PRIMARY};
        }}
        #shortcutHelpButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 2px 9px;
            outline: none;
        }}

        /* ========================================================================= */
        /* Alert & Confirmation Dialogs (QMessageBox)                                */
        /* ========================================================================= */
        QMessageBox {{
            background-color: {COLOR_CARD_SURFACE};
        }}
        QMessageBox QLabel {{
            font-size: 14px;
            color: {COLOR_TEXT_MAIN};
            background-color: transparent;
            padding: 6px 12px;
        }}
        QMessageBox QPushButton {{
            font-size: 14px;
            font-weight: 500;
            min-width: 90px;
            min-height: 24px;
            padding: 7px 18px;
            border-radius: 6px;
            border: 1px solid {COLOR_BORDER_STANDARD};
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            outline: none;
        }}
        QMessageBox QPushButton:hover {{
            background-color: {COLOR_SLATE_HOVER};
            border-color: {COLOR_BORDER_HOVER};
        }}
        QMessageBox QPushButton:pressed {{
            background-color: {COLOR_BORDER_SUBTLE};
        }}
        QMessageBox QPushButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 6px 17px;
        }}
        QMessageBox QPushButton:default {{
            background-color: {COLOR_PRIMARY};
            color: {COLOR_CARD_SURFACE};
            border: 2px solid {COLOR_PRIMARY};
            font-weight: 600;
        }}
        QMessageBox QPushButton:default:hover {{
            background-color: {COLOR_PRIMARY_HOVER};
            border-color: {COLOR_PRIMARY_HOVER};
        }}
        QMessageBox QPushButton:default:pressed {{
            background-color: {COLOR_PRIMARY_PRESSED};
            border-color: {COLOR_PRIMARY_PRESSED};
        }}
        QMessageBox QPushButton:default:focus {{
            border: 2px solid {COLOR_FOCUS_ON_DARK};
        }}

        /* ========================================================================= */
        /* Standard Dialog Button Boxes (QDialogButtonBox)                           */
        /* ========================================================================= */
        QDialogButtonBox QPushButton {{
            font-size: 14px;
            font-weight: 500;
            min-width: 85px;
            min-height: 22px;
            padding: 7px 18px;
            border-radius: 6px;
            border: 1px solid {COLOR_BORDER_STANDARD};
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            outline: none;
        }}
        QDialogButtonBox QPushButton:hover {{
            background-color: {COLOR_SLATE_HOVER};
            border-color: {COLOR_BORDER_HOVER};
        }}
        QDialogButtonBox QPushButton:pressed {{
            background-color: {COLOR_BORDER_SUBTLE};
        }}
        QDialogButtonBox QPushButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
            padding: 6px 17px;
        }}
        QDialogButtonBox QPushButton:disabled {{
            color: {COLOR_TEXT_DISABLED};
            background-color: {COLOR_SLATE_MUTED};
            border-color: {COLOR_BORDER_SUBTLE};
        }}
        QDialogButtonBox QPushButton:default {{
            background-color: {COLOR_PRIMARY};
            color: {COLOR_CARD_SURFACE};
            border: 2px solid {COLOR_PRIMARY};
            font-weight: 600;
        }}
        QDialogButtonBox QPushButton:default:hover {{
            background-color: {COLOR_PRIMARY_HOVER};
            border-color: {COLOR_PRIMARY_HOVER};
        }}
        QDialogButtonBox QPushButton:default:pressed {{
            background-color: {COLOR_PRIMARY_PRESSED};
            border-color: {COLOR_PRIMARY_PRESSED};
        }}
        QDialogButtonBox QPushButton:default:focus {{
            border: 2px solid {COLOR_FOCUS_ON_DARK};
        }}

        /* ========================================================================= */
        /* High-Contrast Court Calendar Widget (QCalendarWidget)                     */
        /* ========================================================================= */
        QCalendarWidget {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 8px;
        }}
        QCalendarWidget QWidget#qt_calendar_navigationbar {{
            background-color: {COLOR_SLATE_MUTED};
            border-bottom: 1px solid {COLOR_BORDER_SUBTLE};
            border-top-left-radius: 7px;
            border-top-right-radius: 7px;
            min-height: 38px;
        }}
        QCalendarWidget QToolButton {{
            color: {COLOR_TEXT_MAIN};
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
            margin: 2px 3px;
            padding: 3px 8px;
        }}
        QCalendarWidget QToolButton:hover {{
            background-color: {COLOR_SURFACE_TINT};
            border-color: {COLOR_PRIMARY};
            color: {COLOR_PRIMARY};
        }}
        QCalendarWidget QToolButton:pressed {{
            background-color: {COLOR_LIGHT_BORDER};
        }}
        QCalendarWidget QToolButton:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
        }}
        QCalendarWidget QHeaderView::section {{
            background-color: {COLOR_SLATE_MUTED};
            color: {COLOR_TEXT_MUTED};
            font-weight: 600;
            font-size: 12px;
            padding: 5px 0px;
            border: none;
            border-bottom: 1px solid {COLOR_BORDER_SUBTLE};
        }}
        QCalendarWidget QTableView {{
            background-color: {COLOR_CARD_SURFACE};
            alternate-background-color: {COLOR_SLATE_MUTED};
            color: {COLOR_TEXT_MAIN};
            font-size: 13px;
            font-weight: 500;
            selection-background-color: {COLOR_PRIMARY};
            selection-color: {COLOR_CARD_SURFACE};
            gridline-color: {COLOR_SLATE_HOVER};
            border: none;
            outline: none;
        }}
        QCalendarWidget QTableView::item:hover {{
            background-color: {COLOR_SURFACE_TINT};
            color: {COLOR_PRIMARY};
        }}
        QCalendarWidget QTableView::item:selected {{
            background-color: {COLOR_PRIMARY};
            color: {COLOR_CARD_SURFACE};
            font-weight: 600;
        }}
        QCalendarWidget QSpinBox {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            font-weight: 600;
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 2px 4px;
        }}
        QCalendarWidget QSpinBox:focus {{
            border: 2px solid {COLOR_FOCUS_RING};
        }}
        QCalendarWidget QMenu {{
            background-color: {COLOR_CARD_SURFACE};
            color: {COLOR_TEXT_MAIN};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 6px;
            padding: 4px;
        }}

        /* First-Run Setup Wizard */
        QLabel#wizardStepDot {{
            font-size: 13px;
            font-weight: 600;
            color: {COLOR_BORDER_HOVER};
            padding: 0px 2px;
        }}
        QLabel#wizardStepDot[state="active"] {{
            color: {COLOR_PRIMARY};
        }}
        QLabel#wizardStepDot[state="done"] {{
            color: {COLOR_SUCCESS};
        }}
        QLabel#wizardStepCaption {{
            font-size: 12px;
            font-weight: 500;
            color: {COLOR_TEXT_MUTED};
        }}
        QLabel#wizardStepNumber {{
            background-color: {COLOR_PRIMARY};
            color: {COLOR_CARD_SURFACE};
            font-weight: 600;
            font-size: 13px;
            border-radius: 13px;
        }}
        QFrame#wizardRowCard {{
            background-color: {COLOR_CARD_SURFACE};
            border: 1px solid {COLOR_BORDER_STANDARD};
            border-radius: 8px;
        }}
        QFrame#wizardBenchRow {{
            background-color: {COLOR_SLATE_MUTED};
            border: 1px solid {COLOR_BORDER_SUBTLE};
            border-radius: 6px;
        }}
        QLabel#wizardSummaryLabel {{
            color: {COLOR_TEXT_MUTED};
            font-size: 13px;
            font-weight: 500;
        }}
        QLabel#wizardSummaryValue {{
            color: {COLOR_TEXT_MAIN};
            font-size: 13px;
            font-weight: 600;
        }}
        QLabel#wizardSummaryValue[status="skipped"] {{
            color: {COLOR_TEXT_SUBTLE};
            font-weight: 400;
        }}
        QLabel#wizardSummaryValue[status="set"] {{
            color: {COLOR_SUCCESS};
            font-weight: 600;
        }}
        QLabel#wizardErrorText {{
            color: {COLOR_DANGER};
            font-size: 12px;
            font-weight: 500;
        }}
    """
