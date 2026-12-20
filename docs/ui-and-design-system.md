# ระบบ UI, หน้าจอ, คอมโพเนนต์ และ Design System

เอกสารนี้ครอบคลุมแนวทางการออกแบบ (Design System), โครงสร้าง QSS, รายละเอียดหน้าจอทั้ง 6 หน้า, คอมโพเนนต์ย่อยทั้งหมด และหน้าต่างโมดอลทั้งหมดใน `ui/dialogs/`

---

## 1. Design System & Theme (`ui/theme.py`, `DESIGN.md`)

CODS ใช้ชุดการออกแบบ **Imperial Amethyst & Judicial Purple** ตามมาตรฐานความอ่านง่าย WCAG 2.1 AA/AAA

### 1.1 ชุดสีหลัก (Color Palette Tokens)

| กลุ่มสี | Token | ค่าสี (Hex) | การใช้งาน / Contrast |
| :--- | :--- | :--- | :--- |
| **Primary Brand** | `COLOR_PRIMARY` | `#4c1d95` | ปุ่มหลัก, แท็บที่เลือก, หัวข้อ, ไอคอนเริ่มต้น (12.2:1 AAA บนพื้นขาว) |
| | `COLOR_PRIMARY_HOVER` | `#5b21b6` | สถานะ Hover ของปุ่มหลัก |
| | `COLOR_PRIMARY_PRESSED` | `#3b0764` | สถานะกดค้าง |
| | `COLOR_SURFACE_TINT` | `#f5f3ff` | พื้นหลังแท็บ/รายการที่เลือก, Drop Zone (11.5:1 AAA กับ Primary) |
| | `COLOR_FOCUS_RING` | `#2563eb` | ขอบ Keyboard Focus Ring สี Royal Blue หนา 2px บนพื้นสว่าง (5.1:1 WCAG 2.1 AA) |
| | `COLOR_FOCUS_ON_DARK` | `#93c5fd` | ขอบ Keyboard Focus Ring สี Sky Blue หนา 2px บนปุ่มเข้ม `#4c1d95` (9.4:1) |
| **Neutral Slate** | `COLOR_TEXT_MAIN` | `#0f172a` | ข้อความหลัก (16.1:1 AAA) |
| | `COLOR_TEXT_MUTED` | `#334155` | ข้อความรอง/คำอธิบาย (9.6:1 AAA) |
| | `COLOR_TEXT_DISABLED` | `#94a3b8` | ข้อความปิดใช้งาน |
| | `COLOR_BORDER_STANDARD` | `#cbd5e1` | เส้นขอบมาตรฐาน |
| | `COLOR_SCROLLBAR_HANDLE` | `#64748b` | ตัวจับ Scrollbar (กว้าง 12px, radius 6px, contrast 3.8:1 บน `#f1f5f9`, hover `#334155`) |
| | `COLOR_SLATE_MUTED` | `#f8fafc` | พื้นหลัง Sidebar, แถวสลับตาราง |
| **Semantic** | Success | `#15803d` / `#f0fdf4` (`#bbf7d0`) | แจ้งเตือนสำเร็จ, สถานะ Air-Gapped (`COLOR_SUCCESS_BG`) |
| | Danger | `#b91c1c` / `#fef2f2` (`#fecaca`) | ข้อผิดพลาด, ปุ่มลบ (`COLOR_DANGER_BG`, `COLOR_DANGER_BORDER`) |
| | Warning | `#b45309` / `#fffbeb` (`#fde68a`) | คำเตือนแม่แบบ, ช่องข้อมูลที่ควรตรวจ (`COLOR_WARNING`, `COLOR_WARNING_BG`) |
| | Info | `#0369a1` / `#f0f9ff` (`#bae6fd`) | แถบคำแนะนำ, แท็กออนไลน์ (`COLOR_INFO_BG`) |

### 1.2 ฟอนต์และสเกลการแสดงผล
- **ฟอนต์หลัก**: โหลดฟอนต์ **Kanit** เฉพาะ **5 น้ำหนักหลัก** (`Kanit-Regular.ttf`, `Kanit-Medium.ttf`, `Kanit-SemiBold.ttf`, `Kanit-Bold.ttf`, `Kanit-Italic.ttf`) แบบ **Regular-First Priority** เพื่อเปิดโปรแกรมเร็วขึ้นและป้องกันไม่ให้ Qt ผูกน้ำหนักเริ่มต้นไปที่ Black (900)
- **Fallback Chain**: `["Kanit", "Sarabun", "Segoe UI", "Tahoma"]`
- **Typography Scale**: `QWidget` base `14px`, `#primaryButton` `14.5px`, `#primaryButtonLarge` `15.5px`, `#primaryButtonSmall` `13.5px`
- **Corner Radius Scale**: `4px` (badges/tags), `6px` (buttons/inputs/sidebar/scrollbars), `8px` (cards/frames), `12px` (upload zone/doc-type cards)
- **Global QSS**: รวมศูนย์ใน `get_application_stylesheet()` ครอบคลุม Sidebar, Cards, Form Containers, Inputs, Tables, Button Hierarchy, Scrollbars (`12px` width/height, `6px` radius), Checkboxes (ใช้ `assets/icons/check-white.svg` แบบ Offline), Autocomplete Popup, Shortcut Bar, MessageBox และ High-Contrast `QCalendarWidget`

