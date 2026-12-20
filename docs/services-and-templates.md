# บริการประมวลผลเอกสาร, Excel และระบบตัวแปรแม่แบบ (Services & Template Engine)

เอกสารนี้ลงรายละเอียดเชิงลึกของ Service Layer ทั้งหมด (นอกเหนือจาก `storage_service.py` ที่อยู่ใน [database-and-storage.md](database-and-storage.md))

> **PEP 562 Lazy Loading (`services/__init__.py`)**: แพ็กเกจ `services` ใช้ `__getattr__` ใน `services/__init__.py` เพื่อโหลดโมดูลย่อย (`excel_service`, `docx_service`, `storage_service`, `icon_service`, `startup_service`, `template_share_service`) แบบ Lazy เมื่อมีการเรียกใช้จริง ช่วยป้องกันการโหลด `openpyxl`, `lxml` และ SQLite ล่วงหน้าก่อนที่ Splash Screen จะปรากฏขึ้น

---

## 1. บริการอ่านและวิเคราะห์ไฟล์ Excel (`services/excel_service.py`)

### 1.1 การรองรับไฟล์ (`read_excel_data`)
- **`.xlsx`**: ใช้ `openpyxl.load_workbook(file_path, data_only=True)` อ่านชีตแรก (`wb.active`) แบบ `values_only=True` และปิดไฟล์ในบล็อก `finally`
- **`.xls`**: โหลด `xlrd` แบบ Lazy Import อ่านชีต index `0` และแปลงเซลล์ชนิด `XL_CELL_DATE` เป็นสตริง `"YYYY-MM-DD"` ผ่าน `xlrd.xldate.xldate_as_datetime`

### 1.2 การตรวจจับหัวตารางและทำความสะอาดข้อมูล
1. ตัดแถวที่ว่างทั้งหมดออก
2. **Header Row Detection**: สแกน 15 แถวแรกเพื่อหาคำสำคัญใน `HEADER_KEYWORDS` (`ดำ`, `แดง`, `คดี`, `โจทก์`, `จำเลย`, `นัด`, `เวลา`, `ลำดับ`, `ที่`, `ผู้ร้อง`, `ผู้คัดค้าน`, `บัลลังก์`, `ผู้พิพากษา`, `ประเภท`, `เรื่อง`) เลือกแถวแรกที่มี `(เซลล์ไม่ว่าง >= 3 และตรงคำสำคัญ >= 2)` หรือ `ตรงคำสำคัญ >= 3`
3. **Empty Column Pruning**: ตัดคอลัมน์ที่ว่างทั้งหัวตารางและทุกแถวข้อมูล
4. **Header Deduplication**: ยุบอักขระขึ้นบรรทัดใหม่ในหัวตาราง ตั้งชื่อคอลัมน์ว่างเป็น `Column_<N>` และเติม `_2`, `_3` หากชื่อซ้ำ
5. **Row Normalization**: แปลง `None` → `""`, ตัวเลขทศนิยมที่เป็นจำนวนเต็ม (`12.0`) → `12`

### 1.3 ระบบเดาคอลัมน์อัตโนมัติ 4 รอบ (`guess_column_mapping`)
จับคู่หัวตารางเข้ากับ 17 ฟิลด์มาตรฐานใน `COMMON_HEADERS` (`case_black_no`, `case_red_no`, `hearing_date`, `hearing_day`, `hearing_month`, `hearing_year`, `hearing_time`, `plaintiff_name`, `defendant_name`, `case_type`, `case_subject`, `court_name`, `hearing_purpose`, `appointment_date`, `judge_1_name`, `judge_2_name`, `judge_name`):

1. **Pass 1 (Exact Match)**: ตรงกับชื่อมาตรฐานหลังตัดช่องว่างและแปลงเป็นตัวพิมพ์เล็ก
2. **Pass 2 (Safe Court Substring)**: จับคู่ `case_black_no` ด้วย regex `r'ดำ(?!เนิน)'` (ป้องกันการสับสนกับคำว่า `"ดำเนิน"`) และ `case_red_no` ด้วย `'แดง'` หรือ `\bred\b`
3. **Pass 3 (Fuzzy Substring + Guards)**: จับคู่แบบ substring พร้อมกฎป้องกัน เช่น `court_name` ห้ามมีคำว่า `มาศาล`, `คำสั่ง`, `หมาย`, `เจ้าหน้าที่`, `ห้อง`, `บัลลังก์`, `ผล`, `สถานะ` และต้องขึ้นต้นด้วย `ศาล`
4. **Pass 4 (Content Inspection บน 10 แถวแรก)**:
   - ตรวจหาเลขคดีดำจากรูปแบบที่มี `/` เพียง 1 ตัวและไม่ใช่วันที่ 3 ส่วน
   - ตรวจหาเลขคดีแดงจากคำว่า `'แดง'` ร่วมกับ `/` หรือตัวเลข
   - ตรวจหาเวลานัดจากรูปแบบ `^\d{1,2}[:.]\d{2}`
   - ตรวจหาชื่อศาลจากแถวที่ขึ้นต้นด้วย `'ศาล'`

