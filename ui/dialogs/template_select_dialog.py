"""
Template Select Dialog Component
Quickly search, preview, and select a paragraph template.
"""

import re
from typing import Optional

from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QListWidget, QListWidgetItem,
    QComboBox, QFrame, QSplitter, QMessageBox
)
from PySide6.QtCore import Qt

from services import storage_service
from services.icon_service import get_icon
from services.template_variable_service import parse_variable_tag
from ui.components.template_chip_highlighter import format_text_as_chips_html
from ui.dialogs.base_dialog import BaseModalDialog
from ui.theme import COLOR_PRIMARY, COLOR_CARD_SURFACE


class TemplateSelectDialog(BaseModalDialog):
    """Dialog to quickly search, preview, and select a paragraph template."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("เลือกแม่แบบย่อหน้า - CODS")
        self.clamp_to_screen(860, 580, min_w=680, min_h=440)
        self.selected_content: Optional[str] = None
        self.templates = storage_service.load_templates()
        self.filtered_templates = []
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.btn_manage = QPushButton("จัดการแม่แบบ")
        self.btn_manage.setObjectName("secondaryButtonSmall")
        self.btn_manage.setIcon(get_icon("settings", color=COLOR_PRIMARY, size=14))
        self.btn_manage.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_manage.clicked.connect(self.open_manager)

        header = self.build_header(
            "คลังแม่แบบย่อหน้า",
            "เลือกข้อความสำเร็จรูปเพื่อนำไปแทรกในย่อหน้ากระบวนพิจารณา",
            icon_name="clipboard-list",
            right_widget=self.btn_manage,
        )
        root.addWidget(header)

        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 14)
        body.setSpacing(12)

        # Search Bar & Filter
        search_bar = QHBoxLayout()
        search_bar.setSpacing(10)
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("ค้นหาแม่แบบ (ชื่อ หรือ เนื้อหา)...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.filter_templates)
        self.txt_search.returnPressed.connect(self.accept_selection)
        search_bar.addWidget(self.txt_search, 2)

        self.cmb_category = QComboBox()
        self.cmb_category.currentTextChanged.connect(self.filter_templates)
        search_bar.addWidget(self.cmb_category, 1)
        body.addLayout(search_bar)

        # Splitter: List & Preview
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_widget = QFrame()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(6)

        lbl_list = QLabel("รายการแม่แบบย่อหน้า")
        lbl_list.setObjectName("fieldLabel")
        left_layout.addWidget(lbl_list)

        self.list_widget = QListWidget()
        self.list_widget.currentRowChanged.connect(self.on_item_selected)
        self.list_widget.itemDoubleClicked.connect(lambda: self.accept_selection())
        left_layout.addWidget(self.list_widget, 1)
        splitter.addWidget(left_widget)

        right_widget = QFrame()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.setSpacing(6)

        lbl_preview = QLabel("ตัวอย่างข้อความ")
        lbl_preview.setObjectName("fieldLabel")
        right_layout.addWidget(lbl_preview)

        self.txt_preview = QTextEdit()
        self.txt_preview.setReadOnly(True)
        right_layout.addWidget(self.txt_preview, 1)

        self.lbl_preview_vars = QLabel()
        self.lbl_preview_vars.setObjectName("statusBannerInfo")
        self.lbl_preview_vars.setWordWrap(True)
        self.lbl_preview_vars.setVisible(False)
        right_layout.addWidget(self.lbl_preview_vars)

        splitter.addWidget(right_widget)
        splitter.setSizes([320, 500])
        body.addWidget(splitter, 1)
        root.addLayout(body, 1)

        # Footer Bar
        footer, btn_bar = self.build_footer()
        btn_bar.addStretch()

        btn_cancel = QPushButton("ยกเลิก")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(btn_cancel)

        self.btn_insert = QPushButton("ใช้แม่แบบนี้")
        self.btn_insert.setObjectName("primaryButton")
        self.btn_insert.setIcon(get_icon("check", color=COLOR_CARD_SURFACE, size=14))
        self.btn_insert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_insert.clicked.connect(self.accept_selection)
        btn_bar.addWidget(self.btn_insert)

        root.addWidget(footer)
        self.configure_dialog_buttons(primary_btn=self.btn_insert)
        self.refresh_list()

    def _reload_categories(self):
        current = self.cmb_category.currentText()
        self.cmb_category.blockSignals(True)
        self.cmb_category.clear()
        self.cmb_category.addItem("ทุกหมวดหมู่")
        cats = sorted(list(set(t.get("category", "ทั่วไป") for t in self.templates if t.get("category", "ทั่วไป"))))
        for c in cats:
            self.cmb_category.addItem(c)
        idx = self.cmb_category.findText(current)
        self.cmb_category.setCurrentIndex(idx if idx >= 0 else 0)
        self.cmb_category.blockSignals(False)

    def refresh_list(self):
        self.templates = storage_service.load_templates()
        self._reload_categories()
        self.filter_templates()

    def filter_templates(self):
        q = self.txt_search.text().strip().lower()
        selected_cat = self.cmb_category.currentText()

        self.list_widget.clear()
        self.filtered_templates = []

        for tpl in self.templates:
            title = tpl.get("title", "")
            content = tpl.get("content", "")
            cat = tpl.get("category", "ทั่วไป")

            if selected_cat and selected_cat != "ทุกหมวดหมู่" and cat != selected_cat:
                continue
            if q and (q not in title.lower() and q not in content.lower()):
                continue

            self.filtered_templates.append(tpl)
            item = QListWidgetItem(f"[{cat}] {title}")
            item.setData(Qt.ItemDataRole.UserRole, tpl)
            self.list_widget.addItem(item)

        if self.filtered_templates:
            self.list_widget.setCurrentRow(0)
            self.btn_insert.setEnabled(True)
        else:
            self.txt_preview.clear()
            self.lbl_preview_vars.setVisible(False)
            self.btn_insert.setEnabled(False)
            empty_item = QListWidgetItem("ไม่พบแม่แบบย่อหน้าที่ตรงกับเงื่อนไขการค้นหา")
            empty_item.setFlags(Qt.ItemFlag.NoItemFlags)
            empty_item.setForeground(Qt.GlobalColor.darkGray)
            self.list_widget.addItem(empty_item)

    def on_item_selected(self, row: int):
        if 0 <= row < len(self.filtered_templates):
            tpl = self.filtered_templates[row]
            cnt = tpl.get("content", "")
            self.txt_preview.setHtml(format_text_as_chips_html(cnt))
            self.btn_insert.setEnabled(True)

            matches = re.findall(
                r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
                cnt,
            )
            vars_found = []
            for m1, m2, m3 in matches:
                t = (m1 or m2 or m3).strip()
                t = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", t).strip()
                if t and not t.startswith(("#", "/")):
                    base_n = parse_variable_tag(t)["name"] or t
                    vars_found.append(base_n)
            if vars_found:
                unique_vars = sorted(list(set(vars_found)))
                chips_display = ", ".join(unique_vars)
                self.lbl_preview_vars.setText(f"ตัวแปรในแม่แบบนี้ ({len(unique_vars)} รายการ): {chips_display}")
                self.lbl_preview_vars.setVisible(True)
            else:
                self.lbl_preview_vars.setVisible(False)
        else:
            self.txt_preview.clear()
            self.lbl_preview_vars.setVisible(False)
            self.btn_insert.setEnabled(False)

    def accept_selection(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.filtered_templates):
            self.selected_content = self.filtered_templates[row].get("content", "")
            self.accept()
        elif self.filtered_templates:
            QMessageBox.information(self, "ยังไม่ได้เลือกแม่แบบ", "กรุณาเลือกแม่แบบย่อหน้าที่ต้องการ")

    def open_manager(self):
        from ui.dialogs.template_manager_dialog import TemplateManagerDialog
        dlg = TemplateManagerDialog(self)
        dlg.exec()
        self.refresh_list()