---

## 2. หน้าจอขั้นตอนการทำงานทั้ง 6 หน้า (`ui/pages/`)

| หน้าจอ | ไฟล์ / คลาส | Step | รายละเอียดและจุดเด่น |
| :--- | :--- | :---: | :--- |
| **หน้าหลัก** | `menu_page.py` (`MenuPage`) | 0 | การ์ดหลักเข้าสู่ระบบสร้างเอกสาร + ตาราง 2 คอลัมน์เข้าถึง 5 ศูนย์ตั้งค่า (คลัง Template, คู่องค์คณะ, บทบาทผู้มาศาล, ตั้งค่าศาลเริ่มต้นแบบแสดงค่าจริง Real-time, เกี่ยวกับระบบ) |
| **นำเข้า Excel** | `import_page.py` (`ImportPage`) | 1 | พื้นที่ลากวางไฟล์ `DragDropUploadFrame` (`.xlsx`/`.xls`) พร้อมเอฟเฟกต์ไฮไลต์ `[dragOver="true"]`, ปุ่ม Browse (`Ctrl+O`) และรายการ **Recent Files** (ไฟล์ Excel ที่เปิดล่าสุดพร้อมปุ่มเปิดซ้ำ/ลบออกจากประวัติ) |
| **ตารางเลือกคดี** | `table_page.py` (`TablePage`) | 2 | แสดงรายการคดีทั้งหมดจาก Excel, ค้นหาทุกคอลัมน์แบบ Real-time (`Ctrl+F`), เก็บ original row index ใน `UserRole`, มี Empty State Overlay พร้อมปุ่มล้างคำค้นหา และดับเบิลคลิกเพื่อไปต่อ |
| **เลือกประเภทเอกสาร** | `doc_type_page.py` (`DocTypePage`) | 3 | แบนเนอร์สรุปคดีที่เลือก + การ์ดเลือกเอกสาร (`รายงานกระบวนพิจารณา` พร้อม Checkbox `ออนไลน์ (ผ่านจอภาพ)`, `คำพิพากษาตามยอม` และ `รายงานเจ้าหน้าที่`) รองรับการเลือกด้วยลูกศรและ `Enter` (แทนที่ `DocTypeSelectDialog` ที่ยกเลิกแล้ว) |
| **ฟอร์มมาตรฐาน / ตามยอม / รายงานเจ้าหน้าที่** | `form_page.py` (`FormPage` สืบทอดจาก `BaseFormPage`) | 4 | **วิซาร์ด 4 ส่วน (4-Section Wizard)** พร้อมแท็บที่ 4 **Inline Summary** (`InlineDocumentSummaryWidget`) สำหรับตรวจสอบความครบถ้วนและกดสร้างไฟล์ Word ทันที (หากผู้ใช้กดคีย์ลัด `Ctrl+S`/`F5` จากแท็บ 1–3 จะแสดง `DocumentSummaryDialog` แบบ Modal ก่อนสร้าง) รองรับ System Report Presets และตรวจสุขภาพแม่แบบก่อนสร้างไฟล์ |
| **ฟอร์มรายงานออนไลน์** | `online_form_page.py` (`OnlineFormPage` สืบทอดจาก `BaseFormPage`) | 4 | **วิซาร์ด 4 ส่วน** เฉพาะรายงานกระบวนพิจารณาออนไลน์ ใช้ `OnlineSignatoriesManagerWidget` ในแท็บ 2 และมีแท็บ 4 Inline Summary เช่นเดียวกัน (ใช้แม่แบบ `รายงานกระบวนพิจารณาออนใลน์.docx`) |

---

## 3. คอมโพเนนต์หลัก (`ui/components/`)

แพ็กเกจ `ui/components/__init__.py` ใช้ **PEP 562 Lazy Loading (`__getattr__`)** เพื่อไม่ให้โหลด Widget หนักทั้งหมดตอนเปิดโปรแกรม

