"""
CODS (Court Official Document System) - Python Standalone 100% Offline
Fast Bootstrap Launcher with Real Measurable Startup Pipeline & Splash Screen
"""

import sys
import os
import traceback
from datetime import datetime

# Configure Windows Taskbar AppUserModelID for judicial branding
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("coj.cods.desktop.app")
    except Exception:
        pass

# Ultra-lean imports so the Splash Screen appears immediately (< 100ms)
# before fonts, SQLite, openpyxl, lxml, or UI pages are loaded.
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from ui.components.splash_screen import CODSSplashScreen


def setup_global_exception_handler():
    """Catch unhandled exceptions, log them to crash.log, and display the log path."""
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        crash_file = None
        try:
            from services import storage_service
            log_dir = storage_service.resolve_data_dir()
            crash_file = os.path.join(log_dir, "crash.log")
            with open(crash_file, "a", encoding="utf-8") as f:
                f.write(f"\n--- CRASH AT {datetime.now().isoformat()} ---\n{err_msg}\n")
        except Exception:
            pass

        log_notice = f"บันทึกรายละเอียดไว้ที่:\n{crash_file}" if crash_file else "ไม่สามารถบันทึกไฟล์ crash.log ได้"
        try:
            QMessageBox.critical(
                None,
                "ข้อผิดพลาดที่ไม่คาดคิด",
                f"เกิดข้อผิดพลาดในการทำงานของระบบ:\n{str(exc_value)}\n\n{log_notice}",
            )
        except Exception:
            pass

    sys.excepthook = handle_exception


def extract_cods_package_arg(argv: list[str]) -> str | None:
    """Return the absolute path of the first existing .cods / .cods.zip CLI argument."""
    for raw in argv:
        if not raw or raw.startswith("-"):
            continue
        cleaned = raw.strip().strip('"')
        low = cleaned.lower()
        if (low.endswith(".cods") or low.endswith(".cods.zip")) and os.path.isfile(cleaned):
            return os.path.abspath(cleaned)
    return None


def force_foreground_window(window) -> None:
    """Ensure a Qt top-level window is visible, restored/maximized, and brought to foreground."""
    if window is None:
        return
    if not window.isVisible():
        window.showMaximized()
    elif window.isMinimized():
        window.showNormal()
    window.raise_()
    window.activateWindow()

    if sys.platform == "win32":
        try:
            import ctypes
            hwnd = int(window.winId())
            if hwnd:
                user32 = ctypes.windll.user32
                sw_cmd = 3 if window.isMaximized() else 9  # SW_MAXIMIZE / SW_RESTORE
                user32.ShowWindow(hwnd, sw_cmd)
                user32.SetForegroundWindow(hwnd)
        except Exception:
            pass


class SingleApplicationManager:
    """Ensure a single instance, raise existing window, and forward double-clicked .cods files."""

    def __init__(self, app_id: str = "coj.cods.single_instance"):
        self.app_id = app_id
        self.server: QLocalServer | None = None
        self._window = None
        self._pending_open_file: str | None = None
        self._pending_raise: bool = False

    def set_window(self, window):
        self._window = window
        if self._pending_raise:
            self._pending_raise = False
            QTimer.singleShot(0, self._raise_window)
        if self._pending_open_file and os.path.isfile(self._pending_open_file):
            pending = self._pending_open_file
            self._pending_open_file = None
            QTimer.singleShot(150, lambda p=pending: self._open_file_in_window(p))

    def is_running(self, open_file: str | None = None) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(self.app_id)
        if socket.waitForConnected(250):
            payload = f"OPEN:{open_file}\n".encode("utf-8") if open_file else b"RAISE\n"
            socket.write(payload)
            socket.flush()
            socket.waitForBytesWritten(250)
            socket.close()
            return True

        QLocalServer.removeServer(self.app_id)
        self.server = QLocalServer()
        self.server.newConnection.connect(self._on_new_connection)
        self.server.listen(self.app_id)
        return False

    def _on_new_connection(self):
        if self.server is None:
            return
        while self.server.hasPendingConnections():
            client = self.server.nextPendingConnection()
            if client is not None:
                client.readyRead.connect(lambda c=client: self._handle_client(c))
                client.disconnected.connect(client.deleteLater)

    def _raise_window(self):
        if self._window is None:
            self._pending_raise = True
            return
        force_foreground_window(self._window)

    def _open_file_in_window(self, file_path: str):
        if self._window is None:
            self._pending_open_file = file_path
            return
        self._raise_window()
        if hasattr(self._window, "open_template_share_dialog"):
            self._window.open_template_share_dialog(import_file_path=file_path)

    def _handle_client(self, client: QLocalSocket):
        raw = bytes(client.readAll()).decode("utf-8", errors="ignore")
        client.close()
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith("OPEN:"):
                file_path = line[5:].strip()
                if file_path and os.path.isfile(file_path):
                    QTimer.singleShot(0, lambda p=file_path: self._open_file_in_window(p))
                else:
                    self._raise_window()
                return
        if "RAISE" in raw:
            self._raise_window()