### 1.4 การแปลงวันที่ไทยและปี พ.ศ.
- `to_full_buddhist_year(val)`: แปลงปี 2 หลัก/4 หลัก (ค.ศ. `1900..2200` → `+543`, เลข `50..99` → `2500 + n`, เลข `< 50` → `2000 + n + 543`)
- `clean_date_string(s)`: ตัดคำนำหน้า (`วันที่`, `เมื่อ`, `นัด`, `เวลา`) และส่วนเวลา (`T09:00:00`, `09.30 น.`)
- `format_thai_date(date_val) -> (day, month, year)`: รองรับ `datetime`/`date`, ชื่อเดือนย่อ/เต็มภาษาไทย, `YYYY-MM-DD`, และ `DD/MM/YYYY`

---

## 2. OpenXML Word Engine (`services/docx_service.py`)

### 2.1 กลไกการทำงานระดับ XML
แม้จะมี `python-docx` ใน `requirements.txt` แต่การสร้างเอกสารจริงใน `docx_service.py` ใช้วิธีจัดการ OpenXML โดยตรงผ่าน **`zipfile` + `lxml.etree`** ในหน่วยความจำ (`io.BytesIO`) เพื่อให้คงรูปแบบต้นฉบับของแบบพิมพ์ศาล (ฟอนต์, ระยะขอบ, ตาราง, เส้นประ, Header/Footer) ได้ 100%:
- ประมวลผลทั้ง `word/document.xml` และทุกไฟล์ `word/(header|footer)\d+\.xml`
- **Run-Split-Safe Replacement (`replace_in_nodes`)**: Word มักแตกแท็กเช่น `{{case_black_no}}` ออกเป็นหลาย `<w:r><w:t>` ระบบจึงสร้างแผนที่ตำแหน่งอักขระข้าม `<w:t>` ทั้งหมดในย่อหน้า แล้วแทนที่แบบย้อนกลับโดยไม่ทำให้การจัดรูปแบบพัง
- **Atomic File Write**: เขียนลงไฟล์ชั่วคราว `<output>.tmp_<hex6>` + `os.fsync()` แล้วค่อย `os.replace()` เพื่อป้องกันไฟล์เสีย และดักจับ `PermissionError` เมื่อผู้ใช้เปิดไฟล์ปลายทางค้างไว้ใน Microsoft Word
- **Auto-Comma Formatting**: หากชื่อตัวแปรมีคำบ่งชี้ตัวเลข/เงิน (`number`, `currency`, `เงิน`, `บาท`, `จำนวน`, `ยอด`, `ราคา`, `ทุนทรัพย์`, `ดอกเบี้ย`) จะจัดรูปคอมม่าอัตโนมัติผ่าน `format_number_comma()`
- **Thai Numeral Key Aliases**: สร้าง alias อัตโนมัติสำหรับคีย์ที่มีเลข `1`/`2` เป็น `๑`/`๒` (เช่น `judge_1_name` → `judge_๑_name`)
- **Court Name Deduplication**: ตัดคำว่า `ศาล` ที่นำหน้าออกก่อนแทนที่ เพื่อป้องกันคำซ้ำ `"ศาลศาล..."` ในแม่แบบ
- **System Report Presets & Word XML Mutation Engine (`_apply_report_preset_mutations`)**: เมื่อผู้ใช้เลือกชุดแม่แบบมาตรฐานระบบ (System Report Presets) เช่น รายงานกรณีจำเลยขาดนัดหรือเลื่อนคดี กลไก `_apply_report_preset_mutations()` จะปรับแก้โครงสร้าง XML ใน `word/document.xml` โดยตรง (เช่น การปรับย่อหน้า/ข้อความมาตรฐานในหัวและท้ายรายงาน) อย่างปลอดภัยโดยไม่ทำให้การจัดหน้าต้นฉบับเสียหาย

### 2.2 เอกสารทั้ง 3 ประเภทที่รองรับ

