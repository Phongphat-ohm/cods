# ระบบ UI, หน้าจอ, คอมโพเนนต์ และ Design System

เอกสารนี้ครอบคลุมแนวทางการออกแบบ (Design System), โครงสร้าง QSS, รายละเอียดหน้าจอทั้ง 6 หน้า, คอมโพเนนต์ย่อยทั้งหมด และหน้าต่างโมดอลทั้ง 12 ตัว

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
| | `COLOR_FOCUS_RING` | `#7c3aed` | ขอบ Keyboard Focus Ring หนา 2px รอบคอนโทรลทุกตัว |
| **Neutral Slate** | `COLOR_TEXT_MAIN` | `#0f172a` | ข้อความหลัก (16.1:1 AAA) |
| | `COLOR_TEXT_MUTED` | `#334155` | ข้อความรอง/คำอธิบาย (9.6:1 AAA) |
| | `COLOR_TEXT_DISABLED` | `#94a3b8` | ข้อความปิดใช้งาน |
| | `COLOR_BORDER_STANDARD` | `#cbd5e1` | เส้นขอบมาตรฐาน |
| | `COLOR_SLATE_MUTED` | `#f8fafc` | พื้นหลัง Sidebar, แถวสลับตาราง |
| **Semantic** | Success | `#15803d` / `#dcfce7` | แจ้งเตือนสำเร็จ, สถานะ Air-Gapped |
| | Danger | `#b91c1c` / `#fee2e2` | ข้อผิดพลาด, ปุ่มลบ |
| | Warning | `#92400e` / `#fef3c7` | คำเตือนแม่แบบ, ช่องข้อมูลที่ควรตรวจ |
| | Info | `#0369a1` / `#e0f2fe` | แถบคำแนะนำ, แท็กออนไลน์ |

### 1.2 ฟอนต์และสเกลการแสดงผล
- **ฟอนต์หลัก**: ชุดฟอนต์ **Kanit** (18 ไฟล์ TTF ใน `fonts/`) โหลดแบบ **Regular-First Priority** (`Kanit-Regular.ttf` ก่อนน้ำหนักอื่น) เพื่อป้องกันไม่ให้ Qt ผูกน้ำหนักเริ่มต้นไปที่ Black (900)
- **Fallback Chain**: `["Kanit", "Sarabun", "Segoe UI", "Tahoma", "sans-serif"]`
- **Corner Radius Scale**: `4px` (badges/tags), `6px` (buttons/inputs/sidebar), `8px` (cards/frames), `12px` (upload zone/doc-type cards)
- **Global QSS**: รวมศูนย์ใน `get_application_stylesheet()` (~990 บรรทัด) ครอบคลุม Sidebar, Cards, Form Containers, Inputs, Tables, Button Hierarchy, Slim Scrollbars (10px), Autocomplete Popup, Shortcut Bar, MessageBox และ High-Contrast `QCalendarWidget`

---

## 2. หน้าจอขั้นตอนการทำงานทั้ง 6 หน้า (`ui/pages/`)

| หน้าจอ | ไฟล์ / คลาส | Step | รายละเอียดและจุดเด่น |
| :--- | :--- | :---: | :--- |
| **หน้าหลัก** | `menu_page.py` (`MenuPage`) | 0 | การ์ดหลักเข้าสู่ระบบสร้างเอกสาร + ตาราง 2 คอลัมน์เข้าถึง 5 ศูนย์ตั้งค่า (คลัง Template, คู่องค์คณะ, บทบาทผู้มาศาล, ตั้งค่าศาลเริ่มต้นแบบแสดงค่าจริง Real-time, เกี่ยวกับระบบ) |
| **นำเข้า Excel** | `import_page.py` (`ImportPage`) | 1 | พื้นที่ลากวางไฟล์ `DragDropUploadFrame` (`.xlsx`/`.xls`) พร้อมเอฟเฟกต์ไฮไลต์ `[dragOver="true"]` และปุ่ม Browse (`Ctrl+O`) |
| **ตารางเลือกคดี** | `table_page.py` (`TablePage`) | 2 | แสดงรายการคดีทั้งหมดจาก Excel, ค้นหาทุกคอลัมน์แบบ Real-time (`Ctrl+F`), เก็บ original row index ใน `UserRole`, มี Empty State Overlay พร้อมปุ่มล้างคำค้นหา และดับเบิลคลิกเพื่อไปต่อ |
| **เลือกประเภทเอกสาร** | `doc_type_page.py` (`DocTypePage`) | 3 | แบนเนอร์สรุปคดีที่เลือก + การ์ดเลือกเอกสาร 2 ใบ (`รายงานกระบวนพิจารณา` พร้อม Checkbox `ออนไลน์ (ผ่านจอภาพ)` และ `คำพิพากษาตามยอม`) รองรับการเลือกด้วยลูกศรและ `Enter` |
| **ฟอร์มมาตรฐาน / ตามยอม** | `form_page.py` (`FormPage`) | 4 | ฟอร์ม 3 ส่วนแบบ Dual-Mode (`QStackedWidget` 5 หน้าย่อย):<br>• **โหมด Report**: Sec 1 (ข้อมูลคดี + องค์คณะ) → Sec 2 (ผู้มาศาล) → Sec 3 (ย่อหน้า + ส่งออก Word)<br>• **โหมด Compromise**: Sec 1 (ข้อมูลคดี + องค์คณะ) → Sec 2 (รายละเอียดตามยอม + คืนค่าขึ้นศาล) → Sec 3 (สรุปข้อมูล + ส่งออก Word)<br>• ตรวจสอบสุขภาพแม่แบบก่อนสร้างไฟล์ และเปิดโฟลเดอร์ไฟล์ปลายทางใน Explorer ได้ทันที |
| **ฟอร์มรายงานออนไลน์** | `online_form_page.py` (`OnlineFormPage`) | 4 | ฟอร์ม 3 ส่วนเฉพาะรายงานกระบวนพิจารณาออนไลน์ ใช้ `OnlineSignatoriesManagerWidget` ใน Sec 2 สำหรับเลือกแพลตฟอร์มประชุมจอภาพและกำหนดสถานะออนไลน์รายบุคคล ใช้แม่แบบ `รายงานกระบวนพิจารณาออนใลน์.docx` |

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
- **`SidebarWidget`** (`sidebar.py`): แถบเมนูซ้ายกว้าง 280px แสดงโลโก้ ป้ายชื่อศาลเริ่มต้น เมนูนำทาง สถานะ Air-Gapped และป้ายเวอร์ชัน
- **คอมโพเนนต์สนับสนุนอื่น**: `DraggableListWidget`, `JudicialAccentCard`, `ShortcutTipBar`, `CODSSplashScreen`