def __getattr__(name: str):
    """Dynamic resolution for backward compatibility if CODSMainWindow is imported from main."""
    if name in ("CODSMainWindow", "JADSMainWindow"):
        from ui.main_window import CODSMainWindow
        return CODSMainWindow
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


def setup_qt_message_handler():
    """Filter out benign Windows DirectWrite font metric warnings."""
    from PySide6.QtCore import qInstallMessageHandler, QtMsgType

    def qt_message_handler(msg_type, context, message):
        msg_str = str(message or "")
        if any(w in msg_str for w in ("GetDesignGlyphMetrics", "recalcAdvances", "QWindowsFontEngineDirectWrite", "setPointSize")):
            return
        cat_str = str(getattr(context, "category", "") or "")
        if "qt.qpa.fonts" in cat_str or "qt.text" in cat_str:
            return

        if msg_type == QtMsgType.QtFatalMsg:
            sys.stderr.write(f"[FATAL] {message}\n")
        elif msg_type == QtMsgType.QtCriticalMsg:
            sys.stderr.write(f"[CRITICAL] {message}\n")
        elif msg_type == QtMsgType.QtWarningMsg:
            if not any(f in msg_str for f in ("QWindowsFontEngine", "DirectWrite", "glyph", "GetDesignGlyphMetrics", "setPointSize")):
                sys.stderr.write(f"[WARN] {message}\n")

    qInstallMessageHandler(qt_message_handler)


