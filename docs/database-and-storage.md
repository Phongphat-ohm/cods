# ฐานข้อมูล SQLite และชั้นจัดเก็บข้อมูล (Database & Storage Layer)

ไฟล์หลัก: [services/storage_service.py](file:///d:/งาน/cods/services/storage_service.py) (re-exported ที่ root ผ่าน `storage_service.py`)

CODS จัดเก็บข้อมูลทั้งหมดแบบ 100% Local ภายในไฟล์ SQLite เดียวชื่อ `data/cods.db` (รองรับการย้ายอัตโนมัติจากชื่อเดิม `data/jads.db` และไฟล์ JSON ยุคแรก)

---

## 1. การตั้งค่า SQLite และกลไกความเสถียร

ทุกการเชื่อมต่อผ่าน `get_db_connection()` และ context manager `get_db()` (ซึ่ง auto-commit เมื่อสำเร็จ, rollback เมื่อเกิดข้อผิดพลาด และปิดการเชื่อมต่อเสมอ) จะกำหนดค่าดังนี้:

```sql
PRAGMA journal_mode = WAL;      -- Write-Ahead Logging ลดปัญหาล็อกไฟล์และเพิ่มความเร็ว
PRAGMA synchronous = NORMAL;    -- สมดุลระหว่างความปลอดภัยและความเร็วในโหมด WAL
PRAGMA foreign_keys = ON;       -- บังคับใช้ความสัมพันธ์ Foreign Keys
PRAGMA busy_timeout = 30000;    -- รอปลดล็อกสูงสุด 30 วินาที
```

### ระบบตรวจสอบและกู้คืนฐานข้อมูลอัตโนมัติ (`check_and_recover_db`)
- เรียกทำงานระหว่างการบูตโปรแกรมใน `main.py` (Step 2)
- รันคำสั่ง `PRAGMA quick_check;` เพื่อตรวจความสมบูรณ์ของไฟล์ `cods.db`
- หากผลลัพธ์ไม่ใช่ `"ok"` หรือไฟล์เสียหาย ระบบจะสำรองไฟล์เดิม (รวมถึง `-wal` และ `-shm`) เป็น `<DB_FILE>.corrupt_<YYYYMMDD_HHMMSS>.bak` เพื่อให้ `init_db()` สร้างฐานข้อมูลใหม่ที่สมบูรณ์แทนได้ทันที

---

## 2. โครงสร้างตารางฐานข้อมูล (SQLite Schema)

ฐานข้อมูลประกอบด้วย **6 ตาราง** และ **5 Indexes**:

```mermaid
erDiagram
    schema_migrations {
        TEXT name PK
        TIMESTAMP migrated_at
    }
    app_config {
        TEXT key PK
        TEXT value
        TIMESTAMP updated_at
    }
    paragraph_templates {
        TEXT id PK
        TEXT title
        TEXT category
        TEXT content
        INTEGER sort_order
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }
    bench_pairs {
        INTEGER id PK
        TEXT judge1 UK
        TEXT judge2
        TEXT note
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }
    preset_roles {
        INTEGER id PK
        TEXT role UK
        INTEGER sort_order
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }
    recent_files {
        INTEGER id PK
        TEXT file_path UK
        TEXT file_name
        INTEGER file_size
        INTEGER case_count
        TIMESTAMP last_opened
    }
```

### รายละเอียดแต่ละตารางและ Indexes

#### 2.1 `schema_migrations`
บันทึกสถานะการย้ายข้อมูล (One-time Migrations) เพื่อไม่ให้รันซ้ำ
- `name TEXT PRIMARY KEY`
- `migrated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

#### 2.2 `app_config`
เก็บการตั้งค่าแบบ Key-Value ของเครื่อง เช่น ชื่อศาลเริ่มต้น (`default_court_name`), แพลตฟอร์มออนไลน์เริ่มต้น (`default_online_platform`), และสถานะการผ่าน Tutorial (`tut_welcome_wizard`, `tut_step_menu`, `tut_step_import`, `tut_step_table`, `tut_step_doctype`, `tut_step_form`, `tut_step_online_form`)
- `key TEXT PRIMARY KEY`
- `value TEXT NOT NULL`
- `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

#### 2.3 `paragraph_templates`
เก็บคลังข้อความย่อหน้ากระบวนพิจารณาส่วนตัว
- `id TEXT PRIMARY KEY` (รูปแบบเมื่อผู้ใช้สร้างใหม่: `tpl_user_<hex8>`)
- `title TEXT NOT NULL`
- `category TEXT DEFAULT 'ทั่วไป'`
- `content TEXT NOT NULL`
- `sort_order INTEGER DEFAULT 0`
- `created_at / updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- **Indexes**:
  - `idx_template_category ON paragraph_templates(category)`
  - `idx_template_sort ON paragraph_templates(sort_order ASC)`

#### 2.4 `bench_pairs`
เก็บการจับคู่ผู้พิพากษาเจ้าของสำนวน (คนที่ 1) กับองค์คณะ (คนที่ 2)
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `judge1 TEXT NOT NULL UNIQUE`
- `judge2 TEXT NOT NULL`
- `note TEXT DEFAULT ''` (หมายเหตุ/บัลลังก์)
- `created_at / updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- **Index**: `idx_bench_judge1 ON bench_pairs(judge1)`

#### 2.5 `preset_roles`
เก็บรายการปุ่มลัดบทบาทผู้มาศาล (เช่น โจทก์, ทนายโจทก์, จำเลย, ทนายจำเลย)
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `role TEXT NOT NULL UNIQUE`
- `sort_order INTEGER DEFAULT 0`
- `created_at / updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- **Index**: `idx_preset_role_order ON preset_roles(sort_order)`

#### 2.6 `recent_files`
เก็บประวัติไฟล์ Excel ที่เปิดล่าสุด (MRU — เก็บสูงสุด 15 รายการล่าสุด)
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `file_path TEXT NOT NULL UNIQUE` (เก็บเป็น `os.path.abspath`)
- `file_name TEXT NOT NULL`
- `file_size INTEGER DEFAULT 0`
- `case_count INTEGER DEFAULT 0`
- `last_opened TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- **Index**: `idx_recent_files_opened ON recent_files(last_opened DESC)`

---

## 3. ระบบ Migration ข้อมูลเดิม (Legacy Migrations)

1. **ย้ายฐานข้อมูลชื่อเดิม (`jads.db` → `cods.db`)**: ทำงานอัตโนมัติตอน import `storage_service.py` หากยังไม่พบ `cods.db` แต่พบ `jads.db` จะคัดลอกมาเป็น `cods.db`
2. **One-Time Migrations ใน `init_db()`** (บันทึกชื่อลง `schema_migrations`):
   - `app_config_migrated`: นำเข้า `data/app_config.json` แล้วสำรองไฟล์เดิมเป็น `.migrated`
   - `paragraph_templates_migrated`: นำเข้า `data/paragraph_templates.json` แล้วสำรองเป็น `.migrated`
   - `bench_pairs_migrated`: นำเข้า `data/bench_pairs.json` แล้วสำรองเป็น `.migrated`
   - `legacy_seeds_purged`: ลบข้อมูลตัวอย่างเก่า (`tpl_1`..`tpl_7` และชื่อผู้พิพากษาสมมติ 5 รายชื่อ) ครั้งเดียวเพื่อให้การติดตั้งใหม่สะอาด
   - `preset_roles_seeded`: เติมบทบาทเริ่มต้น 4 รายการจาก `constants.PRESET_ROLES` หากตารางว่าง

---

## 4. อัลกอริทึมจับคู่ชื่อผู้พิพากษาอัจฉริยะ (Fuzzy Judge Name Matching)

เนื่องจากในไฟล์ Excel ตารางนัดมักมีคำนำหน้าชื่อไม่ตรงกัน (เช่น `"นายสมชาย ใจดี"` vs `"ท่านสมชาย ใจดี"` vs `"สมชาย ใจดี"`) ระบบจึงมีกลไกเปรียบเทียบชื่อใน `storage_service.py`:

1. **`KNOWN_PREFIXES`** (20 คำนำหน้า/ยศไทย): เช่น `ม.ร.ว.`, `ม.ล.`, `พ.ต.อ.`, `นางสาว`, `น.ส.`, `นาย`, `นาง`, `ท่าน` ฯลฯ
2. **`normalize_judge_name(name)`**: ยุบช่องว่างซ้ำและตัดคำนำหน้าใน `KNOWN_PREFIXES` ออก
3. **`is_name_match(name1, name2)`** คืนค่า `True` เมื่อตรงตามเงื่อนไขใดเงื่อนไขหนึ่ง:
   - ชื่อหลังตัดคำนำหน้าตรงกันทุกตัวอักษร
   - กลุ่มคำ (token set) เท่ากัน หรือเป็น subset ของกันและกัน (เมื่อมีอย่างน้อย 2 คำขึ้นไป)
   - ชื่อหนึ่งเป็น substring ของอีกชื่อหนึ่ง โดยทั้งสองชื่อหลัง normalize ต้องยาวอย่างน้อย 6 ตัวอักษร

---

## 5. สรุป Public API ของ `storage_service.py`

| กลุ่มหน้าที่ | ฟังก์ชันหลัก |
| :--- | :--- |
| **Path & Lifecycle** | `get_app_dir`, `get_bundle_dir`, `resolve_data_dir`, `get_templates_dir`, `get_default_templates_dir`, `get_fonts_dir`, `get_logo_path`, `ensure_data_dir`, `init_db`, `check_and_recover_db`, `get_db_connection`, `get_db` |
| **Paragraph Templates** | `load_templates`, `save_templates`, `reorder_templates`, `add_template`, `update_template`, `delete_template` |
| **System Report Presets** | `ensure_system_report_presets` (สร้าง/ซิงค์ 3 ชุดมาตรฐานระบบที่ลบไม่ได้ลง SQLite), `is_system_template`, `get_system_preset_content`, `restore_system_preset_defaults` (คืนข้อความเริ่มต้นของชุดมาตรฐานระบบ) |
| **Bench Pairs** | `normalize_judge_name`, `is_name_match`, `load_bench_pairs`, `save_bench_pairs`, `clear_all_bench_pairs`, `find_paired_judge`, `save_or_update_pair`, `delete_bench_pair` |
| **Signatory Preset Roles** | `load_preset_roles`, `add_preset_role`, `update_preset_role`, `delete_preset_role`, `clear_all_preset_roles`, `reorder_preset_roles` |
| **App & Court Config** | `load_app_config`, `save_app_config`, `get_default_court_name`, `set_default_court_name`, `get_default_online_platform`, `set_default_online_platform`, `get_online_platforms` |
| **Onboarding / Tutorials** | `is_tutorial_completed`, `mark_tutorial_completed`, `reset_all_tutorials` |
| **Recent Files (MRU)** | `add_recent_file`, `get_recent_files`, `remove_recent_file` (ลบรายการเดียวออกจากประวัติ), `clear_recent_files` |
