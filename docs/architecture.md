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

`main.py` ถูกออกแบบให้เปิดหน้าจอโหลด (`CODSSplashScreen`) ได้ภายใน **< 150ms** ด้วยเทคนิค Lazy Import และรันขั้นตอนการเตรียมระบบจริงที่วัดผลได้ผ่าน **`StartupRunner`** ร่วมกับ **`services/startup_service.py`** (เก็บผลลัพธ์ลง `StartupReport` โดยไม่มี Fake Timer)

```mermaid
sequenceDiagram
    participant OS as Windows OS
    participant Main as main.py
    participant Lock as SingleApplicationManager
    participant Splash as CODSSplashScreen
    participant Runner as StartupRunner
    participant Svc as startup_service.py
    participant Win as CODSMainWindow

    OS->>Main: เริ่มรันโปรแกรม (อาจมีอาร์กิวเมนต์ไฟล์ .cods)
    Main->>OS: SetCurrentProcessExplicitAppUserModelID("coj.cods.desktop.app")
    Main->>Main: ตั้งค่า QT_LOGGING_RULES, Global Exception Hook & Qt Message Handler
    Main->>Lock: ตรวจสอบ QLocalSocket("coj.cods.single_instance")
    alt เปิดซ้อนอยู่แล้ว
        Lock-->>Main: is_running() == True
        Lock->>Lock: ส่งข้อความ IPC ("OPEN:<file>\n" หรือ "RAISE\n") ไปยังอินสแตนซ์เดิม
        Main->>OS: อินสแตนซ์เดิมยกหน้าต่างขึ้นหน้าสุด (และเปิด .cods ถ้ามี) แล้ว sys.exit(0)
    else ยังไม่ได้เปิด
        Lock->>Lock: QLocalServer.listen("coj.cods.single_instance")
        Main->>Splash: แสดงหน้าจอโหลดทันที (repaint + processEvents)
        Main->>Runner: QTimer.singleShot -> เริ่มรัน StartupRunner
        Runner->>Svc: Step 1: step_load_fonts_and_theme() (โหลดฟอนต์ Kanit, QSS, โลโก้, .cods assoc)
        Runner->>Svc: Step 2: step_init_database() (check_and_recover_db() -> init_db())
        Runner->>Svc: Step 3: step_preload_library_data() (โหลดข้อมูลคลัง Template, คู่เวร, บทบาท, Recent Files)
        Runner->>Svc: Step 4: step_verify_word_templates() (ตรวจสุขภาพและกู้คืนแม่แบบ Word อัตโนมัติ)
        Runner->>Svc: Step 5: step_load_document_engines() (โหลด Document Engines & Lazy-import CODSMainWindow)
        Runner->>Win: สร้างอินสแตนซ์ CODSMainWindow() และส่ง StartupReport
        Runner->>Splash: เสร็จสิ้น -> finish(window)
        Runner->>Win: showMaximized() (และเปิดไฟล์ .cods หากส่งผ่าน CLI)
        Win->>Win: QTimer(250ms): check_first_run_tutorial()
    end
```

