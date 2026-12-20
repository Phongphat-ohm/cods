"""
Tests for the 3 Quick-Insert Report Presets (Onsite & Online Proceedings Reports):
  1. ลดค่าทนาย
  2. ลดค่าทนายและค่าใช้จ่ายในการดำเนินคดี
  3. ทำยอมก่อนวันนัด
"""

import os
import sys
import tempfile
import unittest
import zipfile
from lxml import etree

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

APP = QApplication.instance() or QApplication(sys.argv)

from constants import SYSTEM_REPORT_PRESETS, SYSTEM_TEMPLATE_IDS
from services import storage_service
from services.docx_service import generate_report_docx, generate_online_report_docx


def _extract_docx_paragraphs(docx_path: str) -> list[str]:
    with zipfile.ZipFile(docx_path, "r") as z:
        xml = z.read("word/document.xml")
    root = etree.fromstring(xml)
    paras = []
    for p in root.iter():
        if p.tag.endswith("}p"):
            txt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t")).strip()
            if txt:
                paras.append(txt)
    return paras


class TestReportPresets(unittest.TestCase):

    def setUp(self):
        storage_service.ensure_system_report_presets()

    def tearDown(self):
        storage_service.restore_system_preset_defaults()

    def test_system_presets_protected_from_delete_and_editable(self):
        templates = storage_service.load_templates()
        ids = {t["id"] for t in templates}
        self.assertTrue(SYSTEM_TEMPLATE_IDS.issubset(ids))

        # Cannot delete any system preset
        for sid in SYSTEM_TEMPLATE_IDS:
            self.assertFalse(storage_service.delete_template(sid))
        self.assertTrue(SYSTEM_TEMPLATE_IDS.issubset({t["id"] for t in storage_service.load_templates()}))

        # Can edit content and read it back
        target_id = "sys_reduce_attorney_fee"
        orig = storage_service.get_system_preset_content(target_id)
        custom = orig + " (ทดสอบแก้ไข)"
        self.assertTrue(storage_service.update_template(target_id, "ลดค่าทนาย", custom, "แม่แบบระบบ"))
        self.assertEqual(storage_service.get_system_preset_content(target_id), custom)

        # restore_system_preset_defaults resets cleanly
        storage_service.restore_system_preset_defaults()
        self.assertEqual(storage_service.get_system_preset_content(target_id), orig)

    def test_template_manager_disables_delete_for_system_presets(self):
        from ui.dialogs.template_manager_dialog import TemplateManagerDialog
        dlg = TemplateManagerDialog()
        try:
            sys_row = -1
            for i, tpl in enumerate(dlg.displayed_templates):
                if tpl.get("id") == "sys_reduce_attorney_fee":
                    sys_row = i
                    break
            self.assertGreaterEqual(sys_row, 0)
            self.assertTrue(dlg.list_widget.item(sys_row).text().startswith("[ระบบ]"))
            dlg.list_widget.setCurrentRow(sys_row)
            dlg._load_template_at_row(sys_row)
            self.assertFalse(dlg.btn_delete.isEnabled())
        finally:
            dlg.close()

    def test_ui_toggle_default_amount_drag_reorder_and_visibility(self):
        from ui.pages.form_page import FormPage
        from ui.pages.online_form_page import OnlineFormPage
        from ui.pages.officer_report_form_page import OfficerReportFormPage

        for cls in (FormPage, OnlineFormPage):
            page = cls()
            pw = page.paragraphs_widget
            self.assertFalse(pw.preset_bar_widget.isHidden())

            # Toggle button 1 ON -> card added with default 3,000 in จำนวนเงิน chip
            pw.btn_preset_attorney.setChecked(True)
            self.assertEqual(len(pw.paragraph_cards), 1)
            c1 = pw.paragraph_cards[0]
            self.assertEqual(c1.preset_key, "reduce_attorney_fee")
            self.assertEqual(c1.chip_components["จำนวนเงิน"].get_value(), "3,000")

            # Toggle button 2 ON -> second card added independently
            pw.btn_preset_attorney_cost.setChecked(True)
            self.assertEqual(len(pw.paragraph_cards), 2)
            c2 = pw.paragraph_cards[1]
            self.assertEqual(c2.preset_key, "reduce_attorney_and_cost")

            # Reorder cards (drag button 2 above button 1)
            pw.reorder_paragraph_cards(2, 1)
            self.assertEqual(pw.paragraph_cards[0].preset_key, "reduce_attorney_and_cost")
            self.assertEqual(pw.paragraph_cards[1].preset_key, "reduce_attorney_fee")

            # Split collection preserves dragged order
            regular, after_comp = page._collect_split_paragraphs_with_replacements(pw.paragraph_cards, {})
            self.assertEqual(regular, [])
            self.assertEqual(len(after_comp), 2)
            self.assertIn("ค่าใช้จ่ายในการดำเนินคดีและค่าทนายความ", after_comp[0])
            self.assertNotIn("ค่าใช้จ่ายในการดำเนินคดีและค่าทนายความ", after_comp[1])

            # Delete card syncs toggle button back to unchecked
            pw.delete_paragraph_card(pw.paragraph_cards[0])
            self.assertFalse(pw.btn_preset_attorney_cost.isChecked())
            self.assertTrue(pw.btn_preset_attorney.isChecked())

            # Toggle button 3 ON -> early compromise config available
            pw.btn_preset_early_comp.setChecked(True)
            cfg = pw.get_early_compromise_config()
            self.assertIsNotNone(cfg)
            self.assertIn("พร้อมกับยื่นคำร้องขอให้ศาลออกนั่งพิจารณาก่อนวันนัด", cfg["opening_text"])
            self.assertEqual(cfg["closing_text"], "ยกเลิกวันนัดเดิม./ อ่านแล้ว")

        # Hidden in compromise mode
        fp = FormPage()
        fp.set_doc_type("compromise")
        self.assertTrue(fp.paragraphs_widget.preset_bar_widget.isHidden())

        # Hidden in officer report
        op = OfficerReportFormPage()
        self.assertTrue(op.paragraphs_widget.preset_bar_widget.isHidden())

    def test_docx_onsite_presets_placement_and_early_compromise(self):
        tpl_path = os.path.join(storage_service.get_templates_dir(), "รายงานกระบวนพิจารณา.docx")
        self.assertTrue(os.path.exists(tpl_path))

        fd, out_path = tempfile.mkstemp(suffix=".docx", prefix="cods_onsite_preset_")
        os.close(fd)
        try:
            attorney_txt = "จำเลยแถลงเพิ่มเติมว่า ปรับลดค่าทนายความ 2,500 บาท"
            cost_txt = "จำเลยแถลงเพิ่มเติมว่า ปรับลดค่าใช้จ่ายรวม 3,000 บาท"
            data = {
                "case_black_no": "ผบE100/2569",
                "court_name": "จังหวัดนางรอง",
                "hearing_purpose": "นัดสืบพยานเดิม",
                "attendees_summary": "โจทก์และจำเลย",
                "judge_1_name": "ผู้พิพากษา 1",
                "judge_2_name": "ผู้พิพากษา 2",
                "paragraphs": ["ข้อความย่อหน้าทั่วไป"],
                "after_compromise_paragraphs": [cost_txt, attorney_txt],  # intentionally swapped order
                "early_compromise": {
                    "enabled": "1",
                    "opening_text": SYSTEM_REPORT_PRESETS[2]["content"],
                    "closing_text": "ยกเลิกวันนัดเดิม./ อ่านแล้ว",
                },
            }
            generate_report_docx(tpl_path, out_path, data)
            paras = _extract_docx_paragraphs(out_path)

            # Opening paragraph replaced (no hearing_purpose, no duplicate มาศาล)
            self.assertTrue(any("วันนี้ โจทก์และจำเลย มาศาล พร้อมกับยื่นคำร้องขอให้ศาลออกนั่งพิจารณาก่อนวันนัด" in p for p in paras))
            self.assertFalse(any("นัดสืบพยานเดิม" in p for p in paras))
            self.assertFalse(any("มาศาล มาศาล" in p for p in paras))

            # Placement after 'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้' in exact order
            idx_agree = next(i for i, p in enumerate(paras) if "คู่ความทั้งสองฝ่ายสามารถตกลงกันได้" in p)
            idx_cost = next(i for i, p in enumerate(paras) if cost_txt in p)
            idx_attorney = next(i for i, p in enumerate(paras) if attorney_txt in p)
            idx_consider = next(i for i, p in enumerate(paras) if "ศาลพิเคราะห์สัญญาประนีประนอมยอมความ" in p)
            self.assertTrue(idx_agree < idx_cost < idx_attorney < idx_consider)

            # Single 'อ่านแล้ว' at closing paragraph before judge signature
            read_hits = [p for p in paras if "อ่านแล้ว" in p and "บันทึก/อ่าน" not in p]
            self.assertEqual(len(read_hits), 1)
            self.assertEqual(read_hits[0], "ยกเลิกวันนัดเดิม./ อ่านแล้ว")

            idx_closing = next(i for i, p in enumerate(paras) if p == "ยกเลิกวันนัดเดิม./ อ่านแล้ว")
            idx_judge = next(i for i, p in enumerate(paras) if "บันทึก/อ่าน" in p)
            self.assertLess(idx_closing, idx_judge)
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)

    def test_docx_online_presets_placement_and_early_compromise(self):
        tpl_path = os.path.join(storage_service.get_templates_dir(), "รายงานกระบวนพิจารณาออนใลน์.docx")
        self.assertTrue(os.path.exists(tpl_path))

        fd, out_path = tempfile.mkstemp(suffix=".docx", prefix="cods_online_preset_")
        os.close(fd)
        try:
            attorney_txt = "จำเลยแถลงเพิ่มเติมว่า ปรับลดค่าทนายออนไลน์ 3,000 บาท"
            data = {
                "case_black_no": "ผบE200/2569",
                "court_name": "จังหวัดนางรอง",
                "hearing_purpose": "นัดไกล่เกลี่ยเดิม",
                "attendees_summary": "โจทก์ปรากฏตัวผ่านระบบการประชุมทางจอภาพ Google Meet ส่วนจำเลยมาศาล",
                "judge_1_name": "ผู้พิพากษา 1",
                "judge_2_name": "",
                "signatories": [{"position": "โจทก์", "is_online": True}, {"position": "จำเลย", "is_online": False}],
                "paragraphs": [],
                "after_compromise_paragraphs": [attorney_txt],
                "early_compromise": {
                    "enabled": "1",
                    "opening_text": SYSTEM_REPORT_PRESETS[2]["content"],
                    "closing_text": "ยกเลิกวันนัดเดิม./ อ่านแล้ว",
                },
            }
            generate_online_report_docx(tpl_path, out_path, data)
            paras = _extract_docx_paragraphs(out_path)

            self.assertTrue(any("Google Meet ส่วนจำเลยมาศาล พร้อมกับยื่นคำร้อง" in p for p in paras))
            self.assertFalse(any("นัดไกล่เกลี่ยเดิม" in p for p in paras))
            self.assertFalse(any("มาศาล มาศาล" in p for p in paras))

            idx_agree = next(i for i, p in enumerate(paras) if "คู่ความทั้งสองฝ่ายสามารถตกลงกันได้" in p)
            idx_attorney = next(i for i, p in enumerate(paras) if attorney_txt in p)
            idx_consider = next(i for i, p in enumerate(paras) if "ศาลพิเคราะห์สัญญาประนีประนอมยอมความ" in p)
            self.assertTrue(idx_agree < idx_attorney < idx_consider)

            read_hits = [p for p in paras if "อ่านแล้ว" in p and "บันทึก/อ่าน" not in p]
            self.assertEqual(len(read_hits), 1)
            self.assertEqual(read_hits[0], "ยกเลิกวันนัดเดิม./ อ่านแล้ว")
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)


if __name__ == "__main__":
    unittest.main()
