"""
Reusable Document Summary Card Builders
Shared by DocumentSummaryDialog (modal) and InlineDocumentSummaryWidget (inline Step 4 tab).
Styled exclusively via objectName + dynamic [status="..."] properties and Global QSS in ui/theme.py.
"""

from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services.icon_service import get_icon, get_pixmap
from ui.theme import COLOR_DANGER, COLOR_PRIMARY, COLOR_SUCCESS, COLOR_WARNING

SummaryErrorItem = Union[str, Tuple[str, int]]


def _extract_error_messages(errors: Sequence[SummaryErrorItem]) -> List[str]:
    """Normalize errors from either List[str] or List[Tuple[str, int]] into plain messages."""
    messages: List[str] = []
    for err in errors:
        if isinstance(err, tuple) and err:
            messages.append(str(err[0]))
        else:
            messages.append(str(err))
    return messages


def update_summary_status_banner(
    banner: QFrame,
    errors: Sequence[SummaryErrorItem],
    warnings: Sequence[str],
    *,
    warning_title: Optional[str] = None,
    success_title: str = "ข้อมูลครบถ้วน พร้อมสร้างเอกสาร Word",
    success_desc: str = 'ท่านสามารถกดปุ่ม "ยืนยันและสร้างไฟล์ Word (.docx)" เพื่อเลือกตำแหน่งบันทึกไฟล์',
    icon_size: int = 22,
) -> QFrame:
    """Update an existing status banner built by build_summary_status_banner()."""
    err_messages = _extract_error_messages(errors)
    ic: Optional[QLabel] = getattr(banner, "_icon_label", None)
    lbl_t: Optional[QLabel] = getattr(banner, "_title_label", None)
    lbl_d: Optional[QLabel] = getattr(banner, "_desc_label", None)

    if err_messages:
        banner.setObjectName("statusBannerDanger")
        if ic is not None:
            ic.setPixmap(get_pixmap("alert-triangle", color=COLOR_DANGER, size=icon_size))
        if lbl_t is not None:
            lbl_t.setText(f"พบข้อมูลจำเป็นที่ยังไม่ได้กรอก {len(err_messages)} รายการ")
        if lbl_d is not None:
            lbl_d.setText(" • ".join(err_messages))
    elif warnings:
        banner.setObjectName("statusBannerWarning")
        if ic is not None:
            ic.setPixmap(get_pixmap("alert-triangle", color=COLOR_WARNING, size=icon_size))
        if lbl_t is not None:
            lbl_t.setText(
                warning_title
                if warning_title is not None
                else f"ตรวจสอบพบคำเตือน {len(warnings)} รายการ (สามารถสร้างเอกสารได้)"
            )
        if lbl_d is not None:
            lbl_d.setText("\n".join(f"• {w}" for w in warnings))
    else:
        banner.setObjectName("statusBannerSuccess")
        if ic is not None:
            ic.setPixmap(get_pixmap("check-circle", color=COLOR_SUCCESS, size=icon_size))
        if lbl_t is not None:
            lbl_t.setText(success_title)
        if lbl_d is not None:
            lbl_d.setText(success_desc)

    banner.style().unpolish(banner)
    banner.style().polish(banner)
    return banner


def build_summary_status_banner(
    errors: Sequence[SummaryErrorItem],
    warnings: Sequence[str],
    parent: Optional[QWidget] = None,
    *,
    warning_title: Optional[str] = None,
    success_title: str = "ข้อมูลครบถ้วน พร้อมสร้างเอกสาร Word",
    success_desc: str = 'ท่านสามารถกดปุ่ม "ยืนยันและสร้างไฟล์ Word (.docx)" เพื่อเลือกตำแหน่งบันทึกไฟล์',
    icon_size: int = 22,
) -> QFrame:
    """Build a readiness status banner frame styled via Global QSS (#statusBanner*)."""
    banner = QFrame(parent)
    lay = QHBoxLayout(banner)
    lay.setContentsMargins(14, 12, 14, 12)
    lay.setSpacing(12)

    ic = QLabel()
    ic.setFixedSize(icon_size + 2, icon_size + 2)
    ic.setAlignment(Qt.AlignmentFlag.AlignCenter)

    v_txt = QVBoxLayout()
    v_txt.setSpacing(2)

    lbl_t = QLabel()
    lbl_t.setObjectName("summaryBannerTitle")
    lbl_d = QLabel()
    lbl_d.setObjectName("summaryBannerDesc")
    lbl_d.setWordWrap(True)

    v_txt.addWidget(lbl_t)
    v_txt.addWidget(lbl_d)
    lay.addWidget(ic, 0, Qt.AlignmentFlag.AlignTop)
    lay.addLayout(v_txt, 1)

    banner._icon_label = ic
    banner._title_label = lbl_t
    banner._desc_label = lbl_d

    return update_summary_status_banner(
        banner,
        errors,
        warnings,
        warning_title=warning_title,
        success_title=success_title,
        success_desc=success_desc,
        icon_size=icon_size,
    )