| ฟังก์ชัน | ประเภทเอกสาร | แม่แบบเริ่มต้น | พฤติกรรมพิเศษ |
| :--- | :--- | :--- | :--- |
| `generate_report_docx` | รายงานกระบวนพิจารณา (ปกติ) | `รายงานกระบวนพิจารณา.docx` | ขยายลูป `{{#paragraphs}}...{{/paragraphs}}` และ `{{#signatories}}...{{/signatories}}`, ลบผู้พิพากษาคนที่ 2 ผ่าน Bookmark ID=`"2"` เมื่อไม่ได้กรอก, ลบ `<w:tab/>` หน้าคำว่า `บันทึก` |
| `generate_online_report_docx` | รายงานกระบวนพิจารณา (ออนไลน์) | `รายงานกระบวนพิจารณาออนใลน์.docx` | เหมือนรายงานปกติ แต่ลูปลายมือชื่อแยกระหว่างผู้มาศาลออนไลน์ (`".........ไม่สามารถลงลายมือชื่อได้เนื่องจากปรากฎตัวผ่านระบบการประชุมทางจอภาพ.....{pos}"`) กับผู้มาศาลด้วยตนเอง (`"..............................................{pos}"`) |
| `generate_compromise_docx` | คำพิพากษาตามยอม (แบบพิมพ์ ๓๐) | `คำพิพากษาตามยอม.docx` | สร้าง `full_date` อัตโนมัติ, ลบแถว `<w:tr>` ของผู้พิพากษาคนที่ 2 ในตารางเมื่อไม่มีชื่อ, ล้างเศษข้อความ `' ย'` และ `'FORMTEXT'` |

### 2.3 ตัวแปรสงวนและไวยากรณ์ควบคุม
- **System Reserved Variables (`SYSTEM_RESERVED_VARIABLES`)**:
  `case_black_no`, `case_red_no`, `court_name`, `court`, `ชื่อศาล`, `case_type`, `hearing_purpose`, `appointment_date`, `appointment_reason`, `appointment_purpose`, `นัดมาทำไม`, `day`, `d`, `date`, `month`, `year`, `hearing_time`, `plaintiff_name`, `defendant_name`, `judge_1_name`, `judge_2_name`, `judge_๑_name`, `judge_๒_name`, `attendees_summary`, `full_date`, `case_subject`, `refund_total`
- **Forbidden Control Keywords**: `paragraphs`, `#paragraphs`, `/paragraphs`, `signatories`, `#signatories`, `/signatories`, `.`, `position`
- **ไวยากรณ์สรุปผู้มาศาล**:
  - ปกติ (`format_attendees_summary`): 1 คน → `A`, 2 คน → `AและB`, 3+ คน → `A BและC`
  - ออนไลน์ (`format_online_attendees_summary`): ผสม → `"{online}ปรากฏตัวผ่านระบบการประชุมทางจอภาพ {plat} ส่วน{in_person}มาศาล"`

---

## 3. ระบบตัวแปรแม่แบบแบบระบุชนิดข้อมูล (`services/template_variable_service.py`)

### 3.1 ไวยากรณ์แท็ก (Tag Syntax)
รองรับวงเล็บ 3 แบบ (`[ชื่อตัวแปร]`, `{{ชื่อตัวแปร}}`, `{ชื่อตัวแปร}`) พร้อมระบุชนิดและรูปแบบต่อท้ายด้วยเครื่องหมาย `:` เช่น:
- `[วันนัด:วันที่:full]`
- `[เวลานัด:เวลา:court]`
- `[ค่าเสียหาย:ตัวเลข:currency]`
- `[ผลพิจารณา:ตัวเลือก:อนุญาต,ไม่อนุญาต,รอสั่ง]`

### 3.2 ชนิดข้อมูลที่รองรับ (6 Types) และ Type Inference