### 3.1 คอมโพเนนต์สำคัญ
- **`ParagraphCard`** (`paragraph_card.py`): การ์ดย่อหน้ากระบวนพิจารณา รองรับ Drag & Drop สลับลำดับ (`application/x-cods-paragraph`), แปลง `{{var}}`/`{var}` เป็น `[var]`, ไฮไลต์ตัวแปรเป็นเม็ดสีม่วง, มีแผงกรอกค่าตัวแปรในตัว (`var_panel`) ที่ซิงค์กับย่อหน้าอื่น, แทรกตัวแปรผ่านเมนู, แทรก Template และบันทึกเป็น Template
- **`SignatoriesManagerWidget`** (`signatories_manager.py`): จัดการรายชื่อผู้มาศาลด้วย `FlowLayout` ปุ่มลัดบทบาทจาก SQLite, ลากสลับลำดับใน `DraggableListWidget`, จัดเรียงตามธรรมเนียมศาล (`ROLE_WEIGHTS`) และแสดงตัวอย่างประโยค `"วันนี้ ... มาศาล"` แบบ Real-time
- **`OnlineSignatoriesManagerWidget`** (`online_signatories_manager.py`): ต่อยอดจากรุ่นปกติ เพิ่มช่องเลือกแพลตฟอร์มประชุมออนไลน์ (`Google Meet`, `Zoom` ฯลฯ), ปุ่มตั้งเป็นค่าเริ่มต้นของศาล, และแถว `OnlineAttendeeRowWidget` ที่มี Checkbox ออนไลน์รายบุคคล
- **ระบบ Template Chip (`template_chip_highlighter.py`, `template_chip_menu.py`, `variable_chip_widget.py`)**:
  - `TemplateChipHighlighter`: ซ่อนวงเล็บและส่วน `:type:format` ด้วยฟอนต์โปร่งใส 1pt แสดงเฉพาะชื่อตัวแปรบนพื้นหลังสีม่วงอ่อน (`#ede9fe`)
  - `TemplateChipKeyFilter`: จัดการปุ่ม `Backspace`/`Delete`/`Ctrl+Backspace`/`Ctrl+X` และคลิกเมาส์ไม่ให้หลุดเข้าไปในโซนที่ซ่อนอยู่ สามารถแก้ไขชื่อหรือลบทั้งชิปได้อย่างเป็นธรรมชาติ
  - `VariableChipComponent`: แถวกรอกค่าตัวแปรใน `ParagraphCard` ที่สร้างอินพุตตามชนิดข้อมูลผ่าน Factory พร้อมปุ่มแทนที่ในข้อความทันที
- **`TutorialOverlay`** (`tutorial_overlay.py`): หน้ากากสอนการใช้งานแบบ Spotlight เจาะช่องไฮไลต์รอบ Widget เป้าหมาย (เส้นประ `#c084fc`) จัดวางการ์ดคำอธิบายอัตโนมัติไม่ให้ตกขอบ และบันทึกสถานะ `"ไม่ต้องแสดงอีก"` ลง SQLite
- **`JudicialAutocompleteInput`** (`autocomplete_input.py`): ช่องกรอกคำแนะนำแบบ Offline ที่เปิด Dropdown ทันทีเมื่อโฟกัส/คลิก กรองคำแบบ real-time รองรับ `Up`/`Down`/`Enter`/`Tab`/`Esc` และสลับทิศเปิดขึ้นบนเมื่อใกล้ขอบจอล่าง
- **`SidebarWidget`** (`sidebar.py`): แถบเมนูซ้ายปรับขนาดยืดหยุ่นกว้าง **232–268px** (`minimumWidth=232`, `maximumWidth=268`) แสดงโลโก้ ป้ายชื่อศาลเริ่มต้น เมนูนำทาง สถานะ Air-Gapped และป้ายเวอร์ชัน
- **คอมโพเนนต์สนับสนุนอื่น**: `BaseSignatoriesManager`, `ClickableOnlineCheckBox`, `SummaryCards`, `DraggableListWidget`, `JudicialAccentCard`, `ShortcutTipBar`, `CODSSplashScreen`

### 3.2 Form Sections (`ui/components/form_sections/`) — Modular Architecture

