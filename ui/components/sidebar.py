"""
Sidebar Navigation Component for CODS
Official, clean, and responsive navigation panel adhering to Court of Justice standards.
"""

from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from services import storage_service
import constants
from services.icon_service import get_icon, get_pixmap, get_app_logo_pixmap
from ui.theme import COLOR_PRIMARY, COLOR_SUCCESS, COLOR_BORDER_SUBTLE


class SidebarWidget(QFrame):
    """Left navigation panel with brand, court indicator, and navigation menu."""

    step_navigation_requested = Signal(int)
    template_manager_requested = Signal()
    bench_manager_requested = Signal()
    signatory_roles_requested = Signal()
    court_settings_requested = Signal()
    tutorial_requested = Signal()
    about_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebarFrame")
        self.setMinimumWidth(232)
        self.setMaximumWidth(268)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        self.init_ui()

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ---------------------------------------------------------------------
        # 1. FIXED TOP HEADER: Brand Logo, Title & Court Name Badge
        # ---------------------------------------------------------------------
        top_fixed_widget = QWidget()
        top_fixed_widget.setObjectName("sidebarTopFixedWidget")
        top_layout = QVBoxLayout(top_fixed_widget)
        top_layout.setContentsMargins(14, 16, 14, 10)
        top_layout.setSpacing(10)

        # Brand Header with App Logo
        h_brand = QHBoxLayout()
        h_brand.setSpacing(10)
        h_brand.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        brand_logo = QLabel()
        brand_logo.setObjectName("sidebarBrandLogo")
        brand_logo.setPixmap(get_app_logo_pixmap(size=38))
        brand_logo.setFixedSize(38, 38)
        brand_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h_brand.addWidget(brand_logo)

        v_brand_text = QVBoxLayout()
        v_brand_text.setSpacing(2)
        brand_label = QLabel("ระบบงานศาล CODS")
        brand_label.setObjectName("brandLabel")
        brand_sub = QLabel("จัดทำเอกสารงานห้องพิจารณาคดี")
        brand_sub.setObjectName("brandSubLabel")
        v_brand_text.addWidget(brand_label)
        v_brand_text.addWidget(brand_sub)
        h_brand.addLayout(v_brand_text, 1)

        top_layout.addLayout(h_brand)

        # Court Badge Indicator (stretch=1 fixes premature word-wrapping)
        self.court_badge = QFrame()
        self.court_badge.setObjectName("sidebarCourtBadge")
        cb_layout = QHBoxLayout(self.court_badge)
        cb_layout.setContentsMargins(10, 8, 10, 8)
        cb_layout.setSpacing(8)

        icon_court = QLabel()
        icon_court.setPixmap(get_pixmap("landmark", color=COLOR_PRIMARY, size=15))
        icon_court.setFixedSize(16, 16)
        cb_layout.addWidget(icon_court)

        self.lbl_court_name = QLabel()
        self.lbl_court_name.setObjectName("sidebarCourtName")
        self.lbl_court_name.setWordWrap(True)
        cb_layout.addWidget(self.lbl_court_name, 1)

        top_layout.addWidget(self.court_badge)
        self.refresh_court_badge()

        # Subtle separator line
        sep_line = QFrame()
        sep_line.setFrameShape(QFrame.Shape.HLine)
        sep_line.setStyleSheet(f"border: none; border-bottom: 1px solid {COLOR_BORDER_SUBTLE}; max-height: 1px;")
        top_layout.addWidget(sep_line)

        root_layout.addWidget(top_fixed_widget)

        # ---------------------------------------------------------------------
        # 2. SCROLLABLE NAVIGATION & SETTINGS AREA
        # ---------------------------------------------------------------------
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setObjectName("borderlessScrollArea")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        content_widget = QWidget()
        content_widget.setObjectName("sidebarContentWidget")
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(6)

        # Section 1: เมนูหลัก
        menu_title = QLabel("เมนูหลัก")
        menu_title.setObjectName("menuSectionTitle")
        layout.addWidget(menu_title)

        self.btn_nav_menu = self._make_nav_button(
            "หน้าหลัก", "landmark", "กลับหน้าหลัก (Ctrl+H)",
            lambda: self.step_navigation_requested.emit(0)
        )
        layout.addWidget(self.btn_nav_menu)

        self.btn_nav_generator = self._make_nav_button(
            "สร้างเอกสารคดี", "file-text", "เริ่มนำเข้าไฟล์ Excel และจัดทำเอกสาร (Ctrl+O)",
            lambda: self.step_navigation_requested.emit(1)
        )
        layout.addWidget(self.btn_nav_generator)

        layout.addSpacing(8)

        # Section 2: คลังข้อมูลและตั้งค่า
        self.tools_title = QLabel("คลังข้อมูลและตั้งค่า")
        self.tools_title.setObjectName("menuSectionTitle")
        layout.addWidget(self.tools_title)

        self.btn_nav_templates = self._make_nav_button(
            "คลังแม่แบบย่อหน้า", "clipboard-list", "จัดการคลังแม่แบบย่อหน้าส่วนตัว (Ctrl+T)",
            self.template_manager_requested.emit
        )
        layout.addWidget(self.btn_nav_templates)

        self.btn_nav_bench = self._make_nav_button(
            "คู่องค์คณะผู้พิพากษา", "users", "จัดการคู่องค์คณะผู้พิพากษา (Ctrl+B)",
            self.bench_manager_requested.emit
        )
        layout.addWidget(self.btn_nav_bench)

        self.btn_nav_roles = self._make_nav_button(
            "บทบาทผู้มาศาล", "user", "จัดการปุ่มลัดบทบาทผู้มาศาล",
            self.signatory_roles_requested.emit
        )
        layout.addWidget(self.btn_nav_roles)

        self.btn_nav_court = self._make_nav_button(
            "ตั้งค่าข้อมูลพื้นฐาน", "settings", "ตั้งค่าชื่อศาลเริ่มต้น ระบบออนไลน์ และเจ้าหน้าที่ผู้รายงาน",
            self.court_settings_requested.emit
        )
        layout.addWidget(self.btn_nav_court)

        self.btn_nav_tutorial = self._make_nav_button(
            "แนะนำการใช้งาน", "help-circle", "เปิดศูนย์แนะนำการใช้งานและคู่มือคีย์ลัด (F1)",
            self.tutorial_requested.emit
        )
        layout.addWidget(self.btn_nav_tutorial)

        self.btn_nav_about = self._make_nav_button(
            "เกี่ยวกับระบบ", "info", "ดูรายละเอียดระบบและเปิดโฟลเดอร์ไฟล์ (F12)",
            self.about_requested.emit
        )
        layout.addWidget(self.btn_nav_about)

        layout.addStretch()

        self.scroll_area.setWidget(content_widget)
        root_layout.addWidget(self.scroll_area, 1)

        # ---------------------------------------------------------------------
        # 3. FIXED BOTTOM FOOTER: Offline Status & Version
        # ---------------------------------------------------------------------
        bottom_fixed_widget = QWidget()
        bottom_fixed_widget.setObjectName("sidebarBottomFixedWidget")
        bottom_layout = QVBoxLayout(bottom_fixed_widget)
        bottom_layout.setContentsMargins(12, 6, 12, 10)
        bottom_layout.setSpacing(6)

        sep_bottom = QFrame()
        sep_bottom.setFrameShape(QFrame.Shape.HLine)
        sep_bottom.setStyleSheet(f"border: none; border-top: 1px solid {COLOR_BORDER_SUBTLE}; max-height: 1px;")
        bottom_layout.addWidget(sep_bottom)

        status_box = QFrame()
        status_box.setObjectName("statusBox")
        status_box_layout = QVBoxLayout(status_box)
        status_box_layout.setContentsMargins(10, 8, 10, 8)
        status_box_layout.setSpacing(3)

        status_head = QHBoxLayout()
        status_head.setSpacing(6)
        lbl_status_icon = QLabel()
        lbl_status_icon.setPixmap(get_pixmap("status-dot", color=COLOR_SUCCESS, size=10))
        lbl_status_dot = QLabel("ทำงานแบบออฟไลน์")
        lbl_status_dot.setObjectName("statusDot")
        status_head.addWidget(lbl_status_icon)
        status_head.addWidget(lbl_status_dot)
        status_head.addStretch()
        status_box_layout.addLayout(status_head)

        lbl_status_desc = QLabel("ประมวลผลภายในเครื่องทั้งหมด ไม่เชื่อมต่อเครือข่ายภายนอก")
        lbl_status_desc.setObjectName("statusDesc")
        lbl_status_desc.setWordWrap(True)
        status_box_layout.addWidget(lbl_status_desc)

        bottom_layout.addWidget(status_box)

        btn_ver_footer = QPushButton(f"{constants.APP_NAME} รุ่น {constants.APP_VERSION}")
        btn_ver_footer.setObjectName("sidebarVersionBtn")
        btn_ver_footer.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ver_footer.setToolTip("ดูข้อมูลระบบและประวัติการอัปเดต (F12)")
        btn_ver_footer.clicked.connect(self.about_requested.emit)
        bottom_layout.addWidget(btn_ver_footer)

        root_layout.addWidget(bottom_fixed_widget)

    def _make_nav_button(self, text: str, icon_name: str, tooltip: str, callback) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("sidebarButton")
        btn.setIcon(get_icon(icon_name, color=COLOR_PRIMARY, size=17))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.clicked.connect(callback)
        return btn

    def set_current_step(self, step_idx: int):
        """Update active states on sidebar buttons."""
        self.btn_nav_menu.setProperty("active", step_idx == 0)
        self.btn_nav_generator.setProperty("active", step_idx > 0)
        for btn in [self.btn_nav_menu, self.btn_nav_generator]:
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def refresh_court_badge(self, court_name=None):
        """Update court name badge from parameter or configuration."""
        c = court_name if court_name is not None else storage_service.get_default_court_name()
        if c:
            self.lbl_court_name.setText(c)
        else:
            self.lbl_court_name.setText("ยังไม่ได้กำหนดชื่อศาล")
