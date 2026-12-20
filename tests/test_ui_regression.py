"""
UI/UX Regression Test Suite for CODS Refactored Interface.
Runs headless with QT_QPA_PLATFORM=offscreen.
"""

import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QKeyEvent

APP = QApplication.instance() or QApplication(sys.argv)


class TestUIRegression(unittest.TestCase):
    """Regression tests for critical UX/UI fixes across all 6 UI layers."""

    def test_template_recovery_dialog_imports_and_inits(self):
        from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
        dlg = TemplateRecoveryDialog()
        self.assertIsNotNone(dlg)
        dlg.close()

    def test_thai_date_picker_clearing_and_yearless_stability(self):
        from ui.components.variable_inputs.date_picker import ThaiDatePickerWidget
        w = ThaiDatePickerWidget(initial_value="", default_format="full")
        qd = QDate(2026, 5, 15)
        w.selected_date = qd
        w.apply_date(qd)
        self.assertEqual(w.selected_date, qd)

        # Switching to a yearless format must NOT clobber selected_date's year
        idx_yearless = -1
        for i in range(w.cmb_format.count()):
            data = w.cmb_format.itemData(i)
            if data and ("y" not in str(data)):
                idx_yearless = i
                break
        if idx_yearless >= 0:
            w.cmb_format.setCurrentIndex(idx_yearless)
            self.assertEqual(w.selected_date.year(), 2026)

        # Clearing text resets selected_date to None
        w.set_value("")
        self.assertIsNone(w.selected_date)

    def test_select_variable_input_does_not_preselect_first(self):
        from ui.components.variable_inputs.select_input import SelectVariableInputWidget
        w = SelectVariableInputWidget(options=["ตัวเลือกที่ 1", "ตัวเลือกที่ 2"])
        self.assertEqual(w.cmb_select.currentIndex(), -1)
        self.assertEqual(w.get_value(), "")

    def test_dynamic_variables_panel_no_widget_leak(self):
        from ui.components.form_sections.dynamic_variables_panel import DynamicVariablesPanel
        from ui.components.paragraph_card import ParagraphCard

        panel = DynamicVariablesPanel()
        card = ParagraphCard(0, "คดีนี้มีค่าเสียหาย {{จำนวนเงิน:number}} บาท ในวันที่ {{วันนัด:date}}")

        for _ in range(5):
            panel.scan_and_update([card], "report", None)
        APP.processEvents()

        # Verify layout contains no unbounded growth across repeated scans
        count_after_5 = panel.inputs_box.count()
        for _ in range(5):
            panel.scan_and_update([card], "report", None)
        APP.processEvents()
        count_after_10 = panel.inputs_box.count()

        self.assertEqual(count_after_5, count_after_10)

    def test_signatory_role_manager_swap_keeps_selection(self):
        import tempfile
        from unittest.mock import patch
        from services import storage_service
        from ui.dialogs.signatory_role_manager_dialog import SignatoryRoleManagerDialog

        with tempfile.TemporaryDirectory(prefix="cods_role_swap_") as tmp_dir:
            tmp_db = os.path.join(tmp_dir, "cods.db")
            with (
                patch.object(storage_service, "DATA_DIR", tmp_dir),
                patch.object(storage_service, "DB_FILE", tmp_db),
                patch.object(storage_service, "_DB_INITIALIZED", False),
            ):
                storage_service.init_db(force=True)
                dlg = SignatoryRoleManagerDialog()
                try:
                    if dlg.table.rowCount() >= 2:
                        dlg.table.selectRow(0)
                        first_role = dlg.table.item(0, 1).text()
                        dlg._swap_move(1)
                        self.assertEqual(dlg.table.currentRow(), 1)
                        self.assertEqual(dlg.table.item(1, 1).text(), first_role)
                finally:
                    dlg.close()
                    dlg.deleteLater()
                    APP.processEvents()

    def test_table_page_empty_search_disables_next_and_resets_filter(self):
        from ui.pages.table_page import TablePage
        page = TablePage()
        headers = ["คดีหมายเลขดำ", "โจทก์", "จำเลย"]
        rows = [{"คดีหมายเลขดำ": "พ.1/2569", "โจทก์": "นาย ก", "จำเลย": "นาย ข"}]
        mapping = {"case_black_no": "คดีหมายเลขดำ", "plaintiff_name": "โจทก์", "defendant_name": "จำเลย"}

        page.set_table_data(headers, rows, "test.xlsx", mapping)
        page.filter_input.setText("ไม่พบคำนี้แน่นอน_XYZ999")
        page.handle_filter_table(page.filter_input.text())
        self.assertFalse(page.btn_next_to_form.isEnabled())

        # Loading a new file must clear the stale filter
        page.set_table_data(headers, rows, "test2.xlsx", mapping)
        self.assertEqual(page.filter_input.text(), "")
        self.assertEqual(page.table_widget.rowCount(), 1)

    def test_doc_type_page_active_property_and_html_escape(self):
        from ui.pages.doc_type_page import DocTypePage
        page = DocTypePage()
        row = {
            "คดีหมายเลขดำ": "<b>พ.99/2569</b>",
            "โจทก์": "<script>alert(1)</script>",
            "จำเลย": "นาย ข",
        }
        mapping = {"case_black_no": "คดีหมายเลขดำ", "plaintiff_name": "โจทก์", "defendant_name": "จำเลย"}
        page.set_case_info(row, mapping)
        self.assertIn("&lt;b&gt;", page.lbl_case_summary.text())
        self.assertNotIn("<script>", page.lbl_parties_summary.text())

        page.set_selected_type("officer_report", False)
        self.assertTrue(page.card_officer.property("active"))
        self.assertFalse(page.card_report.property("active"))

    def test_form_pages_single_header_change_case_button_and_dirty_flag(self):
        from ui.pages.form_page import FormPage
        from ui.pages.online_form_page import OnlineFormPage
        from ui.pages.officer_report_form_page import OfficerReportFormPage

        for cls in (FormPage, OnlineFormPage, OfficerReportFormPage):
            page = cls()
            # Freshly loaded case row should NOT be marked dirty
            page.load_case_row({"คดีดำ": "พ.1/2569"}, {"case_black_no": "คดีดำ"})
            self.assertFalse(page.has_unsaved_content(), f"{cls.__name__} should not be dirty after load_case_row")

            # Editing case black number SHOULD mark dirty
            page.txt_case_black.setText("พ.2/2569")
            self.assertTrue(page.has_unsaved_content(), f"{cls.__name__} should be dirty after edit")

    def test_main_window_shortcuts_step3_ctrl_s_and_pagedown(self):
        from ui.main_window import CODSMainWindow
        win = CODSMainWindow()
        win.current_step = 3
        win.selected_row_data = {"คดีดำ": "พ.1/2569"}
        win.mapping = {"case_black_no": "คดีดำ"}

        # Ctrl+S on Step 3 must NOT advance to Step 4
        ev_ctrl_s = QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier
        )
        win.keyPressEvent(ev_ctrl_s)
        self.assertEqual(win.current_step, 3)

        # PageDown on Step 3 must NOT be intercepted to jump steps
        ev_pgdn = QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_PageDown, Qt.KeyboardModifier.NoModifier
        )
        win.keyPressEvent(ev_pgdn)
        self.assertEqual(win.current_step, 3)
        win.close()

    def test_legacy_doc_type_select_dialog_removed(self):
        legacy_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "ui", "dialogs", "doc_type_select_dialog.py",
        )
        self.assertFalse(os.path.exists(legacy_path))

    def test_clickable_online_checkbox_mouse_click(self):
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QMouseEvent
        from ui.components.online_signatories_manager import ClickableOnlineCheckBox as OnlineChk
        from ui.pages.doc_type_page import ClickableOnlineCheckBox as DocTypeChk

        for cls in (OnlineChk, DocTypeChk):
            chk = cls("ออนไลน์")
            chk.resize(120, 32)
            clicked_values = []
            toggled_values = []
            chk.clicked[bool].connect(clicked_values.append)
            chk.toggled.connect(toggled_values.append)

            press = QMouseEvent(
                QMouseEvent.Type.MouseButtonPress, QPointF(10, 10), QPointF(10, 10),
                Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
            )
            release = QMouseEvent(
                QMouseEvent.Type.MouseButtonRelease, QPointF(10, 10), QPointF(10, 10),
                Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
            )
            chk.mousePressEvent(press)
            chk.mouseReleaseEvent(release)

            self.assertTrue(chk.isChecked(), cls.__module__)
            self.assertEqual(toggled_values, [True], cls.__module__)
            self.assertEqual(clicked_values, [True], cls.__module__)

    def test_import_page_recent_files_one_click_open_and_remove(self):
        import tempfile
        from PySide6.QtWidgets import QPushButton
        from services import storage_service
        from ui.pages.import_page import ImportPage

        fd, temp_xlsx = tempfile.mkstemp(suffix=".xlsx", prefix="cods_recent_test_")
        os.close(fd)
        try:
            storage_service.add_recent_file(temp_xlsx, os.path.basename(temp_xlsx), 2048, 12)
            page = ImportPage()
            emitted = []
            page.file_selected.connect(emitted.append)

            self.assertFalse(page.btn_clear_recent.isHidden())

            # Click the first "เปิดไฟล์" button for our temp file
            page._open_recent_file(temp_xlsx)
            self.assertEqual(emitted, [temp_xlsx])

            # Remove the test entry and verify it is no longer listed
            page._handle_remove_recent(temp_xlsx)
            remaining = [r["file_path"] for r in storage_service.get_recent_files()]
            self.assertNotIn(os.path.abspath(temp_xlsx), remaining)
        finally:
            storage_service.remove_recent_file(temp_xlsx)
            if os.path.exists(temp_xlsx):
                os.remove(temp_xlsx)

    def test_document_summary_dialog_all_four_doc_types(self):
        from ui.dialogs.doc_summary_dialog import DocumentSummaryDialog, find_unfilled_tags

        # Unfilled variable tag detection
        self.assertEqual(find_unfilled_tags(["ค่าเสียหาย [จำนวนเงิน] และ {{ดอกเบี้ย}}"]), ["จำนวนเงิน", "ดอกเบี้ย"])

        # 1. Missing required field blocks confirm button
        dlg_err = DocumentSummaryDialog("compromise", {"case_black_no": ""})
        self.assertGreaterEqual(len(dlg_err.errors), 4)
        self.assertFalse(dlg_err.btn_confirm.isEnabled())
        dlg_err._jump_and_close(1)
        self.assertEqual(dlg_err.jump_to_section, 1)
        dlg_err.close()

        # 2. Complete payload for all 4 document types enables confirm button with zero errors
        base = {
            "case_black_no": "ผบE100/2569",
            "court_name": "จังหวัดนางรอง",
            "hearing_date": "20 ธันวาคม 2569",
            "plaintiff_name": "นาย ก",
            "defendant_name": "นาย ข",
            "judge_1_name": "ผู้พิพากษา 1",
        }
        payloads = {
            "report": {
                **base,
                "signatories": [{"position": "โจทก์"}],
                "attendees_summary": "โจทก์",
                "paragraphs": ["ข้อความสมบูรณ์"],
                "active_preset_labels": ["ลดค่าทนาย"],
            },
            "online_report": {
                **base,
                "meeting_platform": "Google Meet",
                "signatories": [{"position": "โจทก์", "is_online": True}],
                "attendees_summary": "โจทก์ปรากฏตัวผ่านระบบการประชุมทางจอภาพ Google Meet",
                "paragraphs": [],
            },
            "compromise": {
                **base,
                "case_subject": "กู้ยืมเงิน",
                "full_date": "20 ธันวาคม 2569",
                "refund_total": "1,000 บาท",
            },
            "officer_report": {
                **base,
                "owner_name": "นายเจ้าหน้าที่",
                "owner_position": "นิติกร",
                "show_signatories": False,
                "paragraphs": [],
            },
        }
        for dt, pl in payloads.items():
            dlg = DocumentSummaryDialog(dt, pl)
            self.assertEqual(dlg.errors, [], f"{dt} should have no errors")
            self.assertTrue(dlg.btn_confirm.isEnabled(), f"{dt} should allow confirm")
            dlg.close()

        # 3. Unfilled variable produces non-blocking warning
        dlg_warn = DocumentSummaryDialog("report", {
            **payloads["report"],
            "paragraphs": ["จำนวน [จำนวนเงิน] บาท"],
        })
        self.assertEqual(dlg_warn.errors, [])
        self.assertTrue(any("จำนวนเงิน" in w for w in dlg_warn.warnings))
        self.assertTrue(dlg_warn.btn_confirm.isEnabled())
        dlg_warn.close()

    def test_inline_summary_present_on_all_four_form_modes(self):
        from ui.pages.form_page import FormPage
        from ui.pages.online_form_page import OnlineFormPage
        from ui.pages.officer_report_form_page import OfficerReportFormPage

        # 1. Normal Report (Onsite): 4 tabs, summary on dedicated Tab 4 (index 3)
        fp = FormPage()
        fp.set_doc_type("report")
        self.assertEqual(fp.max_section_index(), 3)
        self.assertFalse(fp.btn_sec_tab4.isHidden())
        fp.txt_case_black.setText("ผบE11/2569")
        fp.paragraphs_widget.btn_preset_attorney.setChecked(True)
        fp.set_form_section(3)
        self.assertIs(fp.form_sub_stack.currentWidget(), fp.page_sec4_summary)
        self.assertTrue(fp.inline_summary_report.sections_container.count() >= 4)

        # 2. Compromise Judgment: 3 tabs, summary on Tab 3 (index 2)
        fp.set_doc_type("compromise")
        self.assertEqual(fp.max_section_index(), 2)
        self.assertTrue(fp.btn_sec_tab4.isHidden())
        fp.txt_compromise_subject.setText("")
        fp.set_form_section(2)
        self.assertIs(fp.form_sub_stack.currentWidget(), fp.page_sec3_compromise)
        self.assertIn("พบข้อมูลจำเป็นที่ยังไม่ได้กรอก", fp.inline_summary_comp.lbl_banner_title.text())

        # 3. Online Report: 4 tabs, summary on dedicated Tab 4 (index 3)
        op = OnlineFormPage()
        self.assertEqual(op.max_section_index(), 3)
        op.txt_case_black.setText("ผบE22/2569")
        op.paragraphs_widget.btn_preset_early_comp.setChecked(True)
        op.set_form_section(3)
        self.assertIs(op.form_sub_stack.currentWidget(), op.page_sec4_summary)
        self.assertTrue(op.inline_summary_online.sections_container.count() >= 4)

        # 4. Officer Report (Form 23): 4 tabs, summary on dedicated Tab 4 (index 3)
        ofp = OfficerReportFormPage()
        self.assertEqual(ofp.max_section_index(), 3)
        ofp.txt_case_black.setText("ผบE33/2569")
        ofp.set_form_section(3)
        self.assertIs(ofp.form_sub_stack.currentWidget(), ofp.page_sec4_summary)
        self.assertTrue(ofp.inline_summary_officer.sections_container.count() >= 4)

    def test_base_form_page_confirm_with_summary_dialog_non_redundant(self):
        from unittest.mock import MagicMock, patch
        from ui.pages.base_form_page import BaseFormPage

        page = BaseFormPage()
        payload = {"case_black_no": "ผบE100/2569"}
        try:
            with patch("ui.dialogs.doc_summary_dialog.DocumentSummaryDialog") as mock_dlg_cls:
                # When already on the summary section (index 3), return True without opening modal dialog
                page.form_section = 3
                self.assertTrue(
                    page._confirm_with_summary_dialog("report", payload, summary_section_index=3)
                )
                mock_dlg_cls.assert_not_called()

                # When on another section (index 0), instantiate DocumentSummaryDialog and return its result
                mock_instance = MagicMock()
                mock_instance.exec.return_value = 1
                mock_instance.jump_to_section = None
                mock_dlg_cls.return_value = mock_instance

                page.form_section = 0
                self.assertTrue(
                    page._confirm_with_summary_dialog("report", payload, summary_section_index=3)
                )
                mock_dlg_cls.assert_called_once_with("report", payload, page)

                # Rejected modal returns False
                mock_dlg_cls.reset_mock()
                mock_instance.exec.return_value = 0
                self.assertFalse(
                    page._confirm_with_summary_dialog("report", payload, summary_section_index=3)
                )
                mock_dlg_cls.assert_called_once_with("report", payload, page)
        finally:
            page.close()

    def test_welcome_wizard_zero_inline_stylesheets(self):
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ui", "dialogs", "welcome_wizard_dialog.py")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertNotIn(".setStyleSheet(", content)

    def test_welcome_wizard_five_steps_save_and_skip(self):
        import tempfile
        from unittest.mock import patch
        from services import storage_service
        from ui.dialogs.welcome_wizard_dialog import WelcomeWizardDialog

        with tempfile.TemporaryDirectory(prefix="cods_wizard_test_") as tmp_dir:
            tmp_db = os.path.join(tmp_dir, "cods.db")
            with (
                patch.object(storage_service, "DATA_DIR", tmp_dir),
                patch.object(storage_service, "DB_FILE", tmp_db),
                patch.object(storage_service, "_DB_INITIALIZED", False),
            ):
                storage_service.init_db(force=True)
                dlg = WelcomeWizardDialog()
                try:
                    self.assertEqual(dlg.stack.count(), 5)
                    # Page 0 -> Page 1 (profile & court)
                    dlg.next_page()
                    dlg.txt_owner_name.setText("นายทดสอบ ระบบ")
                    dlg.txt_owner_position.setText("เจ้าพนักงานศาลยุติธรรมชำนาญการ")
                    dlg.txt_court.setText("ศาลจังหวัดทดสอบ")
                    dlg.txt_platform.setText("Zoom")
                    dlg.chk_officer_signatories.setChecked(False)
                    dlg.next_page()

                    # Page 2: Bench pairs quick add
                    self.assertEqual(dlg.stack.currentIndex(), 2)
                    dlg.txt_judge1.setText("นาย ก")
                    dlg.txt_judge2.setText("นาง ข")
                    dlg._quick_add_bench_pair()
                    self.assertEqual(len(storage_service.load_bench_pairs()), 1)

                    # Skip optional Page 2 -> Page 3 -> Skip -> Page 4 (summary)
                    dlg.skip_wizard()
                    self.assertEqual(dlg.stack.currentIndex(), 3)
                    dlg.skip_wizard()
                    self.assertEqual(dlg.stack.currentIndex(), 4)

                    dlg.finish_wizard()
                    self.assertEqual(storage_service.get_default_owner_name(), "นายทดสอบ ระบบ")
                    self.assertEqual(storage_service.get_default_owner_position(), "เจ้าพนักงานศาลยุติธรรมชำนาญการ")
                    self.assertEqual(storage_service.get_default_court_name(), "ศาลจังหวัดทดสอบ")
                    self.assertEqual(storage_service.get_default_online_platform(), "Zoom")
                    self.assertFalse(storage_service.get_officer_report_show_signatories())
                    self.assertTrue(storage_service.is_tutorial_completed("welcome_wizard"))
                    self.assertTrue(storage_service.is_tutorial_completed("setup_wizard_v2_done"))
                finally:
                    dlg.close()
                    dlg.deleteLater()
                    APP.processEvents()

    def test_single_app_manager_pending_raise(self):
        from unittest.mock import MagicMock, patch
        import main as app_main

        mgr = app_main.SingleApplicationManager()
        # RAISE arriving before window exists must queue _pending_raise
        mgr._raise_window()
        self.assertTrue(mgr._pending_raise)

        fake_win = MagicMock()
        with patch.object(app_main, "force_foreground_window") as mock_fg:
            mgr.set_window(fake_win)
            APP.processEvents()
            self.assertFalse(mgr._pending_raise)
            mock_fg.assert_called_once_with(fake_win)

    def test_check_first_run_triggers_v2_wizard(self):
        from unittest.mock import patch, MagicMock
        from ui.main_window import CODSMainWindow

        fake_self = MagicMock()
        fake_self.open_welcome_wizard = MagicMock()
        fake_self.show_step_tutorial = MagicMock()

        def fake_completed(key):
            return key == "welcome_wizard"  # Legacy v1 done, v2 NOT done

        with patch("services.storage_service.is_tutorial_completed", side_effect=fake_completed):
            CODSMainWindow.check_first_run_tutorial(fake_self)
            fake_self.open_welcome_wizard.assert_called_once()
            fake_self.show_step_tutorial.assert_not_called()


if __name__ == "__main__":
    unittest.main()
