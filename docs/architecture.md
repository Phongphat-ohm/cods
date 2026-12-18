# สถาปัตยกรรมระบบและการทำงานภายใน (System Architecture)

เอกสารนี้อธิบายโครงสร้างสถาปัตยกรรม การเริ่มต้นระบบ (Startup Lifecycle) การไหลของข้อมูล (Data Flow) ตัวควบคุมหน้าต่างหลัก (`CODSMainWindow`) ระบบคีย์ลัด และการจัดการ Path ในสภาพแวดล้อมต่างๆ

---

## 1. ภาพรวมสถาปัตยกรรมแบบแบ่งชั้น (Layered Architecture)

CODS ใช้สถาปัตยกรรมแบบ **Modular Layered Architecture** แยกส่วนแสดงผล (UI) ออกจากตรรกะประมวลผล (Services) และชั้นข้อมูล (SQLite / OpenXML) อย่างชัดเจน

```mermaid
flowchart TD
    Entry["main.py (Fast Bootstrapper & Single-Instance)"] --> MW["CODSMainWindow (ui/main_window.py)"]

    subgraph Presentation["Presentation Layer (ui/)"]
        MW --> Sidebar["SidebarWidget + ShortcutTipBar"]
        MW --> Pages["6 Wizard Pages (ui/pages/)"]
        MW --> Dialogs["12 Modal Dialogs (ui/dialogs/)"]
        Pages --> Sections["5 Form Sections (ui/components/form_sections/)"]
        Pages --> Comps["Core Components (ParagraphCard, Signatories, Chips)"]
        Sections --> TypedInputs["Typed Variable Inputs (ui/components/variable_inputs/)"]
        Theme["ui/theme.py (Kanit Font + Global QSS)"] -.-> MW
    end

    subgraph Services["Service Layer (services/)"]
        ExcelSvc["excel_service.py (.xlsx / .xls Parser)"]
        DocxSvc["docx_service.py (OpenXML Engine)"]
        StorageSvc["storage_service.py (SQLite WAL & Config)"]
        VarSvc["template_variable_service.py (Tag Parser & Formatter)"]
        RecovSvc["template_recovery_service.py (Template Diagnostics)"]
        IconSvc["icon_service.py (36 SVG Icons + Cache)"]
    end

    subgraph Storage["Local Storage (100% Offline)"]
        DB[("data/cods.db (SQLite WAL)")]
        TplDir["templates/*.docx"]
        DefDir["default_templates/*"]
        Fonts["fonts/Kanit-*.ttf"]
        Crash["data/crash.log"]
    end

    Pages --> ExcelSvc
    Pages --> DocxSvc
    Pages --> RecovSvc
    Comps --> VarSvc
    Comps --> IconSvc
    Dialogs --> StorageSvc
    Dialogs --> RecovSvc
    StorageSvc --> DB
    DocxSvc --> TplDir
    RecovSvc --> TplDir
    RecovSvc --> DefDir
    Theme --> Fonts
    Entry --> Crash
```

---

## 2. ลำดับการเริ่มต้นระบบ (`main.py` Startup Lifecycle)

`main.py` ถูกออกแบบให้เปิดหน้าจอโหลด (`CODSSplashScreen`) ได้ภายใน **< 150ms** ด้วยเทคนิค Lazy Import และแบ่งการโหลดงานหนักเป็น 5 ระยะผ่าน `QTimer.singleShot`

```mermaid
sequenceDiagram
    participant OS as Windows OS
    participant Main as main.py
    participant Lock as SingleApplicationManager
    participant Splash as CODSSplashScreen
    participant Init as AppInitializer
    participant Win as CODSMainWindow

    OS->>Main: เริ่มรันโปรแกรม
    Main->>OS: SetCurrentProcessExplicitAppUserModelID("coj.cods.desktop.app")
    Main->>Main: ตั้งค่า QT_LOGGING_RULES, Global Exception Hook & Qt Message Handler
    Main->>Lock: ตรวจสอบ QLocalSocket("coj.cods.single_instance")
    alt เปิดซ้อนอยู่แล้ว
        Lock-->>Main: is_running() == True
        Main->>OS: แสดง QMessageBox แจ้งเตือนแล้ว sys.exit(0)
    else ยังไม่ได้เปิด
        Lock->>Lock: QLocalServer.listen("coj.cods.single_instance")
        Main->>Splash: แสดงหน้าจอโหลดทันที (repaint + processEvents)
        Main->>Init: QTimer.singleShot(20ms, start)
        Init->>Splash: 15% กำลังเริ่มต้นระบบ CODS...
        Init->>Init: Step 1 (35%): โหลดฟอนต์ Kanit (ui.theme)
        Init->>Init: Step 2 (60%): init_db() & check_and_recover_db()
        Init->>Init: Step 3 (80%): Lazy-import CODSMainWindow
        Init->>Win: Step 4 (95%): สร้างอินสแตนซ์ CODSMainWindow()
        Init->>Splash: Step 5 (100%): เสร็จสิ้น -> finish(window)
        Init->>Win: showMaximized()
        Win->>Win: QTimer(250ms): check_first_run_tutorial()
    end
```

