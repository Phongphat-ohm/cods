"""
Central Constants for CODS (Court Official Document System)
Provides standardized court case types, attendee roles, and judicial sorting weights.
"""

APP_NAME = "CODS"
APP_FULL_NAME = "CODS - Court Official Document System"
APP_SUBTITLE = "ระบบจัดทำรายงานกระบวนพิจารณาและคำพิพากษาตามยอม"
APP_VERSION = "2.0 Test version"
APP_RELEASE_DATE = "20 ธันวาคม 2569"
APP_ORGANIZATION = "Court of Justice (ศาลยุติธรรม)"
APP_OFFLINE_COMPLIANCE = "100% Offline & Air-Gapped Certified"

APP_CHANGELOG = [
    {
        "version": "2.0 Test version",
        "date": "20 ธันวาคม 2569",
        "highlights": [
            "เพิ่มรองรับรายงานเจ้าหน้าที่ (Form 23 / OfficerReportFormPage) พร้อมแถบสลับประเภทเอกสารด่วน (DocTypeQuickSwitchBar) ในหัวหน้าฟอร์ม Step 4",
            "ขยายหน้าฟอร์มเป็นวิซาร์ด 4 ส่วน พร้อมหน้าสรุปข้อมูลแบบ Inline (InlineDocumentSummaryWidget) และข้าม Modal ยืนยันซ้ำเมื่อกดสร้างจากแท็บสรุป",
            "เพิ่มระบบส่งออก/นำเข้าแพ็กเกจแชร์แม่แบบ (.cods) แบบ Offline พร้อมลงทะเบียน File Association และเปิดไฟล์ผ่าน IPC",
            "เพิ่ม System Report Presets 3 ชุดมาตรฐานระบบที่ป้องกันการลบ และกลไก Word XML Mutation สำหรับรายงานกระบวนพิจารณา",
            "ปรับสถาปัตยกรรม Startup Pipeline ใหม่ (StartupRunner + startup_service) ตรวจสอบ/กู้คืนฐานข้อมูล SQLite ก่อนสร้าง Schema และกู้คืนแม่แบบ Word ที่หายไปอัตโนมัติ",
            "ปรับปรุงคอนทราสต์ Scrollbar ตามเกณฑ์ WCAG 2.1 AA, ยุบรวมคลาสฐาน (BaseFormPage, BaseModalDialog, BaseSignatoriesManager) และแยกบริการสรุปเอกสาร (doc_summary_service)",
            "ปรับชุดทดสอบอัตโนมัติให้แยกสภาพแวดล้อม DB/Registry และผ่านการตรวจสอบทั้งหมด 78/78 เทสต์ (Test version)"
        ]
    },
    {
        "version": "1.4",
        "date": "18 ตุลาคม 2569",
        "highlights": [
            "สถาปัตยกรรม Modular Component Architecture แยกหน้าแบบฟอร์มออกเป็นคอมโพเนนต์อิสระ (CaseInfo, BenchPairing, CompromiseDetails, Paragraphs, DynamicVariables)",
            "ระบบกล่องกรอกตัวแปรเฉพาะทาง (Typed Variable Inputs): ปฏิทินไทย (DatePicker), เวลานัด (Time), ตัวเลข/เงิน (Number/Money), ตัวเลือก (Select)",
            "ระบบชิปตัวแปรไดนามิก (Dynamic Variable Chips) ใต้การ์ดย่อหน้า พร้อมเมนูกำหนดตัวแปรและไฮไลต์ในตัวแก้ไขข้อความ",
            "ระบบกู้คืนแม่แบบเอกสารฉุกเฉิน (Template Recovery System) พร้อมชุดแม่แบบมาตรฐาน default_templates ในตัวติดตั้ง",
            "ปรับปรุงความเร็วและประสิทธิภาพของระบบ พร้อมการป้องกันการเขียนทับข้อมูลคดีเดิม 100%"
        ]
    },
    {
        "version": "1.3.1",
        "date": "17 ตุลาคม 2569",
        "highlights": [
            "เพิ่มระบบตรวจสอบความสมบูรณ์ของแม่แบบเอกสาร Word (.docx) ตรวจหาตัวแปรที่ขาดหายไปและข้อผิดพลาดไวยากรณ์อย่างละเอียด",
            "เพิ่มระบบกู้คืนแม่แบบ Word (Template Recovery) ดึงไฟล์แม่แบบต้นฉบับของโปรแกรมมาใช้ พร้อมสำรองไฟล์เดิมอัตโนมัติ",
            "เพิ่มระบบกู้คืน Template ย่อหน้าข้อความกระบวนพิจารณาเริ่มต้น (7 รายการมาตรฐาน)",
            "เพิ่มปุ่มตรวจสอบ/กู้คืนแม่แบบในหน้าจัดทำเอกสารปกติ, รายงานออนไลน์ และหน้าต่างตั้งค่าข้อมูลพื้นฐาน",
            "เปลี่ยนชื่อเมนูและหัวข้อ 'ตั้งค่าชื่อศาลเริ่มต้น' เป็น 'ตั้งค่าข้อมูลพื้นฐาน' ให้ครอบคลุมทุกการตั้งค่า"
        ]
    },
    {
        "version": "1.3",
        "date": "17 ตุลาคม 2569",
        "highlights": [
            "เพิ่มระบบออกรายงานกระบวนพิจารณาแบบออนไลน์ (Electronic Hearing Report) พร้อมแม่แบบเฉพาะ",
            "ระบบเลือกแพลตฟอร์มการประชุมทางจอภาพ (Google Meet, Zoom, Cisco Webex, MS Teams) พร้อมตั้งค่าเริ่มต้นประจำศาล",
            "ระบุสถานะ 'ออนไลน์' รายบุคคลท้ายชื่อคู่ความ พร้อมสรุปข้อความทางไวยากรณ์ศาลและช่องลงลายมือชื่อที่ถูกต้อง",
            "แก้ไขการจัดระยะย่อหน้าบรรทัดแรก (First Line Indent 72pt) และการกระจายแบบไทย (thaiDistribute) สวยงามสมบูรณ์",
            "ปรับปรุงช่อง Checkbox ออนไลน์ให้มีขนาดใหญ่ขึ้น ชัดเจน และคลิกได้ทั่วทั้งพื้นที่ของ Component",
            "ปรับปรุงหน้าเลือกประเภทเอกสาร ให้เลือกได้เฉพาะการกดปุ่มโดยตรง และแสดงกรอบเน้นเฉพาะตอน Hover"
        ]
    },
    {
        "version": "1.2.1",
        "date": "16 ตุลาคม 2569",
        "highlights": [
            "แก้ไขข้อผิดพลาด NameError: 'QApplication' ตอนอัปโหลดไฟล์ตารางนัด Excel",
            "กู้คืนและปรับปรุงโครงสร้าง XML ไฟล์แม่แบบรายงานกระบวนพิจารณาให้เปิดกับ Microsoft Word ได้อย่างสมบูรณ์",
            "ปรับระยะห่างหลังชื่อผู้พิพากษาเจ้าของสำนวนกับคำว่า 'บันทึก/อ่าน' ให้เว้นวรรค 1 เคาะอย่างถูกต้อง",
            "ปรับปรุงระบบคีย์ลัด Ctrl+S, F5 และ PageDown ให้รองรับการสร้างทั้งรายงานกระบวนฯ และคำพิพากษาตามยอมอย่างถูกต้อง",
            "เพิ่มคีย์ลัดลูกศรซ้าย/ขวา และ Enter ในขั้นตอนเลือกประเภทเอกสาร"
        ]
    },
    {
        "version": "1.2.0",
        "date": "15 ตุลาคม 2569",
        "highlights": [
            "หน้าต่าง Loading Screen (Splash Screen) ธีมสว่างศาลยุติธรรม (Judicial White Theme) แสดงผลรวดเร็วทันที",
            "สถาปัตยกรรม Asynchronous Phased Loader เปิดระบบและอัปเดตแถบเปอร์เซ็นต์อย่างนุ่มนวล",
            "ระบบความปลอดภัยตอนถอนการติดตั้ง (Uninstall) ยืนยันก่อนลบและเลือกได้ว่าจะเก็บหรือลบข้อมูลคดี",
            "แยกสถาปัตยกรรม Ultra-Fast Bootstrapper ลดเวลาเริ่มระบบให้ตอบสนองทันที (< 150ms)"
        ]
    },
    {
        "version": "1.1.0",
        "date": "14 ตุลาคม 2569",
        "highlights": [
            "ระบบตัวติดตั้ง Inno Setup รองรับโหมด Maintenance (Update / Repair / Uninstall)",
            "เพิ่มหน้าต่างเกี่ยวกับโปรแกรม (About CODS) พร้อมปุ่มลัดเปิดโฟลเดอร์ data/ และ templates/",
            "แสดงผลหมายเลขเวอร์ชันชัดเจนทั่วทั้งระบบ (Title Bar, Sidebar, Dashboard)",
            "ปรับปรุงสคริปต์คอมไพล์ build_installer.py รองรับ Unicode 100% ปลอดภัยต่อโฟลเดอร์ภาษาไทย",
            "ระบบปกป้องฐานข้อมูลคดี SQLite ไม่ให้ถูกเขียนทับหรือสูญหายในทุกกรณี"
        ]
    },
    {
        "version": "1.0.0",
        "date": "12 ตุลาคม 2569",
        "highlights": [
            "ระบบประมวลผลตารางนัด Excel (.xlsx) และจับคู่หัวตารางอัตโนมัติ",
            "สร้างเอกสารรายงานกระบวนพิจารณา Word (.docx) ตามแบบพิมพ์ ๒๒ แบบออฟไลน์ 100%",
            "ระบบบันทึกและจับคู่คู่องค์คณะผู้พิพากษาอัตโนมัติ (Bench Pairing)",
            "คลังข้อความแม่แบบย่อหน้าส่วนตัว (Personal Paragraph Templates)",
            "ระบบจัดลำดับและบทบาทผู้มาศาลตามธรรมเนียมปฏิบัติของศาลยุติธรรม",
            "ชุดฟอนต์ Kanit TTF และธีมราชการศาลทางการ (Official Judicial Theme)"
        ]
    }
]

