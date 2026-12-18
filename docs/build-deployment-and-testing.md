# การพัฒนา, ทดสอบ, Build และติดตั้ง (Build, Deployment & Testing Guide)

เอกสารนี้อธิบายสภาพแวดล้อมการพัฒนา ขั้นตอนการ Build ตัวติดตั้งด้วย PyInstaller + Inno Setup กลไกการอัปเดตที่รักษาฐานข้อมูลผู้ใช้ และรายละเอียดชุดทดสอบอัตโนมัติทั้งหมดใน `tests/`

---

## 1. สภาพแวดล้อมการพัฒนา (Developer Setup)

### ไลบรารีที่จำเป็น (`requirements.txt`)
| แพ็กเกจ | เวอร์ชันขั้นต่ำ | บทบาทในระบบ |
| :--- | :--- | :--- |
| `PySide6` | `>=6.6.0` | เฟรมเวิร์ก GUI (Qt6) — โปรเจกต์ใช้งานเฉพาะ `QtCore`, `QtGui`, `QtWidgets`, `QtNetwork`, `QtSvg` (สามารถติดตั้งเฉพาะ `PySide6-Essentials` เพื่อประหยัดพื้นที่ได้) |
| `openpyxl` | `>=3.1.2` | อ่านไฟล์ตารางนัด Excel สมัยใหม่ (`.xlsx`) |
| `xlrd` | `>=2.0.1` | อ่านไฟล์ตารางนัด Excel รุ่นเก่า (`.xls`) |
| `python-docx` | `>=1.2.0` | ไลบรารีอ้างอิงเอกสาร Word |
| `lxml` | `>=5.0.0` | จัดการ OpenXML (`lxml.etree`) โดยตรงใน `docx_service.py` |

### คำสั่งติดตั้งและรันโปรแกรม
```powershell
# 1. ติดตั้งไลบรารีทั้งหมด
python -m pip install -r requirements.txt

# 2. รันโปรแกรมในโหมดพัฒนา (หรือดับเบิลคลิก run.bat)
python main.py
```

---

## 2. ขั้นตอนการ Build และแพ็กเกจ (Build Pipeline)

**เครื่องมือเพิ่มเติมที่ต้องมีในเครื่อง Build**:
- `PyInstaller` (`pip install pyinstaller`)
- `Inno Setup 6` (`ISCC.exe`)

### สั่ง Build แบบอัตโนมัติ
รัน `build_inno.bat` หรือ `python build_installer.py` จาก Root ของโปรเจกต์ ซึ่งจะดำเนินการ 3 ขั้นตอนอัตโนมัติ:

```mermaid
flowchart LR
    A["build_inno.bat /<br/>build_installer.py"] --> B["[1/3] PyInstaller<br/>cods.spec (--noconfirm)"]
    B --> C["dist/CODS/CODS.exe<br/>(One-Dir Bundle)"]
    C --> D["[2/3] Sync Assets<br/>templates/, default_templates/,<br/>logo.ico, logo.png"]
    D --> E["[3/3] Inno Setup 6<br/>ISCC.exe installer_inno.iss"]
    E --> F["dist_installer/<br/>CODS_Setup_v1.4.exe"]
```

1. **เตรียมไอคอน**: หากยังไม่มี `logo.ico` แต่มี `logo.png` สคริปต์จะแปลงให้อัตโนมัติด้วย `PySide6.QtGui.QImage`
2. **[1/3] PyInstaller (`cods.spec`)**:
   - **โหมด**: **One-Dir (`COLLECT`)** (`console=False`, `upx=True`, `icon=logo.ico`) สร้าง `dist/CODS/CODS.exe`
   - **Included `datas`**: `fonts/`, `templates/`, `default_templates/`, `logo.png`, `logo.ico`
   - **`hiddenimports` (16 โมดูล)**: `PySide6` (`QtCore`, `QtGui`, `QtWidgets`, `QtSvg`), `openpyxl`, `xlrd`, `docx`, `lxml`, `lxml.etree`, `sqlite3`, `uuid`, `shutil`, `json`, `ui.main_window`, `ui.components.splash_screen`
   - **`excludes` (10 แพ็กเกจเพื่อลดขนาด)**: `tkinter`, `unittest`, `pydoc`, `pdb`, `matplotlib`, `scipy`, `numpy`, `pandas`, `torch`, `tensorflow`