### กลไกความปลอดภัยและเสถียรภาพใน `main.py`
1. **Single-Instance Guard (`SingleApplicationManager`)**: ใช้ `QLocalSocket` เชื่อมต่อไปยังชื่อ `"coj.cods.single_instance"` (timeout 300ms) เพื่อป้องกันการเปิดโปรแกรมซ้อนหลายหน้าต่างจนเกิดการชนกันของไฟล์ หากไม่พบจะลบ stale socket และเปิด `QLocalServer` รอรับแทน
2. **Global Crash Handler (`setup_global_exception_handler`)**: ดักจับ Exception ที่ไม่ได้ถูกจัดการทั้งหมดผ่าน `sys.excepthook` (ยกเว้น `KeyboardInterrupt`) แล้วบันทึก Traceback พร้อมเวลา ISO ลงไฟล์ `<DATA_DIR>/crash.log` (UTF-8) และแจ้งเตือนผู้ใช้ผ่าน `QMessageBox.critical`
3. **Qt Message Filter (`setup_qt_message_handler`)**: กรองข้อความ Warning ของ DirectWrite บน Windows (`GetDesignGlyphMetrics`, `recalcAdvances`, `QWindowsFontEngineDirectWrite`, `setPointSize`) ไม่ให้รบกวน console ขณะที่ยังส่งต่อ Critical/Fatal ไปยัง `sys.stderr`
4. **High DPI Support**: ตั้งค่า `Qt.HighDpiScaleFactorRoundingPolicy.PassThrough` เพื่อให้แสดงผลคมชัดบนจอ 125%–200% scaling

---

## 3. การจัดการเส้นทางไฟล์ (Dev Mode vs PyInstaller Frozen Mode)

ฟังก์ชันใน `services/storage_service.py` จัดการ Path ให้อัตโนมัติทั้งตอนรันจากซอร์สโค้ดและตอนแพ็กเป็น `.exe`:

| ฟังก์ชัน | โหมดพัฒนา (Dev) | โหมดแพ็กเกจ (`sys.frozen`) | พฤติกรรม Fallback |
| :--- | :--- | :--- | :--- |
| `get_app_dir()` | โฟลเดอร์ Root ของโปรเจกต์ | `os.path.dirname(sys.executable)` | - |
| `get_bundle_dir()` | โฟลเดอร์ Root ของโปรเจกต์ | `sys._MEIPASS` | - |
| `resolve_data_dir()` | `<app_dir>/data` | `<app_dir>/data` (ทดสอบเขียนไฟล์ `.write_test` จริง) | หากเขียนไม่ได้ (เช่น ติดตั้งใน Program Files) จะย้ายไป `%LOCALAPPDATA%/CODS/data` |
| `get_templates_dir()` | `<app_dir>/templates` | `<app_dir>/templates` (หากไม่มี `.docx` จะคัดลอกจาก `<bundle_dir>/templates` ให้อัตโนมัติ) | `<bundle_dir>/templates` |
| `get_default_templates_dir()` | `<app_dir>/default_templates` | `<app_dir>/default_templates` → `<bundle_dir>/default_templates` | - |
| `get_fonts_dir()` | `<app_dir>/fonts` | `<app_dir>/fonts` → `<bundle_dir>/fonts` | - |
| `get_logo_path()` | `<app_dir>/logo.png` | `<app_dir>/logo.png` → `<bundle_dir>/logo.png` → `<cwd>/logo.png` | - |

---

## 4. State Machine และตัวควบคุมหลัก (`CODSMainWindow`)

