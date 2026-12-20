# เอกสารประกอบโปรเจกต์ CODS (Court Official Document System)

> **CODS v2.0 Test version** — ระบบจัดทำรายงานกระบวนพิจารณาและคำพิพากษาตามยอม แบบ **100% Offline (Air-Gapped)** พัฒนาด้วย Python และ PySide6 (Qt6) สำหรับศาลยุติธรรม (Court of Justice)

---

## สารบัญเอกสาร (Documentation Index)

เอกสารในโฟลเดอร์ `docs/` ถูกจัดหมวดหมู่ตามชั้นสถาปัตยกรรมเพื่อให้ง่ายต่อการศึกษา พัฒนา และดูแลรักษา:

| เอกสาร | หัวข้อและรายละเอียดภายใน |
| :--- | :--- |
| [architecture.md](architecture.md) | สถาปัตยกรรมระบบ, ลำดับการบูต (`main.py`), `SingleApplicationManager`, Crash Handler, State Machine ของ `CODSMainWindow`, Signal Wiring, ระบบคีย์ลัด, Path Resolution (Dev vs Frozen) และข้อสังเกตเชิงเทคนิค |
| [database-and-storage.md](database-and-storage.md) | โครงสร้างฐานข้อมูล SQLite (`cods.db`) ทั้ง 6 ตารางและ 5 Indexes, โหมด WAL & Auto-Recovery, ระบบ Migration จาก JSON/`jads.db`, อัลกอริทึมจับคู่ชื่อผู้พิพากษา และ API ของ `storage_service` |
| [services-and-templates.md](services-and-templates.md) | บริการประมวลผล Excel (`.xlsx`/`.xls`), OpenXML Word Engine (`docx_service`), ตัวแปรแม่แบบแบบระบุชนิดข้อมูล (`template_variable_service`), ระบบตรวจสอบและกู้คืนแม่แบบ (`template_recovery_service`) และคลังไอคอน SVG (`icon_service`) |
| [ui-and-design-system.md](ui-and-design-system.md) | ระบบสี Imperial Amethyst & Judicial Purple, ฟอนต์ Kanit, QSS Theme, รายละเอียดหน้าจอทั้ง 6 หน้า (`ui/pages/`), คอมโพเนนต์หลัก, Form Sections, Typed Variable Inputs และ Modal Dialogs ทั้ง 12 ตัว |
| [build-deployment-and-testing.md](build-deployment-and-testing.md) | การติดตั้งสำหรับนักพัฒนา, ขั้นตอนการ Build (`PyInstaller` + `Inno Setup`), ระบบ Auto-Update/Repair/Uninstall ที่รักษาข้อมูลผู้ใช้ และรายละเอียดชุดทดสอบทั้ง 36 Test Cases ใน `tests/` |

---

## ข้อมูลทั่วไปของโปรเจกต์ (Project Metadata)

| รายการ | รายละเอียด |
| :--- | :--- |
| **ชื่อระบบ** | CODS (`CODS - Court Official Document System`) |
| **ชื่อภาษาไทย** | ระบบจัดทำรายงานกระบวนพิจารณาและคำพิพากษาตามยอม |
| **เวอร์ชันปัจจุบัน** | `1.4` (วันที่เผยแพร่: 18 ตุลาคม 2569) |
| **หน่วยงาน** | ศาลยุติธรรม (Court of Justice) |
| **มาตรฐานความปลอดภัย** | 100% Offline & Air-Gapped Certified (ไม่มีการเชื่อมต่ออินเทอร์เน็ตหรือ Web View) |
| **เทคโนโลยีหลัก** | Python 3.x, PySide6 (Qt6), SQLite 3 (WAL Mode), `lxml`, `openpyxl`, `xlrd`, `python-docx` |
| **แพลตฟอร์มเป้าหมาย** | Windows 10 / 11 (64-bit, Non-Admin Inno Setup Installer) |
| **ชนิดเอกสารที่รองรับ** | 1. รายงานกระบวนพิจารณา (ปกติ)<br>2. รายงานกระบวนพิจารณา (ระบบออนไลน์ / จอภาพ)<br>3. คำพิพากษาตามยอม (แบบพิมพ์ ๓๐) |

---

## โครงสร้างโฟลเดอร์และไฟล์ทั้งหมด (Project Structure)

