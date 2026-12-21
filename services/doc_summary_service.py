"""
Pure-logic Document Summary & Completeness Validation Service.
Works uniformly across all 4 CODS document types:
  - report (รายงานกระบวนพิจารณา)
  - online_report (รายงานกระบวนพิจารณาออนไลน์)
  - compromise (คำพิพากษาตามยอม)
  - officer_report (รายงานเจ้าหน้าที่ แบบพิมพ์ ๒๓)
"""

import re
from typing import Any, Dict, List, Tuple

DOC_TYPE_META: Dict[str, Tuple[str, str]] = {
    "report": ("รายงานกระบวนพิจารณา (แบบพิมพ์ ๒๒)", "file-text"),
    "online_report": ("รายงานกระบวนพิจารณาออนไลน์ (แบบพิมพ์ ๒๒)", "file-text"),
    "compromise": ("คำพิพากษาตามยอม (แบบพิมพ์ ๓๐)", "scale"),
    "officer_report": ("รายงานเจ้าหน้าที่ ตกลงกันได้ (แบบพิมพ์ ๒๓)", "clipboard-list"),
}


def find_unfilled_tags(paragraphs: List[str]) -> List[str]:
    """Detect any remaining {{var}} or [var] placeholders inside final paragraph texts."""
    found: List[str] = []
    seen = set()
    pattern = re.compile(r"\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}|\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]")
    for text in paragraphs:
        for m1, m2, m3 in pattern.findall(text or ""):
            tag = (m1 or m2 or m3).strip()
            if tag and not tag.startswith(("#", "/")) and tag not in seen:
                seen.add(tag)
                found.append(tag)
    return found