ไฟล์: [ui/main_window.py](file:///d:/งาน/cods/ui/main_window.py) (มี alias `JADSMainWindow = CODSMainWindow`)

### 4.1 โครงสร้าง `QStackedWidget` (6 หน้า)
| Stack Index | Attribute | Class | Wizard Step | หน้าที่ |
| :---: | :--- | :--- | :---: | :--- |
| `0` | `page_menu` | `MenuPage` | `0` | หน้าหลักและศูนย์เข้าถึงเครื่องมือ/ตั้งค่า |
| `1` | `page_import` | `ImportPage` | `1` | นำเข้าไฟล์ตารางนัด Excel (`.xlsx`/`.xls`) |
| `2` | `page_table` | `TablePage` | `2` | ตารางแสดงรายการคดีและค้นหากรองข้อมูล |
| `3` | `page_doc_type` | `DocTypePage` | `3` | เลือกประเภทเอกสาร (รายงานปกติ / ออนไลน์ / ตามยอม) |
| `4` | `page_form` | `FormPage` | `4` (`is_online_report=False`) | ฟอร์ม 3 ส่วนสำหรับรายงานปกติและคำพิพากษาตามยอม |
| `5` | `page_online_form` | `OnlineFormPage` | `4` (`is_online_report=True`) | ฟอร์ม 3 ส่วนเฉพาะรายงานกระบวนพิจารณาออนไลน์ |

### 4.2 สถานะแอปพลิเคชันที่เก็บใน `CODSMainWindow`
- `current_step` (`0`–`4`) — ขั้นตอนปัจจุบันของ Wizard
- `excel_headers`, `excel_rows`, `excel_filename` — ข้อมูลดิบจากไฟล์ Excel ที่โหลดล่าสุด
- `mapping` — ผลลัพธ์การจับคู่คอลัมน์อัตโนมัติจาก `guess_column_mapping()`
- `selected_row_data` — แถวข้อมูลคดีที่ผู้ใช้เลือกใน Step 2
- `case_types_list` — รวม `DEFAULT_CASE_TYPES` เข้ากับประเภทคดีที่ดึงเพิ่มเติมจากไฟล์ Excel
- `current_doc_type` (`"report"` | `"compromise"`) และ `is_online_report` (`bool`)

### 4.3 การไหลของข้อมูล (End-to-End Workflow)

```mermaid
flowchart LR
    S0["Step 0: MenuPage"] --> S1["Step 1: ImportPage<br/>(.xlsx/.xls)"]
    S1 -->|"read_excel_data()<br/>guess_column_mapping()<br/>add_recent_file()"| S2["Step 2: TablePage<br/>(Filter & Select Row)"]
    S2 -->|"selected_row_data"| S3["Step 3: DocTypePage<br/>(Report / Online / Compromise)"]
    S3 -->|"doc_type='report'<br/>is_online=False"| F1["Step 4: FormPage (Report)<br/>Sec 1 -> Sec 2 -> Sec 3"]
    S3 -->|"doc_type='compromise'"| F2["Step 4: FormPage (Compromise)<br/>Sec 1 -> Sec 2 -> Sec 3"]
    S3 -->|"doc_type='report'<br/>is_online=True"| F3["Step 4: OnlineFormPage<br/>Sec 1 -> Sec 2 -> Sec 3"]
    F1 -->|"generate_report_docx()"| Out[".docx Output"]
    F2 -->|"generate_compromise_docx()"| Out
    F3 -->|"generate_online_report_docx()"| Out
```

### 4.4 เงื่อนไขป้องกันการเปลี่ยนหน้า (Navigation Guards)
- **Unsaved Content Guard**: เมื่อออกจาก Step 4 กลับไปขั้นตอนก่อนหน้า หรือเมื่อปิดโปรแกรม (`closeEvent`) จะตรวจสอบ `page_form.has_unsaved_content()` และถามยืนยันก่อนทิ้งข้อมูล
- **Prerequisite Guards**:
  - ไป Step 2 ต้องมีข้อมูล `excel_rows` แล้ว มิฉะนั้นแจ้งเตือนและส่งกลับ Step 1
  - ไป Step 3 และ 4 ต้องมีทั้งข้อมูล Excel และ `selected_row_data` มิฉะนั้นส่งกลับ Step 1 หรือ Step 2
- **Smart Focus & Tutorials**: หลังเปลี่ยนหน้า ระบบจะโฟกัสช่องค้นหาใน Step 2 หรือช่องว่างแรกใน Step 4 อัตโนมัติ และเรียก `show_step_tutorial(step_idx)` หลังผ่านไป 250ms หากผู้ใช้ยังไม่เคยผ่าน Tutorial ของหน้านั้น

---

## 5. ระบบคีย์ลัดทั้งหมด (Keyboard-First Reference)

จัดการใน `CODSMainWindow.keyPressEvent()`:

| คีย์ลัด | ขอบเขตการใช้งาน | การทำงาน |
| :--- | :--- | :--- |
| `F1` | ทุกหน้าจอ | เปิดหน้าต่างสรุปคีย์ลัดทั้งหมด (`ShortcutsGuideDialog`) |
| `F12` หรือ `Ctrl + I` | ทุกหน้าจอ | เปิดหน้าต่างเกี่ยวกับระบบ (`AboutDialog`) |
| `Ctrl + H` | ทุกหน้าจอ | กลับหน้าหลัก (Step 0) |
| `Ctrl + O` | ทุกหน้าจอ | กระโดดไป Step 1 และเปิด File Dialog เลือกไฟล์ Excel ทันที |
| `Ctrl + F` | เมื่อโหลด Excel แล้ว | กระโดดไป Step 2 และโฟกัสช่องค้นหา (`filter_input`) |
| `Ctrl + S` หรือ `F5` | Step 3 หรือ Step 4 | สั่งสร้างไฟล์ Word (`.docx`) ทันที |
| `Ctrl + T` | ทุกหน้าจอ | เปิดคลัง Template ย่อหน้าส่วนตัว (`TemplateManagerDialog`) |
| `Ctrl + B` | ทุกหน้าจอ | เปิดหน้าต่างจัดการคู่องค์คณะ (`BenchManagerDialog`) |
| `Ctrl + 1` / `2` / `3` / `4` | ทุกหน้าจอ | กระโดดไปยัง Step 1–4 โดยตรง (ผ่าน Navigation Guard) |
| `PageDown` | ทุกหน้าจอ | เดินหน้าขั้นตอนถัดไป (`0→1→2→3→4`) และใน Step 4 จะเลื่อน Section `0→1→2→สร้างไฟล์ Word` |
| `PageUp` | ทุกหน้าจอ | ถอยกลับขั้นตอนก่อนหน้า และใน Step 4 จะถอย Section `2→1→0→Step 3` |
| `←`/`↑` และ `→`/`↓` | Step 3 (`DocTypePage`) | สลับเลือกการ์ด `"report"` และ `"compromise"` |
| `Enter` | Step 3 (`DocTypePage`) | ยืนยันประเภทเอกสารที่เลือกเพื่อเข้าสู่ Step 4 |

---

## 6. ข้อสังเกตเชิงเทคนิคที่พบจากการสำรวจเชิงลึก (Technical Findings)

จากการตรวจสอบโค้ดทุกไฟล์อย่างละเอียด พบจุดที่ควรทราบและควรพิจารณาปรับปรุงในอนาคตดังนี้:

1. **Missing Import ใน `services/docx_service.py`**:
   - ในบรรทัดที่ 323, 522 และ 646 ของ [services/docx_service.py](file:///d:/งาน/cods/services/docx_service.py) มีการเรียก `storage_service.get_default_court_name()` เป็นค่าสำรองเมื่อ `data.get('court_name')` ว่างเปล่า แต่ไม่ได้ `import storage_service` ไว้ในไฟล์ ทำให้จะเกิด `NameError` หากเรียกฟังก์ชันสร้างไฟล์โดยไม่ส่ง `court_name` เข้ามา
2. **Unsaved Content Check ของ `OnlineFormPage`**:
   - `CODSMainWindow.go_to_step()` และ `closeEvent()` ตรวจสอบ `self.page_form.has_unsaved_content()` แต่ยังไม่ได้ตรวจสอบ `self.page_online_form.has_unsaved_content()` เมื่อผู้ใช้อยู่ในโหมดรายงานออนไลน์
3. **การสะกดชื่อไฟล์แม่แบบออนไลน์**:
   - ไฟล์แม่แบบต้นฉบับใน `templates/` และ `default_templates/` ใช้ชื่อว่า `รายงานกระบวนพิจารณาออนใลน์.docx` (สะกดด้วยสระใอ `ใลน์`) ซึ่งโค้ดใน `OnlineFormPage` และ `template_recovery_service.py` รองรับทั้งสองแบบ (`ออนใลน์` และ `ออนไลน์`) เพื่อความปลอดภัย
4. **การซิงค์เลขเวอร์ชันระหว่างโค้ดกับ Installer**:
   - `constants.py` กำหนด `APP_VERSION = "1.4"` (ถูกอ่านโดย `build_installer.py`) แต่ `installer_inno.iss` ฮาร์ดโค้ด `#define MyAppVersion "1.4"` และ `OutputBaseFilename=CODS_Setup_v1.4` แยกไว้ ดังนั้นเมื่ออัปเกรดเวอร์ชันต้องแก้ทั้ง 2 ไฟล์ให้ตรงกัน