```text
cods/
├── main.py                                 # Entry Point: Bootstrapper, Single-Instance, Crash Handler, Async Init
├── constants.py                            # ค่าคงที่ส่วนกลาง: Metadata, Changelog, ประเภทคดี, ลำดับบทบาท, แพลตฟอร์มออนไลน์
├── requirements.txt                        # ไลบรารี Python ที่จำเป็น (5 แพ็กเกจหลัก)
├── run.bat                                 # สคริปต์รันโปรแกรมในโหมดพัฒนา (Developer Mode)
├── build_inno.bat                          # สคริปต์สั่ง Build Installer แบบ 1-คลิก
├── build_installer.py                      # สคริปต์ Python อัตโนมัติสำหรับ PyInstaller + Sync Assets + Inno Setup
├── cods.spec                               # ไฟล์ตั้งค่า PyInstaller (One-Dir Mode, Hidden Imports, Excludes)
├── installer_inno.iss                      # สคริปต์ Inno Setup 6 (Non-Admin, Maintenance Mode, Data Preservation)
├── logo.png / logo.ico                     # ไอคอนและโลโก้แอปพลิเคชัน
├── README.md / ARCHITECTURE.md / DESIGN.md # เอกสารภาพรวมและแนวทางการออกแบบเดิมที่ Root
│
├── services/                               # Service Layer (ตรรกะประมวลผลและข้อมูล)
│   ├── storage_service.py                  # SQLite (WAL), Migrations, Templates, Bench Pairs, Roles, Config, Recent Files
│   ├── excel_service.py                    # อ่านไฟล์ .xlsx/.xls, เดาคอลัมน์อัตโนมัติ 4 รอบ, แปลงวันที่ พ.ศ.
│   ├── docx_service.py                     # OpenXML Engine (zipfile + lxml) สร้างไฟล์ Word 3 ประเภทแบบ Run-Split-Safe
│   ├── template_variable_service.py        # Parser/Formatter ตัวแปรแบบมีชนิดข้อมูล (date, time, number, select, text)
│   ├── template_recovery_service.py        # ตรวจสอบโครงสร้างแม่แบบ Word + สำรองและกู้คืนจาก default_templates/
│   └── icon_service.py                     # คลังไอคอน Vector SVG 36 แบบ พร้อมระบบ Tint สีและ Memory Cache
│
├── ui/                                     # Presentation Layer (PySide6)
│   ├── main_window.py                      # CODSMainWindow: Controller หลัก, QStackedWidget 6 หน้า, คีย์ลัด, Tutorial
│   ├── theme.py                            # โหลดฟอนต์ Kanit (Regular-First) และ Global QSS (~990 บรรทัด)
│   ├── pages/                              # หน้าจอขั้นตอนการทำงาน (Wizard Pages)
│   │   ├── menu_page.py                    # Step 0: หน้าหลักและศูนย์ตั้งค่าระบบ
│   │   ├── import_page.py                  # Step 1: นำเข้าไฟล์ Excel (Drag & Drop / Browse)
│   │   ├── table_page.py                   # Step 2: ตารางเลือกคดีและค้นหาแบบ Real-time
│   │   ├── doc_type_page.py                # Step 3: เลือกประเภทเอกสาร (ปกติ / ออนไลน์ / ตามยอม)
│   │   ├── form_page.py                    # Step 4: ฟอร์ม 3 ส่วน (รายงานปกติ & คำพิพากษาตามยอม)
│   │   └── online_form_page.py             # Step 4: ฟอร์ม 3 ส่วน (รายงานกระบวนพิจารณาออนไลน์)
│   ├── components/                         # คอมโพเนนต์ UI แบบนำกลับมาใช้ซ้ำ (Lazy Loaded via PEP 562)
│   │   ├── sidebar.py                      # แถบเมนูซ้าย, ป้ายชื่อศาลเริ่มต้น, สถานะ Air-Gapped
│   │   ├── shortcut_bar.py                 # แถบแสดงปุ่มคีย์ลัดด้านล่าง
│   │   ├── splash_screen.py                # หน้าจอโหลดเริ่มต้นแบบโปร่งแสง
│   │   ├── tutorial_overlay.py             # ระบบสอนการใช้งานแบบ Spotlight Overlay
│   │   ├── autocomplete_input.py           # ช่องกรอกคำแนะนำอัตโนมัติ (เปิดทันทีเมื่อโฟกัส)
│   │   ├── draggable_list.py               # รายการลากสลับลำดับ (Drag & Drop)
│   │   ├── judicial_card.py                # การ์ดขอบโค้งพร้อมแถบสีด้านซ้าย (QPainter)
│   │   ├── paragraph_card.py               # การ์ดย่อหน้าพร้อม Chip Highlighting และแผงกรอกตัวแปรในตัว
│   │   ├── signatories_manager.py          # จัดการรายชื่อผู้มาศาล (ปกติ) + จัดเรียงตามธรรมเนียมศาล
│   │   ├── online_signatories_manager.py   # จัดการรายชื่อผู้มาศาล (ออนไลน์) + เลือกแพลตฟอร์มและสถานะจอภาพ
│   │   ├── template_chip_highlighter.py    # QSyntaxHighlighter ซ่อน :type:format + KeyFilter อัจฉริยะ
│   │   ├── template_chip_menu.py           # เมนูแทรกตัวแปรสำเร็จรูปและกำหนดเอง
│   │   ├── variable_chip_widget.py         # แถวกรอกค่าตัวแปรแบบแยกตามชนิดข้อมูลใน ParagraphCard
│   │   ├── typed_variable_input.py         # Facade เพื่อความเข้ากันได้ย้อนหลังของ variable_inputs
│   │   ├── form_sections/                  # ส่วนประกอบย่อยของหน้าฟอร์ม (v1.4 Modular Refactor)
│   │   │   ├── case_info_section.py        # ข้อมูลคดี, ศาล, ประเภทคดี, วันเวลานัด, คู่ความ
│   │   │   ├── bench_pairing_section.py    # องค์คณะผู้พิพากษาและระบบจับคู่อัตโนมัติ
│   │   │   ├── compromise_details_section.py # รายละเอียดคำพิพากษาตามยอมและคำนวณคืนค่าขึ้นศาล
│   │   │   ├── paragraphs_section.py       # จัดการรายการ ParagraphCard ทั้งหมด
│   │   │   └── dynamic_variables_panel.py  # แผงรวบรวมและซิงค์ตัวแปรแบบไดนามิก
│   │   └── variable_inputs/                # ตัวรับข้อมูลตามชนิดตัวแปร (Factory Pattern)
│   │       ├── factory.py                  # create_typed_variable_input()
│   │       ├── date_picker.py              # ปฏิทิน พ.ศ. พร้อมตัวเลือกรูปแบบ 9 สไตล์ และปุ่มลัด (+7/+14/+30 วัน)
│   │       ├── time_input.py               # ตัวเลือกเวลานัดพิจารณาของศาล
│   │       ├── number_input.py             # ตัวเลข/จำนวนเงิน ใส่คอมม่าอัตโนมัติ + ปุ่มเติม "บาท"
│   │       └── select_input.py             # Dropdown ตัวเลือกพร้อม Autocomplete
│   └── dialogs/                            # หน้าต่างโมดอลทั้ง 12 ตัว
│       ├── about_dialog.py                 # เกี่ยวกับระบบ, Changelog, ข้อมูลเทคนิค และปุ่มเปิดโฟลเดอร์ DB/Templates
│       ├── bench_manager_dialog.py         # จัดการคู่องค์คณะผู้พิพากษา (CRUD)
│       ├── court_settings_dialog.py        # ตั้งค่าชื่อศาลเริ่มต้นและแพลตฟอร์มออนไลน์เริ่มต้น
│       ├── doc_type_select_dialog.py       # โมดอลเลือกประเภทเอกสาร (Legacy/Standalone)
│       ├── save_template_modal.py          # บันทึกย่อหน้าเป็น Template ส่วนตัว
│       ├── shortcuts_guide_dialog.py       # คู่มือคีย์ลัดทั้งหมด (F1)
│       ├── signatory_role_manager_dialog.py # จัดการปุ่มลัดบทบาทผู้มาศาล
│       ├── template_manager_dialog.py      # IDE จัดการคลัง Template ย่อหน้าส่วนตัว
│       ├── template_recovery_dialog.py     # ตรวจสอบสุขภาพและกู้คืนแม่แบบ Word (.docx)
│       ├── template_select_dialog.py       # เลือก Template ย่อหน้ามาแทรก
│       ├── variable_define_dialog.py       # สร้างแท็กตัวแปรแบบระบุชนิดข้อมูล
│       └── welcome_wizard_dialog.py        # ตัวช่วยตั้งค่าเริ่มต้นเมื่อเปิดใช้งานครั้งแรก
│
├── tests/                                  # ชุดทดสอบอัตโนมัติ (unittest + PySide6, 36 tests)
│   ├── test_excel_loading.py               # ทดสอบการโหลด Excel และการเติมผู้พิพากษาองค์คณะ
│   ├── test_form_sections.py               # ทดสอบ Form Sections ทั้ง 5 ส่วน
│   ├── test_template_resolution.py         # ทดสอบการเลือกไฟล์แม่แบบและการจัดวาง Section 2/3
│   └── test_template_variables.py          # ทดสอบระบบตัวแปร, รูปแบบวันที่ พ.ศ., คอมม่า และ KeyFilter
│
├── templates/                              # แม่แบบ Word ที่ใช้งานจริง (ผู้ใช้แก้ไขได้)
├── default_templates/                      # แม่แบบมาตรฐานจากโรงงาน (ใช้สำหรับกู้คืน)
├── data/                                   # ฐานข้อมูล SQLite (cods.db), crash.log และไฟล์ JSON เดิม (.migrated)
├── fonts/                                  # ชุดฟอนต์ Kanit TTF ครบทุกน้ำหนัก (18 ไฟล์)
└── [Legacy Root Shims]                     # dialogs.py, docx_service.py, excel_service.py,
                                            # icon_service.py, storage_service.py, ui_components.py
```