3. **[2/3] Asset Synchronization**: คัดลอกไฟล์ใน `templates/`, `default_templates/`, `logo.ico` และ `logo.png` ไปวางที่ชั้นนอกสุดของ `dist/CODS/` เพื่อความแน่นอนในการอ้างอิง Path ของ PyInstaller 6+ และ Inno Setup
4. **[3/3] ค้นหา `ISCC.exe` และคอมไพล์ `installer_inno.iss`**: `find_iscc_path()` ค้นหา `ISCC.exe` ตามลำดับจาก Path ประจำเครื่อง → `PATH` → Windows Registry (`HKLM`/`HKCU` Uninstall keys) → โฟลเดอร์มาตรฐานของ Inno Setup 5/6 แล้วสร้างไฟล์ `dist_installer/CODS_Setup_v1.4.exe`

---

## 3. โครงสร้างตัวติดตั้ง Inno Setup (`installer_inno.iss`)

ตัวติดตั้งถูกออกแบบมาสำหรับเครื่องคอมพิวเตอร์ในหน่วยงานราชการที่ผู้ใช้ทั่วไปไม่มีสิทธิ์ Administrator:

| คุณสมบัติ | การตั้งค่าใน `installer_inno.iss` |
| :--- | :--- |
| **AppId** | `{{C0D50001-8A81-4C5C-9A8E-2B5FD13A492E}` |
| **สิทธิ์การติดตั้ง** | `PrivilegesRequired=lowest` (Non-Admin, ติดตั้งลง `{localappdata}\Programs\CODS` โดยไม่ขึ้น UAC) |
| **สถาปัตยกรรมและการบีบอัด** | 64-bit (`x64compatible`), `Compression=lzma2/ultra64`, `SolidCompression=yes` |
| **ปิดโปรแกรมที่เปิดค้าง** | `CloseApplications=yes`, `CloseApplicationsFilter=CODS.exe,JADS.exe` |
| **การรักษาข้อมูลผู้ใช้** | โฟลเดอร์ `{app}\data` มี flag `uninsneveruninstall`; ส่วน `[Files]` ยกเว้น `data\*` ออกจากชุดอัปเดตหลัก และยกเว้น `*.db, *.db-wal, *.db-shm, *.migrated, *.tmp*` ไม่ให้ถูกเขียนทับ |
| **การลบตอน Uninstall** | `[UninstallDelete]` ลบเฉพาะไฟล์ชั่วคราว (`*.tmp`, `data\cache`, `data\crash.log`) โดยคง `data\cods.db` ไว้ครบถ้วน |

### Maintenance Mode (Pascal Script `[Code]`)
เมื่อตรวจพบการติดตั้งเดิมผ่าน Registry (`HKCU`/`HKLM`) หรือ `{localappdata}\Programs\CODS\CODS.exe` ตัวติดตั้งจะเปิดหน้า **Maintenance Mode** ให้เลือก 3 โหมดอัตโนมัติ:
1. **อัปเดต (Update)** — ค่าเริ่มต้น: ข้ามหน้าเลือกโฟลเดอร์ อัปเดตไฟล์ระบบเป็น v1.4 โดยคงฐานข้อมูล `cods.db` ไว้ 100%
2. **ซ่อมแซม (Repair)** — เขียนทับและกู้คืนไฟล์ระบบและแม่แบบทั้งหมด
3. **ถอนการติดตั้ง (Uninstall)** — ถามยืนยัน (แจ้งว่าโฟลเดอร์ `data` ยังปลอดภัย) แล้วเรียก `unins000.exe` แบบ synchronous

---

## 4. ชุดทดสอบอัตโนมัติ (`tests/`)

โปรเจกต์ใช้ `unittest` ร่วมกับ `PySide6.QtWidgets.QApplication` ครอบคลุม **4 ไฟล์, 6 คลาส, 36 Test Methods**

### คำสั่งรันทดสอบ
```powershell
# รันชุดทดสอบทั้งหมด
python -m unittest discover -s tests -v

# รันเฉพาะไฟล์ทดสอบ
python -m unittest tests/test_template_variables.py -v

# รันเฉพาะคลาสทดสอบ
python -m unittest tests.test_template_variables.TestTemplateChipKeyFilter -v
```

