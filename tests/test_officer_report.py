"""
Automated Tests for Form 23: Officer Report (รายงานเจ้าหน้าที่ ตกลงกันได้)
Covers storage config, OpenXML Word generation (show/hide signatories),
template recovery validation, and PySide6 UI components.
"""

import os
import sys
import tempfile
import unittest
import zipfile
from lxml import etree

from PySide6.QtWidgets import QApplication

from services import storage_service
from services.docx_service import generate_officer_report_docx, SYSTEM_RESERVED_VARIABLES
from services.template_recovery_service import validate_word_template, TEMPLATE_DEFINITIONS
from ui.components.form_sections import OwnerInfoSectionWidget
from ui.dialogs.court_settings_dialog import CourtSettingsDialog
from ui.pages.doc_type_page import DocTypePage
from ui.pages.officer_report_form_page import OfficerReportFormPage


def _read_docx_all_text(docx_path: str) -> str:
    with zipfile.ZipFile(docx_path, 'r') as z:
        root = etree.fromstring(z.read('word/document.xml'))
        return '\n'.join(''.join(p.itertext()) for p in root.iter() if p.tag.endswith('}p'))


class TestOfficerReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.template_path = os.path.join(
            storage_service.get_templates_dir(),
            "รายงานเจ้าหน้าที่ ตกลงกันได้.docx"
        )

    def setUp(self):
        # Snapshot user's existing settings so tests never pollute real DB
        self._orig_owner_name = storage_service.get_default_owner_name()
        self._orig_owner_pos = storage_service.get_default_owner_position()
        self._orig_show_sigs = storage_service.get_officer_report_show_signatories()

    def tearDown(self):
        storage_service.set_default_owner_name(self._orig_owner_name)
        storage_service.set_default_owner_position(self._orig_owner_pos)
        storage_service.set_officer_report_show_signatories(self._orig_show_sigs)

    def test_storage_owner_and_signatories_config(self):
        storage_service.set_default_owner_name("นายทดสอบ ระบบศาล")
        storage_service.set_default_owner_position("นิติกรปฏิบัติการ")
        storage_service.set_officer_report_show_signatories(False)

        self.assertEqual(storage_service.get_default_owner_name(), "นายทดสอบ ระบบศาล")
        self.assertEqual(storage_service.get_default_owner_position(), "นิติกรปฏิบัติการ")
        self.assertFalse(storage_service.get_officer_report_show_signatories())

        storage_service.set_officer_report_show_signatories(True)
        self.assertTrue(storage_service.get_officer_report_show_signatories())

    def test_system_reserved_variables_include_owner_fields(self):
        self.assertIn("owner_name", SYSTEM_RESERVED_VARIABLES)
        self.assertIn("owner_position", SYSTEM_RESERVED_VARIABLES)

    def test_template_recovery_validates_officer_report(self):
        self.assertIn("officer_report", TEMPLATE_DEFINITIONS)
        self.assertTrue(os.path.exists(self.template_path))
        res = validate_word_template(self.template_path, "officer_report")
        self.assertTrue(res["valid"], f"Validation failed: {res}")
        self.assertEqual(res["status_level"], "success")
        self.assertEqual(res["missing_required"], [])
        self.assertEqual(res["missing_loops"], [])

    def test_generate_docx_with_signatories_shown(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = os.path.join(tmpdir, "out_with_sigs.docx")
            data = {
                "case_black_no": "ผบE123/2569",
                "case_red_no": "ผบE45/2569",
                "court_name": "ศาลแพ่ง",
                "date": "18",
                "month": "ธันวาคม",
                "year": "2569",
                "case_type": "ผบ.",
                "plaintiff_name": "บริษัท ก. จำกัด",
                "defendant_name": "นาย ข.",
                "owner_name": "นายสมชาย ใจดี",
                "owner_position": "นิติกรชำนาญการ",
                "paragraphs": ["ย่อหน้าเพิ่มเติมที่ 1", "ย่อหน้าเพิ่มเติมที่ 2"],
                "show_signatories": True,
                "signatories": ["โจทก์", "จำเลย"],
            }
            generate_officer_report_docx(self.template_path, out_path, data)
            self.assertTrue(os.path.exists(out_path))
            full_text = _read_docx_all_text(out_path)

            self.assertIn("ผบE123/2569", full_text)
            self.assertIn("ผบE45/2569", full_text)
            self.assertIn("ศาลแพ่ง", full_text)
            self.assertNotIn("ศาลศาล", full_text)
            self.assertIn("นายสมชาย ใจดี", full_text)
            self.assertIn("นิติกรชำนาญการ", full_text)
            self.assertIn("นัดชี้สองสถานหรือนัดสืบพยานวันนี้ โจทก์และจำเลยมาศาล", full_text)
            self.assertNotIn("{{attendees_summary}}", full_text)
            self.assertIn("ย่อหน้าเพิ่มเติมที่ 1", full_text)
            self.assertIn("ย่อหน้าเพิ่มเติมที่ 2", full_text)
            self.assertIn("........................................ โจทก์", full_text)
            self.assertIn("........................................ จำเลย", full_text)
            self.assertNotIn("{#signatories}", full_text)
            self.assertNotIn("{/signatories}", full_text)
            self.assertNotIn("{{#paragraphs}}", full_text)

    def test_generate_docx_with_signatories_hidden(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = os.path.join(tmpdir, "out_no_sigs.docx")
            data = {
                "case_black_no": "ผบE999/2569",
                "case_red_no": "",
                "court_name": "ศาลจังหวัดนนทบุรี",
                "date": "20",
                "month": "ธันวาคม",
                "year": "2569",
                "case_type": "แพ่ง",
                "plaintiff_name": "นายหนึ่ง",
                "defendant_name": "นายสอง",
                "owner_name": "นางสาวมาลี ดีงาม",
                "owner_position": "เจ้าพนักงานศาลยุติธรรมปฏิบัติการ",
                "paragraphs": [],
                "show_signatories": False,
                "signatories": ["โจทก์", "จำเลย"],
            }
            generate_officer_report_docx(self.template_path, out_path, data)
            full_text = _read_docx_all_text(out_path)

            self.assertIn("นางสาวมาลี ดีงาม", full_text)
            self.assertIn("เจ้าพนักงานศาลยุติธรรมปฏิบัติการ", full_text)
            self.assertIn("นัดชี้สองสถานหรือนัดสืบพยานวันนี้ โจทก์และจำเลยมาศาล", full_text)
            self.assertNotIn("{{attendees_summary}}", full_text)
            self.assertNotIn("........................................", full_text)
            self.assertNotIn("{#signatories}", full_text)
            self.assertNotIn("{/signatories}", full_text)
            self.assertNotIn("{position}", full_text)
            self.assertNotIn("{{#paragraphs}}", full_text)

    def test_generate_docx_with_signatories_shown_but_empty_list(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = os.path.join(tmpdir, "out_empty_sigs.docx")
            data = {
                "case_black_no": "ผบE101/2569",
                "court_name": "ศาลแพ่ง",
                "date": "1",
                "month": "มกราคม",
                "year": "2570",
                "case_type": "แพ่ง",
                "plaintiff_name": "ก",
                "defendant_name": "ข",
                "owner_name": "ค",
                "owner_position": "นิติกร",
                "paragraphs": [],
                "show_signatories": True,
                "signatories": [],
            }
            generate_officer_report_docx(self.template_path, out_path, data)
            full_text = _read_docx_all_text(out_path)
            self.assertIn("นัดชี้สองสถานหรือนัดสืบพยานวันนี้ โจทก์และจำเลยทั้งสองมาศาล", full_text)
            self.assertNotIn("{{attendees_summary}}", full_text)
            self.assertNotIn("........................................", full_text)
            self.assertNotIn("{#signatories}", full_text)
            self.assertNotIn("{position}", full_text)

    def test_owner_info_section_widget(self):
        storage_service.set_default_owner_name("")
        storage_service.set_default_owner_position("")
        w = OwnerInfoSectionWidget()
        self.assertTrue(w.has_missing_fields())

        w.txt_owner_name.setText("นายวิชัย")
        w.txt_owner_position.setText("เจ้าพนักงานคดี")
        self.assertFalse(w.has_missing_fields())
        self.assertEqual(w.get_data(), {
            "owner_name": "นายวิชัย",
            "owner_position": "เจ้าพนักงานคดี",
        })

    def test_court_settings_dialog_loads_owner_fields(self):
        storage_service.set_default_owner_name("นางสาวอารี")
        storage_service.set_default_owner_position("นิติกรปฏิบัติการ")
        dlg = CourtSettingsDialog()
        self.assertEqual(dlg.txt_owner_name.text(), "นางสาวอารี")
        self.assertEqual(dlg.txt_owner_position.text(), "นิติกรปฏิบัติการ")

    def test_doc_type_page_has_third_card_and_cycles(self):
        page = DocTypePage()
        self.assertTrue(hasattr(page, "card_officer"))
        emitted = []
        page.doc_type_selected.connect(lambda dt, is_on: emitted.append((dt, is_on)))
        page.select_doc_type("officer_report")
        self.assertEqual(emitted, [("officer_report", False)])

        page.set_selected_type("report")
        self.assertEqual(page.cycle_doc_type(1), "compromise")
        self.assertEqual(page.cycle_doc_type(1), "officer_report")
        self.assertEqual(page.cycle_doc_type(1), "report")

    def test_officer_report_form_page_behavior(self):
        storage_service.set_default_owner_name("นายเจ้าหน้าที่")
        storage_service.set_default_owner_position("นิติกร")
        storage_service.set_officer_report_show_signatories(True)

        form = OfficerReportFormPage()
        self.assertIsNotNone(form.get_active_template_path())
        self.assertTrue(form.get_active_template_path().endswith("รายงานเจ้าหน้าที่ ตกลงกันได้.docx"))
        self.assertTrue(form.is_signatories_shown())
        self.assertFalse(form.sig_hidden_banner.isVisible())

        # Toggle off signatories: banner shows, attendees widget stays accessible
        form.chk_show_signatories.setChecked(False)
        self.assertFalse(form.is_signatories_shown())
        self.assertFalse(storage_service.get_officer_report_show_signatories())
        self.assertTrue(form.sig_hidden_banner.isHidden() is False)
        self.assertFalse(form.signatories_widget.isHidden())

        # Load case row
        row = {
            "คดีดำ": "ผบE555/2569",
            "โจทก์": "นาย ก",
            "จำเลย": "นาย ข",
        }
        mapping = {
            "case_black_no": "คดีดำ",
            "plaintiff_name": "โจทก์",
            "defendant_name": "จำเลย",
        }
        form.load_case_row(row, mapping)
        self.assertEqual(form.txt_case_black.text(), "ผบE555/2569")
        self.assertEqual(form.get_default_output_filename(), "รายงานเจ้าหน้าที่_ตกลงกันได้_ผบE555-2569.docx")
        self.assertEqual(form.owner_info_widget.txt_owner_name.text(), "นายเจ้าหน้าที่")
        self.assertEqual(form.owner_info_widget.txt_owner_position.text(), "นิติกร")

    def test_quick_switch_bar_visibility_and_carryover(self):
        from ui.components.doc_type_quick_switch import DocTypeQuickSwitchBar
        from ui.main_window import CODSMainWindow

        bar = DocTypeQuickSwitchBar("report")
        self.assertEqual(bar.visible_target_types(), ["compromise", "officer_report"])

        bar.set_current_doc_type("online_report")
        self.assertEqual(bar.visible_target_types(), ["compromise", "officer_report"])

        bar.set_current_doc_type("compromise")
        self.assertEqual(bar.visible_target_types(), ["report", "officer_report"])

        bar.set_current_doc_type("officer_report")
        self.assertEqual(bar.visible_target_types(), ["compromise", "report"])

        # End-to-end quick switch in CODSMainWindow with edited case carryover
        win = CODSMainWindow()
        win.excel_rows = [{"คดีดำ": "ผบE100/2569", "โจทก์": "โจทก์เดิม", "จำเลย": "จำเลยเดิม"}]
        win.mapping = {"case_black_no": "คดีดำ", "plaintiff_name": "โจทก์", "defendant_name": "จำเลย"}
        win.page_table.set_table_data(["คดีดำ", "โจทก์", "จำเลย"], win.excel_rows, "test.xlsx", win.mapping)
        win.selected_row_data = win.excel_rows[0]
        win.handle_doc_type_selected("report", is_online=False)

        # User edits case_black_no and plaintiff_name before quick-switching
        win.page_form.case_info_widget.txt_case_black.setText("ผบE999/2569")
        win.page_form.case_info_widget.txt_plaintiff.setText("โจทก์แก้ไขแล้ว")
        win.handle_quick_switch_doc_type("officer_report")

        self.assertEqual(win.current_doc_type, "officer_report")
        self.assertIs(win._get_active_form_page(), win.page_officer_form)
        self.assertEqual(win.page_officer_form.case_info_widget.txt_case_black.text(), "ผบE999/2569")
        self.assertEqual(win.page_officer_form.case_info_widget.txt_plaintiff.text(), "โจทก์แก้ไขแล้ว")
        self.assertEqual(win.page_officer_form.quick_switch_bar.visible_target_types(), ["compromise", "report"])

        # Switch from officer_report -> compromise
        win.handle_quick_switch_doc_type("compromise")
        self.assertEqual(win.current_doc_type, "compromise")
        self.assertEqual(win.page_form.quick_switch_bar.visible_target_types(), ["report", "officer_report"])
        self.assertEqual(win.page_form.case_info_widget.txt_case_black.text(), "ผบE999/2569")
        # Clean teardown in headless test without blocking on unsaved-changes dialog
        win.current_step = 0
        win.close()


if __name__ == "__main__":
    unittest.main()