### 3.2 Form Sections (`ui/components/form_sections/`) — v1.4 Modular Architecture

| คลาส | ไฟล์ | หน้าที่หลัก |
| :--- | :--- | :--- |
| `CaseInfoSectionWidget` | `case_info_section.py` | กรอก/โหลดข้อมูลคดี (เลขดำ, เลขแดง, ศาล + ปุ่มตั้งเป็นค่าเริ่มต้น, ประเภทคดี, ข้อหานัด, วัน/เดือน/ปี/เวลา, โจทก์, จำเลย) |
| `BenchPairingWidget` | `bench_pairing_section.py` | ผู้พิพากษาคนที่ 1 และ 2 พร้อมเติมคู่องค์คณะอัตโนมัติ (`find_paired_judge`) และถามยืนยันการบันทึกคู่ใหม่ก่อนไปขั้นตอนถัดไป |
| `CompromiseDetailsWidget` | `compromise_details_section.py` | รายละเอียดคำพิพากษาตามยอม (เรื่อง/ข้อหา, วันทำสัญญาพร้อมปุ่มเติมจากวันนัด/วันนี้, เงินคืนค่าขึ้นศาลพร้อมจัดรูปคอมม่าและสลับเลขไทย/อารบิก) และสร้าง `summary_card` |
| `ParagraphsSectionWidget` | `paragraphs_section.py` | บริหารรายการ `ParagraphCard` ทั้งหมด (เพิ่ม, ลบ, เลื่อนขึ้น/ลง, ลากสลับลำดับ, ซิงค์ค่าตัวแปรข้ามการ์ด) |
| `DynamicVariablesPanel` | `dynamic_variables_panel.py` | สแกนรวบรวมตัวแปรจากทุกย่อหน้าและไฟล์ `.docx` (หักตัวแปรระบบออก) เพื่อซิงค์ค่าแบบสองทางกับ `ParagraphCard` และส่งค่าตอนสร้างไฟล์ Word |

### 3.3 Typed Variable Inputs (`ui/components/variable_inputs/`)
สร้างผ่าน Factory `create_typed_variable_input(var_def, initial_value)` โดยทุกคลาสมีอินเทอร์เฟซกลางเหมือนกัน (`text()`, `get_value()`, `set_value()`, `textChanged`, `returnPressed`):
1. **`ThaiDatePickerWidget`** (`date_picker.py`): ปฏิทิน พ.ศ. แบบ Popup + ตัวเลือกรูปแบบ 9 สไตล์ (ปรับข้อความทันทีเมื่อเปลี่ยนรูปแบบ) + เมนูลัด `+ นัด` (วันนี้, พรุ่งนี้, +7/+14/+30/+60/+90 วัน)
2. **`TimeVariableInputWidget`** (`time_input.py`): ช่องกรอกเวลาพร้อมเมนูเวลาศาล 12 ตัวเลือก (`09.00 นาฬิกา`–`14.30 นาฬิกา` และแบบย่อ)
3. **`NumberVariableInputWidget`** (`number_input.py`): ใส่คอมม่าอัตโนมัติผ่าน `format_number_comma()` พร้อมปุ่มลัด `+ บาท`
4. **`SelectVariableInputWidget`** (`select_input.py`): `QComboBox` แบบแก้ไขได้พร้อม `QCompleter` (`MatchContains`) เปิด Dropdown ทันทีเมื่อคลิก
5. **Standard Text Input** (`factory.py`): `QLineEdit` มาตรฐานสำหรับข้อความทั่วไป