### กลไกความปลอดภัยและเสถียรภาพใน `main.py`
1. **Single-Instance Guard & IPC (`SingleApplicationManager`)**: ใช้ `QLocalSocket` เชื่อมต่อไปยังชื่อ `"coj.cods.single_instance"` หากพบว่ามีอินสแตนซ์กำลังทำงานอยู่แล้ว จะส่งคำสั่งผ่าน IPC (`RAISE\n` เพื่อดึงหน้าต่างเดิมขึ้นมาแสดง หรือ `OPEN:<file>\n` เพื่อส่งไฟล์แพ็กเกจ `.cods` ให้หน้าต่างเดิมเปิดนำเข้าทันที) แทนการแสดง `QMessageBox` ปิดกั้น หากไม่พบจะลบ stale socket และเปิด `QLocalServer` รอรับคำสั่งแทน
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
| `4` | `page_form` | `FormPage` | `4` (`is_online_report=False`) | ฟอร์ม 4 ส่วนสำหรับรายงานปกติ, คำพิพากษาตามยอม และรายงานเจ้าหน้าที่ |
| `5` | `page_online_form` | `OnlineFormPage` | `4` (`is_online_report=True`) | ฟอร์ม 4 ส่วนเฉพาะรายงานกระบวนพิจารณาออนไลน์ |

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
- **Unsaved Content Guard**: เมื่อออกจาก Step 4 กลับไปขั้นตอนก่อนหน้า หรือเมื่อปิดโปรแกรม (`closeEvent`) จะตรวจสอบ `has_unsaved_content()` ของหน้าแบบฟอร์มที่ใช้งานอยู่ (ทั้ง `FormPage` และ `OnlineFormPage`) และถามยืนยันก่อนทิ้งข้อมูล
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
| `Ctrl + S` หรือ `F5` | Step 4 เท่านั้น (`FormPage` / `OnlineFormPage`) | สั่งสร้างไฟล์ Word (`.docx`) ทันที (หากกดจากแท็บ 1–3 จะเปิดหน้าต่างสรุปตรวจสอบก่อนสร้าง) |
| `Ctrl + T` | ทุกหน้าจอ | เปิดคลัง Template ย่อหน้าส่วนตัว (`TemplateManagerDialog`) |
| `Ctrl + B` | ทุกหน้าจอ | เปิดหน้าต่างจัดการคู่องค์คณะ (`BenchManagerDialog`) |
| `Ctrl + 1` / `2` / `3` / `4` | ทุกหน้าจอ | กระโดดไปยัง Step 1–4 โดยตรง (ผ่าน Navigation Guard) |
| `Alt + Right` / `Ctrl + Tab` | Step 4 (`FormPage` / `OnlineFormPage`) | สลับไปยังแท็บถัดไปในแบบฟอร์ม 4 ส่วน |
| `Alt + Left` / `Ctrl + Shift + Tab` | Step 4 (`FormPage` / `OnlineFormPage`) | สลับกลับไปยังแท็บก่อนหน้าในแบบฟอร์ม 4 ส่วน |
| `←`/`↑` และ `→`/`↓` | Step 3 (`DocTypePage`) | สลับเลือกการ์ดประเภทเอกสาร |
| `Enter` | Step 3 (`DocTypePage`) | ยืนยันประเภทเอกสารที่เลือกเพื่อเข้าสู่ Step 4 |

---

## 6. ข้อสังเกตเชิงเทคนิคที่พบจากการสำรวจเชิงลึก (Technical Findings)

จากการตรวจสอบโค้ดทุกไฟล์อย่างละเอียด จุดที่ควรทราบสำหรับการบำรุงรักษามีดังนี้:

1. **การสะกดชื่อไฟล์แม่แบบออนไลน์**:
   - ไฟล์แม่แบบต้นฉบับใน `templates/` และ `default_templates/` ใช้ชื่อว่า `รายงานกระบวนพิจารณาออนใลน์.docx` (สะกดด้วยสระใอ `ใลน์`) ซึ่งโค้ดใน `OnlineFormPage` และ `template_recovery_service.py` รองรับทั้งสองแบบ (`ออนใลน์` และ `ออนไลน์`) เพื่อความปลอดภัย
2. **การซิงค์เลขเวอร์ชันระหว่างโค้ดกับ Installer**:
   - `constants.py` กำหนด `APP_VERSION` (ถูกอ่านโดย `build_installer.py`) แต่ `installer_inno.iss` ฮาร์ดโค้ด `#define MyAppVersion` และ `OutputBaseFilename` แยกไว้ ดังนั้นเมื่ออัปเกรดเวอร์ชันต้องแก้ทั้ง 2 ไฟล์ให้ตรงกัน
