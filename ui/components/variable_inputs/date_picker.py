"""
Thai Date Picker Component
Interactive date selector with true Buddhist Era (พ.ศ.) navigation,
quick delta presets (+7, +14, +30 days), live preview, and dynamic format conversion.
"""

from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QCalendarWidget, QDialog, QMenu,
    QSpinBox, QFrame
)
from PySide6.QtCore import Qt, Signal, QDate, QPoint, QLocale, QRect
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QGuiApplication
from services.icon_service import get_icon
from services.template_variable_service import (
    DATE_FORMAT_STYLES,
    format_thai_date_by_style,
    parse_date_to_dmy,
    normalize_date_format_style,
)
from ui.theme import (
    COLOR_PRIMARY,
    COLOR_SURFACE_TINT,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_DISABLED,
    COLOR_CARD_SURFACE,
    COLOR_BORDER_STANDARD,
)

THAI_MONTH_NAMES = [
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน",
    "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม",
    "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
]


class _ArabicCalendarWidget(QCalendarWidget):
    """
    QCalendarWidget that preserves Thai weekday labels while strictly rendering
    Arabic numerals (0-9) for all day cells and clean Judicial Slate & Amethyst styling.
    Navigation bar is hidden so the popup provides a true Buddhist Era (พ.ศ.) header.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLocale(QLocale(QLocale.Language.Thai, QLocale.Country.Thailand))
        self.setNavigationBarVisible(False)
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.ShortDayNames)
        self.setGridVisible(False)

    def paintCell(self, painter: QPainter, rect: QRect, date: QDate):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        is_selected = (date == self.selectedDate())
        is_today = (date == QDate.currentDate())
        is_current_month = (date.month() == self.monthShown() and date.year() == self.yearShown())

        painter.fillRect(rect, QColor(COLOR_CARD_SURFACE))
        inner = rect.adjusted(3, 2, -3, -2)

        font = QFont(self.font())
        font.setPixelSize(13)

        if is_selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(COLOR_PRIMARY))
            painter.drawRoundedRect(inner, 6, 6)
            font.setBold(True)
            painter.setPen(QColor(COLOR_CARD_SURFACE))
        elif is_today:
            painter.setPen(QPen(QColor(COLOR_PRIMARY), 1.5))
            painter.setBrush(QColor(COLOR_SURFACE_TINT))
            painter.drawRoundedRect(inner, 6, 6)
            font.setBold(True)
            painter.setPen(QColor(COLOR_PRIMARY))
        elif is_current_month:
            font.setBold(False)
            painter.setPen(QColor(COLOR_TEXT_MAIN))
        else:
            font.setBold(False)
            painter.setPen(QColor(COLOR_TEXT_DISABLED))

        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(date.day()))
        painter.restore()


class ThaiDatePickerWidget(QWidget):
    """
    Dedicated Thai Date Picker Widget with:
    - Text field showing formatted date
    - True Buddhist Era (พ.ศ.) calendar popup with live formatted preview
    - Quick shortcut menu: 'วันนี้', '+7 วัน', '+14 วัน', '+30 วัน', etc.
    - Compact date format dropdown allowing instant on-the-fly reformatting
    """

    textChanged = Signal(str)
    returnPressed = Signal()

    def __init__(self, initial_value: str = "", default_format: str = "full", parent=None):
        super().__init__(parent)
        self.current_format = normalize_date_format_style(default_format)
        self.selected_date: Optional[QDate] = None
        self._suppress_signal = False

        self.init_ui(initial_value)

    def init_ui(self, initial_value: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # 1. Main Text Input
        self.txt_date = QLineEdit()
        self.txt_date.setObjectName("formInput")
        self.txt_date.setPlaceholderText("เลือกหรือพิมพ์วันที่...")
        self.txt_date.textChanged.connect(self._on_text_edited)
        self.txt_date.returnPressed.connect(self.returnPressed.emit)
        layout.addWidget(self.txt_date, 1)

        # 2. Calendar Popup Button
        self.btn_cal = QPushButton()
        self.btn_cal.setObjectName("secondaryButtonSmall")
        self.btn_cal.setIcon(get_icon("calendar", color=COLOR_PRIMARY, size=15))
        self.btn_cal.setToolTip("เปิดปฏิทินเลือกวันที่ (พ.ศ.)")
        self.btn_cal.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cal.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_cal.clicked.connect(self.show_calendar_popup)
        layout.addWidget(self.btn_cal)

        # 3. Compact Format Selector Dropdown
        self.cmb_format = QComboBox()
        self.cmb_format.setObjectName("formInput")
        self.cmb_format.setToolTip("เลือกรูปแบบการแสดงผลวันที่")
        self.cmb_format.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cmb_format.setMinimumContentsLength(14)
        self.cmb_format.setMaximumWidth(200)

        for style_id, meta in DATE_FORMAT_STYLES.items():
            self.cmb_format.addItem(f"{meta['label']} ({meta['example']})", style_id)

        idx = self.cmb_format.findData(self.current_format)
        if idx >= 0:
            self.cmb_format.setCurrentIndex(idx)

        self.cmb_format.currentIndexChanged.connect(self._on_format_changed)
        layout.addWidget(self.cmb_format)

        # 4. Quick Shortcuts Menu Button
        self.btn_quick = QPushButton("+ ลัด")
        self.btn_quick.setObjectName("secondaryButtonSmall")
        self.btn_quick.setToolTip("เลือกวันที่ด่วน (วันนี้, +7 วัน, +14 วัน, +30 วัน)")
        self.btn_quick.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_quick.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.btn_quick.clicked.connect(self.show_quick_menu)
        layout.addWidget(self.btn_quick)

        if initial_value:
            self.set_value(initial_value)

    def _parse_valid_qdate(self, text: str) -> Optional[QDate]:
        """Parse Thai/numeric date string into a validated QDate, or None if empty/invalid."""
        if not text or not text.strip():
            return None
        parsed = parse_date_to_dmy(text)
        if not parsed:
            return None
        d, m, be_y, _ = parsed
        ce_y = be_y - 543 if be_y >= 2400 else be_y
        qd = QDate(ce_y, m, d)
        return qd if qd.isValid() else None

    def text(self) -> str:
        return self.txt_date.text().strip()

    def get_value(self) -> str:
        return self.text()

    def set_value(self, val: str):
        self._suppress_signal = True
        self.txt_date.setText(val or "")
        self.selected_date = self._parse_valid_qdate(val)
        self._suppress_signal = False

    def setText(self, val: str):
        self.set_value(val)

    def set_format(self, format_style: str):
        clean_fmt = normalize_date_format_style(format_style)
        self.current_format = clean_fmt
        idx = self.cmb_format.findData(clean_fmt)
        if idx >= 0 and self.cmb_format.currentIndex() != idx:
            self.cmb_format.setCurrentIndex(idx)
        else:
            self._reformat_current_value()

    def _on_format_changed(self, index: int):
        fmt_id = self.cmb_format.itemData(index)
        if fmt_id:
            self.current_format = fmt_id
            self._reformat_current_value()

    def _reformat_current_value(self):
        curr_text = self.text()
        if not curr_text:
            self.selected_date = None
            return

        target_date = self.selected_date if (self.selected_date and self.selected_date.isValid()) else curr_text
        new_formatted = format_thai_date_by_style(target_date, self.current_format)
        if new_formatted and new_formatted != curr_text:
            self._suppress_signal = True
            self.txt_date.setText(new_formatted)
            self._suppress_signal = False
            self.textChanged.emit(new_formatted)

    def _on_text_edited(self, new_text: str):
        if not self._suppress_signal:
            if not new_text.strip():
                self.selected_date = None
            else:
                self.selected_date = self._parse_valid_qdate(new_text)
            self.textChanged.emit(new_text)

    def apply_date(self, qdate: QDate):
        if not qdate or not qdate.isValid():
            return
        self.selected_date = qdate
        formatted = format_thai_date_by_style(qdate, self.current_format)
        # Suppress _on_text_edited so yearless formats (day_month) never clobber selected_date's year
        self._suppress_signal = True
        self.txt_date.setText(formatted)
        self._suppress_signal = False
        self.textChanged.emit(formatted)

    def show_calendar_popup(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("เลือกวันที่ (ปฏิทิน พ.ศ.)")
        dlg.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        dlg.setStyleSheet(
            f"QDialog {{ background-color: {COLOR_CARD_SURFACE}; "
            f"border: 1px solid {COLOR_BORDER_STANDARD}; border-radius: 10px; }}"
        )

        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        # Header title + Close button
        head_layout = QHBoxLayout()
        lbl_head = QLabel("เลือกวันที่ (ปฏิทิน พ.ศ.)")
        lbl_head.setObjectName("fieldLabel")
        head_layout.addWidget(lbl_head)
        head_layout.addStretch()

        btn_close = QPushButton()
        btn_close.setIcon(get_icon("x", color="#475569", size=14))
        btn_close.setFixedSize(28, 28)
        btn_close.setToolTip("ปิดหน้าต่าง")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setAutoDefault(False)
        btn_close.clicked.connect(dlg.reject)
        head_layout.addWidget(btn_close)
        lay.addLayout(head_layout)

        # Calendar Widget with true Buddhist Era (พ.ศ.) navigation bar
        cal = _ArabicCalendarWidget()
        initial_qdate = (
            self.selected_date
            if (self.selected_date and self.selected_date.isValid())
            else QDate.currentDate()
        )
        cal.setSelectedDate(initial_qdate)

        # Custom B.E. Navigation Bar: [◀] [Month Combo] [พ.ศ. Year SpinBox] [▶]
        nav_frame = QFrame()
        nav_frame.setObjectName("previewCalloutBox")
        nav_lay = QHBoxLayout(nav_frame)
        nav_lay.setContentsMargins(6, 5, 6, 5)
        nav_lay.setSpacing(6)

        btn_prev = QPushButton()
        btn_prev.setObjectName("secondaryButtonSmall")
        btn_prev.setIcon(get_icon("arrow-left", color=COLOR_TEXT_MAIN, size=14))
        btn_prev.setToolTip("เดือนก่อนหน้า")
        btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_prev.setAutoDefault(False)
        btn_prev.setFixedWidth(34)

        cmb_month = QComboBox()
        cmb_month.setObjectName("formInput")
        cmb_month.addItems(THAI_MONTH_NAMES)
        cmb_month.setCurrentIndex(initial_qdate.month() - 1)

        spin_be_year = QSpinBox()
        spin_be_year.setObjectName("formInput")
        spin_be_year.setLocale(QLocale.c())
        spin_be_year.setRange(2450, 2700)
        spin_be_year.setPrefix("พ.ศ. ")
        spin_be_year.setValue(initial_qdate.year() + 543)
        spin_be_year.setMinimumWidth(112)

        btn_next = QPushButton()
        btn_next.setObjectName("secondaryButtonSmall")
        btn_next.setIcon(get_icon("arrow-right", color=COLOR_TEXT_MAIN, size=14))
        btn_next.setToolTip("เดือนถัดไป")
        btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_next.setAutoDefault(False)
        btn_next.setFixedWidth(34)

        nav_lay.addWidget(btn_prev)
        nav_lay.addWidget(cmb_month, 1)
        nav_lay.addWidget(spin_be_year)
        nav_lay.addWidget(btn_next)
        lay.addWidget(nav_frame)

        _syncing_nav = [False]

        def _sync_nav_from_cal(ce_year: int, month: int):
            if _syncing_nav[0]:
                return
            _syncing_nav[0] = True
            cmb_month.setCurrentIndex(max(0, min(11, month - 1)))
            spin_be_year.setValue(ce_year + 543)
            _syncing_nav[0] = False

        def _apply_nav_to_cal():
            if _syncing_nav[0]:
                return
            _syncing_nav[0] = True
            ce_year = spin_be_year.value() - 543
            month = cmb_month.currentIndex() + 1
            cal.setCurrentPage(ce_year, month)
            _syncing_nav[0] = False

        btn_prev.clicked.connect(cal.showPreviousMonth)
        btn_next.clicked.connect(cal.showNextMonth)
        cmb_month.currentIndexChanged.connect(lambda _i: _apply_nav_to_cal())
        spin_be_year.valueChanged.connect(lambda _v: _apply_nav_to_cal())
        cal.currentPageChanged.connect(_sync_nav_from_cal)

        lay.addWidget(cal)

        # Live preview of currently selected date in active format
        lbl_preview = QLabel()
        lbl_preview.setObjectName("helperText")
        lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)

        def _update_preview():
            qd = cal.selectedDate()
            sample = format_thai_date_by_style(qd, self.current_format)
            lbl_preview.setText(f"วันที่ที่เลือก: {sample}")

        _update_preview()
        cal.selectionChanged.connect(_update_preview)
        lay.addWidget(lbl_preview)

        # Quick preset buttons row
        h_quick = QHBoxLayout()
        h_quick.setSpacing(6)
        today = QDate.currentDate()
        for label, days in [("วันนี้", 0), ("+7 วัน", 7), ("+14 วัน", 14), ("+30 วัน", 30)]:
            btn = QPushButton(label)
            btn.setObjectName("secondaryButtonSmall")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setAutoDefault(False)
            target_qdate = today.addDays(days)
            btn.clicked.connect(lambda checked=False, qd=target_qdate: (
                self.apply_date(qd),
                dlg.accept(),
            ))
            h_quick.addWidget(btn)
        lay.addLayout(h_quick)

        # Action buttons row (Cancel & Confirm)
        h_actions = QHBoxLayout()
        h_actions.setSpacing(8)

        btn_cancel = QPushButton("ยกเลิก")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setAutoDefault(False)
        btn_cancel.clicked.connect(dlg.reject)
        h_actions.addWidget(btn_cancel)

        btn_confirm = QPushButton("ยืนยันวันที่เลือก")
        btn_confirm.setObjectName("primaryButton")
        btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_confirm.setDefault(True)
        btn_confirm.clicked.connect(lambda: (
            self.apply_date(cal.selectedDate()),
            dlg.accept(),
        ))
        h_actions.addWidget(btn_confirm, 1)
        lay.addLayout(h_actions)

        cal.activated.connect(lambda qd: (
            self.apply_date(qd),
            dlg.accept(),
        ))

        dlg.adjustSize()

        # Position popup near anchor button and clamp strictly within screen bounds
        anchor = self.btn_cal
        btn_pos = anchor.mapToGlobal(QPoint(0, anchor.height()))
        screen = QGuiApplication.screenAt(btn_pos) or QGuiApplication.primaryScreen()
        x = btn_pos.x() - 60
        y = btn_pos.y() + 4
        if screen is not None:
            avail = screen.availableGeometry()
            w = dlg.width()
            h = dlg.height()
            if x + w > avail.right():
                x = avail.right() - w - 8
            if x < avail.left():
                x = avail.left() + 8
            if y + h > avail.bottom():
                above_y = anchor.mapToGlobal(QPoint(0, 0)).y() - h - 4
                y = above_y if above_y >= avail.top() else max(avail.top() + 8, avail.bottom() - h - 8)
        dlg.move(x, y)
        dlg.exec()

    def show_quick_menu(self):
        menu = QMenu(self)
        today = QDate.currentDate()
        options = [
            ("วันนี้", 0),
            ("วันพรุ่งนี้", 1),
            ("อีก 7 วัน (1 สัปดาห์)", 7),
            ("อีก 14 วัน (2 สัปดาห์)", 14),
            ("อีก 30 วัน (1 เดือน)", 30),
            ("อีก 60 วัน (2 เดือน)", 60),
            ("อีก 90 วัน (3 เดือน)", 90),
        ]

        for label, days in options:
            target = today.addDays(days)
            fmt_sample = format_thai_date_by_style(target, self.current_format)
            action = menu.addAction(f"{label} ({fmt_sample})")
            action.triggered.connect(lambda checked=False, qd=target: self.apply_date(qd))

        menu.exec(self.btn_quick.mapToGlobal(QPoint(0, self.btn_quick.height())))


def open_thai_calendar_popup(
    parent: Optional[QWidget],
    anchor_widget: Optional[QWidget],
    current_text: str,
    on_selected,
    format_style: str = "full"
) -> None:
    """
    Open the styled Thai Buddhist Era calendar popup near `anchor_widget` and invoke
    `on_selected(formatted_thai_date_str)` when the user selects a date.
    Shared by CaseInfoSectionWidget and CompromiseDetailsWidget.
    """
    picker = ThaiDatePickerWidget(initial_value=current_text or "", default_format=format_style, parent=parent)
    picker.setVisible(False)

    if anchor_widget is not None:
        picker.btn_cal = anchor_widget

    def _on_apply(qd: QDate):
        if qd and qd.isValid():
            formatted = format_thai_date_by_style(qd, format_style)
            on_selected(formatted)

    picker.apply_date = _on_apply
    picker.show_calendar_popup()
    picker.deleteLater()
