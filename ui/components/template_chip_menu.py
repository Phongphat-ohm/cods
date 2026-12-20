"""
Template Chip Preset Menu Builder
Reusable helper component for creating quick variable insertion menus
using Lucide vector icons (zero emojis) and global QMenu theme styling.
"""

from typing import Callable
from PySide6.QtWidgets import QMenu, QPushButton, QWidget
from services.icon_service import get_icon
from ui.dialogs.variable_define_dialog import VariableDefineDialog
from ui.theme import COLOR_PRIMARY

DATE_PRESETS = [
    ("แบบเต็ม (18 ตุลาคม 2569)", "วันนัด:วันที่:เต็ม"),
    ("แบบย่อ (18 ต.ค. 2569)", "วันนัด:วันที่:ย่อ"),
    ("แบบตัวเลข (18/10/2569)", "วันนัด:วันที่:ตัวเลข"),
    ("แบบทางการศาล (วันที่ 18 เดือน ตุลาคม พ.ศ. 2569)", "วันนัด:วันที่:ทางการ"),
    ("วันและเดือน (18 ตุลาคม)", "วันนัด:วันที่:วันเดือน"),
    ("มีชื่อวันในสัปดาห์ (วันอาทิตย์ที่ 18 ตุลาคม 2569)", "วันนัด:วันที่:วันในสัปดาห์"),
]

TIME_PRESETS = [
    ("เวลานัดทางการ (09.00 นาฬิกา)", "เวลานัด:เวลา"),
    ("เวลานัดแบบย่อ (09.30 น.)", "เวลานัด:เวลา:น"),
    ("เวลาเริ่มพิจารณา (ทางการ)", "เวลาเริ่มพิจารณา:เวลา"),
]

MONEY_PRESETS = [
    ("จำนวนเงิน (เช่น 50,000 บาท)", "จำนวนเงิน:ตัวเลข"),
    ("ทุนทรัพย์ (ตัวเลข/บาท)", "ทุนทรัพย์:ตัวเลข"),
    ("อัตราดอกเบี้ย (ตัวเลข)", "อัตราดอกเบี้ย:ตัวเลข"),
    ("ค่าเสียหาย (ตัวเลข/บาท)", "ค่าเสียหาย:ตัวเลข"),
]

SELECT_PRESETS = [
    ("ผลการเจรจา (ไกล่เกลี่ยสำเร็จ, เจรจาไม่สำเร็จ, เลื่อนนัด)", "ผลการเจรจา:เลือก:ไกล่เกลี่ยสำเร็จ,เจรจาไม่สำเร็จ,เลื่อนนัด"),
    ("การมาศาล (โจทก์และจำเลยมาศาล, โจทก์มาศาล จำเลยไม่มา, ทนายความมาศาล)", "การมาศาล:เลือก:โจทก์และจำเลยมาศาล,โจทก์มาศาล จำเลยไม่มา,ทนายความมาศาล"),
    ("สถานะพยาน (สืบพยานเสร็จสิ้น, สืบพยานยังไม่เสร็จ, เลื่อนสืบพยาน)", "สถานะพยาน:เลือก:สืบพยานเสร็จสิ้น,สืบพยานยังไม่เสร็จ,เลื่อนสืบพยาน"),
]

TEXT_PRESETS = [
    ("ชื่อพยาน", "ชื่อพยาน"),
    ("หมายเหตุ", "หมายเหตุ"),
    ("ข้อตกลง", "ข้อตกลง"),
    ("คำสั่งศาล", "คำสั่งศาล"),
]


def create_base_chip_menu(parent: QWidget) -> QMenu:
    """Build a popup menu inheriting global QMenu styling from theme.py."""
    return QMenu(parent)


def prompt_custom_variable_define(
    parent: QWidget,
    on_insert: Callable[[str], None],
    initial_type: str = "date",
):
    """Open VariableDefineDialog and invoke on_insert with clean tag without brackets."""
    dlg = VariableDefineDialog(initial_type=initial_type, parent=parent)
    if dlg.exec() and dlg.generated_tag:
        clean_tag = dlg.generated_tag.strip().lstrip("[").rstrip("]")
        on_insert(clean_tag)


