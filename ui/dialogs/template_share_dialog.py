"""
Template Share Export & Import Dialog (.cods.zip).
Two-tab modal dialog allowing court officers to export custom templates/settings
as a single shareable package and import packages onto other computers with
conflict preview and automatic Word template backup.
"""

import os
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QRadioButton, QButtonGroup, QListWidget, QListWidgetItem,
    QFrame, QTabWidget, QFileDialog, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt

from constants import SYSTEM_TEMPLATE_IDS
from services import storage_service, template_share_service
from services.icon_service import get_icon, get_pixmap, get_app_logo_pixmap
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_PRIMARY, COLOR_INFO, COLOR_CARD_SURFACE, COLOR_TEXT_SUBTLE


class TemplateShareDialog(BaseModalDialog):
    """Modal dialog for exporting and importing CODS template share packages (.cods.zip)."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        initial_tab: int = 0,
        import_file_path: Optional[str] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("ส่งออก / นำเข้าแพ็กเกจแม่แบบ — CODS")
        self.import_completed: bool = False
        self._inspected_package: Optional[Dict[str, Any]] = None
        self._import_checkboxes: Dict[str, QCheckBox] = {}

        self.init_ui()
        if import_file_path:
            self.tabs.setCurrentIndex(1)
            self.load_import_preview(import_file_path)
        else:
            self.tabs.setCurrentIndex(1 if initial_tab == 1 else 0)
        self.clamp_to_screen(780, 660, min_w=620, min_h=500)

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self.build_header(
            "ส่งออก / นำเข้าแพ็กเกจแชร์แม่แบบ",
            "ส่งต่อแม่แบบย่อหน้า คู่องค์คณะ บทบาทผู้มาศาล และแม่แบบ Word ไปยังเครื่องอื่นในไฟล์เดียว (.cods)",
            icon_name="save",
        ))

        body_wrap = QVBoxLayout()
        body_wrap.setContentsMargins(20, 14, 20, 10)
        body_wrap.setSpacing(10)

        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._build_export_tab(), "ส่งออกแพ็กเกจ (แชร์ให้เครื่องอื่น)")
        self.tabs.addTab(self._build_import_tab(), "นำเข้าแพ็กเกจ (รับจากเครื่องอื่น)")
        body_wrap.addWidget(self.tabs, 1)
        root.addLayout(body_wrap, 1)

        footer, f_lay = self.build_footer()
        btn_close = QPushButton("ปิดหน้าต่าง")
        btn_close.setObjectName("secondaryButton")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.accept)
        f_lay.addStretch()
        f_lay.addWidget(btn_close)
        root.addWidget(footer)

        self.configure_dialog_buttons()

    # =========================================================================
    # TAB 1: EXPORT
    # =========================================================================
    def _build_export_tab(self) -> QWidget:
        tab = QWidget()
        t_lay = QVBoxLayout(tab)
        t_lay.setContentsMargins(12, 12, 12, 12)
        t_lay.setSpacing(12)

        scroll = QScrollArea(tab)
        scroll.setObjectName("borderlessScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(12)

        # Load current local counts
        all_tpls = storage_service.load_templates()
        self._user_templates = [t for t in all_tpls if t["id"] not in SYSTEM_TEMPLATE_IDS]
        sys_presets_count = sum(1 for t in all_tpls if t["id"] in SYSTEM_TEMPLATE_IDS)
        bench_count = len(storage_service.load_bench_pairs())
        roles_count = len(storage_service.load_preset_roles())
        word_files = template_share_service.get_available_word_templates()
        default_court = storage_service.get_default_court_name()

        # Card 1: Granular User Paragraph Templates
        card_tpl = QFrame(content)
        card_tpl.setObjectName("innerGroupFrame")
        ct_lay = QVBoxLayout(card_tpl)
        ct_lay.setContentsMargins(16, 12, 16, 12)
        ct_lay.setSpacing(8)

        tpl_head = QHBoxLayout()
        self.chk_exp_user_tpls = QCheckBox(f"แม่แบบย่อหน้าส่วนตัว ({len(self._user_templates)} รายการ)")
        self.chk_exp_user_tpls.setChecked(bool(self._user_templates))
        self.chk_exp_user_tpls.setEnabled(bool(self._user_templates))
        self.chk_exp_user_tpls.toggled.connect(self._on_exp_user_tpls_master_toggled)
        tpl_head.addWidget(self.chk_exp_user_tpls)
        tpl_head.addStretch()

        self.btn_sel_all_tpl = QPushButton("เลือกทั้งหมด")
        self.btn_sel_all_tpl.setObjectName("secondaryButtonSmall")
        self.btn_sel_all_tpl.setEnabled(bool(self._user_templates))
        self.btn_sel_all_tpl.clicked.connect(lambda: self._set_all_export_tpl_checked(True))
        tpl_head.addWidget(self.btn_sel_all_tpl)

        self.btn_sel_none_tpl = QPushButton("ไม่เลือก")
        self.btn_sel_none_tpl.setObjectName("secondaryButtonSmall")
        self.btn_sel_none_tpl.setEnabled(bool(self._user_templates))
        self.btn_sel_none_tpl.clicked.connect(lambda: self._set_all_export_tpl_checked(False))
        tpl_head.addWidget(self.btn_sel_none_tpl)
        ct_lay.addLayout(tpl_head)

        self.list_exp_tpls = QListWidget()
        self.list_exp_tpls.setMaximumHeight(140)
        if self._user_templates:
            for tpl in self._user_templates:
                cat = tpl.get("category", "ทั่วไป")
                item = QListWidgetItem(f"[{cat}] {tpl['title']}")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setData(Qt.ItemDataRole.UserRole, tpl["id"])
                self.list_exp_tpls.addItem(item)
        else:
            empty_item = QListWidgetItem("ยังไม่มีแม่แบบย่อหน้าส่วนตัวที่สร้างเพิ่มเติม")
            empty_item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_exp_tpls.addItem(empty_item)
        ct_lay.addWidget(self.list_exp_tpls)
        lay.addWidget(card_tpl)

        # Card 2: Other Shareable Categories
        card_other = QFrame(content)
        card_other.setObjectName("innerGroupFrame")
        co_lay = QVBoxLayout(card_other)
        co_lay.setContentsMargins(16, 12, 16, 12)
        co_lay.setSpacing(8)

        lbl_other = QLabel("ข้อมูลแม่แบบและการตั้งค่าอื่นที่ต้องการแนบในแพ็กเกจ")
        lbl_other.setObjectName("cardSubTitle")
        co_lay.addWidget(lbl_other)

        self.chk_exp_sys_presets = QCheckBox(
            f"แม่แบบระบบ 3 ปุ่มด่วน (ลดค่าทนาย, ลดค่าทนายและค่าใช้จ่ายฯ, ทำยอมก่อนวันนัด) — {sys_presets_count} รายการ"
        )
        self.chk_exp_sys_presets.setChecked(True)
        co_lay.addWidget(self.chk_exp_sys_presets)

        self.chk_exp_bench = QCheckBox(f"คู่องค์คณะผู้พิพากษา ({bench_count} คู่)")
        self.chk_exp_bench.setChecked(bench_count > 0)
        self.chk_exp_bench.setEnabled(bench_count > 0)
        co_lay.addWidget(self.chk_exp_bench)

        self.chk_exp_roles = QCheckBox(f"ปุ่มลัดบทบาทผู้มาศาล ({roles_count} รายการ)")
        self.chk_exp_roles.setChecked(roles_count > 0)
        self.chk_exp_roles.setEnabled(roles_count > 0)
        co_lay.addWidget(self.chk_exp_roles)

        court_hint = f" ({default_court})" if default_court else ""
        self.chk_exp_court = QCheckBox(f"ตั้งค่าชื่อศาลเริ่มต้นและแพลตฟอร์มออนไลน์{court_hint}")
        self.chk_exp_court.setChecked(bool(default_court))
        co_lay.addWidget(self.chk_exp_court)

        self.chk_exp_word = QCheckBox(f"ไฟล์แม่แบบเอกสาร Word (.docx) ({len(word_files)} ไฟล์)")
        self.chk_exp_word.setChecked(bool(word_files))
        self.chk_exp_word.setEnabled(bool(word_files))
        co_lay.addWidget(self.chk_exp_word)

        lbl_privacy = QLabel(
            "หมายเหตุ: เพื่อความเป็นส่วนตัว ระบบจะไม่ส่งออกชื่อ-ตำแหน่งเจ้าหน้าที่ผู้รายงาน "
            "และไม่ส่งออกประวัติการเปิดไฟล์ของเครื่องนี้"
        )
        lbl_privacy.setObjectName("helperText")
        lbl_privacy.setWordWrap(True)
        co_lay.addWidget(lbl_privacy)

        lay.addWidget(card_other)
        lay.addStretch()

        scroll.setWidget(content)
        t_lay.addWidget(scroll, 1)

        # Bottom Export Action
        bar = QHBoxLayout()
        bar.addStretch()
        self.btn_do_export = QPushButton("ส่งออกเป็นไฟล์ (.cods)")
        self.btn_do_export.setObjectName("primaryButtonLarge")
        self.btn_do_export.setIcon(get_icon("save", color=COLOR_CARD_SURFACE, size=16))
        self.btn_do_export.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_do_export.clicked.connect(self.handle_export)
        bar.addWidget(self.btn_do_export)
        t_lay.addLayout(bar)
        return tab

    def _on_exp_user_tpls_master_toggled(self, checked: bool):
        self.list_exp_tpls.setEnabled(checked)
        self.btn_sel_all_tpl.setEnabled(checked and bool(self._user_templates))
        self.btn_sel_none_tpl.setEnabled(checked and bool(self._user_templates))

    def _set_all_export_tpl_checked(self, checked: bool):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.list_exp_tpls.count()):
            item = self.list_exp_tpls.item(i)
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                item.setCheckState(state)

    def _get_selected_export_template_ids(self) -> List[str]:
        if not self.chk_exp_user_tpls.isChecked():
            return []
        ids: List[str] = []
        for i in range(self.list_exp_tpls.count()):
            item = self.list_exp_tpls.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                tid = item.data(Qt.ItemDataRole.UserRole)
                if tid:
                    ids.append(str(tid))
        return ids

    def handle_export(self):
        options = {
            "selected_template_ids": self._get_selected_export_template_ids(),
            "include_system_presets": self.chk_exp_sys_presets.isChecked(),
            "include_bench_pairs": self.chk_exp_bench.isChecked(),
            "include_preset_roles": self.chk_exp_roles.isChecked(),
            "include_court_settings": self.chk_exp_court.isChecked(),
            "include_word_templates": self.chk_exp_word.isChecked(),
        }

        if not any([
            options["selected_template_ids"],
            options["include_system_presets"],
            options["include_bench_pairs"],
            options["include_preset_roles"],
            options["include_court_settings"],
            options["include_word_templates"],
        ]):
            QMessageBox.warning(self, "ยังไม่ได้เลือกรายการ", "กรุณาเลือกข้อมูลอย่างน้อย 1 รายการก่อนส่งออก")
            return

        default_name = template_share_service.get_default_export_filename()
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "บันทึกแพ็กเกจแชร์แม่แบบ (.cods)",
            default_name,
            "CODS Template Package (*.cods)",
        )
        if not save_path:
            return
        if not save_path.lower().endswith(".cods"):
            save_path += ".cods"

        try:
            res = template_share_service.export_share_package(save_path, options)
            c = res["counts"]
            lines = [
                f"ส่งออกแพ็กเกจเรียบร้อยแล้ว:\n{save_path}\n",
                f"• แม่แบบย่อหน้าส่วนตัว: {c['paragraph_templates']} รายการ",
                f"• แม่แบบระบบ 3 ปุ่มด่วน: {c['system_presets']} รายการ",
                f"• คู่องค์คณะผู้พิพากษา: {c['bench_pairs']} คู่",
                f"• บทบาทผู้มาศาล: {c['preset_roles']} รายการ",
                f"• ตั้งค่าศาลและแพลตฟอร์ม: {'รวมอยู่ด้วย' if c['court_settings'] else 'ไม่ได้แนบ'}",
                f"• แม่แบบ Word (.docx): {c['word_templates']} ไฟล์",
            ]
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("ส่งออกแพ็กเกจสำเร็จ")
            msg.setText("\n".join(lines))
            btn_open = msg.addButton("เปิดโฟลเดอร์ไฟล์", QMessageBox.ButtonRole.ActionRole)
            btn_ok = msg.addButton("ปิด", QMessageBox.ButtonRole.AcceptRole)
            msg.setDefaultButton(btn_ok)
            msg.exec()
            if msg.clickedButton() == btn_open:
                storage_service.reveal_file_in_explorer(save_path)
        except Exception as e:
            QMessageBox.critical(self, "ส่งออกไม่สำเร็จ", f"ไม่สามารถสร้างไฟล์แพ็กเกจได้:\n{str(e)}")

    # =========================================================================
    # TAB 2: IMPORT
    # =========================================================================
    def _build_import_tab(self) -> QWidget:
        tab = QWidget()
        t_lay = QVBoxLayout(tab)
        t_lay.setContentsMargins(12, 12, 12, 12)
        t_lay.setSpacing(12)

        # File Picker Row with CODS App Logo
        picker_card = QFrame(tab)
        picker_card.setObjectName("innerGroupFrame")
        p_lay = QHBoxLayout(picker_card)
        p_lay.setContentsMargins(14, 12, 14, 12)
        p_lay.setSpacing(10)

        lbl_file_logo = QLabel()
        lbl_file_logo.setFixedSize(28, 28)
        lbl_file_logo.setPixmap(get_app_logo_pixmap(size=26))
        lbl_file_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        p_lay.addWidget(lbl_file_logo)

        self.lbl_import_file = QLabel("ยังไม่ได้เลือกไฟล์แพ็กเกจ (.cods)")
        self.lbl_import_file.setObjectName("helperText")
        self.lbl_import_file.setWordWrap(True)
        p_lay.addWidget(self.lbl_import_file, 1)

        btn_pick = QPushButton("เลือกไฟล์แพ็กเกจ (.cods)")
        btn_pick.setObjectName("secondaryButton")
        btn_pick.setIcon(get_icon("folder-open", color=COLOR_PRIMARY, size=15))
        btn_pick.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_pick.clicked.connect(self.handle_browse_import_file)
        p_lay.addWidget(btn_pick)
        t_lay.addWidget(picker_card)

        # Scrollable Preview Area so checkboxes & radio buttons never clip
        self.import_scroll = QScrollArea(tab)
        self.import_scroll.setObjectName("borderlessScrollArea")
        self.import_scroll.setWidgetResizable(True)
        self.import_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        import_scroll_body = QWidget()
        isb_lay = QVBoxLayout(import_scroll_body)
        isb_lay.setContentsMargins(0, 0, 6, 0)
        isb_lay.setSpacing(12)

        self.import_preview_card = QFrame(import_scroll_body)
        self.import_preview_card.setObjectName("innerGroupFrame")
        ip_lay = QVBoxLayout(self.import_preview_card)
        ip_lay.setContentsMargins(16, 14, 16, 14)
        ip_lay.setSpacing(10)

        # Manifest Info Banner
        meta_banner = QFrame(self.import_preview_card)
        meta_banner.setObjectName("statusBannerInfo")
        mb_lay = QHBoxLayout(meta_banner)
        mb_lay.setContentsMargins(12, 10, 12, 10)
        mb_lay.setSpacing(10)
        mb_ic = QLabel()
        mb_ic.setPixmap(get_pixmap("info", color=COLOR_INFO, size=18))
        mb_ic.setFixedSize(20, 20)
        mb_lay.addWidget(mb_ic, 0, Qt.AlignmentFlag.AlignTop)
        self.lbl_pkg_meta = QLabel("")
        self.lbl_pkg_meta.setWordWrap(True)
        mb_lay.addWidget(self.lbl_pkg_meta, 1)
        ip_lay.addWidget(meta_banner)

        cat_head = QHBoxLayout()
        lbl_pick_cat = QLabel("เลือกหมวดข้อมูลที่ต้องการนำเข้าสู่เครื่องนี้:")
        lbl_pick_cat.setObjectName("cardSubTitle")
        cat_head.addWidget(lbl_pick_cat)
        cat_head.addStretch()

        self.btn_imp_sel_all = QPushButton("เลือกทั้งหมด")
        self.btn_imp_sel_all.setObjectName("secondaryButtonSmall")
        self.btn_imp_sel_all.clicked.connect(lambda: self._set_all_import_cats_checked(True))
        cat_head.addWidget(self.btn_imp_sel_all)

        self.btn_imp_sel_none = QPushButton("ไม่เลือก")
        self.btn_imp_sel_none.setObjectName("secondaryButtonSmall")
        self.btn_imp_sel_none.clicked.connect(lambda: self._set_all_import_cats_checked(False))
        cat_head.addWidget(self.btn_imp_sel_none)
        ip_lay.addLayout(cat_head)

        self._import_checkboxes = {}
        cat_defs = [
            ("paragraph_templates", "แม่แบบย่อหน้าส่วนตัว"),
            ("system_presets", "แม่แบบระบบ 3 ปุ่มด่วน"),
            ("bench_pairs", "คู่องค์คณะผู้พิพากษา"),
            ("preset_roles", "ปุ่มลัดบทบาทผู้มาศาล"),
            ("court_settings", "ตั้งค่าชื่อศาลและแพลตฟอร์มออนไลน์"),
            ("word_templates", "ไฟล์แม่แบบเอกสาร Word (.docx)"),
        ]
        for key, title in cat_defs:
            chk = QCheckBox(title)
            chk.setCursor(Qt.CursorShape.PointingHandCursor)
            chk.toggled.connect(self._update_import_button_state)
            self._import_checkboxes[key] = chk
            ip_lay.addWidget(chk)

        # Conflict Mode Radio Buttons
        lbl_conflict = QLabel("การจัดการเมื่อพบรายการชื่อซ้ำกับข้อมูลเดิมในเครื่อง:")
        lbl_conflict.setObjectName("cardSubTitle")
        ip_lay.addSpacing(6)
        ip_lay.addWidget(lbl_conflict)

        self.conflict_group = QButtonGroup(self)
        self.rad_skip = QRadioButton("รวมกับของเดิม — ข้ามรายการชื่อซ้ำ (แนะนำ)")
        self.rad_skip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rad_skip.setChecked(True)
        self.rad_overwrite = QRadioButton("เขียนทับรายการชื่อซ้ำ (สำรองไฟล์ Word เดิมลง templates/backup/ อัตโนมัติ)")
        self.rad_overwrite.setCursor(Qt.CursorShape.PointingHandCursor)
        self.conflict_group.addButton(self.rad_skip)
        self.conflict_group.addButton(self.rad_overwrite)
        ip_lay.addWidget(self.rad_skip)
        ip_lay.addWidget(self.rad_overwrite)

        self.import_preview_card.setVisible(False)
        isb_lay.addWidget(self.import_preview_card)
        isb_lay.addStretch()

        self.import_scroll.setWidget(import_scroll_body)
        t_lay.addWidget(self.import_scroll, 1)

        # Bottom Import Action
        imp_bar = QHBoxLayout()
        imp_bar.addStretch()
        self.btn_do_import = QPushButton("ยืนยันการนำเข้าข้อมูล")
        self.btn_do_import.setObjectName("primaryButtonLarge")
        self.btn_do_import.setIcon(get_icon("check", color=COLOR_CARD_SURFACE, size=16))
        self.btn_do_import.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_do_import.setEnabled(False)
        self.btn_do_import.clicked.connect(self.handle_import)
        imp_bar.addWidget(self.btn_do_import)
        t_lay.addLayout(imp_bar)
        return tab

    def _set_all_import_cats_checked(self, checked: bool):
        for chk in self._import_checkboxes.values():
            if chk.isEnabled():
                chk.setChecked(checked)

    def handle_browse_import_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "เลือกไฟล์แพ็กเกจแชร์แม่แบบ (.cods)",
            "",
            "CODS Template Package (*.cods *.cods.zip *.zip)",
        )
        if file_path:
            self.load_import_preview(file_path)

    def load_import_preview(self, file_path: str) -> bool:
        """Inspect package and populate the preview checklist & duplicate counts."""
        try:
            info = template_share_service.inspect_share_package(file_path)
        except Exception as e:
            QMessageBox.warning(self, "ไม่สามารถเปิดไฟล์แพ็กเกจได้", str(e))
            self._inspected_package = None
            self.import_preview_card.setVisible(False)
            self.btn_do_import.setEnabled(False)
            return False

        self._inspected_package = info
        self.lbl_import_file.setText(os.path.basename(file_path))
        self.lbl_import_file.setToolTip(file_path)

        court = info.get("source_court") or "ไม่ระบุศาล"
        exp_at = info.get("exported_at") or "-"
        ver = info.get("app_version") or "-"
        self.lbl_pkg_meta.setText(f"ต้นทาง: {court}  •  วันที่ส่งออก: {exp_at}  •  CODS รุ่น {ver}")

        labels_map = {
            "paragraph_templates": ("แม่แบบย่อหน้าส่วนตัว", "รายการ"),
            "system_presets": ("แม่แบบระบบ 3 ปุ่มด่วน", "รายการ"),
            "bench_pairs": ("คู่องค์คณะผู้พิพากษา", "คู่"),
            "preset_roles": ("ปุ่มลัดบทบาทผู้มาศาล", "รายการ"),
            "court_settings": ("ตั้งค่าชื่อศาลและแพลตฟอร์มออนไลน์", "ชุด"),
            "word_templates": ("ไฟล์แม่แบบเอกสาร Word (.docx)", "ไฟล์"),
        }

        cats = info["categories"]
        for key, chk in self._import_checkboxes.items():
            title, unit = labels_map[key]
            total = int(cats[key]["total"])
            dups = int(cats[key]["duplicates"])
            if total > 0:
                dup_txt = f" — ซ้ำกับของเดิม {dups} {unit}" if dups > 0 else " — ใหม่ทั้งหมด"
                chk.setText(f"{title}: {total} {unit}{dup_txt}")
                chk.setEnabled(True)
                chk.setChecked(True)
            else:
                chk.setText(f"{title}: ไม่มีข้อมูลในแพ็กเกจนี้")
                chk.setEnabled(False)
                chk.setChecked(False)

        self.import_preview_card.setVisible(True)
        self._update_import_button_state()
        return True

    def _update_import_button_state(self):
        has_pkg = self._inspected_package is not None
        any_checked = any(chk.isEnabled() and chk.isChecked() for chk in self._import_checkboxes.values())
        self.btn_do_import.setEnabled(has_pkg and any_checked)

    def handle_import(self):
        if not self._inspected_package:
            return
        selected = {k: (chk.isEnabled() and chk.isChecked()) for k, chk in self._import_checkboxes.items()}
        conflict_mode = "overwrite" if self.rad_overwrite.isChecked() else "skip"

        try:
            res = template_share_service.import_share_package(
                self._inspected_package["package_path"],
                selected,
                conflict_mode=conflict_mode,
            )
            self.import_completed = True
            lines = [
                "นำเข้าแพ็กเกจแม่แบบเรียบร้อยแล้ว\n",
                f"• เพิ่มใหม่: {res['added']} รายการ",
                f"• อัปเดต / เขียนทับ: {res['updated']} รายการ",
                f"• ข้ามรายการซ้ำ: {res['skipped']} รายการ",
            ]
            if res.get("backed_up_files"):
                lines.append(f"• สำรองแม่แบบ Word เดิมไว้ใน templates/backup/ จำนวน {len(res['backed_up_files'])} ไฟล์")
            if res.get("warnings"):
                lines.append("\nคำเตือน:\n" + "\n".join(f"• {w}" for w in res["warnings"]))
            QMessageBox.information(self, "นำเข้าแพ็กเกจสำเร็จ", "\n".join(lines))
            # Refresh preview counts after import
            self.load_import_preview(self._inspected_package["package_path"])
        except Exception as e:
            QMessageBox.critical(self, "นำเข้าไม่สำเร็จ", f"เกิดข้อผิดพลาดระหว่างนำเข้าข้อมูล:\n{str(e)}")
