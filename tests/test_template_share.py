"""
Tests for CODS Template Share Export & Import (.cods.zip).
Verifies export integrity, privacy exclusions, conflict inspection, skip vs overwrite modes,
automatic Word template backup, Zip-Slip protection, and TemplateShareDialog UI.
"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

APP = QApplication.instance() or QApplication(sys.argv)

from services import storage_service, template_share_service


class TestTemplateShare(unittest.TestCase):

    def setUp(self):
        # Never write to the real Windows Registry (HKCU\Software\Classes\.cods) during tests
        reg_patcher = patch(
            "services.template_share_service.register_cods_file_association",
            return_value=False,
        )
        self._mock_register_assoc = reg_patcher.start()
        self.addCleanup(reg_patcher.stop)

        self._created_tpl_ids = []
        self._created_pair_j1s = []
        self._created_roles = []
        self._orig_court = storage_service.get_default_court_name()
        self._orig_platform = storage_service.get_default_online_platform()

    def tearDown(self):
        # Clean up any temporary test templates/pairs/roles
        for tid in self._created_tpl_ids:
            storage_service.delete_template(tid)
        for tpl in storage_service.load_templates():
            if tpl["title"].startswith("__TEST_SHARE_"):
                storage_service.delete_template(tpl["id"])
        pairs = storage_service.load_bench_pairs()
        kept_pairs = [p for p in pairs if not str(p.get("judge1", "")).startswith("__TEST_J1_")]
        if len(kept_pairs) != len(pairs):
            storage_service.save_bench_pairs(kept_pairs)
        with storage_service.get_db() as conn:
            conn.execute("DELETE FROM preset_roles WHERE role LIKE '__TEST_ROLE_%'")
        storage_service.set_default_court_name(self._orig_court)
        storage_service.set_default_online_platform(self._orig_platform)
        storage_service.restore_system_preset_defaults()

    def test_export_inspect_and_privacy(self):
        t1 = storage_service.add_template("__TEST_SHARE_A", "เนื้อหา A", "ทดสอบ")
        t2 = storage_service.add_template("__TEST_SHARE_B", "เนื้อหา B", "ทดสอบ")
        self._created_tpl_ids.extend([t1["id"], t2["id"]])

        with tempfile.TemporaryDirectory(prefix="cods_share_exp_") as tmp:
            # Put a fake .docx in isolated templates dir
            fake_docx = os.path.join(tmp, "sample.docx")
            with zipfile.ZipFile(fake_docx, "w") as z:
                z.writestr("word/document.xml", "<w:document/>")

            pkg_path = os.path.join(tmp, "out.cods")
            res = template_share_service.export_share_package(
                pkg_path,
                {
                    "selected_template_ids": [t1["id"]],  # select only t1, NOT t2
                    "include_system_presets": True,
                    "include_bench_pairs": False,
                    "include_preset_roles": False,
                    "include_court_settings": True,
                    "include_word_templates": True,
                },
                templates_dir=tmp,
            )
            self.assertTrue(os.path.isfile(pkg_path))
            self.assertEqual(res["counts"]["paragraph_templates"], 1)
            self.assertEqual(res["counts"]["word_templates"], 1)

            # Verify privacy: no recent_files or owner_name/owner_position in data.json
            with zipfile.ZipFile(pkg_path, "r") as z:
                data = json.loads(z.read("data.json").decode("utf-8"))
                self.assertNotIn("recent_files", data)
                cs = data.get("court_settings") or {}
                self.assertNotIn("default_owner_name", cs)
                self.assertNotIn("default_owner_position", cs)
                self.assertEqual([t["title"] for t in data["paragraph_templates"]], ["__TEST_SHARE_A"])

            # Inspect detects t1 and sample.docx as duplicates against current local state
            info = template_share_service.inspect_share_package(pkg_path, templates_dir=tmp)
            self.assertEqual(info["categories"]["paragraph_templates"]["total"], 1)
            self.assertEqual(info["categories"]["paragraph_templates"]["duplicates"], 1)
            self.assertEqual(info["categories"]["word_templates"]["total"], 1)
            self.assertEqual(info["categories"]["word_templates"]["duplicates"], 1)

    def test_import_skip_and_overwrite_with_word_backup(self):
        t_exist = storage_service.add_template("__TEST_SHARE_DUP", "ข้อความเดิมในเครื่อง", "ทดสอบ")
        self._created_tpl_ids.append(t_exist["id"])

        with tempfile.TemporaryDirectory(prefix="cods_share_imp_") as tmp:
            pkg_path = os.path.join(tmp, "incoming.cods")
            local_tpl_dir = os.path.join(tmp, "local_templates")
            os.makedirs(local_tpl_dir, exist_ok=True)

            # Existing local Word template
            local_docx = os.path.join(local_tpl_dir, "report_test.docx")
            with zipfile.ZipFile(local_docx, "w") as z:
                z.writestr("word/document.xml", "<w:document>OLD</w:document>")

            # Incoming Word template bytes
            incoming_docx_buf_path = os.path.join(tmp, "inc.docx")
            with zipfile.ZipFile(incoming_docx_buf_path, "w") as z:
                z.writestr("word/document.xml", "<w:document>NEW</w:document>")

            manifest = {"schema_version": 1, "app_name": "CODS", "app_version": "1.4", "source_court": "ศาลต้นทาง"}
            data = {
                "paragraph_templates": [
                    {"title": "__TEST_SHARE_DUP", "category": "ทดสอบ", "content": "ข้อความใหม่จากแพ็กเกจ"},
                    {"title": "__TEST_SHARE_NEW", "category": "ทดสอบ", "content": "ข้อความใหม่เอี่ยม"},
                ],
                "system_presets": [],
                "bench_pairs": [{"judge1": "__TEST_J1_A", "judge2": "ผู้พิพากษา B", "note": ""}],
                "preset_roles": ["__TEST_ROLE_X"],
                "court_settings": None,
            }
            with zipfile.ZipFile(pkg_path, "w") as z:
                z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False).encode("utf-8"))
                z.writestr("data.json", json.dumps(data, ensure_ascii=False).encode("utf-8"))
                z.write(incoming_docx_buf_path, arcname="word_templates/report_test.docx")

            sel = {
                "paragraph_templates": True,
                "system_presets": False,
                "bench_pairs": True,
                "preset_roles": True,
                "court_settings": False,
                "word_templates": True,
            }

            # 1. Mode = 'skip': adds NEW items, keeps DUP & local_docx untouched
            res_skip = template_share_service.import_share_package(
                pkg_path, sel, conflict_mode="skip", templates_dir=local_tpl_dir
            )
            self.assertEqual(res_skip["details"]["paragraph_templates"], {"added": 1, "updated": 0, "skipped": 1})
            self.assertEqual(res_skip["details"]["word_templates"], {"added": 0, "updated": 0, "skipped": 1})
            dup_now = next(t for t in storage_service.load_templates() if t["title"] == "__TEST_SHARE_DUP")
            self.assertEqual(dup_now["content"], "ข้อความเดิมในเครื่อง")
            with zipfile.ZipFile(local_docx, "r") as z:
                self.assertIn("OLD", z.read("word/document.xml").decode("utf-8"))

            # 2. Mode = 'overwrite': updates DUP and backs up old Word template to templates/backup/
            res_ov = template_share_service.import_share_package(
                pkg_path, sel, conflict_mode="overwrite", templates_dir=local_tpl_dir
            )
            self.assertEqual(res_ov["details"]["paragraph_templates"]["updated"], 2)
            self.assertEqual(res_ov["details"]["word_templates"]["updated"], 1)
            self.assertEqual(len(res_ov["backed_up_files"]), 1)
            self.assertTrue(os.path.isfile(res_ov["backed_up_files"][0]))
            dup_after = next(t for t in storage_service.load_templates() if t["title"] == "__TEST_SHARE_DUP")
            self.assertEqual(dup_after["content"], "ข้อความใหม่จากแพ็กเกจ")
            with zipfile.ZipFile(local_docx, "r") as z:
                self.assertIn("NEW", z.read("word/document.xml").decode("utf-8"))

    def test_security_rejects_invalid_zip_and_zip_slip(self):
        with tempfile.TemporaryDirectory(prefix="cods_share_sec_") as tmp:
            bad_zip = os.path.join(tmp, "not_a_pkg.cods")
            with zipfile.ZipFile(bad_zip, "w") as z:
                z.writestr("random.txt", "hello")
            with self.assertRaises(ValueError):
                template_share_service.inspect_share_package(bad_zip)

            # Package with Zip-Slip path traversal entry must never write outside templates_dir
            slip_pkg = os.path.join(tmp, "slip.cods")
            tpl_dir = os.path.join(tmp, "tpls")
            os.makedirs(tpl_dir, exist_ok=True)
            with zipfile.ZipFile(slip_pkg, "w") as z:
                z.writestr("manifest.json", json.dumps({"schema_version": 1}).encode("utf-8"))
                z.writestr("data.json", json.dumps({}).encode("utf-8"))
                z.writestr("word_templates/../../evil.docx", b"PK\x03\x04evil")

            info = template_share_service.inspect_share_package(slip_pkg, templates_dir=tpl_dir)
            self.assertEqual(info["categories"]["word_templates"]["total"], 0)
            self.assertTrue(info["rejected_entries"])
            template_share_service.import_share_package(
                slip_pkg, {"word_templates": True}, conflict_mode="overwrite", templates_dir=tpl_dir
            )
            self.assertFalse(os.path.exists(os.path.join(tmp, "evil.docx")))

    def test_template_share_dialog_ui(self):
        from ui.dialogs.template_share_dialog import TemplateShareDialog

        with tempfile.TemporaryDirectory(prefix="cods_share_ui_") as tmp:
            pkg_path = os.path.join(tmp, "ui_test.cods")
            template_share_service.export_share_package(
                pkg_path,
                {"selected_template_ids": [], "include_system_presets": True},
                templates_dir=tmp,
            )

            self.assertTrue(template_share_service.get_default_export_filename().endswith(".cods"))
            self.assertIsNotNone(template_share_service.get_cods_icon_path())

            dlg = TemplateShareDialog()
            try:
                # Default conflict mode must be skip (safe default)
                self.assertTrue(dlg.rad_skip.isChecked())
                self.assertFalse(dlg.btn_do_import.isEnabled())

                # Load preview enables import button and select all/none work
                ok = dlg.load_import_preview(pkg_path)
                self.assertTrue(ok)
                self.assertTrue(dlg.btn_do_import.isEnabled())
                dlg._set_all_import_cats_checked(False)
                self.assertFalse(dlg.btn_do_import.isEnabled())
                dlg._set_all_import_cats_checked(True)
                self.assertTrue(dlg.btn_do_import.isEnabled())
            finally:
                dlg.close()

            # Preloaded import_file_path opens directly on Import tab with preview ready
            dlg_preload = TemplateShareDialog(import_file_path=pkg_path)
            try:
                self.assertEqual(dlg_preload.tabs.currentIndex(), 1)
                self.assertIsNotNone(dlg_preload._inspected_package)
                self.assertEqual(dlg_preload.lbl_import_file.text(), os.path.basename(pkg_path))
                self.assertEqual(dlg_preload.lbl_import_file.toolTip(), pkg_path)
                self.assertTrue(dlg_preload.btn_do_import.isEnabled())
            finally:
                dlg_preload.close()

            # CLI arg extraction for double-clicked .cods files
            import main as cods_main
            self.assertEqual(cods_main.extract_cods_package_arg([pkg_path]), os.path.abspath(pkg_path))
            self.assertIsNone(cods_main.extract_cods_package_arg(["--flag", os.path.join(tmp, "missing.cods")]))
            self.assertIsNone(cods_main.extract_cods_package_arg([os.path.join(tmp, "notes.txt")]))

    def test_export_share_package_does_not_register_file_association(self):
        with tempfile.TemporaryDirectory(prefix="cods_share_noreg_") as tmp:
            pkg_path = os.path.join(tmp, "no_reg.cods")
            self._mock_register_assoc.reset_mock()
            template_share_service.export_share_package(
                pkg_path,
                {"selected_template_ids": [], "include_system_presets": True},
                templates_dir=tmp,
            )
            self.assertTrue(os.path.isfile(pkg_path))
            self._mock_register_assoc.assert_not_called()


if __name__ == "__main__":
    unittest.main()
