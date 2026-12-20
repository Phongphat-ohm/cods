"""
Tests for CODS Real Startup Pipeline & Splash Screen.
Verifies lazy imports, measurable initialization steps, missing template auto-restore,
Splash detail updates, and MainWindow progress callbacks.
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

APP = QApplication.instance() or QApplication(sys.argv)


class TestStartupLoading(unittest.TestCase):

    def test_services_package_uses_lazy_getattr(self):
        import services
        self.assertTrue(hasattr(services, "__getattr__"))
        self.assertIn("storage_service", services.__all__)
        self.assertIn("startup_service", services.__all__)
        self.assertIn("excel_service", services.__all__)
        self.assertIn("docx_service", services.__all__)

    def test_startup_pipeline_steps_collect_real_metrics(self):
        from services import storage_service
        from services.startup_service import (
            StartupReport,
            step_load_fonts_and_theme,
            step_init_database,
            step_preload_library_data,
            step_verify_word_templates,
            step_load_document_engines,
        )

        from unittest.mock import MagicMock
        report = StartupReport()
        mock_app = MagicMock()
        with tempfile.TemporaryDirectory(prefix="cods_startup_db_") as tmp_dir:
            tmp_db = os.path.join(tmp_dir, "cods.db")
            with (
                patch.object(storage_service, "DATA_DIR", tmp_dir),
                patch.object(storage_service, "DB_FILE", tmp_db),
                patch.object(storage_service, "_DB_INITIALIZED", False),
                patch("services.template_share_service.register_cods_file_association", return_value=False) as mock_reg,
            ):
                font_msg = step_load_fonts_and_theme(mock_app, report)
                self.assertTrue(bool(font_msg))
                mock_app.setFont.assert_called_once()
                mock_app.setStyleSheet.assert_called_once()
                mock_app.setWindowIcon.assert_called_once()
                mock_reg.assert_called_once()

                db_msg = step_init_database(report)
                self.assertTrue(report.db_ready)
                self.assertIn("SQLite", db_msg)

                lib_msg = step_preload_library_data(report)
                self.assertGreaterEqual(report.templates_count, 3)  # 3 protected system presets
                self.assertIn("แม่แบบย่อหน้า", lib_msg)

                tpl_msg = step_verify_word_templates(report)
                self.assertGreaterEqual(report.total_word_templates, 3)
                self.assertIn("แม่แบบ Word", tpl_msg)

                eng_msg = step_load_document_engines(report)
                self.assertTrue(report.engines_loaded)
                self.assertIn("Excel", eng_msg)

    def test_step_init_database_recovers_before_init_db(self):
        from services.startup_service import StartupReport, step_init_database

        call_order = []
        report = StartupReport()
        with (
            patch(
                "services.storage_service.check_and_recover_db",
                side_effect=lambda: call_order.append("check_and_recover_db"),
            ) as mock_recover,
            patch(
                "services.storage_service.init_db",
                side_effect=lambda: call_order.append("init_db"),
            ) as mock_init,
        ):
            msg = step_init_database(report)

        mock_recover.assert_called_once()
        mock_init.assert_called_once()
        self.assertEqual(call_order, ["check_and_recover_db", "init_db"])
        self.assertTrue(report.db_ready)
        self.assertIn("SQLite", msg)

    def test_verify_word_templates_auto_restores_missing_file(self):
        from services.startup_service import StartupReport, step_verify_word_templates

        report = StartupReport()
        with tempfile.TemporaryDirectory(prefix="cods_tpl_check_") as tmp_dir:
            with patch("services.template_recovery_service.restore_word_template") as mock_restore:
                mock_restore.return_value = (True, "กู้คืนสำเร็จ", None)
                step_verify_word_templates(report, templates_dir=tmp_dir)
                self.assertEqual(mock_restore.call_count, report.total_word_templates)
                self.assertEqual(len(report.auto_restored_templates), report.total_word_templates)

    def test_splash_screen_detail_label_updates(self):
        from ui.components.splash_screen import CODSSplashScreen

        splash = CODSSplashScreen()
        try:
            splash.set_progress(45, "กำลังโหลดข้อมูลคลัง...", "แม่แบบย่อหน้า 3 รายการ")
            self.assertEqual(splash.progress_bar.value(), 45)
            self.assertEqual(splash.percent_lbl.text(), "45%")
            self.assertEqual(splash.status_lbl.text(), "กำลังโหลดข้อมูลคลัง...")
            self.assertEqual(splash.detail_lbl.text(), "แม่แบบย่อหน้า 3 รายการ")
        finally:
            splash.close()
            splash.deleteLater()
            APP.processEvents()

    def test_main_window_emits_six_real_ui_progress_callbacks(self):
        from ui.main_window import CODSMainWindow

        events = []
        win = CODSMainWindow(progress_callback=lambda msg, detail: events.append((msg, detail)))
        try:
            self.assertEqual(len(events), 6)
            self.assertTrue(all(msg and detail for msg, detail in events))
        finally:
            win.close()
            win.deleteLater()
            APP.processEvents()


if __name__ == "__main__":
    unittest.main()