### รายการชุดทดสอบทั้งหมด (36 Tests)

| ไฟล์ทดสอบ | คลาสทดสอบ | จำนวน | สิ่งที่ตรวจสอบ |
| :--- | :--- | :---: | :--- |
| [test_excel_loading.py](file:///d:/งาน/cods/tests/test_excel_loading.py) | `TestExcelLoading` | 2 | • `test_full_excel_propagation`: ตรวจการจับคู่หัวตาราง 11 คอลัมน์และการส่งข้อมูลเข้า `FormPage`, `OnlineFormPage`, `DocTypePage`<br>• `test_immediate_associate_judge_autofill`: ตรวจการเติมชื่อผู้พิพากษาคนที่ 2 อัตโนมัติทันทีจากฐานข้อมูลเมื่อโหลดแถวคดีหรือเปลี่ยนชื่อผู้พิพากษาคนที่ 1 |
| [test_form_sections.py](file:///d:/งาน/cods/tests/test_form_sections.py) | `TestFormSections` | 5 | • `CaseInfoSectionWidget` โหลด/ดึงข้อมูลคดีและแยกวันที่ไทย<br>• `BenchPairingWidget` ตั้ง/อ่านชื่อองค์คณะ<br>• `CompromiseDetailsWidget` จัดรูปแบบคอมม่าสกุลเงินไทยและดึงข้อมูล<br>• `ParagraphsSectionWidget` เพิ่ม/เลื่อนขึ้น/ลบ/ล้าง `ParagraphCard`<br>• `DynamicVariablesPanel` สแกนตัวแปรแบบระบุชนิดข้อมูล (`{{วันนัด:วันที่}}`, `{{ค่าเสียหาย:ตัวเลข}}`) |
| [test_template_resolution.py](file:///d:/งาน/cods/tests/test_template_resolution.py) | `TestTemplateResolutionAndLayout` | 5 | • ตรวจการเลือกไฟล์แม่แบบที่ถูกต้องสำหรับ `report` (`รายงานกระบวนพิจารณา.docx`), `compromise` (`คำพิพากษาตามยอม.docx`) และ `online_report` (`รายงานกระบวนพิจารณาออนใลน์.docx`)<br>• Regression test ยืนยันว่า `dynamic_variables_panel` ถูกซ่อนใน Section 3<br>• ยืนยันตำแหน่ง `compromise_widget.summary_card` ว่าอยู่เฉพาะใน Section 3 ไม่ซ้ำใน Section 2 |
| [test_template_variables.py](file:///d:/งาน/cods/tests/test_template_variables.py) | `TestTemplateVariableService` | 6 | • `parse_variable_tag()` ทุกชนิดข้อมูล<br>• `format_thai_date_by_style()` ครบทั้ง 9 รูปแบบ<br>• แปลงวันที่จากสตริงไทย/สแลช/ISO<br>• `get_variable_replace_pattern()`, `validate_template_variable()` และ `docx_service.replace_in_nodes()` บน `lxml.etree` |
| | `TestTypedVariableUIWidgets` | 5 | • ทดสอบ Widget รับข้อมูล: `ThaiDatePickerWidget`, `TimeVariableInputWidget`, `NumberVariableInputWidget`, `SelectVariableInputWidget` และ `VariableChipComponent` |
| | `TestTemplateChipKeyFilter` | 13 | • พฤติกรรมปุ่ม `Backspace` / `Ctrl+A` / Boundary protection บนตัวแปรธรรมดาและตัวแปรแบบมี `:type:format`<br>• `SelectVariableInputWidget` autocomplete<br>• `format_text_as_chips_html()` ไม่รั่วไหล metadata<br>• Identity re-exports ของสถาปัตยกรรม Modular + `create_typed_variable_input()`<br>• การจัดรูปคอมม่าตัวเลข (`format_number_comma()` และ auto-format ใน `NumberVariableInputWidget`) |

> **ข้อควรระวังในการรัน `test_excel_loading.py`**: เมธอด `test_immediate_associate_judge_autofill` เรียก `storage_service.save_or_update_pair()` ลงฐานข้อมูลที่ใช้งานจริงโดยตรงโดยไม่ได้ mock หรือ rollback หลังจบการทดสอบ