DEFAULT_CASE_TYPES = [
    "ผบ.",
    "ผบ. (ผู้บริโภค)",
    "แพ่ง",
    "แพ่งสามัญ",
    "มโนสาเร่",
    "ไม่มีข้อยุ่งยาก",
    "อาญา",
    "อาญาสามัญ",
    "จัดการมรดก",
    "ล้มละลาย",
    "ฟื้นฟูกิจการ",
    "แรงงาน",
    "ภาษีอากร",
    "ทรัพย์สินทางปัญญาและการค้าระหว่างประเทศ",
    "เยาวชนและครอบครัว",
    "คุ้มครองสิทธิ",
    "คำร้อง/คำขอทั่วไป",
    "ไกล่เกลี่ยข้อพิพาท",
    "ชันสูตรพลิกศพ",
]

# Seed roles for the attendee quick-add chips (users add the rest themselves)
PRESET_ROLES = [
    "โจทก์",
    "ทนายโจทก์",
    "จำเลย",
    "ทนายจำเลย",
]

# Canonical sorting weights based on Court of Justice (COJ) tradition
ROLE_WEIGHTS = {
    "พนักงานอัยการ": 1,
    "โจทก์": 2,
    "ทนายโจทก์": 3,
    "ผู้รับมอบอำนาจโจทก์": 4,
    "ผู้รับมอบฉันทะโจทก์": 5,
    "พยานโจทก์": 6,
    "ผู้ร้อง": 7,
    "ทนายผู้ร้อง": 8,
    "จำเลย": 10,
    "จำเลยที่ 1": 11,
    "จำเลยที่ 2": 12,
    "ทนายจำเลย": 13,
    "ผู้รับมอบอำนาจจำเลย": 14,
    "ผู้รับมอบฉันทะจำเลย": 15,
    "พยานจำเลย": 16,
    "ผู้คัดค้าน": 17,
    "ทนายผู้คัดค้าน": 18,
    "เจ้าพนักงานคดี": 20,
    "ล่าม": 25,
}

