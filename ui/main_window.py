"""
CODS Main Application Window - Python Standalone 100% Offline
Refined Judicial Slate & Deep Amethyst Theme with Wizard Steps and Personal Templates
"""

import os
from typing import List, Dict, Any, Optional, Callable

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QMessageBox, QLabel, QPushButton
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeyEvent

from constants import DEFAULT_CASE_TYPES, APP_NAME, APP_VERSION
from services.excel_service import read_excel_data, guess_column_mapping
from services import storage_service
from services.icon_service import get_app_logo_icon, get_icon
from ui.dialogs import (
    TemplateManagerDialog, BenchManagerDialog, SignatoryRoleManagerDialog,
    CourtSettingsDialog, ShortcutsGuideDialog, AboutDialog
)
from ui.dialogs.base_dialog import BaseModalDialog, confirm_destructive
from ui.dialogs.welcome_wizard_dialog import WelcomeWizardDialog
from ui.theme import get_application_stylesheet, COLOR_PRIMARY, COLOR_DANGER, COLOR_TEXT_MUTED
from ui.components.sidebar import SidebarWidget
from ui.components.shortcut_bar import ShortcutTipBar
from ui.components.tutorial_overlay import TutorialOverlay, TutorialStep
from ui.pages.menu_page import MenuPage
from ui.pages.import_page import ImportPage
from ui.pages.table_page import TablePage
from ui.pages.doc_type_page import DocTypePage
from ui.pages.form_page import FormPage
from ui.pages.online_form_page import OnlineFormPage
from ui.pages.officer_report_form_page import OfficerReportFormPage


