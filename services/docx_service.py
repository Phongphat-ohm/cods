"""
CODS Docx Service - High Performance 100% Offline Word Document Generation
Performs OpenXML manipulation on template Word files (.docx) using lxml and zipfile.
Handles placeholder tags, loop blocks, attendee formatting, and XML sanitization.
100% Offline (Air-Gapped) - Zero external network interactions.
"""

import os
import re
import io
import copy
import zipfile
import uuid
from typing import Dict, Any, List, Tuple, Set
from lxml import etree
from services import storage_service
from services.template_variable_service import parse_variable_tag, get_variable_replace_pattern, format_number_comma

W_NS = 'http://purl.oclc.org/ooxml/wordprocessingml/main'

# Reserved control keywords for OpenXML template loops
FORBIDDEN_CONTROL_KEYWORDS: Set[str] = {
    'paragraphs', '#paragraphs', '/paragraphs',
    'signatories', '#signatories', '/signatories',
    '.', 'position'
}

# Standard system variables bound directly to court case metadata
SYSTEM_RESERVED_VARIABLES: Set[str] = {
    'case_black_no', 'case_red_no', 'court_name', 'court', 'ชื่อศาล',
    'case_type', 'hearing_purpose', 'appointment_date', 'appointment_reason', 'appointment_purpose', 'นัดมาทำไม',
    'day', 'd', 'date', 'month', 'year', 'hearing_time',
    'plaintiff_name', 'defendant_name',
    'judge_1_name', 'judge_2_name', 'judge_๑_name', 'judge_๒_name',
    'owner_name', 'owner_position',
    'attendees_summary', 'full_date', 'case_subject', 'refund_total'
}


def validate_template_variable(var_name: str) -> Tuple[bool, str]:
    """
    Validate variable syntax and check against forbidden keywords.
    Supports typed variables (e.g. 'วันนัด:date:full' or 'วันนัด:วันที่:ย่อ').
    Returns (is_valid, error_message).
    """
    if not var_name or not var_name.strip():
        return False, "ชื่อตัวแปรว่างเปล่า (เช่น {{}})"
    name = var_name.strip()

    # If it contains colons (type/format specification), split and validate base name and type
    parts = [p.strip() for p in name.split(':') if p.strip()]
    base_name = parts[0] if parts else ""
    if not base_name:
        return False, "ชื่อตัวแปรว่างเปล่า"

    # Check loop control keywords (forbidden as custom input variable)
    clean_tag = base_name.lstrip('#/').strip()
    if clean_tag.lower() in {k.lower() for k in FORBIDDEN_CONTROL_KEYWORDS}:
        return False, f"คำว่า '{base_name}' เป็นคำสั่งสงวนโครงสร้างเอกสารของระบบ ห้ามใช้เป็นตัวแปร"

    # Check invalid characters in base name
    invalid_chars = ['<', '>', '&', '"', "'", '/', '\\', '?', '*', '|']
    for ch in invalid_chars:
        if ch in base_name:
            return False, f"ชื่อตัวแปร '{base_name}' มีอักขระต้องห้าม '{ch}' ที่อาจทำให้ไฟล์ Word เสียหาย"

    # Check spaces inside variable base name
    if ' ' in base_name or '\t' in base_name or '\n' in base_name:
        return False, f"ชื่อตัวแปร '{base_name}' ห้ามมีเว้นวรรค (ควรใช้ขีดล่าง '_' เช่น '{{ข้อหา_แห่งคดี}}')"

    # Check basic character validity (Thai, English, numbers, underscore)
    if not re.match(r'^[a-zA-Z0-9_\u0E00-\u0E7F]+$', base_name):
        return False, f"ชื่อตัวแปร '{base_name}' มีรูปแบบอักขระที่ไม่ถูกต้อง"

    # Validate type if specified
    if len(parts) >= 2:
        from services.template_variable_service import INPUT_TYPES
        type_str = parts[1].lower()
        valid_types = set()
        for t_k, t_v in INPUT_TYPES.items():
            valid_types.add(t_k.lower())
            for al in t_v['aliases']:
                valid_types.add(al.lower())
        if type_str not in valid_types:
            return False, f"ประเภทข้อมูล '{parts[1]}' ไม่ถูกต้อง (ประเภทที่รองรับ: วันที่, เวลา, ตัวเลข, ตัวเลือก, ข้อความ)"

    return True, ""


def extract_and_categorize_template_variables(docx_path: str) -> Dict[str, Any]:
    """
    Scan an OpenXML .docx template and categorize all detected variables:
    - custom_variables: variables requiring dynamic user inputs
    - system_variables: built-in variables automatically filled from case data
    - errors: validation errors for forbidden keywords or invalid syntax
    """
    result: Dict[str, Any] = {
        'custom_variables': [],
        'system_variables': [],
        'errors': []
    }
    if not os.path.exists(docx_path):
        return result

    raw_tags = set()
    try:
        with zipfile.ZipFile(docx_path, 'r') as zin:
            for item in zin.infolist():
                if item.filename == 'word/document.xml' or re.match(r'^word/(header|footer)\d+\.xml$', item.filename):
                    txt = zin.read(item.filename).decode('utf-8', errors='ignore')
                    # Strip XML tags to get pure text runs
                    clean_txt = re.sub(r'<[^>]+>', '', txt)
                    # Search for {{...}} and {...}
                    matches = re.findall(r'\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}', clean_txt)
                    for m1, m2 in matches:
                        tag = (m1 or m2).strip()
                        if tag:
                            raw_tags.add(tag)
    except Exception as e:
        result['errors'].append(f"ไม่สามารถอ่านไฟล์แม่แบบได้: {str(e)}")
        return result

    for tag in sorted(list(raw_tags)):
        # Skip loop control tags
        clean_tag = tag.lstrip('#/').strip()
        base_tag = clean_tag.split(':')[0].strip()
        if base_tag in FORBIDDEN_CONTROL_KEYWORDS or clean_tag in FORBIDDEN_CONTROL_KEYWORDS:
            continue

        # Check if it's a known system variable
        if base_tag in SYSTEM_RESERVED_VARIABLES or clean_tag in SYSTEM_RESERVED_VARIABLES:
            target_sys = base_tag if base_tag in SYSTEM_RESERVED_VARIABLES else clean_tag
            if target_sys not in result['system_variables']:
                result['system_variables'].append(target_sys)
            continue

        # Validate custom variable (with type if provided)
        is_valid, err_msg = validate_template_variable(clean_tag)
        if is_valid:
            if base_tag not in result['custom_variables']:
                result['custom_variables'].append(base_tag)
        else:
            result['errors'].append(err_msg)

    return result