def main():
    os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.fonts.warning=false;qt.text.*=false")

    setup_global_exception_handler()
    setup_qt_message_handler()

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)

    dev_mode = os.environ.get("CODS_DEV_MODE") == "1"
    initial_cods_file = extract_cods_package_arg(sys.argv[1:])

    # Single-instance check (skipped in dev.py so auto-reload never shows a lock popup)
    single_app = SingleApplicationManager()
    if not dev_mode and single_app.is_running(open_file=initial_cods_file):
        # Running instance was notified with RAISE or OPEN:<path> and will bring itself to the foreground
        sys.exit(0)

    # Show Splash Screen IMMEDIATELY before loading fonts, DB, templates, or engines
    # (shown in BOTH normal mode and dev.py mode so real initialization is always visible)
    splash = CODSSplashScreen()
    splash.show()
    splash.raise_()
    splash.activateWindow()
    splash.repaint()
    app.processEvents()

    class StartupRunner:
        """Executes real measurable startup steps and reports actual completion %."""

        # 5 service steps + 6 UI construction steps = 11 real units of work
        TOTAL_UNITS = 11

        def __init__(self, qapp, splash_screen, instance_mgr, open_cods_file: str | None = None):
            self.app = qapp
            self.splash = splash_screen
            self.instance_mgr = instance_mgr
            self.open_cods_file = open_cods_file
            self.completed_units = 0
            self.report = None
            self.window = None

        def _pct(self) -> int:
            return min(100, round(self.completed_units / self.TOTAL_UNITS * 100))

        def _advance(self, message: str, detail: str = ""):
            self.completed_units += 1
            self.splash.set_progress(self._pct(), message, detail)

        def _on_ui_progress(self, message: str, detail: str = ""):
            self._advance(message, detail)

        def run(self):
            from services.startup_service import (
                StartupReport,
                step_load_fonts_and_theme,
                step_init_database,
                step_preload_library_data,
                step_verify_word_templates,
                step_load_document_engines,
            )

            self.report = StartupReport()

            # Step 1: Fonts & Theme
            self.splash.set_progress(self._pct(), "กำลังโหลดฟอนต์และธีมระบบ...", "โหลดชุดฟอนต์ Kanit และสไตล์ชีต")
            detail = step_load_fonts_and_theme(self.app, self.report)
            self._advance("โหลดฟอนต์และธีมระบบเรียบร้อย", detail)

            # Step 2: SQLite Database
            self.splash.set_progress(self._pct(), "กำลังตรวจสอบฐานข้อมูล SQLite...", "ตรวจสอบโครงสร้างและความสมบูรณ์ของข้อมูล")
            try:
                detail = step_init_database(self.report)
            except Exception as e:
                self.splash.hide()
                QMessageBox.critical(
                    None,
                    "ข้อผิดพลาดฐานข้อมูล",
                    f"ไม่สามารถเริ่มต้นหรือตรวจสอบฐานข้อมูลของระบบได้:\n{str(e)}\n\n"
                    "กรุณาตรวจสอบสิทธิ์การเขียนไฟล์ในโฟลเดอร์ข้อมูลแล้วเปิดโปรแกรมใหม่อีกครั้ง",
                )
                self.app.quit()
                return
            self._advance("ฐานข้อมูลพร้อมใช้งาน", detail)

            # Step 3: Preload Library Data
            self.splash.set_progress(self._pct(), "กำลังโหลดข้อมูลคลัง...", "แม่แบบย่อหน้า • คู่องค์คณะ • บทบาท • ประวัติไฟล์")
            detail = step_preload_library_data(self.report)
            self._advance("โหลดข้อมูลคลังเรียบร้อย", detail)

            # Step 4: Verify & Auto-Restore Missing Word Templates
            self.splash.set_progress(self._pct(), "กำลังตรวจสอบแม่แบบ Word (.docx)...", "ตรวจไฟล์แม่แบบมาตรฐานและกู้คืนไฟล์ที่ขาดหาย")
            detail = step_verify_word_templates(self.report)
            self._advance("ตรวจสอบแม่แบบ Word เรียบร้อย", detail)

            # Step 5: Load Excel & Word Engines
            self.splash.set_progress(self._pct(), "กำลังโหลดโมดูลเอกสารและแบบฟอร์ม...", "โหลดตัวอ่าน Excel และตัวสร้าง Word (.docx)")
            detail = step_load_document_engines(self.report)
            self._advance("โหลดโมดูลเอกสารเรียบร้อย", detail)

            # Step 6: Build MainWindow page-by-page (reports remaining 6 real units)
            from ui.main_window import CODSMainWindow
            self.window = CODSMainWindow(
                progress_callback=self._on_ui_progress,
                startup_report=self.report,
            )
            # Finalize & close splash BEFORE processEvents() so modal timers (e.g. WelcomeWizard)
            # can never enter a nested exec() loop while the always-on-top splash is still visible.
            self.splash.set_progress(100, "ระบบพร้อมใช้งาน", self.report.word_templates_summary_text())
            self.window.showMaximized()
            self.splash.finish(self.window)
            force_foreground_window(self.window)
            self.app.processEvents()
            self.instance_mgr.set_window(self.window)

            if self.report.corrupted_templates:
                QTimer.singleShot(0, self.window.show_startup_template_warnings)

            if self.open_cods_file:
                QTimer.singleShot(
                    150,
                    lambda p=self.open_cods_file: self.window.open_template_share_dialog(import_file_path=p),
                )

    runner = StartupRunner(app, splash, single_app, open_cods_file=initial_cods_file)
    QTimer.singleShot(0, runner.run)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