| คลาส | ไฟล์ | หน้าที่หลัก |
| :--- | :--- | :--- |
| `CaseInfoSectionWidget` | `case_info_section.py` | กรอก/โหลดข้อมูลคดี (เลขดำ, เลขแดง, ศาล + ปุ่มตั้งเป็นค่าเริ่มต้น, ประเภทคดี, ข้อหานัด, วัน/เดือน/ปี/เวลา, โจทก์, จำเลย) |
| `BenchPairingWidget` | `bench_pairing_section.py` | ผู้พิพากษาคนที่ 1 และ 2 พร้อมเติมคู่องค์คณะอัตโนมัติ (`find_paired_judge`) และถามยืนยันการบันทึกคู่ใหม่ก่อนไปขั้นตอนถัดไป |
| `CompromiseDetailsWidget` | `compromise_details_section.py` | รายละเอียดคำพิพากษาตามยอม (เรื่อง/ข้อหา, วันทำสัญญาพร้อมปุ่มเติมจากวันนัด/วันนี้, เงินคืนค่าขึ้นศาลพร้อมจัดรูปคอมม่าและสลับเลขไทย/อารบิก) และสร้าง `summary_card` |
| `ParagraphsSectionWidget` | `paragraphs_section.py` | บริหารรายการ `ParagraphCard` ทั้งหมด (เพิ่ม, ลบ, เลื่อนขึ้น/ลง, ลากสลับลำดับ, ซิงค์ค่าตัวแปรข้ามการ์ด) |
| `DynamicVariablesPanel` | `dynamic_variables_panel.py` | สแกนรวบรวมตัวแปรจากทุกย่อหน้าและไฟล์ `.docx` (หักตัวแปรระบบออก) เพื่อซิงค์ค่าแบบสองทางกับ `ParagraphCard` และส่งค่าตอนสร้างไฟล์ Word |
| `InlineDocumentSummaryWidget` | `inline_summary_section.py` | แท็บที่ 4 ของแบบฟอร์ม แสดงสรุปข้อมูลเอกสารและผลการตรวจสอบความครบถ้วนจาก `doc_summary_service` พร้อมปุ่มกระโดดกลับไปแก้ไขส่วนที่ขาดและปุ่มสร้างไฟล์ Word |

### 3.3 Typed Variable Inputs (`ui/components/variable_inputs/`)
สร้างผ่าน Factory `create_typed_variable_input(var_def, initial_value)` โดยทุกคลาสมีอินเทอร์เฟซกลางเหมือนกัน (`text()`, `get_value()`, `set_value()`, `textChanged`, `returnPressed`):
1. **`ThaiDatePickerWidget`** (`date_picker.py`): ปฏิทิน พ.ศ. แบบ Popup + ตัวเลือกรูปแบบ 9 สไตล์ (ปรับข้อความทันทีเมื่อเปลี่ยนรูปแบบ) + เมนูลัด `+ นัด` (วันนี้, พรุ่งนี้, +7/+14/+30/+60/+90 วัน)
2. **`TimeVariableInputWidget`** (`time_input.py`): ช่องกรอกเวลาพร้อมเมนูเวลาศาล 12 ตัวเลือก (`09.00 นาฬิกา`–`14.30 นาฬิกา` และแบบย่อ)
3. **`NumberVariableInputWidget`** (`number_input.py`): ใส่คอมม่าอัตโนมัติผ่าน `format_number_comma()` พร้อมปุ่มลัด `+ บาท`
4. **`SelectVariableInputWidget`** (`select_input.py`): `QComboBox` แบบแก้ไขได้พร้อม `QCompleter` (`MatchContains`) เปิด Dropdown ทันทีเมื่อคลิก
5. **Standard Text Input** (`factory.py`): `QLineEdit` มาตรฐานสำหรับข้อความทั่วไป

---

## 4. หน้าต่างโมดอล (`ui/dialogs/`)

ทุกหน้าต่างโมดอลสืบทอดจากคลาสฐาน **`BaseModalDialog`** (`ui/dialogs/base_dialog.py`) เพื่อควบคุมมาตรฐาน Layout, ปุ่มปิด/Esc และธีมกลางให้สอดคล้องกัน (หมายเหตุ: `DocTypeSelectDialog` ถูกยกเลิกและแทนที่ด้วยหน้า Step 3 `DocTypePage` แล้ว)