---

## 4. หน้าต่างโมดอลทั้ง 12 ตัว (`ui/dialogs/`)

| # | คลาส (`ไฟล์`) | จุดที่เรียกใช้ | ความสามารถหลัก |
| :---: | :--- | :--- | :--- |
| 1 | `AboutDialog` (`about_dialog.py`) | Sidebar / `F12` / `Ctrl+I` | 3 แท็บ: ภาพรวม + ปุ่มเปิดโฟลเดอร์ DB/Templates ใน Explorer, Changelog, และข้อมูลเทคนิคเครื่อง |
| 2 | `BenchManagerDialog` (`bench_manager_dialog.py`) | Sidebar / `BenchPairingWidget` / `Ctrl+B` | จัดการ CRUD คู่องค์คณะผู้พิพากษา (เพิ่ม/แก้ไข/ลบหลายแถว/ล้างทั้งหมด) |
| 3 | `CourtSettingsDialog` (`court_settings_dialog.py`) | Sidebar / `MenuPage` | ตั้งค่าชื่อศาลเริ่มต้น (มี 5 ปุ่มลัด) และแพลตฟอร์มออนไลน์เริ่มต้น + ทางลัดเปิดหน้ากู้คืนแม่แบบ |
| 4 | `DocTypeSelectDialog` (`doc_type_select_dialog.py`) | Re-exported ใน `dialogs.py` | โมดอลเลือกประเภทเอกสารแบบ Standalone (ปัจจุบันถูกแทนที่ด้วยหน้า Step 3 `DocTypePage`) |
| 5 | `SaveTemplateModal` (`save_template_modal.py`) | `ParagraphCard` | บันทึกข้อความย่อหน้าเป็น Template ส่วนตัวพร้อมตรวจไวยากรณ์ตัวแปรก่อนบันทึก |
| 6 | `ShortcutsGuideDialog` (`shortcuts_guide_dialog.py`) | `ShortcutTipBar` / `F1` | คู่มือสรุปคีย์ลัดทั้งหมดแบ่งตามหมวดหมู่การใช้งาน |
| 7 | `SignatoryRoleManagerDialog` (`signatory_role_manager_dialog.py`) | Sidebar / `SignatoriesManagerWidget` | จัดการ CRUD และจัดลำดับปุ่มลัดบทบาทผู้มาศาลใน SQLite (`preset_roles`) |
| 8 | `TemplateManagerDialog` (`template_manager_dialog.py`) | Sidebar / `TemplateSelectDialog` / `Ctrl+T` | IDE จัดการคลัง Template ย่อหน้าแบบ 2 ฝั่ง: ลากเรียงลำดับ, ปุ่มแทรกตัวแปร 5 ชนิด, แถบตรวจตัวแปร Real-time, กู้คืน 7 Template มาตรฐาน |
| 9 | `TemplateRecoveryDialog` (`template_recovery_dialog.py`) | `FormPage` / `OnlineFormPage` / `CourtSettingsDialog` / `TemplateManagerDialog` | ตรวจสุขภาพแม่แบบ Word ทั้ง 3 ไฟล์แบบไฟจราจร แสดงรายงาน HTML ละเอียด และกู้คืนรายไฟล์หรือทั้งหมดพร้อมสำรองไฟล์เดิม |
| 10 | `TemplateSelectDialog` (`template_select_dialog.py`) | `ParagraphCard` / `FormPage` / `OnlineFormPage` | เลือก Template ย่อหน้ามาแทรก พร้อมค้นหา กรองหมวดหมู่ แสดงพรีวิว Chip HTML และสรุปตัวแปรที่พบ |
| 11 | `VariableDefineDialog` (`variable_define_dialog.py`) | `template_chip_menu` (`ParagraphCard`, `TemplateManagerDialog`) | ตัวช่วยสร้างแท็กตัวแปรกำหนดเอง (ตั้งชื่อ, เลือกชนิด 5 แบบ, ตั้งค่ารูปแบบวันที่/ตัวเลือก, พรีวิวแท็กสด) |
| 12 | `WelcomeWizardDialog` (`welcome_wizard_dialog.py`) | `MainWindow` (เปิดครั้งแรก / เมนู Tutorial) | Wizard 4 หน้าสำหรับแนะนำระบบ Air-Gapped, ขั้นตอนการทำงาน, และตั้งค่าชื่อศาลเริ่มต้น + เปิด/ปิด Spotlight Tutorial |