# Standard online meeting platforms for electronic court hearings
DEFAULT_ONLINE_PLATFORMS = [
    "Google Meet",
    "Zoom",
    "Cisco Webex",
    "Microsoft Teams",
    "Jitsi Meet",
    "Webex Meetings",
]

# Standard reporting officer positions for Form 23 (รายงานเจ้าหน้าที่)
COMMON_OWNER_POSITIONS = [
    "นิติกร",
    "นิติกรปฏิบัติการ",
    "นิติกรชำนาญการ",
    "เจ้าพนักงานศาลยุติธรรมปฏิบัติการ",
    "เจ้าพนักงานศาลยุติธรรมชำนาญการ",
    "เจ้าพนักงานคดี",
]

# Protected system paragraph presets for Step 4 Onsite & Online Proceedings Reports.
# These templates are always present in SQLite (cannot be deleted, but users can edit their content).
SYSTEM_REPORT_PRESETS = [
    {
        "id": "sys_reduce_attorney_fee",
        "key": "reduce_attorney_fee",
        "title": "ลดค่าทนาย",
        "category": "แม่แบบระบบ",
        "content": (
            "จำเลยแถลงเพิ่มเติมว่า ในส่วนค่าทนายความนั้นสูงเกินไป ขอให้ศาลพิจารณาปรับลดค่าทนายความให้ "
            "สอบโจทก์แล้วแถลงว่า ขอให้อยู่ในดุลพินิจของศาล จึงกำหนดค่าทนายความให้จำนวน {{จำนวนเงิน:number}} บาท "
            "โดยคู่ความได้ลงลายมือชื่อแก้ไขสัญญาประนีประนอมยอมความแล้ว"
        ),
        "default_vars": {"จำนวนเงิน": "3,000"},
        "placement_badge": "แทรกหลังย่อหน้าตกลงกันได้",
    },
    {
        "id": "sys_reduce_attorney_and_cost",
        "key": "reduce_attorney_and_cost",
        "title": "ลดค่าทนายและค่าใช้จ่ายในการดำเนินคดี",
        "category": "แม่แบบระบบ",
        "content": (
            "จำเลยแถลงเพิ่มเติมว่า ในส่วนค่าใช้จ่ายในการดำเนินคดีและค่าทนายความนั้นสูงเกินไป "
            "ขอให้ศาลพิจารณาปรับลดค่าใช้จ่ายในการดำเนินคดีและค่าทนายความให้ "
            "สอบโจทก์แล้วแถลงว่า ขอให้อยู่ในดุลพินิจของศาล "
            "จึงกำหนดค่าใช้จ่ายในการดำเนินคดีและค่าทนายความให้รวม {{จำนวนเงิน:number}} บาท "
            "โดยคู่ความได้ลงลายมือชื่อแก้ไขสัญญาประนีประนอมยอมความแล้ว"
        ),
        "default_vars": {"จำนวนเงิน": "3,000"},
        "placement_badge": "แทรกหลังย่อหน้าตกลงกันได้",
    },
    {
        "id": "sys_compromise_before_hearing",
        "key": "compromise_before_hearing",
        "title": "ทำยอมก่อนวันนัด",
        "category": "แม่แบบระบบ",
        "content": (
            "วันนี้ {{attendees_summary}} พร้อมกับยื่นคำร้องขอให้ศาลออกนั่งพิจารณาก่อนวันนัด "
            "เพื่อพิจารณาสัญญาประนีประนอมยอมความ ศาลเรียกคู่ความเข้าห้องพิจารณา"
        ),
        "default_vars": {},
        "closing_text": "ยกเลิกวันนัดเดิม./ อ่านแล้ว",
        "placement_badge": "แทนที่ย่อหน้าแรกและย่อหน้าสุดท้าย",
    },
]

SYSTEM_TEMPLATE_IDS = {p["id"] for p in SYSTEM_REPORT_PRESETS}
SYSTEM_PRESET_BY_ID = {p["id"]: p for p in SYSTEM_REPORT_PRESETS}
SYSTEM_PRESET_BY_KEY = {p["key"]: p for p in SYSTEM_REPORT_PRESETS}


