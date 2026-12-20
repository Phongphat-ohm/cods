"""
CODS Real Startup Pipeline Service.
Performs measurable, genuine initialization steps (no fake timers or hardcoded progress)
and collects a StartupReport describing the exact state of fonts, database, library data,
and Word templates.
"""

import os
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

from PySide6.QtWidgets import QApplication


@dataclass
class StartupReport:
    """Measured results collected during application startup."""

    fonts_loaded: bool = False
    db_ready: bool = False
    templates_count: int = 0
    bench_pairs_count: int = 0
    roles_count: int = 0
    recent_files_count: int = 0
    default_court: str = ""
    total_word_templates: int = 0
    valid_word_templates: int = 0
    auto_restored_templates: List[str] = field(default_factory=list)
    corrupted_templates: List[Tuple[str, str, str]] = field(default_factory=list)  # (tpl_key, filename, message)
    engines_loaded: bool = False

    def library_summary_text(self) -> str:
        parts = [
            f"แม่แบบย่อหน้า {self.templates_count} รายการ",
            f"คู่องค์คณะ {self.bench_pairs_count} คู่",
            f"บทบาท {self.roles_count} รายการ",
        ]
        if self.recent_files_count:
            parts.append(f"ประวัติไฟล์ {self.recent_files_count} ไฟล์")
        return " • ".join(parts)

    def word_templates_summary_text(self) -> str:
        base = f"แม่แบบ Word พร้อมใช้งาน {self.valid_word_templates}/{self.total_word_templates} ไฟล์"
        if self.auto_restored_templates:
            base += f" (กู้คืนอัตโนมัติ {len(self.auto_restored_templates)} ไฟล์)"
        elif self.corrupted_templates:
            base += f" (พบข้อควรตรวจสอบ {len(self.corrupted_templates)} ไฟล์)"
        return base


def step_load_fonts_and_theme(app: QApplication, report: StartupReport) -> str:
    """Load Kanit fonts, apply global stylesheet, and set the application logo icon."""
    from services.icon_service import get_app_logo_icon
    from ui.theme import load_application_fonts, get_application_stylesheet, get_default_font

    loaded = load_application_fonts()
    report.fonts_loaded = bool(loaded)
    app.setFont(get_default_font(11))
    app.setStyleSheet(get_application_stylesheet())
    app.setWindowIcon(get_app_logo_icon())
    try:
        from services.template_share_service import register_cods_file_association
        register_cods_file_association()
    except Exception:
        pass
    return "โหลดฟอนต์ Kanit และธีมระบบเรียบร้อย" if loaded else "ใช้ฟอนต์สำรองของระบบและโหลดธีมเรียบร้อย"


def step_init_database(report: StartupReport) -> str:
    """Verify/recover database integrity and initialize SQLite schema."""
    from services import storage_service

    storage_service.check_and_recover_db()
    storage_service.init_db()
    report.db_ready = True
    return "ฐานข้อมูล SQLite พร้อมใช้งาน"


def step_preload_library_data(report: StartupReport) -> str:
    """Preload library counts and default court metadata from SQLite."""
    from services import storage_service

    templates = storage_service.load_templates()
    bench_pairs = storage_service.load_bench_pairs()
    roles = storage_service.load_preset_roles()
    recent_files = storage_service.get_recent_files()
    default_court = storage_service.get_default_court_name()

    report.templates_count = len(templates)
    report.bench_pairs_count = len(bench_pairs)
    report.roles_count = len(roles)
    report.recent_files_count = len(recent_files)
    report.default_court = default_court or ""
    return report.library_summary_text()


def step_verify_word_templates(
    report: StartupReport,
    templates_dir: Optional[str] = None,
) -> str:
    """
    Verify all standard Word (.docx) templates:
    - Auto-restore any missing template from pristine factory defaults.
    - Record any existing corrupted template so the main window can alert the user.
    """
    from services import storage_service
    from services.template_recovery_service import (
        TEMPLATE_DEFINITIONS,
        validate_word_template,
        restore_word_template,
    )

    tpl_dir = templates_dir or storage_service.get_templates_dir()
    if tpl_dir and not os.path.exists(tpl_dir):
        os.makedirs(tpl_dir, exist_ok=True)

    report.total_word_templates = len(TEMPLATE_DEFINITIONS)
    report.valid_word_templates = 0
    report.auto_restored_templates.clear()
    report.corrupted_templates.clear()

    for tpl_key, tpl_def in TEMPLATE_DEFINITIONS.items():
        fname = tpl_def["filename"]
        path = os.path.join(tpl_dir, fname) if tpl_dir else ""

        # 1. Missing template -> auto-restore from factory default
        if not path or not os.path.exists(path):
            try:
                ok, _msg, _bkp = restore_word_template(fname)
                if ok:
                    report.auto_restored_templates.append(fname)
            except Exception:
                pass

        # 2. Validate template health
        if path and os.path.exists(path):
            try:
                v_res = validate_word_template(path, tpl_key)
                if v_res.get("valid") or v_res.get("status_level") != "error":
                    report.valid_word_templates += 1
                else:
                    report.corrupted_templates.append((
                        tpl_key,
                        fname,
                        str(v_res.get("status_message") or "โครงสร้างแม่แบบไม่สมบูรณ์"),
                    ))
            except Exception as e:
                report.corrupted_templates.append((tpl_key, fname, str(e)))
        else:
            report.corrupted_templates.append((tpl_key, fname, "ไม่พบไฟล์แม่แบบและไม่สามารถกู้คืนอัตโนมัติได้"))

    return report.word_templates_summary_text()


def step_load_document_engines(report: StartupReport) -> str:
    """Import Excel & Word document generation engines."""
    import services.excel_service  # noqa: F401
    import services.docx_service  # noqa: F401

    report.engines_loaded = True
    return "โหลดโมดูลประมวลผล Excel และ Word เรียบร้อย"