| Type ID | คำพ้องภาษาไทย/อังกฤษ | ไอคอน | การเดาอัตโนมัติ (เมื่อไม่ระบุ `:type`) |
| :--- | :--- | :--- | :--- |
| `date` | `date`, `วันที่`, `วันนัด`, `วัน`, `appointment_date` | `calendar` | ชื่อมีคำว่า `วัน`, `วันที่`, `date`, `นัด` (ไม่ติด `เวลา`) |
| `time` | `time`, `เวลา`, `เวลานัด`, `นาฬิกา` | `clock` | ชื่อมีคำว่า `เวลา`, `time`, `นาฬิกา` |
| `number` | `number`, `currency`, `money`, `ตัวเลข`, `จำนวนเงิน`, `เงิน`, `บาท`, `ยอดเงิน`, `ราคา` | `hash` | ชื่อมีคำว่า `เงิน`, `บาท`, `จำนวน`, `ยอด`, `ราคา`, `ทุนทรัพย์`, `ดอกเบี้ย`, `amount`, `price`, `fee`, `cost` |
| `select` | `select`, `dropdown`, `choice`, `ตัวเลือก`, `เลือก`, `รายการ` | `list` | ระบุตัวเลือกคั่นด้วย `,` หรือ `|` |
| `textarea` | `textarea`, `ข้อความยาว`, `หลายบรรทัด` | `file-text` | ระบุชัดเจนเท่านั้น |
| `text` | `text`, `string`, `ข้อความ`, `ทั่วไป` | `type` | ค่าเริ่มต้นเมื่อไม่เข้าเงื่อนไขอื่น |

### 3.3 รูปแบบวันที่ภาษาไทยทั้ง 9 สไตล์ (`DATE_FORMAT_STYLES`)
ตัวอย่างสำหรับวันที่ `18 ตุลาคม 2569` (วันอาทิตย์):

| Style Key | ตัวอย่างผลลัพธ์ |
| :--- | :--- |
| `full` | `18 ตุลาคม 2569` |
| `short` | `18 ต.ค. 2569` |
| `numeric` | `18/10/2569` |
| `court` | `วันที่ 18 เดือน ตุลาคม พ.ศ. 2569` |
| `court_short` | `วันที่ 18 ต.ค. 2569` |
| `day_month` | `18 ตุลาคม` |
| `day_month_short` | `18 ต.ค.` |
| `weekday_full` | `วันอาทิตย์ที่ 18 ตุลาคม 2569` |
| `short_year` | `18 ต.ค. 69` |

---

## 4. ระบบตรวจสอบและกู้คืนแม่แบบ (`services/template_recovery_service.py`)

ดูแลความสมบูรณ์ของไฟล์แม่แบบมาตรฐาน 3 ไฟล์ใน `TEMPLATE_DEFINITIONS`:
1. **`report`** (`รายงานกระบวนพิจารณา.docx`) — ตรวจตัวแปรหลัก 10 ตัว + ลูป `#paragraphs`/`/paragraphs` และ `#signatories`/`/signatories`
2. **`online_report`** (`รายงานกระบวนพิจารณาออนใลน์.docx`) — ตรวจตัวแปรหลัก 10 ตัว + ลูปเดียวกับ `report`
3. **`compromise`** (`คำพิพากษาตามยอม.docx`) — ตรวจตัวแปรหลัก 12 ตัว (`case_black_no`, `case_red_no`, `court_name`, `plaintiff_name`, `defendant_name`, `d`, `month`, `year`, `judge_1_name`, `case_type`, `case_subject`, `refund_total`)

### กระบวนการตรวจสอบและกู้คืน
- **`validate_word_template(docx_path, tpl_key)`**: ตรวจความสมบูรณ์ของ ZIP/XML, ความสมดุลของวงเล็บ `{{` / `}}`, ลูปควบคุม และตัวแปรที่จำเป็น คืนสถานะ `"success"`, `"warning"` หรือ `"error"`
- **`restore_word_template(docx_filename)`**: สำรองไฟล์เดิมของผู้ใช้ไปยัง `templates/backup/<ชื่อไฟล์>_ก่อนกู้คืน_<YYYYMMDD_HHMMSS>.docx` ก่อนคัดลอกต้นฉบับจาก `default_templates/` มาแทนที่ แล้วตรวจสุขภาพซ้ำทันที
- **`restore_default_paragraph_templates()`**: กู้คืน Template ย่อหน้ามาตรฐาน 7 รายการจาก `default_templates/paragraph_templates.json` กลับเข้าสู่ SQLite

---

## 5. คลังไอคอน Vector SVG (`services/icon_service.py`)

- ใช้ไอคอนสไตล์ Lucide แบบ Vector SVG ฝังเป็น inline path ในโค้ด (ไม่มี Emoji เพื่อความคมชัดและเป็นทางการ 100%)
- ใช้ **`viewBox="-2 -2 28 28"`** (เพิ่ม padding รอบขอบเพื่อป้องกัน stroke ถูกตัด) และเรนเดอร์แบบ **2x DPR (High-DPI)** (`devicePixelRatio = 2.0`) ผ่าน `QSvgRenderer` + `QPainter` (Antialiasing) เพื่อให้คมชัดบนจอความละเอียดสูงทุกสเกล
- สีเริ่มต้นคือ `#4c1d95` (Judicial Purple) รองรับการย้อมสี (`color`) และความหนาเส้น (`stroke_width`) แบบไดนามิก พร้อมระบบ **Memory Cache** (`_PIXMAP_CACHE` และ `_ICON_CACHE`) แยกตาม `(icon_name, color, size, stroke_width)`
- จัดเตรียม helper `get_app_logo_pixmap(size)` และ `get_app_logo_icon()` สำหรับโหลด `logo.png` (พร้อม fallback เป็นไอคอนตาชั่ง `scale`)