def build_summary_sections(
    doc_type: str,
    payload: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, int]], List[str]]:
    """
    Validate document payload and build structured summary sections.
    Returns:
      - sections: list of {title, section_idx, rows: [(label, value, status)]}
        status is 'ok', 'missing_required', 'missing_optional', or 'info'
      - errors: list of (message, target_section_idx) that block generation
      - warnings: list of warning strings (non-blocking)
    """
    errors: List[Tuple[str, int]] = []
    warnings: List[str] = []
    sections: List[Dict[str, Any]] = []

    case_black = str(payload.get("case_black_no", "")).strip()
    case_red = str(payload.get("case_red_no", "")).strip()
    court_name = str(payload.get("court_name", "")).strip()
    case_type = str(payload.get("case_type", "")).strip()
    hearing_date = str(payload.get("hearing_date", "")).strip()
    hearing_time = str(payload.get("hearing_time", "")).strip()
    hearing_purpose = str(payload.get("hearing_purpose", "")).strip()
    plaintiff = str(payload.get("plaintiff_name", "")).strip()
    defendant = str(payload.get("defendant_name", "")).strip()

    def _row(label: str, val: str, required: bool = False, warn_msg: str = "", sec_idx: int = 0):
        clean = (val or "").strip()
        if clean:
            return (label, clean, "ok")
        if required:
            errors.append((f"ยังไม่ได้กรอก{label}", sec_idx))
            return (label, "ยังไม่ได้กรอก (จำเป็น)", "missing_required")
        if warn_msg:
            warnings.append(warn_msg)
        return (label, "ไม่ได้ระบุ", "missing_optional")

    # Section 1: Case Info
    case_rows = [
        _row("คดีหมายเลขดำ", case_black, required=True, sec_idx=0),
        _row("คดีหมายเลขแดง", case_red),
        _row("ศาล", court_name, warn_msg="ยังไม่ได้ระบุชื่อศาล"),
        _row("ประเภทคดี", case_type),
        _row("วันที่นัด / วันที่เอกสาร", hearing_date, warn_msg="ยังไม่ได้ระบุวันที่นัดพิจารณา" if doc_type != "compromise" else ""),
        _row("เวลาออกนั่งพิจารณา", hearing_time),
    ]
    if doc_type != "compromise":
        case_rows.append(_row("เหตุที่นัด", hearing_purpose))
    case_rows.extend([
        _row("โจทก์", plaintiff, warn_msg="ยังไม่ได้ระบุชื่อโจทก์"),
        _row("จำเลย", defendant, warn_msg="ยังไม่ได้ระบุชื่อจำเลย"),
    ])
    sections.append({"title": "ข้อมูลคดีและนัดพิจารณา", "section_idx": 0, "rows": case_rows})

    # Section 2: Bench or Reporting Officer
    if doc_type == "officer_report":
        owner_name = str(payload.get("owner_name", "")).strip()
        owner_pos = str(payload.get("owner_position", "")).strip()
        sections.append({
            "title": "เจ้าหน้าที่ผู้รายงาน",
            "section_idx": 0,
            "rows": [
                _row("ชื่อ-สกุลเจ้าหน้าที่", owner_name, warn_msg="ยังไม่ได้กรอกชื่อ-สกุลเจ้าหน้าที่ผู้รายงาน"),
                _row("ตำแหน่งเจ้าหน้าที่", owner_pos, warn_msg="ยังไม่ได้กรอกตำแหน่งเจ้าหน้าที่ผู้รายงาน"),
            ],
        })
    else:
        j1 = str(payload.get("judge_1_name", "")).strip()
        j2 = str(payload.get("judge_2_name", "")).strip()
        sections.append({
            "title": "องค์คณะผู้พิพากษา",
            "section_idx": 0,
            "rows": [
                _row("ผู้พิพากษาเจ้าของสำนวน", j1, warn_msg="ยังไม่ได้ระบุชื่อผู้พิพากษาเจ้าของสำนวน"),
                _row("ผู้พิพากษาองค์คณะ", j2),
            ],
        })

    # Section 3: Specific to doc_type
    if doc_type == "compromise":
        subject = str(payload.get("case_subject", "")).strip()
        c_date = str(payload.get("full_date", "")).strip()
        refund = str(payload.get("refund_total", "")).strip()
        sections.append({
            "title": "รายละเอียดคำพิพากษาตามยอม",
            "section_idx": 1,
            "rows": [
                _row("เรื่อง (ข้อหาแห่งคดี)", subject, required=True, sec_idx=1),
                _row("ฉบับลงวันที่สัญญา", c_date, required=True, sec_idx=1),
                _row("คืนค่าขึ้นศาลเป็นกรณีพิเศษ", refund, required=True, sec_idx=1),
            ],
        })
    elif doc_type == "officer_report":
        show_sigs = bool(payload.get("show_signatories", False))
        sigs = payload.get("signatories") or []
        attendees_summary = str(payload.get("attendees_summary", "")).strip()
        sig_rows = [
            ("ข้อความสรุปผู้มาศาล", f"{attendees_summary}มาศาล" if attendees_summary else "โจทก์และจำเลยทั้งสองมาศาล (ค่าเริ่มต้น)", "ok"),
            ("แสดงช่องลายเซ็นด้านล่าง", "เปิดแสดง" if show_sigs else "ปิดการแสดง", "ok"),
        ]
        if show_sigs:
            if sigs:
                names = ", ".join(str(s.get("position", s) if isinstance(s, dict) else s) for s in sigs)
                sig_rows.append(("รายชื่อผู้ลงลายมือชื่อ", f"{len(sigs)} รายการ ({names})", "ok"))
            else:
                warnings.append("เปิดแสดงช่องลายเซ็นด้านล่างไว้ แต่ยังไม่ได้เพิ่มรายชื่อ")
                sig_rows.append(("รายชื่อผู้ลงลายมือชื่อ", "ยังไม่ได้เพิ่มรายชื่อ", "missing_optional"))
        sections.append({"title": "ผู้มาศาลและช่องลายเซ็น", "section_idx": 1, "rows": sig_rows})
    else:
        sigs = payload.get("signatories") or []
        attendees_summary = str(payload.get("attendees_summary", "")).strip()
        rows_sig = []
        if doc_type == "online_report":
            platform = str(payload.get("meeting_platform", "")).strip() or "Google Meet"
            rows_sig.append(("ระบบการประชุมทางจอภาพ", platform, "ok"))
        if sigs:
            rows_sig.append(("จำนวนผู้มาศาล", f"{len(sigs)} รายการ", "ok"))
            rows_sig.append(("ข้อความสรุปผู้มาศาล", attendees_summary or "-", "ok"))
        else:
            warnings.append("ยังไม่ได้เพิ่มรายชื่อผู้มาศาล")
            rows_sig.append(("รายชื่อผู้มาศาล", "ยังไม่ได้เพิ่มรายชื่อ", "missing_optional"))
        sections.append({"title": "รายชื่อผู้มาศาล", "section_idx": 1, "rows": rows_sig})

    # Section 4: Paragraphs & Active Quick Presets (not used in compromise)
    if doc_type != "compromise":
        regular_paras: List[str] = list(payload.get("paragraphs") or [])
        after_comp_paras: List[str] = list(payload.get("after_compromise_paragraphs") or [])
        early_cfg = payload.get("early_compromise")
        all_paras = regular_paras + after_comp_paras
        preset_labels: List[str] = list(payload.get("active_preset_labels") or [])

        p_rows = [("จำนวนย่อหน้าเพิ่มเติม", f"{len(all_paras)} ย่อหน้า", "ok")]
        if preset_labels:
            p_rows.append(("ปุ่มข้อความด่วนที่เปิดใช้", " • ".join(preset_labels), "info"))
        if isinstance(early_cfg, dict) and early_cfg.get("enabled"):
            p_rows.append(("ย่อหน้าปิดท้าย (ทำยอมก่อนวันนัด)", str(early_cfg.get("closing_text", "")), "info"))

        unfilled = find_unfilled_tags(all_paras)
        if unfilled:
            tag_list = ", ".join(f"[{t}]" for t in unfilled[:5])
            warnings.append(f"พบตัวแปรที่ยังไม่ได้กรอกค่าในข้อความย่อหน้า: {tag_list}")
            p_rows.append(("ตัวแปรที่ยังไม่กรอกค่า", tag_list, "missing_optional"))

        sections.append({"title": "เนื้อหาย่อหน้าและตัวเลือกพิเศษ", "section_idx": 2, "rows": p_rows})

    return sections, errors, warnings