### ไฟล์ Legacy Root Shims (Backward Compatibility)
เพื่อป้องกันไม่ให้สคริปต์หรือการ import แบบเดิมเสียหาย โปรเจกต์ยังคงไฟล์ตัวกลางไว้ที่ Root จำนวน 6 ไฟล์ ซึ่งทำหน้าที่ re-export จากแพ็กเกจใหม่ใน `services/` และ `ui/`:
- `dialogs.py` → `ui.dialogs.*`
- `docx_service.py` → `services.docx_service`
- `excel_service.py` → `services.excel_service`
- `icon_service.py` → `services.icon_service`
- `storage_service.py` → `services.storage_service`
- `ui_components.py` → `ui.components.*`

---

## ประวัติการพัฒนาเวอร์ชัน (Changelog Summary)

อ้างอิงจาก `constants.APP_CHANGELOG`:
- **v2.0 Test version (20 ธันวาคม 2569)**: เพิ่มรายงานเจ้าหน้าที่ (Form 23), วิซาร์ด 4 ส่วนพร้อม Inline Summary (ไม่เด้ง Modal ซ้ำ), แพ็กเกจแชร์แม่แบบ `.cods`, System Report Presets 3 ชุด, Startup Pipeline (`StartupRunner`), ปรับ Scrollbar ผ่าน WCAG 2.1 AA และยุบรวมคลาสฐาน/Services พร้อมชุดทดสอบ 9 ไฟล์
- **v1.4 (18 ตุลาคม 2569)**: ปรับสถาปัตยกรรมหน้าฟอร์มเป็นแบบ Modular Form Sections (`ui/components/form_sections/`), รองรับตัวแปรแบบระบุชนิดข้อมูลเต็มรูปแบบ (Typed Variables + Thai Date Picker 9 สไตล์), และเพิ่มระบบตรวจสอบ/กู้คืนแม่แบบ Word (`TemplateRecoveryDialog`)
- **v1.3.1 / v1.3**: เพิ่มระบบรายงานกระบวนพิจารณาออนไลน์ (`OnlineFormPage` + `OnlineSignatoriesManagerWidget`) และการตั้งค่าแพลตฟอร์มประชุมจอภาพเริ่มต้น
- **v1.2.1 / v1.2.0**: เพิ่มการรองรับคำพิพากษาตามยอม (แบบพิมพ์ ๓๐), ระบบสอนการใช้งานแบบ Spotlight (`TutorialOverlay`), และ Welcome Wizard
- **v1.1.0**: ย้ายการจัดเก็บข้อมูลจาก JSON เป็น SQLite (WAL Mode), เพิ่ม Inno Setup Non-Admin Installer พร้อมโหมด Auto-Update/Repair
- **v1.0.0**: เปิดตัว CODS Offline รุ่นแรกด้วย PySide6 พร้อมระบบนำเข้า Excel, คลัง Template ย่อหน้า, จับคู่องค์คณะ และจัดลำดับผู้มาศาล