---

## 6. ไปป์ไลน์เริ่มต้นระบบ (`services/startup_service.py`)

รันขั้นตอนการเตรียมระบบจริงที่วัดผลได้โดยไม่มี Fake Timer และสรุปผลลงใน dataclass **`StartupReport`**:
1. **`step_load_fonts_and_theme(app, report)`**: โหลดฟอนต์ Kanit 5 น้ำหนักหลัก, ตั้งค่า Global QSS, โลโก้หน้าต่าง และลงทะเบียน `.cods` File Association บน HKCU
2. **`step_init_database(report)`**: เรียก `storage_service.check_and_recover_db()` เพื่อตรวจสอบและกู้คืนไฟล์ฐานข้อมูลที่เสียหายก่อนเรียก `storage_service.init_db()`
3. **`step_preload_library_data(report)`**: โหลดจำนวนแม่แบบย่อหน้า, คู่องค์คณะ, บทบาทผู้มาศาล, ประวัติไฟล์ล่าสุด และชื่อศาลเริ่มต้นจาก SQLite
4. **`step_verify_word_templates(report, templates_dir)`**: ตรวจสุขภาพไฟล์แม่แบบ Word ทุกตัวและกู้คืนอัตโนมัติจาก `default_templates/` หากพบไฟล์สูญหายหรือเสียหาย
5. **`step_load_document_engines(report)`**: เตรียมโหลด `excel_service` และ `docx_service` ล่วงหน้าเพื่อให้พร้อมใช้งานทันทีเมื่อเข้าหน้าหลัก

---

## 7. บริการแชร์แพ็กเกจแม่แบบ Offline (`services/template_share_service.py`)

- **Export / Import แพ็กเกจ `.cods`** (โครงสร้าง ZIP ที่มี `manifest.json` พร้อม `SCHEMA_VERSION = 1`): รองรับการส่งออกและนำเข้าแม่แบบย่อหน้าส่วนตัว, System Report Presets ที่แก้ไขแล้ว, คู่องค์คณะผู้พิพากษา, บทบาทผู้มาศาล, การตั้งค่าศาล/แพลตฟอร์มออนไลน์ และแม่แบบ Word (`.docx`) โดยไม่รวมข้อมูลส่วนตัวหรือข้อมูลเฉพาะเครื่อง
- **Windows File Association (`register_cods_file_association`)**: ลงทะเบียนนามสกุล `.cods` (`ProgID: CODS.TemplatePackage`) ภายใต้ `HKCU\Software\Classes` (ไม่ต้องใช้สิทธิ์ Admin) เพื่อแสดงไอคอน `logo.ico` บน File Explorer และรองรับการดับเบิลคลิกเพื่อเปิดนำเข้าผ่าน IPC

---

## 8. บริการตรวจสอบและสรุปเอกสาร (`services/doc_summary_service.py`)

- ตรรกะ Pure-logic สำหรับตรวจสอบความครบถ้วนและสร้างโครงสร้างสรุปข้อมูลก่อนส่งออก Word ครอบคลุมเอกสารทั้ง 4 ประเภทใน `DOC_TYPE_META` (`report`, `online_report`, `compromise`, `officer_report`)
- **`build_summary_sections(doc_type, payload)`**: คืนค่า `(sections, errors, warnings)` โดยระบุสถานะรายฟิลด์ (`ok`, `missing_required`, `missing_optional`, `info`) และ `target_section_idx` เพื่อให้ UI ทั้ง `InlineDocumentSummaryWidget` (แท็บ 4) และ `DocumentSummaryDialog` (Modal) สามารถพาผู้ใช้กระโดดกลับไปแก้ไขส่วนที่ขาดได้ทันที
- **`find_unfilled_tags(paragraphs)`**: ตรวจหาแท็กตัวแปร `{{var}}`, `{var}`, `[var]` ที่ยังไม่ได้แทนที่ค่าในย่อหน้าสุดท้ายและแจ้งเตือนก่อนสร้างเอกสาร