def sanitize_xml_string(val: Any) -> str:
    """
    Remove illegal XML 1.0 control characters and convert None to empty string.
    Prevents lxml ValueError on invalid characters.
    """
    if val is None:
        return ""
    s = str(val)
    # Strip illegal XML 1.0 control characters: \x00-\x08, \x0b, \x0c, \x0e-\x1f
    clean_s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s)
    return clean_s


def parse_attendees_list(input_val: Any) -> List[str]:
    """Parse various attendee inputs into a clean list of position titles."""
    if isinstance(input_val, list):
        res = []
        for x in input_val:
            if isinstance(x, dict) and 'position' in x:
                val = str(x['position']).strip()
            else:
                val = str(x).strip()
            val = re.sub(r'^และ\s*', '', val).strip()
            if val:
                res.append(val)
        return res
    if isinstance(input_val, str) and input_val.strip():
        txt = input_val.strip()
        parts = re.split(r'[,+\n]+', txt) if (',' in txt or '\n' in txt) else txt.split()
        return [re.sub(r'^และ\s*', '', p).strip() for p in parts if p.strip()]
    return []


def format_attendees_summary(positions: List[str]) -> str:
    """
    Format a list of attendee roles into official Thai court grammatical summary.
    Examples:
      ['โจทก์'] -> 'โจทก์'
      ['โจทก์', 'จำเลย'] -> 'โจทก์และจำเลย'
      ['โจทก์', 'ทนายโจทก์', 'จำเลย'] -> 'โจทก์ ทนายโจทก์ และจำเลย' / 'โจทก์ ทนายโจทก์และจำเลย'
    """
    cleaned = [p.strip() for p in positions if p.strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    if len(cleaned) == 2:
        return f"{cleaned[0]}และ{cleaned[1]}"
    return f"{' '.join(cleaned[:-1])}และ{cleaned[-1]}"


def format_online_attendees_summary(attendees: List[Any], platform: str = "Google Meet") -> str:
    """
    Format attendee records into Thai court grammatical summary for electronic/online hearings.
    Handles online vs in-person attendees and incorporates the specified meeting platform.
    Examples:
      - Mixed: "ผู้รับมอบอำนาจช่วงโจทก์และในฐานะทนายโจทก์ปรากฏตัวผ่านระบบการประชุมทางจอภาพ Google Meet ส่วนจำเลยมาศาล"
      - Mixed: "โจทก์และทนายโจทก์ปรากฏตัวผ่านระบบการประชุมทางจอภาพ Google Meet ส่วนจำเลยและทนายจำเลยมาศาล"
      - All online: "โจทก์และจำเลยปรากฏตัวผ่านระบบการประชุมทางจอภาพ Google Meet"
      - All in person: "โจทก์และจำเลยมาศาล"
    """
    if not attendees:
        return ""

    online_roles = []
    in_person_roles = []

    for a in attendees:
        if isinstance(a, dict):
            pos = str(a.get('position', '')).strip()
            is_on = bool(a.get('is_online', False))
        else:
            pos = str(a).strip()
            is_on = False
        pos = re.sub(r'^และ\s*', '', pos).strip()
        if not pos:
            continue
        if is_on:
            online_roles.append(pos)
        else:
            in_person_roles.append(pos)

    plat = platform.strip() if platform and platform.strip() else "Google Meet"

    online_str = format_attendees_summary(online_roles)
    in_person_str = format_attendees_summary(in_person_roles)

    if online_str and in_person_str:
        return f"{online_str}ปรากฏตัวผ่านระบบการประชุมทางจอภาพ {plat} ส่วน{in_person_str}มาศาล"
    elif online_str:
        return f"{online_str}ปรากฏตัวผ่านระบบการประชุมทางจอภาพ {plat}"
    elif in_person_str:
        return f"{in_person_str}มาศาล"
    return ""



def replace_in_nodes(t_nodes: List[Any], replacements: Dict[str, Any]):
    """
    Safely replace placeholder tags ({tag} or {{tag}} or {{ tag }}) across text runs (w:t elements)
    without corrupting XML tags or document structure, resolving run-splitting in Word.
    """
    full_text = ''.join(t.text or '' for t in t_nodes)
    if not full_text:
        return

    char_map = []
    for node_idx, t in enumerate(t_nodes):
        txt = t.text or ''
        for char_idx in range(len(txt)):
            char_map.append((node_idx, char_idx))

    matches = list(re.finditer(
        r'\{{1,2}\s*([^}\n]+?)\s*\}{1,2}|\[\s*(?:\U0001f3f7\ufe0f)?\s*([^\]\n]+?)\s*\]',
        full_text
    ))
    if not matches:
        return

    # Process matches in reverse to maintain indexing
    for m in reversed(matches):
        tag = (m.group(1) or m.group(2) or '').strip()
        base_tag = tag.split(':')[0].strip()
        val = None
        if tag in replacements:
            val = sanitize_xml_string(replacements[tag])
        elif base_tag in replacements:
            val = sanitize_xml_string(replacements[base_tag])

        if val is not None:
            tag_lower = (tag or "").lower()
            base_lower = (base_tag or "").lower()
            num_indicators = ('number', 'currency', 'เงิน', 'บาท', 'จำนวน', 'ยอด', 'ราคา', 'ทุนทรัพย์', 'ดอกเบี้ย')
            if any(ind in tag_lower or ind in base_lower for ind in num_indicators):
                val = sanitize_xml_string(format_number_comma(val))

            start, end = m.start(), m.end()
            start_node_idx, start_char_idx = char_map[start]
            end_node_idx, end_char_idx = char_map[end - 1]

            xml_space_attr = '{http://www.w3.org/XML/1998/namespace}space'
            if start_node_idx == end_node_idx:
                node = t_nodes[start_node_idx]
                curr_text = node.text or ''
                new_text = curr_text[:start_char_idx] + val + curr_text[end_char_idx + 1:]
                node.text = new_text
                if new_text and (new_text[0].isspace() or new_text[-1].isspace()):
                    node.set(xml_space_attr, 'preserve')
            else:
                s_node = t_nodes[start_node_idx]
                s_text = s_node.text or ''
                new_s_text = s_text[:start_char_idx] + val
                s_node.text = new_s_text
                if new_s_text and (new_s_text[0].isspace() or new_s_text[-1].isspace()):
                    s_node.set(xml_space_attr, 'preserve')

                for mid_idx in range(start_node_idx + 1, end_node_idx):
                    t_nodes[mid_idx].text = ''

                e_node = t_nodes[end_node_idx]
                e_text = e_node.text or ''
                new_e_text = e_text[end_char_idx + 1:]
                e_node.text = new_e_text
                if new_e_text and (new_e_text[0].isspace() or new_e_text[-1].isspace()):
                    e_node.set(xml_space_attr, 'preserve')


def _replace_paragraph_text_preserving_style(p_elem: Any, new_text: str) -> None:
    """Replace all text in a w:p element while preserving w:pPr and the first run's w:rPr formatting."""
    t_nodes = [t for t in p_elem.iter() if t.tag.endswith('}t')]
    xml_space_attr = '{http://www.w3.org/XML/1998/namespace}space'
    if t_nodes:
        t_nodes[0].text = sanitize_xml_string(new_text)
        if t_nodes[0].text and (t_nodes[0].text[0].isspace() or t_nodes[0].text[-1].isspace()):
            t_nodes[0].set(xml_space_attr, 'preserve')
        for node in t_nodes[1:]:
            node.text = ''


def _strip_trailing_read_already(p_elem: Any) -> bool:
    """Remove trailing '/อ่านแล้ว' or './อ่านแล้ว' across text runs in a paragraph."""
    t_nodes = [t for t in p_elem.iter() if t.tag.endswith('}t')]
    if not t_nodes:
        return False
    full_text = ''.join(t.text or '' for t in t_nodes)
    match = re.search(r'\s*\.?\s*/\s*อ่านแล้ว\s*$', full_text)
    if not match:
        return False

    cut_start = match.start()
    pos = 0
    for node in t_nodes:
        txt = node.text or ''
        node_end = pos + len(txt)
        if node_end <= cut_start:
            pos = node_end
            continue
        if pos >= cut_start:
            node.text = ''
        else:
            node.text = txt[: cut_start - pos]
        pos = node_end
    return True


def _apply_report_preset_mutations(
    body: Any,
    data: Dict[str, Any],
    context: Dict[str, Any],
    template_p: Any,
    is_online: bool = False,
) -> List[str]:
    """
    Apply quick-preset Word XML mutations for Onsite & Online Proceedings Reports:
      1. Insert after_compromise_paragraphs right after 'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้...'
      2. If early_compromise is enabled:
         - Replace the opening {{attendees_summary}} paragraph (removing {{hearing_purpose}})
         - Strip existing trailing '/อ่านแล้ว' before the judge signature
         - Append closing_text ('ยกเลิกวันนัดเดิม./ อ่านแล้ว') as the last paragraph before judge signature
    Returns any fallback paragraphs that could not be anchored (so caller appends them to {#paragraphs}).
    """
    fallback_paras: List[str] = []

    after_comp = data.get('after_compromise_paragraphs') or []
    if not isinstance(after_comp, list):
        after_comp = [str(after_comp)] if after_comp else []
    after_comp = [sanitize_xml_string(p) for p in after_comp if sanitize_xml_string(p).strip()]

    # 1. Insert Button 1 / Button 2 paragraphs after 'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้'
    if after_comp:
        cur_body = list(body)
        anchor_elem = None
        for ch in cur_body:
            if ch.tag.endswith('}p') and 'คู่ความทั้งสองฝ่ายสามารถตกลงกันได้' in ''.join(ch.itertext()):
                anchor_elem = ch
                break

        if anchor_elem is not None:
            insert_pos = list(body).index(anchor_elem) + 1
            base_proto = template_p if template_p is not None else anchor_elem
            for p_text in after_comp:
                new_p = copy.deepcopy(base_proto)
                t_nodes = [t for t in new_p.iter() if t.tag.endswith('}t')]
                if template_p is not None and ('{{.}}' in ''.join(new_p.itertext()) or '{.}' in ''.join(new_p.itertext())):
                    replace_in_nodes(t_nodes, {'.': p_text})
                else:
                    _replace_paragraph_text_preserving_style(new_p, p_text)
                body.insert(insert_pos, new_p)
                insert_pos += 1
        else:
            fallback_paras.extend(after_comp)

    # 2. Early compromise mode ("ทำยอมก่อนวันนัด")
    early_cfg = data.get('early_compromise')
    if isinstance(early_cfg, dict) and early_cfg.get('enabled'):
        attendees_val = sanitize_xml_string(context.get('attendees_summary', '')).strip()
        if not is_online and attendees_val and 'มาศาล' not in attendees_val:
            attendees_resolved = f"{attendees_val} มาศาล"
        else:
            attendees_resolved = attendees_val

        opening_raw = sanitize_xml_string(early_cfg.get('opening_text', '')).strip()
        closing_text = sanitize_xml_string(early_cfg.get('closing_text', '')).strip() or 'ยกเลิกวันนัดเดิม./ อ่านแล้ว'

        if opening_raw:
            if attendees_resolved:
                opening_resolved = re.sub(
                    r'\{\{\s*attendees_summary\s*\}\}|\{\s*attendees_summary\s*\}',
                    lambda _m, rep=attendees_resolved: rep,
                    opening_raw,
                )
            else:
                opening_resolved = re.sub(
                    r'\{\{\s*attendees_summary\s*\}\}|\{\s*attendees_summary\s*\}',
                    '...........',
                    opening_raw,
                )
            # Avoid accidental duplicate "มาศาล มาศาล"
            opening_resolved = re.sub(r'มาศาล\s+มาศาล', 'มาศาล', opening_resolved)

            # Replace the opening hearing paragraph containing {{attendees_summary}}
            for ch in list(body):
                if ch.tag.endswith('}p'):
                    p_txt = ''.join(ch.itertext())
                    if 'attendees_summary' in p_txt:
                        _replace_paragraph_text_preserving_style(ch, opening_resolved)
                        break

        # Strip existing trailing '/อ่านแล้ว' / './อ่านแล้ว' before judge signature
        for ch in list(body):
            if ch.tag.endswith('}p'):
                txt = ''.join(ch.itertext())
                if 'judge_1_name' in txt or 'judge_2_name' in txt or 'judge_๑_name' in txt or 'บันทึก/อ่าน' in txt:
                    break
                if 'อ่านแล้ว' in txt:
                    _strip_trailing_read_already(ch)

        # Append closing_text as the last paragraph before the judge signature
        if closing_text:
            cur_body = list(body)
            sig_idx = None
            for idx, ch in enumerate(cur_body):
                txt = ''.join(ch.itertext())
                if 'judge_1_name' in txt or 'judge_2_name' in txt or 'judge_๑_name' in txt or 'บันทึก/อ่าน' in txt:
                    sig_idx = idx
                    break
            if template_p is not None:
                closing_p = copy.deepcopy(template_p)
                t_nodes = [t for t in closing_p.iter() if t.tag.endswith('}t')]
                if '{{.}}' in ''.join(closing_p.itertext()) or '{.}' in ''.join(closing_p.itertext()):
                    replace_in_nodes(t_nodes, {'.': closing_text})
                else:
                    _replace_paragraph_text_preserving_style(closing_p, closing_text)
                if sig_idx is not None:
                    body.insert(sig_idx, closing_p)
                else:
                    body.append(closing_p)
            else:
                fallback_paras.append(closing_text)

    return fallback_paras


def _expand_report_paragraphs(
    body: Any,
    paras: List[str],
    data: Dict[str, Any],
    context: Dict[str, Any],
    is_online: bool = False,
) -> None:
    """Expand {#paragraphs} loop, apply report preset mutations, and insert paragraphs in order."""
    cur_body = list(body)
    p_loop_start = None
    p_loop_end = None
    for idx, ch in enumerate(cur_body):
        txt = ''.join(ch.itertext())
        if '{#paragraphs}' in txt or '{{#paragraphs}}' in txt:
            p_loop_start = idx
        elif '{/paragraphs}' in txt or '{{/paragraphs}}' in txt:
            p_loop_end = idx
            break

    if p_loop_start is not None and p_loop_end is not None and p_loop_end >= p_loop_start:
        loop_elems = cur_body[p_loop_start : p_loop_end + 1]
        insert_idx = list(body).index(loop_elems[0])

        # Template paragraph is between loop markers (if any)
        template_p = loop_elems[1] if len(loop_elems) >= 3 else None

        for elem in loop_elems:
            body.remove(elem)

        next_elem = body[insert_idx] if insert_idx < len(body) else None
        fallback_after = _apply_report_preset_mutations(
            body, data, context, template_p, is_online=is_online
        )
        if next_elem is not None:
            insert_idx = list(body).index(next_elem)
        all_loop_paras = list(paras) + fallback_after

        if all_loop_paras and template_p is not None:
            for p_text in all_loop_paras:
                new_p = copy.deepcopy(template_p)
                t_nodes = [t for t in new_p.iter() if t.tag.endswith('}t')]
                replace_in_nodes(t_nodes, {'.': p_text})
                body.insert(insert_idx, new_p)
                insert_idx += 1


def generate_report_docx(template_path: str, output_path: str, data: Dict[str, Any]) -> str:
    """
    Generate a complete judicial report Word document (.docx) from a template.
    Replaces tags, dynamic paragraphs loop, signatories loop, and bench judge markers.
    Performs atomic file writing and raises clear error messages if target file is locked.
    """
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    # Build context dictionary with both Arabic and Thai numeral aliases
    context: Dict[str, Any] = {}
    for k, v in data.items():
        val_clean = sanitize_xml_string(v)
        context[k] = val_clean

        # Add Thai numeral tag aliases
        k_thai = k.replace('1', '๑').replace('2', '๒')
        context[k_thai] = val_clean

    # Court name fallback and normalization to prevent duplicate 'ศาลศาล...'
    court_raw = sanitize_xml_string(data.get('court_name') or storage_service.get_default_court_name() or '').strip()
    clean_court = re.sub(r'^ศาล\s*', '', court_raw) if court_raw.startswith('ศาล') else court_raw
    context['court_name'] = clean_court
    context['court'] = clean_court
    context['ชื่อศาล'] = clean_court

    j1 = sanitize_xml_string(data.get('judge_1_name', ''))
    j2 = sanitize_xml_string(data.get('judge_2_name', ''))

    paras = data.get('paragraphs', [])
    if not isinstance(paras, list):
        paras = [str(paras)] if paras else []
    paras = [sanitize_xml_string(p) for p in paras if sanitize_xml_string(p).strip()]

    sigs = parse_attendees_list(data.get('signatories', []))
    formatted_sigs = [re.sub(r'^และ\s*', '', s).strip() for s in sigs if s.strip()]

    # Process docx package in memory
    zout_buf = io.BytesIO()

    with zipfile.ZipFile(template_path, 'r') as zin, zipfile.ZipFile(zout_buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            buf = zin.read(item.filename)

            # Target main document and any headers/footers
            if item.filename == 'word/document.xml' or re.match(r'^word/(header|footer)\d+\.xml$', item.filename):
                root = etree.fromstring(buf)
                w_ns = root.nsmap.get('w', W_NS)
                body = root.find(f'{{{w_ns}}}body')
                if body is None:
                    for child in root:
                        if child.tag.endswith('}body'):
                            body = child
                            break

                if body is not None and item.filename == 'word/document.xml':
                    # 1. Handle paragraphs loop: {#paragraphs} ... {{.}} ... {/paragraphs}
                    _expand_report_paragraphs(body, paras, data, context, is_online=False)

                    # 2. Handle signatories loop: {#signatories} ... {position} ... {/signatories}
                    cur_body = list(body)
                    sig_loop_start = None
                    sig_loop_end = None
                    for idx, ch in enumerate(cur_body):
                        txt = ''.join(ch.itertext())
                        if '{#signatories}' in txt or '{{#signatories}}' in txt:
                            sig_loop_start = idx
                        elif '{/signatories}' in txt or '{{/signatories}}' in txt:
                            sig_loop_end = idx
                            break

                    if sig_loop_start is not None and sig_loop_end is not None and sig_loop_end >= sig_loop_start:
                        loop_elems = cur_body[sig_loop_start : sig_loop_end + 1]
                        template_sig_p = loop_elems[1] if len(loop_elems) >= 3 else None
                        insert_idx = list(body).index(loop_elems[0])

                        # Remove blank paragraph preceding signatories loop if present
                        if insert_idx > 0:
                            prev_elem = body[insert_idx - 1]
                            if prev_elem.tag.endswith('}p') and not ''.join(prev_elem.itertext()).strip():
                                body.remove(prev_elem)
                                insert_idx -= 1

                        for elem in loop_elems:
                            body.remove(elem)

                        if formatted_sigs and template_sig_p is not None:
                            for pos in formatted_sigs:
                                new_sig_p = copy.deepcopy(template_sig_p)
                                t_nodes = [t for t in new_sig_p.iter() if t.tag.endswith('}t')]
                                replace_in_nodes(t_nodes, {'position': pos})
                                body.insert(insert_idx, new_sig_p)
                                insert_idx += 1

                    # 3. Handle judge 2 removal / replacement (Bookmark id="2" or tag)
                    for p in [p for p in root.iter() if p.tag.endswith('}p')]:
                        txt = ''.join(p.itertext())
                        if 'judge_2_name' in txt or 'judge_๒_name' in txt:
                            if not j2:
                                children = list(p)
                                bm_start_idx = None
                                bm_end_idx = None
                                for c_idx, c in enumerate(children):
                                    if c.tag.endswith('}bookmarkStart') and any(k.endswith('}id') and v == '2' for k, v in c.attrib.items()):
                                        bm_start_idx = c_idx
                                    elif c.tag.endswith('}bookmarkEnd') and any(k.endswith('}id') and v == '2' for k, v in c.attrib.items()):
                                        bm_end_idx = c_idx
                                if bm_start_idx is not None and bm_end_idx is not None:
                                    for c in children[bm_start_idx + 1 : bm_end_idx]:
                                        p.remove(c)
                                else:
                                    t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                                    replace_in_nodes(t_nodes, {'judge_2_name': '', 'judge_๒_name': ''})
                            else:
                                t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                                replace_in_nodes(t_nodes, {'judge_2_name': j2, 'judge_๒_name': j2})

                        # Ensure no tab immediately precedes บันทึก/อ่าน to keep "(ชื่อผู้พิพากษา) บันทึก/อ่าน" close together
                        if 'บันทึก' in txt:
                            runs = [r for r in p if r.tag.endswith('}r')]
                            for r_idx, r in enumerate(runs):
                                if any(ch.tag.endswith('}tab') for ch in r):
                                    next_txt = ''.join([''.join(sub_r.itertext()) for sub_r in runs[r_idx+1:]]).strip()
                                    if next_txt.startswith('บันทึก'):
                                        p.remove(r)

                # 4. Replace simple tags across all paragraphs in document or header/footer
                for p in [p for p in root.iter() if p.tag.endswith('}p')]:
                    txt = ''.join(p.itertext())
                    if '{' in txt or '[' in txt:
                        t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                        replace_in_nodes(t_nodes, context)

                buf = etree.tostring(root, xml_declaration=True, encoding='utf-8', standalone=True)

            zout.writestr(item.filename, buf)

    # Atomic write to target file with PermissionError handling
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    temp_out = f"{output_path}.tmp_{uuid.uuid4().hex[:6]}"
    try:
        with open(temp_out, 'wb') as f:
            f.write(zout_buf.getvalue())
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_out, output_path)
    except PermissionError:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise PermissionError(
            f"ไม่สามารถบันทึกไฟล์ได้เนื่องจากไฟล์ปลายทางกำลังถูกเปิดใช้งานอยู่:\n{output_path}\n\n"
            f"กรุณาปิดโปรแกรม Microsoft Word ที่เปิดไฟล์นี้อยู่ แล้วลองกดบันทึกใหม่อีกครั้ง"
        )
    except Exception as e:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise e

    return output_path


def generate_compromise_docx(template_path: str, output_path: str, data: Dict[str, Any]) -> str:
    """
    Generate a complete judicial compromise judgment document (.docx) from template (e.g. คำพิพากษาตามยอม.docx).
    Replaces all variables: case_black_no, case_red_no, court_name, case_type, case_subject,
    plaintiff_name, defendant_name, d, month, year, full_date, refund_total, judge_1_name, judge_2_name.
    Cleans up any leftover artifacts from the template.
    Removes judge 2 row if judge_2_name is empty.
    Atomic file writing with lock checking.
    """
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    # Build context dictionary
    context: Dict[str, Any] = {}
    for k, v in data.items():
        val_clean = sanitize_xml_string(v)
        context[k] = val_clean
        # Add Thai numeral tag aliases
        k_thai = k.replace('1', '๑').replace('2', '๒')
        context[k_thai] = val_clean

    # Court name fallback and normalization to prevent duplicate 'ศาลศาล...'
    court_raw = sanitize_xml_string(data.get('court_name') or storage_service.get_default_court_name() or '').strip()
    clean_court = re.sub(r'^ศาล\s*', '', court_raw) if court_raw.startswith('ศาล') else court_raw
    context['court_name'] = clean_court
    context['court'] = clean_court
    context['ชื่อศาล'] = clean_court

    # Aliases for day / date
    d_val = sanitize_xml_string(data.get('d') or data.get('day') or data.get('date') or '')
    context['d'] = d_val
    context['day'] = d_val
    context['date'] = d_val

    # Format full_date: e.g. "17 กันยายน 2569"
    full_d = sanitize_xml_string(data.get('full_date', '')).strip()
    if not full_d:
        d_p = d_val
        m_p = sanitize_xml_string(data.get('month', '')).strip()
        y_p = sanitize_xml_string(data.get('year', '')).strip()
        parts = [p for p in [d_p, m_p, y_p] if p]
        full_d = " ".join(parts)
    clean_full_d = re.sub(r'^วันที่\s*', '', full_d).strip() if full_d.startswith('วันที่') else full_d
    context['full_date'] = clean_full_d

    j1 = sanitize_xml_string(data.get('judge_1_name', ''))
    j2 = sanitize_xml_string(data.get('judge_2_name', ''))

    zout_buf = io.BytesIO()

    with zipfile.ZipFile(template_path, 'r') as zin, zipfile.ZipFile(zout_buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            buf = zin.read(item.filename)

            if item.filename == 'word/document.xml' or re.match(r'^word/(header|footer)\d+\.xml$', item.filename):
                root = etree.fromstring(buf)

                # Pre-replacement: Handle judge 2 signature line removal if no judge 2
                if item.filename == 'word/document.xml' and not j2:
                    for tbl in root.iter():
                        if tbl.tag.endswith('}tbl'):
                            trs = [r for r in tbl.iter() if r.tag.endswith('}tr')]
                            for r in trs:
                                r_txt = ''.join(r.itertext())
                                is_judge1_row = ('judge_1_name' in r_txt or 'judge_๑_name' in r_txt)
                                is_judge2_row = ('judge_2_name' in r_txt or 'judge_๒_name' in r_txt)
                                if is_judge2_row or ('ผู้พิพากษา' in r_txt and not is_judge1_row):
                                    parent = r.getparent()
                                    if parent is not None:
                                        parent.remove(r)

                # Pre-replacement cleanup for leftover template artifacts in document.xml
                # Must run BEFORE replace_in_nodes so user-entered text (e.g. "จำนอง ยืม กู้ยืม") is never altered.
                if item.filename == 'word/document.xml':
                    # Remove stray template-only 'ย' inside the table cell containing {{month}}
                    if data.get('month'):
                        for tc in root.iter():
                            if tc.tag.endswith('}tc'):
                                tc_txt = ''.join(tc.itertext())
                                if '{{month}}' in tc_txt or '{month}' in tc_txt:
                                    for p in list(tc):
                                        if p.tag.endswith('}p') and ''.join(p.itertext()).strip() == 'ย':
                                            tc.remove(p)
                                    for t in tc.iter():
                                        if t.tag.endswith('}t') and t.text:
                                            if t.text.strip() == 'ย':
                                                t.text = ''
                                            else:
                                                t.text = re.sub(r'(\{\{?\s*month\s*\}?\})\s*ย(?![\u0E00-\u0E7F])', r'\1', t.text)

                    for p in root.iter():
                        if p.tag.endswith('}p'):
                            p_txt = ''.join(p.itertext())
                            has_month_tag = ('{{month}}' in p_txt or '{month}' in p_txt)
                            t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                            for t in t_nodes:
                                if not t.text:
                                    continue
                                if 'FORMTEXT' in t.text:
                                    t.text = t.text.replace('FORMTEXT', '')
                                if has_month_tag and data.get('month'):
                                    if t.text.strip() == 'ย':
                                        t.text = ''
                                    else:
                                        t.text = re.sub(r'(\{\{?\s*month\s*\}?\})\s*ย(?![\u0E00-\u0E7F])', r'\1', t.text)

                # Process paragraphs and text elements
                for p in root.iter():
                    if p.tag.endswith('}p'):
                        txt = ''.join(p.itertext())
                        if '{' in txt or '[' in txt:
                            t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                            if t_nodes:
                                replace_in_nodes(t_nodes, context)

                buf = etree.tostring(root, xml_declaration=True, encoding='utf-8', standalone=True)

            zout.writestr(item.filename, buf)

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    temp_out = f"{output_path}.tmp_{uuid.uuid4().hex[:6]}"
    try:
        with open(temp_out, 'wb') as f:
            f.write(zout_buf.getvalue())
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_out, output_path)
    except PermissionError:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise PermissionError(
            f"ไม่สามารถบันทึกไฟล์ได้เนื่องจากไฟล์ปลายทางกำลังถูกเปิดใช้งานอยู่:\n{output_path}\n\n"
            f"กรุณาปิดโปรแกรม Microsoft Word ที่เปิดไฟล์นี้อยู่ แล้วลองกดบันทึกใหม่อีกครั้ง"
        )
    except Exception as e:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise e

    return output_path


def generate_online_report_docx(template_path: str, output_path: str, data: Dict[str, Any]) -> str:
    """
    Generate a judicial online court report Word document (.docx) from template (e.g. รายงานกระบวนพิจารณาออนใลน์.docx).
    Replaces placeholders, paragraphs loop, signatories loop (with online disclaimer for online attendees,
    and dots for in-person attendees), and handles bench judge 2 removal if absent.
    Atomic file writing with lock checking.
    """
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    # Build context dictionary with both Arabic and Thai numeral aliases
    context: Dict[str, Any] = {}
    for k, v in data.items():
        val_clean = sanitize_xml_string(v)
        context[k] = val_clean
        k_thai = k.replace('1', '๑').replace('2', '๒')
        context[k_thai] = val_clean

    court_raw = sanitize_xml_string(data.get('court_name') or storage_service.get_default_court_name() or '').strip()
    clean_court = re.sub(r'^ศาล\s*', '', court_raw) if court_raw.startswith('ศาล') else court_raw
    context['court_name'] = clean_court
    context['court'] = clean_court
    context['ชื่อศาล'] = clean_court

    j1 = sanitize_xml_string(data.get('judge_1_name', ''))
    j2 = sanitize_xml_string(data.get('judge_2_name', ''))

    paras = data.get('paragraphs', [])
    if not isinstance(paras, list):
        paras = [str(paras)] if paras else []
    paras = [sanitize_xml_string(p) for p in paras if sanitize_xml_string(p).strip()]

    raw_signatories = data.get('signatories', [])

    zout_buf = io.BytesIO()

    with zipfile.ZipFile(template_path, 'r') as zin, zipfile.ZipFile(zout_buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            buf = zin.read(item.filename)

            if item.filename == 'word/document.xml' or re.match(r'^word/(header|footer)\d+\.xml$', item.filename):
                root = etree.fromstring(buf)
                w_ns = root.nsmap.get('w', W_NS)
                body = root.find(f'{{{w_ns}}}body')
                if body is None:
                    for child in root:
                        if child.tag.endswith('}body'):
                            body = child
                            break

                if body is not None and item.filename == 'word/document.xml':
                    # 1. Handle paragraphs loop: {#paragraphs} ... {{.}} ... {/paragraphs}
                    _expand_report_paragraphs(body, paras, data, context, is_online=True)

                    # 2. Handle online signatories loop: {#signatories} ... {position} ... {/signatories}
                    cur_body = list(body)
                    sig_loop_start = None
                    sig_loop_end = None
                    for idx, ch in enumerate(cur_body):
                        txt = ''.join(ch.itertext())
                        if '{#signatories}' in txt or '{{#signatories}}' in txt:
                            sig_loop_start = idx
                        elif '{/signatories}' in txt or '{{/signatories}}' in txt:
                            sig_loop_end = idx
                            break

                    if sig_loop_start is not None and sig_loop_end is not None and sig_loop_end >= sig_loop_start:
                        loop_elems = cur_body[sig_loop_start : sig_loop_end + 1]
                        template_sig_p = loop_elems[1] if len(loop_elems) >= 3 else None
                        insert_idx = list(body).index(loop_elems[0])

                        if insert_idx > 0:
                            prev_elem = body[insert_idx - 1]
                            if prev_elem.tag.endswith('}p') and not ''.join(prev_elem.itertext()).strip():
                                body.remove(prev_elem)
                                insert_idx -= 1

                        for elem in loop_elems:
                            body.remove(elem)

                        if raw_signatories and template_sig_p is not None:
                            for sig in raw_signatories:
                                if isinstance(sig, dict):
                                    pos = str(sig.get('position', '')).strip()
                                    is_on = bool(sig.get('is_online', False))
                                else:
                                    pos = str(sig).strip()
                                    is_on = False
                                pos = re.sub(r'^และ\s*', '', pos).strip()
                                if not pos:
                                    continue

                                if is_on:
                                    sig_text = f".........ไม่สามารถลงลายมือชื่อได้เนื่องจากปรากฎตัวผ่านระบบการประชุมทางจอภาพ.....{pos}"
                                else:
                                    sig_text = f"..............................................{pos}"

                                new_sig_p = copy.deepcopy(template_sig_p)
                                t_nodes = [t for t in new_sig_p.iter() if t.tag.endswith('}t')]
                                replace_in_nodes(t_nodes, {'position': sig_text})
                                body.insert(insert_idx, new_sig_p)
                                insert_idx += 1

                    # 3. Handle judge 2 removal / replacement (Bookmark id="2" or tag)
                    for p in [p for p in root.iter() if p.tag.endswith('}p')]:
                        txt = ''.join(p.itertext())
                        if 'judge_2_name' in txt or 'judge_๒_name' in txt:
                            if not j2:
                                children = list(p)
                                bm_start_idx = None
                                bm_end_idx = None
                                for c_idx, c in enumerate(children):
                                    if c.tag.endswith('}bookmarkStart') and any(k.endswith('}id') and v == '2' for k, v in c.attrib.items()):
                                        bm_start_idx = c_idx
                                    elif c.tag.endswith('}bookmarkEnd') and any(k.endswith('}id') and v == '2' for k, v in c.attrib.items()):
                                        bm_end_idx = c_idx
                                if bm_start_idx is not None and bm_end_idx is not None:
                                    for c in children[bm_start_idx + 1 : bm_end_idx]:
                                        p.remove(c)
                                else:
                                    t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                                    replace_in_nodes(t_nodes, {'judge_2_name': '', 'judge_๒_name': ''})
                            else:
                                t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                                replace_in_nodes(t_nodes, {'judge_2_name': j2, 'judge_๒_name': j2})

                        if 'บันทึก' in txt:
                            runs = [r for r in p if r.tag.endswith('}r')]
                            for r_idx, r in enumerate(runs):
                                if any(ch.tag.endswith('}tab') for ch in r):
                                    next_txt = ''.join([''.join(sub_r.itertext()) for sub_r in runs[r_idx+1:]]).strip()
                                    if next_txt.startswith('บันทึก'):
                                        p.remove(r)

                # 4. Replace simple tags across all paragraphs in document or header/footer
                for p in [p for p in root.iter() if p.tag.endswith('}p')]:
                    txt = ''.join(p.itertext())
                    if '{' in txt or '[' in txt:
                        t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                        replace_in_nodes(t_nodes, context)

                buf = etree.tostring(root, xml_declaration=True, encoding='utf-8', standalone=True)

            zout.writestr(item.filename, buf)

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    temp_out = f"{output_path}.tmp_{uuid.uuid4().hex[:6]}"
    try:
        with open(temp_out, 'wb') as f:
            f.write(zout_buf.getvalue())
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_out, output_path)
    except PermissionError:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise PermissionError(
            f"ไม่สามารถบันทึกไฟล์ได้เนื่องจากไฟล์ปลายทางกำลังถูกเปิดใช้งานอยู่:\n{output_path}\n\n"
            f"กรุณาปิดโปรแกรม Microsoft Word ที่เปิดไฟล์นี้อยู่ แล้วลองกดบันทึกใหม่อีกครั้ง"
        )
    except Exception as e:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise e

    return output_path


def generate_officer_report_docx(template_path: str, output_path: str, data: Dict[str, Any]) -> str:
    """
    Generate an Officer Report Word document (.docx) from Form 23 template
    (e.g. รายงานเจ้าหน้าที่ ตกลงกันได้.docx).
    Replaces case metadata, owner_name/owner_position, dynamic paragraphs loop,
    and optionally renders or completely removes the bottom signatories loop
    according to data['show_signatories'].
    Performs atomic file writing with lock checking.
    """
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    context: Dict[str, Any] = {}
    for k, v in data.items():
        if k in ('paragraphs', 'signatories', 'show_signatories'):
            continue
        val_clean = sanitize_xml_string(v)
        context[k] = val_clean
        k_thai = k.replace('1', '๑').replace('2', '๒')
        context[k_thai] = val_clean

    # Court name fallback and normalization to prevent duplicate 'ศาลศาล...'
    court_raw = sanitize_xml_string(data.get('court_name') or storage_service.get_default_court_name() or '').strip()
    clean_court = re.sub(r'^ศาล\s*', '', court_raw) if court_raw.startswith('ศาล') else court_raw
    context['court_name'] = clean_court
    context['court'] = clean_court
    context['ชื่อศาล'] = clean_court

    # Date aliases (template uses {{date}}, {{month}}, {{year}})
    day_val = sanitize_xml_string(data.get('date') or data.get('day') or data.get('d') or '').strip()
    context['date'] = day_val
    context['day'] = day_val
    context['d'] = day_val

    # Reporting officer info (fallback to default settings only if key not explicitly provided)
    owner_name_raw = data.get('owner_name') if 'owner_name' in data else storage_service.get_default_owner_name()
    owner_pos_raw = data.get('owner_position') if 'owner_position' in data else storage_service.get_default_owner_position()
    context['owner_name'] = sanitize_xml_string(owner_name_raw).strip()
    context['owner_position'] = sanitize_xml_string(owner_pos_raw).strip()

    paras = data.get('paragraphs', [])
    if not isinstance(paras, list):
        paras = [str(paras)] if paras else []
    paras = [sanitize_xml_string(p) for p in paras if sanitize_xml_string(p).strip()]

    show_signatories = bool(data.get('show_signatories', True))
    raw_sigs = parse_attendees_list(data.get('signatories', []))
    if show_signatories:
        formatted_sigs = [re.sub(r'^และ\s*', '', s).strip() for s in raw_sigs if s.strip()]
    else:
        formatted_sigs = []

    attendees_summary = sanitize_xml_string(data.get('attendees_summary', '')).strip()
    if not attendees_summary and raw_sigs:
        attendees_summary = format_attendees_summary(raw_sigs)
    if attendees_summary.endswith('มาศาล'):
        attendees_summary = attendees_summary[:-len('มาศาล')].strip()
    if not attendees_summary:
        attendees_summary = "โจทก์และจำเลยทั้งสอง"
    context['attendees_summary'] = attendees_summary

    zout_buf = io.BytesIO()

    with zipfile.ZipFile(template_path, 'r') as zin, zipfile.ZipFile(zout_buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            buf = zin.read(item.filename)

            if item.filename == 'word/document.xml' or re.match(r'^word/(header|footer)\d+\.xml$', item.filename):
                root = etree.fromstring(buf)
                w_ns = root.nsmap.get('w', W_NS)
                body = root.find(f'{{{w_ns}}}body')
                if body is None:
                    for child in root:
                        if child.tag.endswith('}body'):
                            body = child
                            break

                if body is not None and item.filename == 'word/document.xml':
                    # 1. Handle paragraphs loop: {{#paragraphs}} ... {{.}} ... {{/paragraphs}}
                    cur_body = list(body)
                    p_loop_start = None
                    p_loop_end = None
                    for idx, ch in enumerate(cur_body):
                        txt = ''.join(ch.itertext())
                        if '{#paragraphs}' in txt or '{{#paragraphs}}' in txt:
                            p_loop_start = idx
                        elif '{/paragraphs}' in txt or '{{/paragraphs}}' in txt:
                            p_loop_end = idx
                            break

                    if p_loop_start is not None and p_loop_end is not None and p_loop_end >= p_loop_start:
                        loop_elems = cur_body[p_loop_start : p_loop_end + 1]
                        insert_idx = list(body).index(loop_elems[0])
                        template_p = loop_elems[1] if len(loop_elems) >= 3 else None

                        for elem in loop_elems:
                            body.remove(elem)

                        if paras and template_p is not None:
                            for p_text in paras:
                                new_p = copy.deepcopy(template_p)
                                t_nodes = [t for t in new_p.iter() if t.tag.endswith('}t')]
                                replace_in_nodes(t_nodes, {'.': p_text})
                                body.insert(insert_idx, new_p)
                                insert_idx += 1

                    # 2. Handle signatories loop: {#signatories} ... {position} ... {/signatories}
                    cur_body = list(body)
                    sig_loop_start = None
                    sig_loop_end = None
                    for idx, ch in enumerate(cur_body):
                        txt = ''.join(ch.itertext())
                        if '{#signatories}' in txt or '{{#signatories}}' in txt:
                            sig_loop_start = idx
                        elif '{/signatories}' in txt or '{{/signatories}}' in txt:
                            sig_loop_end = idx
                            break

                    if sig_loop_start is not None and sig_loop_end is not None and sig_loop_end >= sig_loop_start:
                        loop_elems = cur_body[sig_loop_start : sig_loop_end + 1]
                        template_sig_p = loop_elems[1] if len(loop_elems) >= 3 else None
                        insert_idx = list(body).index(loop_elems[0])

                        # Remove blank paragraph preceding signatories loop when removing/rebuilding
                        if insert_idx > 0:
                            prev_elem = body[insert_idx - 1]
                            if prev_elem.tag.endswith('}p') and not ''.join(prev_elem.itertext()).strip():
                                body.remove(prev_elem)
                                insert_idx -= 1

                        for elem in loop_elems:
                            body.remove(elem)

                        if show_signatories and formatted_sigs and template_sig_p is not None:
                            for pos in formatted_sigs:
                                new_sig_p = copy.deepcopy(template_sig_p)
                                t_nodes = [t for t in new_sig_p.iter() if t.tag.endswith('}t')]
                                replace_in_nodes(t_nodes, {'position': pos})
                                body.insert(insert_idx, new_sig_p)
                                insert_idx += 1

                # 3. Replace simple tags across all paragraphs in document or header/footer
                for p in [p for p in root.iter() if p.tag.endswith('}p')]:
                    txt = ''.join(p.itertext())
                    if '{' in txt or '[' in txt:
                        t_nodes = [t for t in p.iter() if t.tag.endswith('}t')]
                        replace_in_nodes(t_nodes, context)

                buf = etree.tostring(root, xml_declaration=True, encoding='utf-8', standalone=True)

            zout.writestr(item.filename, buf)

    # Atomic write to target file with PermissionError handling
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    temp_out = f"{output_path}.tmp_{uuid.uuid4().hex[:6]}"
    try:
        with open(temp_out, 'wb') as f:
            f.write(zout_buf.getvalue())
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_out, output_path)
    except PermissionError:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise PermissionError(
            f"ไม่สามารถบันทึกไฟล์ได้เนื่องจากไฟล์ปลายทางกำลังถูกเปิดใช้งานอยู่:\n{output_path}\n\n"
            f"กรุณาปิดโปรแกรม Microsoft Word ที่เปิดไฟล์นี้อยู่ แล้วลองกดบันทึกใหม่อีกครั้ง"
        )
    except Exception as e:
        if os.path.exists(temp_out):
            try:
                os.remove(temp_out)
            except OSError:
                pass
        raise e

    return output_path




