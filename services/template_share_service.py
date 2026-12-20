"""
CODS Template Share Service — 100% Offline Export & Import (.cods.zip)
Allows court officers to export and share custom paragraph templates, edited system presets,
judge bench pairs, signatory roles, court/online platform settings, and Word (.docx) templates
as a single self-contained package without exposing personal or machine-specific data.
"""

import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from datetime import datetime
from typing import Any, Dict, List, Optional

from constants import APP_NAME, APP_VERSION, SYSTEM_TEMPLATE_IDS, SYSTEM_PRESET_BY_ID
from services import storage_service

SCHEMA_VERSION = 1
PACKAGE_EXT = ".cods"
CODS_PROG_ID = "CODS.TemplatePackage"


def get_cods_icon_path() -> Optional[str]:
    """Resolve absolute path to logo.ico for Windows .cods file association."""
    candidates = [
        os.path.join(storage_service.get_app_dir(), "logo.ico"),
        os.path.join(storage_service.get_bundle_dir(), "logo.ico"),
        os.path.join(os.getcwd(), "logo.ico"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            return os.path.abspath(p)
    return None


def register_cods_file_association() -> bool:
    """
    Register the .cods file extension under HKCU (no admin privileges required)
    so Windows File Explorer displays the CODS application logo (logo.ico) for .cods files.
    """
    if sys.platform != "win32":
        return False
    icon_path = get_cods_icon_path()
    if not icon_path:
        return False
    try:
        import winreg
        import ctypes

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\.cods") as k_ext:
            winreg.SetValueEx(k_ext, "", 0, winreg.REG_SZ, CODS_PROG_ID)

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{CODS_PROG_ID}") as k_prog:
            winreg.SetValueEx(k_prog, "", 0, winreg.REG_SZ, "CODS Template Share Package (.cods)")

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{CODS_PROG_ID}\DefaultIcon") as k_ico:
            winreg.SetValueEx(k_ico, "", 0, winreg.REG_SZ, f'"{icon_path}",0')

        # Register double-click open command (works for both frozen .exe and source Python)
        if getattr(sys, "frozen", False):
            open_cmd = f'"{sys.executable}" "%1"'
        else:
            py_exe = sys.executable
            pyw_exe = os.path.join(os.path.dirname(py_exe), "pythonw.exe")
            launcher = pyw_exe if os.path.isfile(pyw_exe) else py_exe
            main_py = os.path.join(storage_service.get_app_dir(), "main.py")
            open_cmd = f'"{launcher}" "{main_py}" "%1"'

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{CODS_PROG_ID}\shell\open\command") as k_cmd:
            winreg.SetValueEx(k_cmd, "", 0, winreg.REG_SZ, open_cmd)

        # Notify Windows Shell to refresh file icons immediately
        SHCNE_ASSOCCHANGED = 0x08000000
        SHCNF_IDLIST = 0x0000
        ctypes.windll.shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)
        return True
    except Exception:
        return False


def _is_safe_docx_member(member_name: str) -> Optional[str]:
    """
    Validate a zip member inside word_templates/ against Zip-Slip / path traversal.
    Returns clean basename if safe, or None if rejected.
    """
    norm = member_name.replace("\\", "/")
    if not norm.startswith("word_templates/"):
        return None
    rel = norm[len("word_templates/"):]
    if not rel or "/" in rel or ".." in rel or rel.startswith(".") or rel.startswith("~$"):
        return None
    if not rel.lower().endswith(".docx"):
        return None
    return rel


def get_available_word_templates(templates_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    """List existing .docx files in templates/ (excluding temp ~$ files and backup folder)."""
    tpl_dir = templates_dir or storage_service.get_templates_dir()
    if not tpl_dir or not os.path.isdir(tpl_dir):
        return []
    result: List[Dict[str, Any]] = []
    for fname in sorted(os.listdir(tpl_dir)):
        full = os.path.join(tpl_dir, fname)
        if os.path.isfile(full) and fname.lower().endswith(".docx") and not fname.startswith("~$"):
            result.append({
                "filename": fname,
                "path": full,
                "size": os.path.getsize(full),
            })
    return result


def get_default_export_filename() -> str:
    """Suggest a clean default filename for the exported .cods.zip package."""
    court = (storage_service.get_default_court_name() or "CODS").strip()
    safe_court = re.sub(r'[\\/*?:"<>|\s]+', "_", court).strip("_") or "CODS"
    be_year = datetime.now().year + 543
    date_tag = f"{datetime.now().strftime('%d%m')}{be_year}"
    return f"CODS_Share_{safe_court}_{date_tag}{PACKAGE_EXT}"


def export_share_package(
    output_path: str,
    options: Dict[str, Any],
    templates_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build and atomically write a .cods.zip share package according to user-selected options.
    Never exports machine-specific recent_files or personal reporting officer name/position.
    """
    if not output_path:
        raise ValueError("กรุณาระบุตำแหน่งไฟล์ปลายทางสำหรับส่งออก")

    selected_tpl_ids = set(options.get("selected_template_ids") or [])
    include_system_presets = bool(options.get("include_system_presets", False))
    include_bench_pairs = bool(options.get("include_bench_pairs", False))
    include_preset_roles = bool(options.get("include_preset_roles", False))
    include_court_settings = bool(options.get("include_court_settings", False))
    include_word_templates = bool(options.get("include_word_templates", False))
    selected_word_filenames = options.get("selected_word_filenames")

    all_templates = storage_service.load_templates()
    user_templates = [
        {
            "id": t["id"],
            "title": t["title"],
            "category": t.get("category", "ทั่วไป"),
            "content": t["content"],
        }
        for t in all_templates
        if t["id"] not in SYSTEM_TEMPLATE_IDS and t["id"] in selected_tpl_ids
    ]

    system_presets = []
    if include_system_presets:
        system_presets = [
            {
                "id": t["id"],
                "title": t["title"],
                "category": t.get("category", "แม่แบบระบบ"),
                "content": t["content"],
            }
            for t in all_templates
            if t["id"] in SYSTEM_TEMPLATE_IDS
        ]

    bench_pairs = []
    if include_bench_pairs:
        for bp in storage_service.load_bench_pairs():
            j1 = str(bp.get("judge1", "")).strip()
            j2 = str(bp.get("judge2", "")).strip()
            if j1 and j2:
                bench_pairs.append({
                    "judge1": j1,
                    "judge2": j2,
                    "note": str(bp.get("note", "")).strip(),
                })

    preset_roles = []
    if include_preset_roles:
        for r in storage_service.load_preset_roles():
            role_txt = str(r.get("role", "") if isinstance(r, dict) else r).strip()
            if role_txt:
                preset_roles.append(role_txt)

    court_settings: Optional[Dict[str, Any]] = None
    if include_court_settings:
        court_settings = {
            "default_court_name": storage_service.get_default_court_name(),
            "default_online_platform": storage_service.get_default_online_platform(),
            "online_platforms": storage_service.get_online_platforms(),
        }

    word_files: List[Dict[str, Any]] = []
    if include_word_templates:
        avail = get_available_word_templates(templates_dir)
        if selected_word_filenames is not None:
            allowed = set(selected_word_filenames)
            word_files = [w for w in avail if w["filename"] in allowed]
        else:
            word_files = avail

    counts = {
        "paragraph_templates": len(user_templates),
        "system_presets": len(system_presets),
        "bench_pairs": len(bench_pairs),
        "preset_roles": len(preset_roles),
        "court_settings": 1 if court_settings is not None else 0,
        "word_templates": len(word_files),
    }

    if sum(counts.values()) == 0:
        raise ValueError("กรุณาเลือกข้อมูลอย่างน้อย 1 รายการก่อนส่งออก")

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "app_name": APP_NAME,
        "app_version": APP_VERSION,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "source_court": storage_service.get_default_court_name() or "",
        "counts": counts,
    }

    payload = {
        "paragraph_templates": user_templates,
        "system_presets": system_presets,
        "bench_pairs": bench_pairs,
        "preset_roles": preset_roles,
        "court_settings": court_settings,
    }

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    tmp_path = f"{output_path}.tmp_{uuid.uuid4().hex[:6]}"
    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            zout.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
            zout.writestr("data.json", json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"))
            for wf in word_files:
                zout.write(wf["path"], arcname=f"word_templates/{wf['filename']}")
        os.replace(tmp_path, output_path)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise

    return {
        "output_path": output_path,
        "manifest": manifest,
        "counts": counts,
    }


def inspect_share_package(
    package_path: str,
    templates_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Validate and inspect a .cods.zip package without modifying any local data.
    Returns manifest metadata, category counts, and duplicate/conflict counts against this machine.
    """
    if not package_path or not os.path.isfile(package_path):
        raise FileNotFoundError("ไม่พบไฟล์แพ็กเกจที่เลือก")

    if not zipfile.is_zipfile(package_path):
        raise ValueError("ไฟล์ที่เลือกไม่ใช่แพ็กเกจ .cods ที่ถูกต้อง")

    with zipfile.ZipFile(package_path, "r") as zin:
        names = zin.namelist()
        if "manifest.json" not in names or "data.json" not in names:
            raise ValueError("ไฟล์แพ็กเกจไม่สมบูรณ์ (ไม่พบ manifest.json หรือ data.json)")

        manifest = json.loads(zin.read("manifest.json").decode("utf-8"))
        payload = json.loads(zin.read("data.json").decode("utf-8"))

        if not isinstance(manifest, dict) or not isinstance(payload, dict):
            raise ValueError("โครงสร้างข้อมูลในไฟล์แพ็กเกจไม่ถูกต้อง")

        schema_ver = int(manifest.get("schema_version") or 0)
        if schema_ver < 1 or schema_ver > SCHEMA_VERSION:
            raise ValueError(f"ไม่รองรับเวอร์ชันแพ็กเกจนี้ (schema v{schema_ver})")

        safe_word_files: List[str] = []
        rejected_entries: List[str] = []
        for name in names:
            if name in ("manifest.json", "data.json") or name.endswith("/"):
                continue
            if name.replace("\\", "/").startswith("word_templates/"):
                safe_base = _is_safe_docx_member(name)
                if safe_base:
                    safe_word_files.append(safe_base)
                else:
                    rejected_entries.append(name)
            elif ".." in name:
                rejected_entries.append(name)

    # Compare against existing local data to report exact duplicate counts
    existing_templates = storage_service.load_templates()
    existing_user_titles = {
        t["title"].strip().lower()
        for t in existing_templates
        if t["id"] not in SYSTEM_TEMPLATE_IDS
    }
    existing_sys_map = {
        t["id"]: t["content"]
        for t in existing_templates
        if t["id"] in SYSTEM_TEMPLATE_IDS
    }

    pkg_user_tpls = payload.get("paragraph_templates") or []
    user_tpl_dups = sum(
        1 for t in pkg_user_tpls
        if str(t.get("title", "")).strip().lower() in existing_user_titles
    )

    pkg_sys_presets = [
        t for t in (payload.get("system_presets") or [])
        if t.get("id") in SYSTEM_TEMPLATE_IDS
    ]
    sys_preset_diffs = sum(
        1 for t in pkg_sys_presets
        if existing_sys_map.get(t["id"], "") != str(t.get("content", ""))
    )

    existing_j1_norms = {
        storage_service.normalize_judge_name(bp.get("judge1", ""))
        for bp in storage_service.load_bench_pairs()
    }
    pkg_bench = payload.get("bench_pairs") or []
    bench_dups = sum(
        1 for bp in pkg_bench
        if storage_service.normalize_judge_name(bp.get("judge1", "")) in existing_j1_norms
    )

    existing_roles = {
        str(r.get("role", "") if isinstance(r, dict) else r).strip()
        for r in storage_service.load_preset_roles()
    }
    pkg_roles = [str(r).strip() for r in (payload.get("preset_roles") or []) if str(r).strip()]
    role_dups = sum(1 for r in pkg_roles if r in existing_roles)

    tpl_dir = templates_dir or storage_service.get_templates_dir()
    word_dups = sum(
        1 for fn in safe_word_files
        if tpl_dir and os.path.exists(os.path.join(tpl_dir, fn))
    )

    court_settings = payload.get("court_settings")
    has_court_settings = isinstance(court_settings, dict) and bool(
        court_settings.get("default_court_name") or court_settings.get("default_online_platform")
    )

    return {
        "package_path": package_path,
        "manifest": manifest,
        "source_court": str(manifest.get("source_court", "")).strip(),
        "exported_at": str(manifest.get("exported_at", "")).strip(),
        "app_version": str(manifest.get("app_version", "")).strip(),
        "categories": {
            "paragraph_templates": {"total": len(pkg_user_tpls), "duplicates": user_tpl_dups},
            "system_presets": {"total": len(pkg_sys_presets), "duplicates": sys_preset_diffs},
            "bench_pairs": {"total": len(pkg_bench), "duplicates": bench_dups},
            "preset_roles": {"total": len(pkg_roles), "duplicates": role_dups},
            "court_settings": {"total": 1 if has_court_settings else 0, "duplicates": 1 if (has_court_settings and storage_service.get_default_court_name()) else 0},
            "word_templates": {"total": len(safe_word_files), "duplicates": word_dups, "files": safe_word_files},
        },
        "rejected_entries": rejected_entries,
    }


def _atomic_write_bytes(target_path: str, raw_bytes: bytes) -> None:
    """Write bytes to target_path atomically via a temporary file, cleaning up on error."""
    tmp_path = f"{target_path}.tmp_{uuid.uuid4().hex[:6]}"
    try:
        with open(tmp_path, "wb") as f:
            f.write(raw_bytes)
        os.replace(tmp_path, target_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _import_paragraph_templates(
    payload: Dict[str, Any],
    conflict_mode: str,
    summary: Dict[str, Any],
) -> None:
    """Import custom user paragraph templates from share package payload."""
    existing = storage_service.load_templates()
    title_to_tpl = {
        t["title"].strip().lower(): t
        for t in existing
        if t["id"] not in SYSTEM_TEMPLATE_IDS
    }
    c_add = c_upd = c_skip = 0
    for item in (payload.get("paragraph_templates") or []):
        title = str(item.get("title", "")).strip()
        content = str(item.get("content", "")).strip()
        category = str(item.get("category", "ทั่วไป")).strip() or "ทั่วไป"
        if not title or not content:
            continue
        key = title.lower()
        if key in title_to_tpl:
            if conflict_mode == "overwrite":
                storage_service.update_template(title_to_tpl[key]["id"], title, content, category)
                c_upd += 1
            else:
                c_skip += 1
        else:
            new_t = storage_service.add_template(title, content, category)
            title_to_tpl[key] = new_t
            c_add += 1
    summary["added"] += c_add
    summary["updated"] += c_upd
    summary["skipped"] += c_skip
    summary["details"]["paragraph_templates"] = {"added": c_add, "updated": c_upd, "skipped": c_skip}


def _import_system_presets(
    payload: Dict[str, Any],
    conflict_mode: str,
    summary: Dict[str, Any],
) -> None:
    """Import protected system presets (content-only update, never creates duplicates)."""
    existing_sys = {
        t["id"]: t for t in storage_service.load_templates() if t["id"] in SYSTEM_TEMPLATE_IDS
    }
    c_upd = c_skip = 0
    for item in (payload.get("system_presets") or []):
        sid = str(item.get("id", "")).strip()
        if sid not in SYSTEM_TEMPLATE_IDS:
            continue
        content = str(item.get("content", "")).strip()
        if not content:
            continue
        cur = existing_sys.get(sid)
        default_content = SYSTEM_PRESET_BY_ID[sid]["content"]
        if cur and cur["content"] == content:
            c_skip += 1
        elif cur and cur["content"] != default_content and conflict_mode == "skip":
            c_skip += 1
        else:
            title = SYSTEM_PRESET_BY_ID[sid]["title"]
            category = SYSTEM_PRESET_BY_ID[sid].get("category", "แม่แบบระบบ")
            storage_service.update_template(sid, title, content, category)
            c_upd += 1
    summary["updated"] += c_upd
    summary["skipped"] += c_skip
    summary["details"]["system_presets"] = {"added": 0, "updated": c_upd, "skipped": c_skip}


def _import_bench_pairs(
    payload: Dict[str, Any],
    conflict_mode: str,
    summary: Dict[str, Any],
) -> None:
    """Import judge bench pairs from share package payload."""
    existing_pairs = storage_service.load_bench_pairs()
    j1_map = {
        storage_service.normalize_judge_name(bp.get("judge1", "")): bp
        for bp in existing_pairs
    }
    c_add = c_upd = c_skip = 0
    for bp in (payload.get("bench_pairs") or []):
        j1 = str(bp.get("judge1", "")).strip()
        j2 = str(bp.get("judge2", "")).strip()
        note = str(bp.get("note", "")).strip()
        if not j1 or not j2:
            continue
        norm_j1 = storage_service.normalize_judge_name(j1)
        if norm_j1 in j1_map:
            if conflict_mode == "overwrite":
                storage_service.save_or_update_pair(j1, j2, note, pair_id=j1_map[norm_j1].get("id"))
                c_upd += 1
            else:
                c_skip += 1
        else:
            storage_service.save_or_update_pair(j1, j2, note)
            j1_map[norm_j1] = {"judge1": j1, "judge2": j2}
            c_add += 1
    summary["added"] += c_add
    summary["updated"] += c_upd
    summary["skipped"] += c_skip
    summary["details"]["bench_pairs"] = {"added": c_add, "updated": c_upd, "skipped": c_skip}


def _import_preset_roles(
    payload: Dict[str, Any],
    summary: Dict[str, Any],
) -> None:
    """Import signatory quick-add preset roles from share package payload."""
    existing_roles = {
        str(r.get("role", "") if isinstance(r, dict) else r).strip()
        for r in storage_service.load_preset_roles()
    }
    c_add = c_skip = 0
    for raw_role in (payload.get("preset_roles") or []):
        role = str(raw_role).strip()
        if not role:
            continue
        if role in existing_roles:
            c_skip += 1
        else:
            storage_service.add_preset_role(role)
            existing_roles.add(role)
            c_add += 1
    summary["added"] += c_add
    summary["skipped"] += c_skip
    summary["details"]["preset_roles"] = {"added": c_add, "updated": 0, "skipped": c_skip}


def _import_court_settings(
    payload: Dict[str, Any],
    conflict_mode: str,
    summary: Dict[str, Any],
) -> None:
    """Import court name and online platform settings from share package payload."""
    cs = payload.get("court_settings")
    if not isinstance(cs, dict):
        return
    c_upd = c_skip = 0
    new_court = str(cs.get("default_court_name", "")).strip()
    cur_court = storage_service.get_default_court_name()
    if new_court:
        if not cur_court or conflict_mode == "overwrite":
            storage_service.set_default_court_name(new_court)
            c_upd += 1
        else:
            c_skip += 1

    new_plat = str(cs.get("default_online_platform", "")).strip()
    cur_plat = storage_service.get_default_online_platform()
    if new_plat:
        if not cur_plat or conflict_mode == "overwrite":
            storage_service.set_default_online_platform(new_plat)
            c_upd += 1
        else:
            c_skip += 1

    summary["updated"] += c_upd
    summary["skipped"] += c_skip
    summary["details"]["court_settings"] = {"added": 0, "updated": c_upd, "skipped": c_skip}


def _import_docx_files(
    zin: zipfile.ZipFile,
    conflict_mode: str,
    templates_dir: Optional[str],
    summary: Dict[str, Any],
) -> None:
    """Import Word (.docx) templates with automatic backup and Zip-Slip protection."""
    tpl_dir = templates_dir or storage_service.get_templates_dir()
    if tpl_dir and not os.path.exists(tpl_dir):
        os.makedirs(tpl_dir, exist_ok=True)
    backup_dir = os.path.join(tpl_dir, "backup")
    c_add = c_upd = c_skip = 0
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    for member_name in zin.namelist():
        safe_base = _is_safe_docx_member(member_name)
        if not safe_base:
            continue
        target_path = os.path.join(tpl_dir, safe_base)
        # Verify extracted bytes form a valid zip (.docx)
        raw_bytes = zin.read(member_name)
        if not raw_bytes.startswith(b"PK"):
            summary["warnings"].append(f"ข้ามไฟล์ '{safe_base}' เนื่องจากไม่ใช่ไฟล์ Word (.docx) ที่ถูกต้อง")
            c_skip += 1
            continue

        if os.path.exists(target_path):
            if conflict_mode == "skip":
                c_skip += 1
                continue
            # Backup existing template before overwriting
            os.makedirs(backup_dir, exist_ok=True)
            base_no_ext, ext = os.path.splitext(safe_base)
            bkp_path = os.path.join(backup_dir, f"{base_no_ext}_ก่อนนำเข้า_{ts}{ext}")
            shutil.copy2(target_path, bkp_path)
            summary["backed_up_files"].append(bkp_path)
            _atomic_write_bytes(target_path, raw_bytes)
            c_upd += 1
        else:
            _atomic_write_bytes(target_path, raw_bytes)
            c_add += 1

    summary["added"] += c_add
    summary["updated"] += c_upd
    summary["skipped"] += c_skip
    summary["details"]["word_templates"] = {"added": c_add, "updated": c_upd, "skipped": c_skip}


def import_share_package(
    package_path: str,
    selected_categories: Dict[str, bool],
    conflict_mode: str = "skip",
    templates_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Import selected categories from a .cods.zip package into SQLite and templates/.
    conflict_mode:
      - 'skip' (default): keep existing items untouched when names collide
      - 'overwrite': update colliding items; existing Word .docx files are backed up
        into templates/backup/ automatically before overwriting
    """
    if conflict_mode not in ("skip", "overwrite"):
        raise ValueError("โหมดจัดการข้อมูลซ้ำไม่ถูกต้อง (ต้องเป็น 'skip' หรือ 'overwrite')")

    # Validate package first
    inspect_share_package(package_path, templates_dir=templates_dir)

    summary: Dict[str, Any] = {
        "added": 0,
        "updated": 0,
        "skipped": 0,
        "backed_up_files": [],
        "warnings": [],
        "details": {},
    }

    with zipfile.ZipFile(package_path, "r") as zin:
        payload = json.loads(zin.read("data.json").decode("utf-8"))

        if selected_categories.get("paragraph_templates", False):
            _import_paragraph_templates(payload, conflict_mode, summary)

        if selected_categories.get("system_presets", False):
            _import_system_presets(payload, conflict_mode, summary)

        if selected_categories.get("bench_pairs", False):
            _import_bench_pairs(payload, conflict_mode, summary)

        if selected_categories.get("preset_roles", False):
            _import_preset_roles(payload, summary)

        if selected_categories.get("court_settings", False):
            _import_court_settings(payload, conflict_mode, summary)

        if selected_categories.get("word_templates", False):
            _import_docx_files(zin, conflict_mode, templates_dir, summary)

    return summary