class CODSMainWindow(QMainWindow):
    """Main Application Window orchestrating navigation, state, and pages."""

    def __init__(
        self,
        progress_callback: Optional[Callable[[str, str], None]] = None,
        startup_report: Optional[Any] = None,
    ):
        super().__init__()
        self._progress_callback = progress_callback
        self._startup_report = startup_report
        self.setWindowTitle(f"ระบบสร้างรายงานกระบวนพิจารณาคดี ({APP_NAME} Offline v{APP_VERSION})")
        self.setWindowIcon(get_app_logo_icon())
        self.setMinimumSize(960, 600)
        self._apply_initial_geometry()

        # Application state
        self.current_step = 0  # 0: Menu, 1: Import, 2: Table, 3: DocType, 4: Form Wizard
        self.excel_headers: List[str] = []
        self.excel_rows: List[Dict[str, Any]] = []
        self.excel_filename: str = ""
        self.mapping: Dict[str, str] = {}
        self.selected_row_data: Dict[str, Any] = {}
        self.case_types_list: List[str] = list(DEFAULT_CASE_TYPES)

        self.current_doc_type: str = "report"
        self.is_online_report: bool = False

        self.init_ui()
        self.apply_theme()
        self.update_step_ui()
        QTimer.singleShot(250, self.check_first_run_tutorial)

    def _emit_init_progress(self, message: str, detail: str = ""):
        if self._progress_callback is not None:
            self._progress_callback(message, detail)

    def show_startup_template_warnings(self):
        """Show actionable alert after startup if any existing Word template is corrupted."""
        report = self._startup_report
        corrupted = getattr(report, "corrupted_templates", None) if report is not None else None
        if not corrupted:
            return
        lines = [f"• {fname}: {reason}" for _key, fname, reason in corrupted]
        first_key = corrupted[0][0]
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle("ตรวจพบแม่แบบ Word ที่ควรตรวจสอบ")
        msg.setText(
            "ระบบตรวจสอบพบไฟล์แม่แบบ Word (.docx) ที่อาจชำรุดหรือไม่สมบูรณ์:\n\n"
            + "\n".join(lines)
            + "\n\nท่านสามารถเปิดหน้าต่างกู้คืนแม่แบบเพื่อตรวจสอบหรือกู้คืนเป็นต้นฉบับได้"
        )
        btn_recover = msg.addButton("เปิดหน้าต่างกู้คืนแม่แบบ", QMessageBox.ButtonRole.AcceptRole)
        btn_close = msg.addButton("ปิด", QMessageBox.ButtonRole.RejectRole)
        msg.setDefaultButton(btn_close)
        msg.exec()
        if msg.clickedButton() == btn_recover:
            self.open_template_recovery(first_key)

    def _apply_initial_geometry(self):
        """Clamp initial window size cleanly within the available screen geometry."""
        screen = QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = min(1240, max(960, int(avail.width() * 0.9)))
            h = min(840, max(600, int(avail.height() * 0.9)))
            self.resize(w, h)
            x = avail.x() + (avail.width() - w) // 2
            y = avail.y() + (avail.height() - h) // 2
            self.move(x, y)
        else:
            self.resize(1200, 800)

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Left Sidebar Navigation
        self.sidebar = SidebarWidget(self)
        self.sidebar.step_navigation_requested.connect(self.handle_sidebar_step_nav)
        self.sidebar.template_manager_requested.connect(self.open_template_manager)
        self.sidebar.bench_manager_requested.connect(self.open_bench_manager)
        self.sidebar.signatory_roles_requested.connect(self.open_signatory_role_manager)
        self.sidebar.court_settings_requested.connect(self.open_court_settings)
        self.sidebar.tutorial_requested.connect(self.open_tutorial_menu)
        self.sidebar.about_requested.connect(self.open_about_dialog)
        main_layout.addWidget(self.sidebar)
        self._emit_init_progress("กำลังสร้างหน้าต่างการทำงาน...", "แถบนำทางหลัก (Sidebar)")

        # 2. Central Content Area (Stacked Pages & Bottom Shortcut Bar)
        content_container = QWidget()
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setObjectName("contentArea")

        # Page 0: Main Menu
        self.page_menu = MenuPage(self)
        self.page_menu.start_requested.connect(lambda: self.go_to_step(1))
        self.page_menu.template_manager_requested.connect(self.open_template_manager)
        self.page_menu.bench_manager_requested.connect(self.open_bench_manager)
        self.page_menu.signatory_roles_requested.connect(self.open_signatory_role_manager)
        self.page_menu.court_settings_requested.connect(self.open_court_settings)
        self.page_menu.template_share_requested.connect(self.open_template_share_dialog)
        self.page_menu.about_requested.connect(self.open_about_dialog)
        self.stacked_widget.addWidget(self.page_menu)

        # Page 1: Excel Import
        self.page_import = ImportPage(self)
        self.page_import.back_requested.connect(lambda: self.go_to_step(0))
        self.page_import.file_selected.connect(self.load_excel_file)
        self.stacked_widget.addWidget(self.page_import)
        self._emit_init_progress("กำลังสร้างหน้าต่างการทำงาน...", "หน้าหลักและหน้านำเข้าไฟล์ Excel")

        # Page 2: Case Table Selection
        self.page_table = TablePage(self)
        self.page_table.change_file_requested.connect(lambda: self.go_to_step(1))
        self.page_table.proceed_to_form_requested.connect(self.handle_proceed_from_table)
        self.page_table.doc_type_changed.connect(self.handle_doc_type_changed)
        self.page_table.row_selected.connect(self.handle_row_selected)
        self.stacked_widget.addWidget(self.page_table)

        # Page 3: Document Type Selection
        self.page_doc_type = DocTypePage(self)
        self.page_doc_type.back_requested.connect(lambda: self.go_to_step(2))
        self.page_doc_type.doc_type_selected.connect(self.handle_doc_type_selected)
        self.stacked_widget.addWidget(self.page_doc_type)
        self._emit_init_progress("กำลังสร้างหน้าต่างการทำงาน...", "หน้าตารางคดีและหน้าเลือกประเภทเอกสาร")

        # Page 4: Report / Compromise Form
        self.page_form = FormPage(self)
        self.page_form.back_to_doc_type_requested.connect(lambda: self.go_to_step(3))
        self.page_form.back_to_table_requested.connect(lambda: self.go_to_step(2))
        self.page_form.bench_manager_requested.connect(self.open_bench_manager)
        self.page_form.court_saved_as_default.connect(self.handle_court_saved_as_default)
        self.page_form.quick_switch_doc_type_requested.connect(self.handle_quick_switch_doc_type)
        self.stacked_widget.addWidget(self.page_form)
        self._emit_init_progress("กำลังสร้างหน้าต่างการทำงาน...", "แบบฟอร์มรายงานกระบวนพิจารณาและคำพิพากษาตามยอม")

        # Page 4 (Online): Online Proceedings Report Form
        self.page_online_form = OnlineFormPage(self)
        self.page_online_form.back_to_doc_type_requested.connect(lambda: self.go_to_step(3))
        self.page_online_form.back_to_table_requested.connect(lambda: self.go_to_step(2))
        self.page_online_form.bench_manager_requested.connect(self.open_bench_manager)
        self.page_online_form.court_saved_as_default.connect(self.handle_court_saved_as_default)
        self.page_online_form.quick_switch_doc_type_requested.connect(self.handle_quick_switch_doc_type)
        self.stacked_widget.addWidget(self.page_online_form)
        self._emit_init_progress("กำลังสร้างหน้าต่างการทำงาน...", "แบบฟอร์มรายงานกระบวนพิจารณาออนไลน์")

        # Page 4 (Officer Report): Form 23
        self.page_officer_form = OfficerReportFormPage(self)
        self.page_officer_form.back_to_doc_type_requested.connect(lambda: self.go_to_step(3))
        self.page_officer_form.back_to_table_requested.connect(lambda: self.go_to_step(2))
        self.page_officer_form.court_saved_as_default.connect(self.handle_court_saved_as_default)
        self.page_officer_form.owner_saved_as_default.connect(self.handle_owner_saved_as_default)
        self.page_officer_form.quick_switch_doc_type_requested.connect(self.handle_quick_switch_doc_type)
        self.stacked_widget.addWidget(self.page_officer_form)

        content_layout.addWidget(self.stacked_widget, 1)

        # Bottom Shortcut Tip Bar
        self.shortcut_bar = ShortcutTipBar(self)
        self.shortcut_bar.shortcuts_dialog_requested.connect(self.open_shortcuts_guide)
        content_layout.addWidget(self.shortcut_bar)

        main_layout.addWidget(content_container, 1)
        self._emit_init_progress("กำลังสร้างหน้าต่างการทำงาน...", "แบบฟอร์มรายงานเจ้าหน้าที่และแถบคีย์ลัด")

    def apply_theme(self):
        self.setStyleSheet(get_application_stylesheet())

    def update_step_ui(self):
        self.sidebar.set_current_step(self.current_step)

    def handle_sidebar_step_nav(self, step_idx: int):
        if step_idx == -1 or step_idx == 1:
            self.go_to_step(1)
        else:
            self.go_to_step(step_idx)

    def _get_active_form_page(self):
        """Return whichever Step 4 form page is active for the current document type."""
        if self.current_doc_type == "officer_report":
            return self.page_officer_form
        if getattr(self, "is_online_report", False):
            return self.page_online_form
        return self.page_form

    def closeEvent(self, event):
        """Prompt confirmation if user has unsaved changes in form."""
        active_form = self._get_active_form_page()
        if self.current_step == 4 and hasattr(active_form, "has_unsaved_content") and active_form.has_unsaved_content():
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle("ยืนยันการปิดโปรแกรม")
            msg.setText(
                "ท่านมีข้อมูลที่กำลังกรอกอยู่ในแบบฟอร์ม\n"
                "หากปิดโปรแกรม ข้อมูลที่ยังไม่ได้สร้างเป็นเอกสาร Word จะสูญหาย\n\n"
                "ท่านต้องการปิดโปรแกรมหรือไม่?"
            )
            btn_close = msg.addButton("ปิดโปรแกรม", QMessageBox.ButtonRole.DestructiveRole)
            btn_cancel = msg.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(btn_cancel)
            msg.exec()
            if msg.clickedButton() != btn_close:
                event.ignore()
                return
        event.accept()

    def go_to_step(self, step_idx: int):
        if self.current_step == 4 and step_idx < 4:
            active_form = self._get_active_form_page()
            if hasattr(active_form, "has_unsaved_content") and active_form.has_unsaved_content():
                msg = QMessageBox(self)
                msg.setIcon(QMessageBox.Icon.Question)
                msg.setWindowTitle("ยืนยันการย้อนกลับ")
                msg.setText(
                    "ท่านมีข้อมูลหรือย่อหน้าที่แก้ไขค้างไว้ในแบบฟอร์ม\n"
                    "การย้อนกลับจะทำให้ข้อมูลที่ยังไม่ได้บันทึกสูญหาย\n\n"
                    "ท่านต้องการย้อนกลับหรือไม่?"
                )
                btn_back = msg.addButton("ย้อนกลับ", QMessageBox.ButtonRole.DestructiveRole)
                btn_cancel = msg.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
                msg.setDefaultButton(btn_cancel)
                msg.exec()
                if msg.clickedButton() != btn_back:
                    return

        if step_idx == 2:
            if not self.excel_rows or self.page_table.table_widget.rowCount() == 0:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกไฟล์ Excel ที่มีข้อมูลคดีก่อนเข้าสู่ขั้นตอนที่ 2")
                step_idx = 1
        elif step_idx == 3:
            if not self.excel_rows or self.page_table.table_widget.rowCount() == 0:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกไฟล์ Excel ในขั้นตอนที่ 1 ก่อน")
                step_idx = 1
            elif not self.selected_row_data:
                orig_idx = self.page_table.get_selected_original_index()
                if orig_idx is not None and 0 <= orig_idx < len(self.excel_rows):
                    self.handle_row_selected(orig_idx)
                else:
                    QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกคดีจากตารางในขั้นตอนที่ 2 ก่อน")
                    step_idx = 2
            if self.selected_row_data:
                self.page_doc_type.set_case_info(self.selected_row_data, self.mapping)
                self.page_doc_type.set_selected_type(self.current_doc_type, getattr(self, "is_online_report", False))
        elif step_idx == 4:
            if not self.excel_rows or self.page_table.table_widget.rowCount() == 0:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกไฟล์ Excel ในขั้นตอนที่ 1 ก่อน")
                step_idx = 1
            elif not self.selected_row_data:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกคดีจากตารางในขั้นตอนที่ 2 ก่อน")
                step_idx = 2

        self.current_step = step_idx
        if step_idx == 4:
            self.stacked_widget.setCurrentWidget(self._get_active_form_page())
        else:
            step_widgets = [self.page_menu, self.page_import, self.page_table, self.page_doc_type, self.page_form]
            if 0 <= step_idx < len(step_widgets):
                self.stacked_widget.setCurrentWidget(step_widgets[step_idx])
        self.update_step_ui()

        if step_idx == 2:
            self.page_table.focus_search()
        elif step_idx == 4:
            self._get_active_form_page().focus_first_field()

        if 0 <= step_idx <= 4:
            QTimer.singleShot(
                250,
                lambda s=step_idx: self.show_step_tutorial(s) if self.current_step == s else None,
            )

    def open_shortcuts_guide(self):
        """Open keyboard shortcuts reference dialog."""
        dlg = ShortcutsGuideDialog(self)
        dlg.exec()

    def keyPressEvent(self, event: QKeyEvent):
        """Global keyboard shortcut routing (preserves native PageUp/PageDown scrolling)."""
        key = event.key()
        modifiers = event.modifiers()

        # F1: Open shortcuts guide
        if key == Qt.Key.Key_F1:
            self.open_shortcuts_guide()
            event.accept()
            return

        # F12 or Ctrl+I: Open About dialog
        if key == Qt.Key.Key_F12 or (modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_I):
            self.open_about_dialog()
            event.accept()
            return

        # Ctrl+F: Focus search in Step 2 Table
        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_F:
            if self.current_step != 2 and self.excel_rows:
                self.go_to_step(2)
            if self.current_step == 2:
                self.page_table.focus_search()
                event.accept()
                return

        # Ctrl+O: Open Excel file (respects unsaved-changes guard)
        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_O:
            if self.current_step != 1:
                self.go_to_step(1)
                if self.current_step != 1:
                    event.accept()
                    return
            self.page_import.trigger_file_dialog()
            event.accept()
            return

        # Ctrl+S or F5: Generate Word Document (Step 4 only)
        if (modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_S) or key == Qt.Key.Key_F5:
            if self.current_step == 4:
                self._get_active_form_page().trigger_generate_document()
                event.accept()
                return

        # Ctrl+T: Paragraph Template Manager
        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_T:
            self.open_template_manager()
            event.accept()
            return

        # Ctrl+B: Bench Pairing Manager
        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_B:
            self.open_bench_manager()
            event.accept()
            return

        # Ctrl+H: Return to Main Menu
        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_H:
            self.go_to_step(0)
            event.accept()
            return

        # Ctrl+1 / 2 / 3 / 4: Jump between Wizard Steps
        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_1:
            self.go_to_step(1)
            event.accept()
            return

        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_2:
            if self.excel_rows and self.page_table.table_widget.rowCount() > 0:
                self.go_to_step(2)
            else:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกไฟล์ Excel ที่มีข้อมูลคดีก่อน")
                self.go_to_step(1)
            event.accept()
            return

        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_3:
            if self.selected_row_data:
                self.go_to_step(3)
            else:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกคดีจากตารางในขั้นตอนที่ 2 ก่อน")
            event.accept()
            return

        if modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_4:
            if self.selected_row_data:
                self.go_to_step(4)
            else:
                QMessageBox.information(self, "แจ้งเตือน", "กรุณาเลือกคดีจากตารางในขั้นตอนที่ 2 ก่อน")
            event.accept()
            return

        # Step 4 sub-tab switching: Alt+Left / Alt+Right and Ctrl+Tab / Ctrl+Shift+Tab
        if self.current_step == 4:
            active_form = self._get_active_form_page()
            go_next_tab = (
                (modifiers == Qt.KeyboardModifier.AltModifier and key == Qt.Key.Key_Right)
                or (modifiers == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_Tab)
            )
            go_prev_tab = (
                (modifiers == Qt.KeyboardModifier.AltModifier and key == Qt.Key.Key_Left)
                or (
                    modifiers == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
                    and key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab)
                )
            )
            max_sec = active_form.max_section_index() if hasattr(active_form, "max_section_index") else 2
            if go_next_tab and active_form.form_section < max_sec:
                if active_form.form_section == 0 and hasattr(active_form, "handle_next_to_attendees"):
                    active_form.handle_next_to_attendees()
                else:
                    active_form.set_form_section(active_form.form_section + 1)
                event.accept()
                return
            if go_prev_tab and active_form.form_section > 0:
                active_form.set_form_section(active_form.form_section - 1)
                event.accept()
                return

        # Step 3 (DocType Selection): Arrow Left/Right to cycle cards, Enter to confirm
        if self.current_step == 3:
            if key in (Qt.Key.Key_Left, Qt.Key.Key_Up):
                self.current_doc_type = self.page_doc_type.cycle_doc_type(-1)
                event.accept()
                return
            elif key in (Qt.Key.Key_Right, Qt.Key.Key_Down):
                self.current_doc_type = self.page_doc_type.cycle_doc_type(1)
                event.accept()
                return
            elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                is_on = getattr(self.page_doc_type, "is_online_report", False)
                selected = getattr(self.page_doc_type, "selected_type", None) or self.current_doc_type or "report"
                self.handle_doc_type_selected(selected, is_on)
                event.accept()
                return

        super().keyPressEvent(event)

    # -------------------------------------------------------------------------
    # Backward Compatibility Proxies for Tests and Direct Access
    # -------------------------------------------------------------------------
    @property
    def paragraph_cards(self):
        return self.page_form.paragraph_cards

    @property
    def para_placeholder(self):
        return self.page_form.para_placeholder

    @property
    def btn_bottom_add_para(self):
        return self.page_form.btn_bottom_add_para

    @property
    def txt_case_type(self):
        return self.page_form.txt_case_type

    @property
    def case_type_model(self):
        return self.page_form.case_type_model

    @property
    def form_sub_stack(self):
        return self.page_form.form_sub_stack

    @property
    def table_widget(self):
        return self.page_table.table_widget

    @property
    def filter_input(self):
        return self.page_table.filter_input

    def set_form_section(self, idx: int):
        self.page_form.set_form_section(idx)

    def add_paragraph_card(self, initial_text: str = ""):
        return self.page_form.add_paragraph_card(initial_text)

    def delete_paragraph_card(self, card):
        return self.page_form.delete_paragraph_card(card)

    # -------------------------------------------------------------------------
    # Event Handlers: Excel Import & Selection
    # -------------------------------------------------------------------------
    def load_excel_file(self, file_path: str):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            headers, rows = read_excel_data(file_path)
            if not rows:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(self, "แจ้งเตือน", "ไม่พบข้อมูลแถวในไฟล์ Excel ที่เลือก")
                return

            self.excel_headers = headers
            self.excel_rows = rows
            self.excel_filename = os.path.basename(file_path)
            self.mapping = guess_column_mapping(headers, rows)

            # Harvest unique case types from Excel and update completers across all forms
            excel_case_types = set()
            type_col = self.mapping.get("case_type")
            if type_col:
                for r in rows:
                    v = str(r.get(type_col, "")).strip()
                    if v:
                        excel_case_types.add(v)
            else:
                for col in (rows[0].keys() if rows else []):
                    if any(kw in col for kw in ["ประเภท", "ความ", "คดี"]):
                        for r in rows:
                            v = str(r.get(col, "")).strip()
                            if v and len(v) < 40:
                                excel_case_types.add(v)

            combined = list(DEFAULT_CASE_TYPES)
            for ct in sorted(excel_case_types):
                if ct not in combined:
                    combined.append(ct)
            self.case_types_list = combined
            self.page_form.update_case_types(self.case_types_list)
            self.page_online_form.update_case_types(self.case_types_list)
            self.page_officer_form.update_case_types(self.case_types_list)

            self.page_table.set_table_data(headers, rows, self.excel_filename, self.mapping)

            if not self.excel_rows or self.page_table.table_widget.rowCount() == 0:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(self, "แจ้งเตือน", "ไม่พบข้อมูลคดีในตาราง กรุณาเลือกไฟล์ Excel อื่น")
                self.go_to_step(1)
                return

            if self.excel_rows:
                self.handle_row_selected(0)

            try:
                storage_service.add_recent_file(
                    file_path=file_path,
                    file_name=self.excel_filename,
                    file_size=os.path.getsize(file_path) if os.path.exists(file_path) else 0,
                    case_count=len(rows),
                )
                self.page_import.refresh_recent_files()
            except Exception:
                pass

            QApplication.restoreOverrideCursor()
            self.go_to_step(2)
        except Exception as e:
            while QApplication.overrideCursor():
                QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "เกิดข้อผิดพลาด", f"ไม่สามารถอ่านไฟล์ Excel ได้:\n{str(e)}")
        finally:
            while QApplication.overrideCursor():
                QApplication.restoreOverrideCursor()

    def handle_doc_type_changed(self, doc_type: str):
        self.current_doc_type = doc_type
        self.is_online_report = False
        self.page_form.set_doc_type(doc_type)

    def handle_row_selected(self, orig_idx: int):
        if 0 <= orig_idx < len(self.excel_rows):
            row = self.excel_rows[orig_idx]
            self.selected_row_data = row
            self.page_form.load_case_row(row, self.mapping)
            self.page_online_form.load_case_row(row, self.mapping)
            self.page_officer_form.load_case_row(row, self.mapping)
            if not self.page_form.txt_court_name.text().strip():
                default_court = storage_service.get_default_court_name()
                if default_court:
                    self.page_form.txt_court_name.setText(default_court)
                    self.page_online_form.txt_court_name.setText(default_court)
                    self.page_officer_form.txt_court_name.setText(default_court)

    def handle_proceed_from_table(self):
        """From Step 2 (Table), proceed to Step 3 (Select Doc Type)."""
        if not self.selected_row_data:
            orig_idx = self.page_table.get_selected_original_index()
            if orig_idx is not None and 0 <= orig_idx < len(self.excel_rows):
                self.handle_row_selected(orig_idx)
            else:
                QMessageBox.warning(self, "แจ้งเตือน", "กรุณาคลิกเลือกคดีในตารางก่อน")
                return

        self.page_doc_type.set_case_info(self.selected_row_data, self.mapping)
        self.page_doc_type.set_selected_type(self.current_doc_type, getattr(self, "is_online_report", False))
        self.go_to_step(3)

    def handle_proceed_to_form(self):
        """Backwards compatibility proxy for proceed_to_form_requested."""
        self.handle_proceed_from_table()

    def handle_doc_type_selected(self, doc_type: str, is_online: bool = False):
        """From Step 3 (Doc Type Selection), proceed to Step 4 (Form Wizard)."""
        self.current_doc_type = doc_type
        self.is_online_report = is_online if doc_type == "report" else False
        self.page_table.set_doc_type(doc_type)

        if not self.selected_row_data:
            orig_idx = self.page_table.get_selected_original_index()
            if orig_idx is not None and 0 <= orig_idx < len(self.excel_rows):
                self.handle_row_selected(orig_idx)
            else:
                QMessageBox.warning(self, "แจ้งเตือน", "กรุณาคลิกเลือกคดีในตารางก่อน")
                self.go_to_step(2)
                return

        default_court = storage_service.get_default_court_name()

        if doc_type == "officer_report":
            if self.selected_row_data and self.mapping:
                self.page_officer_form.load_case_row(self.selected_row_data, self.mapping)
            if not self.page_officer_form.txt_court_name.text().strip() and default_court:
                self.page_officer_form.txt_court_name.setText(default_court)
            self.page_officer_form.set_form_section(0)
        elif self.is_online_report:
            if self.selected_row_data and self.mapping:
                self.page_online_form.load_case_row(self.selected_row_data, self.mapping)
            if not self.page_online_form.txt_court_name.text().strip() and default_court:
                self.page_online_form.txt_court_name.setText(default_court)
            self.page_online_form.set_form_section(0)
        else:
            self.page_form.set_doc_type(doc_type)
            if self.selected_row_data and self.mapping:
                self.page_form.load_case_row(self.selected_row_data, self.mapping)
            if not self.page_form.txt_court_name.text().strip() and default_court:
                self.page_form.txt_court_name.setText(default_court)
            self.page_form.set_form_section(0)

        self.go_to_step(4)

    def handle_quick_switch_doc_type(self, target_doc_type: str):
        """Quick-switch directly between Step 4 document types while preserving edited case metadata."""
        source_form = self._get_active_form_page()

        # Only prompt confirmation if paragraphs or signatories would be lost;
        # Section 1 case metadata and bench judges are automatically carried over.
        has_paragraphs = any(
            hasattr(card, "get_text") and card.get_text().strip()
            for card in getattr(source_form, "paragraph_cards", [])
        )
        has_signatories = False
        if hasattr(source_form, "signatories_widget"):
            sigs_visible = getattr(source_form, "is_signatories_shown", lambda: True)()
            if getattr(source_form, "doc_type", "") != "compromise" and sigs_visible:
                has_signatories = bool(source_form.signatories_widget.get_signatories())

        if has_paragraphs or has_signatories:
            doc_labels = {
                "report": "รายงานกระบวนพิจารณา",
                "compromise": "คำพิพากษาตามยอม",
                "officer_report": "รายงานเจ้าหน้าที่",
            }
            target_label = doc_labels.get(target_doc_type, target_doc_type)
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle("ยืนยันการสลับประเภทเอกสาร")
            msg.setText(
                f"ท่านมีข้อมูลย่อหน้าหรือรายชื่อผู้มาศาลที่กรอกค้างไว้ในหน้าปัจจุบัน\n"
                f"ต้องการสลับไปยัง '{target_label}' หรือไม่?\n"
                "(ข้อมูลคดีที่แก้ไขล่าสุดในส่วนที่ 1 จะถูกถ่ายโอนตามไปด้วย)"
            )
            btn_switch = msg.addButton("สลับประเภทเอกสาร", QMessageBox.ButtonRole.AcceptRole)
            btn_cancel = msg.addButton("ยกเลิก", QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(btn_cancel)
            msg.exec()
            if msg.clickedButton() != btn_switch:
                return

        edited_case = {}
        if hasattr(source_form, "case_info_widget"):
            edited_case = source_form.case_info_widget.get_case_data()

        edited_judges = None
        if hasattr(source_form, "bench_widget"):
            j1 = source_form.bench_widget.txt_judge1.text().strip()
            j2 = source_form.bench_widget.txt_judge2.text().strip()
            if j1 or j2:
                edited_judges = (j1, j2)

        self.handle_doc_type_selected(target_doc_type, is_online=False)

        target_form = self._get_active_form_page()
        if edited_case and hasattr(target_form, "case_info_widget"):
            target_form.case_info_widget.apply_case_data(edited_case)
            if target_doc_type == "compromise" and hasattr(target_form, "compromise_widget"):
                h_date = edited_case.get("hearing_date", "")
                if h_date:
                    target_form.compromise_widget.set_compromise_date(h_date, emit_signal=False)

        if edited_judges and hasattr(target_form, "bench_widget"):
            j1, j2 = edited_judges
            if j1:
                target_form.bench_widget.txt_judge1.setText(j1)
            if j2:
                target_form.bench_widget.txt_judge2.setText(j2)

    # -------------------------------------------------------------------------
    # Dialog Openers
    # -------------------------------------------------------------------------
    def open_bench_manager(self):
        dlg = BenchManagerDialog(self)
        dlg.exec()
        self.page_form.refresh_judge1_completer()
        self.page_online_form.refresh_judge1_completer()
        current_j1 = self.page_form.cmb_judge1.currentText().strip()
        if current_j1:
            self.page_form.handle_judge1_changed(current_j1)
            self.page_online_form.handle_judge1_changed(current_j1)

    def open_template_manager(self):
        dlg = TemplateManagerDialog(self)
        dlg.exec()

    def open_signatory_role_manager(self):
        dlg = SignatoryRoleManagerDialog(self)
        dlg.exec()
        self.page_form.signatories_widget.refresh_chips()
        self.page_online_form.signatories_widget.refresh_chips()
        self.page_officer_form.refresh_preset_roles()

    def handle_court_saved_as_default(self, court_name: str):
        """React to court name saved from form page."""
        self.page_menu.update_court_description(court_name)
        if hasattr(self.sidebar, "refresh_court_badge"):
            self.sidebar.refresh_court_badge(court_name)

    def handle_owner_saved_as_default(self, _owner_name: str, _owner_position: str):
        """React to owner name/position saved as default from OfficerReportFormPage."""
        self.page_menu.update_court_description()

    def open_court_settings(self):
        dlg = CourtSettingsDialog(self)
        if dlg.exec():
            default_court = storage_service.get_default_court_name()
            self.page_menu.update_court_description(default_court)
            self.page_form.txt_court_name.setText(default_court)
            self.page_online_form.txt_court_name.setText(default_court)
            self.page_officer_form.txt_court_name.setText(default_court)
            self.page_officer_form.refresh_default_owner()
            if hasattr(self.sidebar, "refresh_court_badge"):
                self.sidebar.refresh_court_badge(default_court)

    def open_template_share_dialog(self, import_file_path: Optional[str] = None):
        """Open Export / Import Template Share Package dialog (optionally preloaded with a .cods file)."""
        from ui.dialogs.template_share_dialog import TemplateShareDialog
        dlg = TemplateShareDialog(
            self,
            initial_tab=1 if import_file_path else 0,
            import_file_path=import_file_path,
        )
        dlg.exec()
        if dlg.import_completed:
            default_court = storage_service.get_default_court_name()
            self.page_menu.update_court_description(default_court)
            if hasattr(self.sidebar, "refresh_court_badge"):
                self.sidebar.refresh_court_badge(default_court)
            if default_court:
                if not self.page_form.txt_court_name.text().strip():
                    self.page_form.txt_court_name.setText(default_court)
                if not self.page_online_form.txt_court_name.text().strip():
                    self.page_online_form.txt_court_name.setText(default_court)
                if not self.page_officer_form.txt_court_name.text().strip():
                    self.page_officer_form.txt_court_name.setText(default_court)
            self.page_form.refresh_judge1_completer()
            self.page_online_form.refresh_judge1_completer()
            self.page_form.signatories_widget.refresh_chips()
            self.page_online_form.signatories_widget.refresh_chips()
            self.page_officer_form.refresh_preset_roles()

    def open_template_recovery(self, tpl_key: Optional[str] = None):
        """Open the Word Template Diagnostic and Recovery Dialog."""
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog(self, initial_tpl_key=tpl_key)
        dlg.exec()

    def open_about_dialog(self):
        """Open About dialog displaying system specs, version, changelog, and directories."""
        dlg = AboutDialog(self)
        dlg.exec()

    def check_first_run_tutorial(self):
        """Check if this is the first launch or v2.0 upgrade and prompt the setup wizard once."""
        if (
            not storage_service.is_tutorial_completed("welcome_wizard")
            or not storage_service.is_tutorial_completed("setup_wizard_v2_done")
        ):
            self.open_welcome_wizard()
        elif not storage_service.is_tutorial_completed("step_menu"):
            self.show_step_tutorial(0)

    def open_welcome_wizard(self):
        """Launch the 5-step first-time setup wizard dialog."""
        dlg = WelcomeWizardDialog(self)
        if dlg.exec():
            court_name = storage_service.get_default_court_name()
            if court_name:
                self.handle_court_saved_as_default(court_name)
            if hasattr(self, "page_officer_form") and hasattr(self.page_officer_form, "refresh_owner_defaults"):
                self.page_officer_form.refresh_owner_defaults()
            if hasattr(self, "page_officer_form") and hasattr(self.page_officer_form, "apply_signatories_visibility"):
                self.page_officer_form.apply_signatories_visibility(
                    storage_service.get_officer_report_show_signatories()
                )
            if hasattr(self, "page_online_form") and hasattr(self.page_online_form, "online_signatories_widget"):
                plat = storage_service.get_default_online_platform()
                if plat and hasattr(self.page_online_form.online_signatories_widget, "txt_platform"):
                    self.page_online_form.online_signatories_widget.txt_platform.setText(plat)

            selected_excel = getattr(dlg, "selected_excel_path", "")
            if selected_excel and os.path.isfile(selected_excel):
                QTimer.singleShot(100, lambda p=selected_excel: self.load_excel_file(p))
            else:
                QTimer.singleShot(
                    350,
                    lambda: self.show_step_tutorial(0) if self.current_step == 0 else None,
                )

    def show_step_tutorial(self, step_idx: int, force: bool = False):
        """Display interactive spotlight tutorial for the given step if not completed or forced."""
        key_map = {
            0: ("step_menu", self.page_menu),
            1: ("step_import", self.page_import),
            2: ("step_table", self.page_table),
            3: ("step_doctype", self.page_doc_type),
            4: ("step_form", self.page_form),
        }
        if step_idx not in key_map:
            return

        tut_key, page = key_map[step_idx]
        if step_idx == 4:
            if self.current_doc_type == "officer_report":
                page = self.page_officer_form
                tut_key = "step_officer_form"
            elif getattr(self, "is_online_report", False):
                page = self.page_online_form
                tut_key = "step_online_form"

        if not force and storage_service.is_tutorial_completed(tut_key):
            return

        if hasattr(page, "get_tutorial_steps"):
            steps = list(page.get_tutorial_steps())
            if step_idx == 0 and hasattr(self, "sidebar") and hasattr(self.sidebar, "tools_title"):
                steps.append(TutorialStep(
                    target=self.sidebar.tools_title,
                    title="เมนูคลังข้อมูลและการตั้งค่า",
                    description="ท่านสามารถเปิดคลังแม่แบบย่อหน้า คู่องค์คณะ บทบาทผู้มาศาล หรือตั้งค่าศาลเริ่มต้นจากแถบด้านซ้ายได้ทุกเมื่อ",
                    preferred_position="right",
                ))
            if steps:
                for child in self.findChildren(TutorialOverlay):
                    child.close_and_cleanup()
                overlay = TutorialOverlay(self, tut_key, steps)
                overlay.show()

    def open_tutorial_menu(self):
        """Modal menu built with BaseModalDialog & theme styles for launching tutorials."""
        dlg = BaseModalDialog(self)
        dlg.setWindowTitle("แนะนำการใช้งาน")
        root = QVBoxLayout(dlg)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(dlg.build_header(
            "ศูนย์แนะนำการใช้งานระบบ CODS",
            "เลือกรูปแบบการแนะนำที่ท่านต้องการ",
            icon_name="book-open",
        ))

        body = QVBoxLayout()
        body.setContentsMargins(24, 18, 24, 18)
        body.setSpacing(10)

        actions = [
            ("เริ่มตัวช่วยตั้งค่าเริ่มต้น", "play-circle", COLOR_PRIMARY, "secondaryButton",
             lambda: (dlg.accept(), self.open_welcome_wizard())),
            ("แนะนำเมนูคลังข้อมูลและการตั้งค่า", "book-open", COLOR_PRIMARY, "secondaryButton",
             lambda: (dlg.accept(), self.go_to_step(0), self.show_step_tutorial(0, force=True))),
            ("แนะนำหน้าจอปัจจุบัน", "lightbulb", COLOR_TEXT_MUTED, "secondaryButton",
             lambda: (dlg.accept(), self.show_step_tutorial(self.current_step, force=True))),
            ("คู่มือคีย์ลัดทั้งหมด (F1)", "keyboard", COLOR_TEXT_MUTED, "secondaryButton",
             lambda: (dlg.accept(), self.open_shortcuts_guide())),
        ]

        for label, icon_name, icon_color, obj_name, callback in actions:
            btn = QPushButton(label, dlg)
            btn.setObjectName(obj_name)
            btn.setIcon(get_icon(icon_name, color=icon_color, size=17))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(callback)
            body.addWidget(btn)

        btn_reset = QPushButton("รีเซ็ตการแนะนำทั้งหมด", dlg)
        btn_reset.setObjectName("dangerButton")
        btn_reset.setIcon(get_icon("rotate-ccw", color=COLOR_DANGER, size=17))
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)

        def do_reset():
            if not confirm_destructive(
                dlg,
                "ยืนยันการรีเซ็ตคำแนะนำ",
                "ท่านต้องการรีเซ็ตสถานะคำแนะนำทั้งหมดเพื่อให้แสดงใหม่ในทุกหน้าจอหรือไม่?",
                confirm_label="รีเซ็ตคำแนะนำ",
            ):
                return
            storage_service.reset_all_tutorials()
            dlg.accept()
            QMessageBox.information(
                self,
                "รีเซ็ตคำแนะนำสำเร็จ",
                "ระบบได้รีเซ็ตสถานะคำแนะนำเรียบร้อยแล้ว คำแนะนำจะแสดงใหม่อัตโนมัติเมื่อท่านเข้าสู่แต่ละหน้าจอ",
            )

        btn_reset.clicked.connect(do_reset)
        body.addWidget(btn_reset)
        root.addLayout(body, 1)

        btn_close = QPushButton("ปิดหน้าต่าง", dlg)
        btn_close.setObjectName("secondaryButton")
        btn_close.clicked.connect(dlg.reject)
        footer, f_lay = dlg.build_footer()
        f_lay.addStretch()
        f_lay.addWidget(btn_close)
        root.addWidget(footer)

        dlg.configure_dialog_buttons()
        dlg.clamp_to_screen(480, 440, min_w=420, min_h=340)
        dlg.exec()


JADSMainWindow = CODSMainWindow