def show_date_chip_menu(btn: QPushButton, parent: QWidget, on_insert: Callable[[str], None]):
    menu = create_base_chip_menu(parent)
    for label, tag_code in DATE_PRESETS:
        act = menu.addAction(label)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))
    menu.addSeparator()
    act_custom = menu.addAction(get_icon("settings", color=COLOR_PRIMARY, size=14), "กำหนดชื่อและรูปแบบวันที่เอง...")
    act_custom.triggered.connect(lambda: prompt_custom_variable_define(parent, on_insert, "date"))
    menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))


def show_time_chip_menu(btn: QPushButton, parent: QWidget, on_insert: Callable[[str], None]):
    menu = create_base_chip_menu(parent)
    for label, tag_code in TIME_PRESETS:
        act = menu.addAction(label)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))
    menu.addSeparator()
    act_custom = menu.addAction(get_icon("settings", color=COLOR_PRIMARY, size=14), "กำหนดชื่อตัวแปรเวลาเอง...")
    act_custom.triggered.connect(lambda: prompt_custom_variable_define(parent, on_insert, "time"))
    menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))


def show_money_chip_menu(btn: QPushButton, parent: QWidget, on_insert: Callable[[str], None]):
    menu = create_base_chip_menu(parent)
    for label, tag_code in MONEY_PRESETS:
        act = menu.addAction(label)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))
    menu.addSeparator()
    act_custom = menu.addAction(get_icon("settings", color=COLOR_PRIMARY, size=14), "กำหนดชื่อตัวเลข/จำนวนเงินเอง...")
    act_custom.triggered.connect(lambda: prompt_custom_variable_define(parent, on_insert, "number"))
    menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))


def show_select_chip_menu(btn: QPushButton, parent: QWidget, on_insert: Callable[[str], None]):
    menu = create_base_chip_menu(parent)
    for label, tag_code in SELECT_PRESETS:
        act = menu.addAction(label)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))
    menu.addSeparator()
    act_custom = menu.addAction(get_icon("settings", color=COLOR_PRIMARY, size=14), "กำหนดรายการตัวเลือกเอง...")
    act_custom.triggered.connect(lambda: prompt_custom_variable_define(parent, on_insert, "select"))
    menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))


def show_text_chip_menu(btn: QPushButton, parent: QWidget, on_insert: Callable[[str], None]):
    menu = create_base_chip_menu(parent)
    for label, tag_code in TEXT_PRESETS:
        act = menu.addAction(label)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))
    menu.addSeparator()
    act_custom = menu.addAction(get_icon("settings", color=COLOR_PRIMARY, size=14), "กำหนดชื่อข้อความทั่วไปเอง...")
    act_custom.triggered.connect(lambda: prompt_custom_variable_define(parent, on_insert, "text"))
    menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))


def show_combined_chip_menu(btn: QPushButton, parent: QWidget, on_insert: Callable[[str], None]):
    """Display cascading menu to pick or create template variable chips with Lucide icons."""
    menu = create_base_chip_menu(parent)

    menu_date = menu.addMenu(get_icon("calendar", color=COLOR_PRIMARY, size=14), "วันนัด (วันที่)")
    for lbl, tag_code in DATE_PRESETS:
        act = menu_date.addAction(lbl)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))

    menu_time = menu.addMenu(get_icon("clock", color=COLOR_PRIMARY, size=14), "เวลานัด (เวลา)")
    for lbl, tag_code in TIME_PRESETS:
        act = menu_time.addAction(lbl)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))

    menu_num = menu.addMenu(get_icon("scale", color=COLOR_PRIMARY, size=14), "จำนวนเงิน / ตัวเลข")
    for lbl, tag_code in MONEY_PRESETS:
        act = menu_num.addAction(lbl)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))

    menu_select = menu.addMenu(get_icon("clipboard-list", color=COLOR_PRIMARY, size=14), "รายการตัวเลือก")
    for lbl, tag_code in SELECT_PRESETS:
        act = menu_select.addAction(lbl)
        act.triggered.connect(lambda checked=False, tc=tag_code: on_insert(tc))

    menu.addSeparator()
    for label, var_name in TEXT_PRESETS:
        act = menu.addAction(get_icon("edit", color=COLOR_PRIMARY, size=14), label)
        act.triggered.connect(lambda checked=False, v=var_name: on_insert(v))

    menu.addSeparator()
    action_custom = menu.addAction(get_icon("settings", color=COLOR_PRIMARY, size=14), "กำหนดตัวแปรและประเภทเอง...")
    action_custom.triggered.connect(lambda: prompt_custom_variable_define(parent, on_insert, "date"))

    menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))