| # | คลาส (`ไฟล์`) | จุดที่เรียกใช้ | ความสามารถหลัก |
| :---: | :--- | :--- | :--- |
| 0 | `BaseModalDialog` (`base_dialog.py`) | คลาสฐานของ Dialogs | จัดการโครงสร้างหัวข้อ, ขอบเขต Layout, สไตล์ธีม และพฤติกรรมปุ่ม Esc มาตรฐานร่วมกัน |
| 1 | `AboutDialog` (`about_dialog.py`) | Sidebar / `F12` / `Ctrl+I` | 3 แท็บ: ภาพรวม + ปุ่มเปิดโฟลเดอร์ DB/Templates ใน Explorer, Changelog, และข้อมูลเทคนิคเครื่อง |
| 2 | `BenchManagerDialog` (`bench_manager_dialog.py`) | Sidebar / `BenchPairingWidget` / `Ctrl+B` | จัดการ CRUD คู่องค์คณะผู้พิพากษา (เพิ่ม/แก้ไข/ลบหลายแถว/ล้างทั้งหมด) |
| 3 | `CourtSettingsDialog` (`court_settings_dialog.py`) | Sidebar / `MenuPage` | ตั้งค่าชื่อศาลเริ่มต้น (มี 5 ปุ่มลัด) และแพลตฟอร์มออนไลน์เริ่มต้น + ทางลัดเปิดหน้ากู้คืนแม่แบบ |
| 4 | `DocumentSummaryDialog` (`doc_summary_dialog.py`) | `BaseFormPage` (`Ctrl+S` / `F5` จากแท็บ 1–3) | แสดงสรุปตรวจสอบความครบถ้วนก่อนสร้างเอกสาร Word แบบ Modal เฉพาะกรณีสั่งสร้างจากแท็บ 1–3 ผ่านคีย์ลัด (ส่วนแท็บ 4 ใช้ `InlineDocumentSummaryWidget` แทน) |
| 5 | `SaveTemplateModal` (`save_template_modal.py`) | `ParagraphCard` | บันทึกข้อความย่อหน้าเป็น Template ส่วนตัวพร้อมตรวจไวยากรณ์ตัวแปรก่อนบันทึก |
| 6 | `ShortcutsGuideDialog` (`shortcuts_guide_dialog.py`) | `ShortcutTipBar` / `F1` | คู่มือสรุปคีย์ลัดทั้งหมดแบ่งตามหมวดหมู่การใช้งาน |
| 7 | `SignatoryRoleManagerDialog` (`signatory_role_manager_dialog.py`) | Sidebar / `SignatoriesManagerWidget` | จัดการ CRUD และจัดลำดับปุ่มลัดบทบาทผู้มาศาลใน SQLite (`preset_roles`) |
| 8 | `TemplateManagerDialog` (`template_manager_dialog.py`) | Sidebar / `TemplateSelectDialog` / `Ctrl+T` | IDE จัดการคลัง Template ย่อหน้าแบบ 2 ฝั่ง: ลากเรียงลำดับ, ปุ่มแทรกตัวแปร 5 ชนิด, แถบตรวจตัวแปร Real-time, จัดการ System Report Presets และกู้คืนค่าเริ่มต้น |
| 9 | `TemplateRecoveryDialog` (`template_recovery_dialog.py`) | `FormPage` / `OnlineFormPage` / `CourtSettingsDialog` / `TemplateManagerDialog` | ตรวจสุขภาพแม่แบบ Word ทั้งหมดแบบไฟจราจร แสดงรายงาน HTML ละเอียด และกู้คืนรายไฟล์หรือทั้งหมดพร้อมสำรองไฟล์เดิม |
| 10 | `TemplateSelectDialog` (`template_select_dialog.py`) | `ParagraphCard` / `FormPage` / `OnlineFormPage` | เลือก Template ย่อหน้ามาแทรก พร้อมค้นหา กรองหมวดหมู่ แสดงพรีวิว Chip HTML และสรุปตัวแปรที่พบ |
| 11 | `TemplateShareDialog` (`template_share_dialog.py`) | `TemplateManagerDialog` / ดับเบิลคลิกไฟล์ `.cods` | ส่งออกและนำเข้าแพ็กเกจ `.cods` แบบ Offline (เลือกหมวดข้อมูล, พรีวิวรายการก่อนนำเข้า, จัดการรายการซ้ำ) |
| 12 | `VariableDefineDialog` (`variable_define_dialog.py`) | `template_chip_menu` (`ParagraphCard`, `TemplateManagerDialog`) | ตัวช่วยสร้างแท็กตัวแปรกำหนดเอง (ตั้งชื่อ, เลือกชนิด 5 แบบ, ตั้งค่ารูปแบบวันที่/ตัวเลือก, พรีวิวแท็กสด) |
| 13 | `WelcomeWizardDialog` (`welcome_wizard_dialog.py`) | `MainWindow` (เปิดครั้งแรก / เมนู Tutorial) | Wizard 4 หน้าสำหรับแนะนำระบบ Air-Gapped, ขั้นตอนการทำงาน, และตั้งค่าชื่อศาลเริ่มต้น + เปิด/ปิด Spotlight Tutorial |