def build_summary_section_card(
    section: Dict[str, Any],
    parent: Optional[QWidget] = None,
    *,
    on_edit: Optional[Callable[[int], None]] = None,
    edit_button_text: str = "แก้ไข",
    card_object_name: str = "innerGroupFrame",
    margins: Tuple[int, int, int, int] = (16, 12, 16, 12),
    spacing: int = 8,
    grid_vertical_spacing: int = 6,
) -> QFrame:
    """Build a summary section card with title, optional edit button, and status-styled row grid."""
    card = QFrame(parent)
    card.setObjectName(card_object_name)
    c_lay = QVBoxLayout(card)
    c_lay.setContentsMargins(*margins)
    c_lay.setSpacing(spacing)

    head = QHBoxLayout()
    lbl_title = QLabel(str(section.get("title", "")))
    lbl_title.setObjectName("cardSubTitle")
    head.addWidget(lbl_title)
    head.addStretch()

    if on_edit is not None:
        sec_idx = int(section.get("section_idx", 0))
        btn_edit = QPushButton(edit_button_text)
        btn_edit.setObjectName("secondaryButtonSmall")
        btn_edit.setIcon(get_icon("edit", color=COLOR_PRIMARY, size=13))
        btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_edit.clicked.connect(lambda _checked=False, idx=sec_idx: on_edit(idx))
        head.addWidget(btn_edit)
    c_lay.addLayout(head)

    grid = QGridLayout()
    grid.setHorizontalSpacing(14)
    grid.setVerticalSpacing(grid_vertical_spacing)
    grid.setColumnStretch(0, 0)
    grid.setColumnStretch(1, 1)

    for r_idx, (label, value, status) in enumerate(section.get("rows", [])):
        lbl_k = QLabel(f"{label}:")
        lbl_k.setObjectName("fieldLabel")
        lbl_k.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(lbl_k, r_idx, 0)

        lbl_v = QLabel(str(value))
        lbl_v.setObjectName("summaryRowValue")
        lbl_v.setProperty("status", status or "ok")
        lbl_v.setWordWrap(True)
        lbl_v.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(lbl_v, r_idx, 1)

    c_lay.addLayout(grid)
    return card


def build_summary_preview_card(
    payload: Dict[str, Any],
    parent: Optional[QWidget] = None,
) -> Optional[QFrame]:
    """Build a concise paragraph preview callout card if payload has active paragraphs or early compromise text."""
    all_paras = list(payload.get("paragraphs") or []) + list(payload.get("after_compromise_paragraphs") or [])
    early_cfg = payload.get("early_compromise")
    if not (all_paras or (isinstance(early_cfg, dict) and early_cfg.get("enabled"))):
        return None

    prev_box = QFrame(parent)
    prev_box.setObjectName("previewCalloutBox")
    p_lay = QVBoxLayout(prev_box)
    p_lay.setContentsMargins(14, 10, 14, 10)
    p_lay.setSpacing(6)

    lbl_prev_h = QLabel("ตัวอย่างข้อความที่จะเพิ่มในเอกสาร Word")
    lbl_prev_h.setObjectName("cardSubTitle")
    p_lay.addWidget(lbl_prev_h)

    if isinstance(early_cfg, dict) and early_cfg.get("enabled"):
        op_txt = str(early_cfg.get("opening_text", "")).strip()
        cl_txt = str(early_cfg.get("closing_text", "")).strip()
        if op_txt:
            lbl_op = QLabel(f"• ย่อหน้าแรก (ทำยอมก่อนวันนัด): {op_txt}")
            lbl_op.setObjectName("summaryPreviewItem")
            lbl_op.setWordWrap(True)
            p_lay.addWidget(lbl_op)
        if cl_txt:
            lbl_cl = QLabel(f"• ย่อหน้าสุดท้าย: {cl_txt}")
            lbl_cl.setObjectName("summaryPreviewItem")
            lbl_cl.setWordWrap(True)
            p_lay.addWidget(lbl_cl)

    for idx, txt in enumerate(all_paras, start=1):
        snippet = str(txt).strip()
        if snippet:
            lbl_p = QLabel(f"• ย่อหน้าที่ {idx}: {snippet}")
            lbl_p.setObjectName("summaryPreviewItem")
            lbl_p.setWordWrap(True)
            p_lay.addWidget(lbl_p)

    return prev_box
