"""
Template Chip Highlighter & Key Filter Component
Provides visual chip-style highlighting for template variables inside QTextEdit,
and intelligent keyboard navigation/editing so that:
- Left/Right arrow keys skip over hidden :type:format metadata cleanly.
- Mouse clicks snap out of hidden metadata after Qt updates the cursor.
- Backspace/Delete/Ctrl+X cleanly edit or remove variable chips without breaking syntax.
"""

import re
from PySide6.QtCore import Qt, QObject, QEvent, QTimer
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont, QTextCursor, QKeyEvent
from PySide6.QtWidgets import QTextEdit, QApplication
import shiboken6
from ui.theme import COLOR_PRIMARY, COLOR_SURFACE_TINT, COLOR_LIGHT_BORDER, COLOR_TEXT_MAIN, FONT_FAMILY_CSS

TOKEN_PATTERN = re.compile(r"(\[[^\]\n]*\]|\{\{[^}\n]*\}\}|\{[^{}\n]*\})")


class TemplateChipKeyFilter(QObject):
    """Event filter for QTextEdit managing seamless keyboard & mouse interaction with variable chips."""

    def __init__(self, editor: QTextEdit):
        super().__init__(editor)
        self.editor = editor

    @classmethod
    def install(cls, editor: QTextEdit) -> "TemplateChipKeyFilter":
        filt = cls(editor)
        editor.installEventFilter(filt)
        if hasattr(editor, "viewport") and editor.viewport():
            editor.viewport().installEventFilter(filt)
        return filt

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.KeyPress:
            if self._handle_key_press(event):
                return True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            # Defer snap until after QTextEdit updates textCursor() from the mouse release
            QTimer.singleShot(0, self._snap_cursor_if_in_hidden_zone)
        return super().eventFilter(watched, event)

    def _snap_cursor_if_in_hidden_zone(self):
        """If cursor lands inside invisible metadata (:type:format), snap it to visible name end."""
        if not shiboken6.isValid(self) or not shiboken6.isValid(self.editor):
            return
        cursor = self.editor.textCursor()
        if cursor.hasSelection():
            return
        pos = cursor.position()
        text = self.editor.toPlainText()
        for m in TOKEN_PATTERN.finditer(text):
            start, end = m.span(1)
            raw = m.group(1)
            open_len = 2 if raw.startswith("{{") else 1
            close_len = 2 if raw.endswith("}}") else 1
            inner_start = start + open_len
            inner_text = raw[open_len : len(raw) - close_len]
            colon_idx = inner_text.find(":")
            if colon_idx > 0:
                visible_name_end = inner_start + colon_idx
                if visible_name_end < pos < end:
                    cursor.setPosition(visible_name_end)
                    self.editor.setTextCursor(cursor)
                    return

    def _delete_range(self, start: int, end: int):
        cur = self.editor.textCursor()
        cur.beginEditBlock()
        cur.setPosition(start)
        cur.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        cur.removeSelectedText()
        cur.endEditBlock()
        self.editor.setTextCursor(cur)

    @staticmethod
    def _expand_selection_over_tokens(text: str, sel_start: int, sel_end: int) -> tuple[int, int]:
        expanded_start = sel_start
        expanded_end = sel_end
        for m in TOKEN_PATTERN.finditer(text):
            start, end = m.span(1)
            raw = m.group(1)
            open_len = 2 if raw.startswith("{{") else 1
            close_len = 2 if raw.endswith("}}") else 1
            inner_text = raw[open_len : len(raw) - close_len]
            colon_idx = inner_text.find(":")
            vis_len = colon_idx if colon_idx > 0 else len(inner_text)
            vis_start = start + open_len
            vis_end = vis_start + vis_len
            if not (sel_end < start or sel_start > end):
                if (sel_start <= vis_start and sel_end >= vis_end) or (sel_start <= start and sel_end >= end):
                    expanded_start = min(expanded_start, start)
                    expanded_end = max(expanded_end, end)
        return expanded_start, expanded_end

    def _handle_key_press(self, event: QKeyEvent) -> bool:
        key = event.key()
        modifiers = event.modifiers()
        is_ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        is_alt = bool(modifiers & Qt.KeyboardModifier.AltModifier)
        is_shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        if is_alt:
            return False

        # Left/Right arrow navigation: jump cleanly over hidden :type:format metadata
        if not is_ctrl and not is_shift and key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            cursor = self.editor.textCursor()
            if not cursor.hasSelection():
                pos = cursor.position()
                text = self.editor.toPlainText()
                for m in TOKEN_PATTERN.finditer(text):
                    start, end = m.span(1)
                    raw = m.group(1)
                    open_len = 2 if raw.startswith("{{") else 1
                    close_len = 2 if raw.endswith("}}") else 1
                    inner_start = start + open_len
                    inner_text = raw[open_len : len(raw) - close_len]
                    colon_idx = inner_text.find(":")
                    vis_end = inner_start + colon_idx if colon_idx > 0 else end - close_len

                    if key == Qt.Key.Key_Right:
                        if pos == start:
                            cursor.setPosition(inner_start)
                            self.editor.setTextCursor(cursor)
                            return True
                        if vis_end <= pos < end:
                            cursor.setPosition(end)
                            self.editor.setTextCursor(cursor)
                            return True
                    elif key == Qt.Key.Key_Left:
                        if pos == end:
                            cursor.setPosition(vis_end)
                            self.editor.setTextCursor(cursor)
                            return True
                        if start < pos <= inner_start:
                            cursor.setPosition(start)
                            self.editor.setTextCursor(cursor)
                            return True
            return False

        # Cut (Ctrl+X): cut entire expanded selection across all covered tokens
        if is_ctrl and key == Qt.Key.Key_X:
            cursor = self.editor.textCursor()
            if cursor.hasSelection():
                text = self.editor.toPlainText()
                exp_start, exp_end = self._expand_selection_over_tokens(
                    text, cursor.selectionStart(), cursor.selectionEnd()
                )
                clip = QApplication.clipboard()
                if clip:
                    clip.setText(text[exp_start:exp_end])
                self._delete_range(exp_start, exp_end)
                return True
            return False

        if key not in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            return False

        cursor = self.editor.textCursor()
        pos = cursor.position()
        text = self.editor.toPlainText()

        # 1. Selection deletion
        if cursor.hasSelection():
            exp_start, exp_end = self._expand_selection_over_tokens(
                text, cursor.selectionStart(), cursor.selectionEnd()
            )
            self._delete_range(exp_start, exp_end)
            return True

        # 2. No selection: check position against variable tokens
        for m in TOKEN_PATTERN.finditer(text):
            start, end = m.span(1)
            raw = m.group(1)
            open_len = 2 if raw.startswith("{{") else 1
            close_len = 2 if raw.endswith("}}") else 1
            inner_start = start + open_len
            inner_end = end - close_len
            inner_text = raw[open_len : len(raw) - close_len]

            if len(inner_text.strip()) == 0:
                if key == Qt.Key.Key_Backspace and start < pos <= end:
                    self._delete_range(start, end)
                    return True
                elif key == Qt.Key.Key_Delete and start <= pos < end:
                    self._delete_range(start, end)
                    return True
                continue

            colon_idx = inner_text.find(":")
            visible_name_len = colon_idx if colon_idx > 0 else len(inner_text)
            visible_name_end = inner_start + visible_name_len

            if key == Qt.Key.Key_Backspace:
                if is_ctrl and (pos == end or (start < pos <= inner_end)):
                    self._delete_range(start, end)
                    return True
                if pos == end:
                    cur = self.editor.textCursor()
                    cur.setPosition(visible_name_end)
                    self.editor.setTextCursor(cur)
                    return True
                if pos == inner_start:
                    if start > 0:
                        self._delete_range(start - 1, start)
                    return True
                if inner_start < pos <= visible_name_end:
                    if visible_name_len <= 1:
                        self._delete_range(start, end)
                        return True
                    return False
                if visible_name_end < pos < end:
                    if visible_name_len <= 1:
                        self._delete_range(start, end)
                        return True
                    self._delete_range(visible_name_end - 1, visible_name_end)
                    return True

            elif key == Qt.Key.Key_Delete:
                if is_ctrl and (pos == start or (inner_start <= pos < end)):
                    self._delete_range(start, end)
                    return True
                if pos == start:
                    cur = self.editor.textCursor()
                    cur.setPosition(inner_start)
                    self.editor.setTextCursor(cur)
                    return True
                if pos == inner_end:
                    cur = self.editor.textCursor()
                    cur.setPosition(end)
                    self.editor.setTextCursor(cur)
                    return True
                if inner_start <= pos < visible_name_end:
                    if visible_name_len <= 1:
                        self._delete_range(start, end)
                        return True
                    return False

        return False


class TemplateChipHighlighter(QSyntaxHighlighter):
    """Syntax highlighter that formats variable tokens as clean judicial chips."""

    def __init__(self, target):
        if isinstance(target, QTextEdit):
            super().__init__(target.document())
            self.editor = target
            self.key_filter = TemplateChipKeyFilter.install(target)
        else:
            super().__init__(target)
            self.editor = None
            self.key_filter = None

        self.chip_format = QTextCharFormat()
        self.chip_format.setBackground(QColor(COLOR_SURFACE_TINT))
        self.chip_format.setForeground(QColor(COLOR_PRIMARY))
        self.chip_format.setFontWeight(QFont.Weight.Bold)

        self.hide_format = QTextCharFormat()
        self.hide_format.setForeground(QColor(0, 0, 0, 0))
        self.hide_format.setFontPointSize(1)
        self.hide_format.setFontLetterSpacing(0.001)

        self.pattern = re.compile(r"(\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]\n]+)\]|\{\{\s*([^}\n]+)\}\}|\{([^{}\n]+)\})")

    def highlightBlock(self, text: str):
        for m in self.pattern.finditer(text):
            start, end = m.span(1)
            raw_full = m.group(1)

            if raw_full.startswith("{{") and raw_full.endswith("}}"):
                open_len, close_len = 2, 2
            elif raw_full.startswith("[") and raw_full.endswith("]"):
                open_len, close_len = 1, 1
                if "\U0001f3f7" in raw_full:
                    tag_pos = raw_full.find("\U0001f3f7")
                    after = tag_pos + 1
                    if after < len(raw_full) and raw_full[after] == "\ufe0f":
                        after += 1
                    while after < len(raw_full) and raw_full[after] == " ":
                        after += 1
                    open_len = after
            elif raw_full.startswith("{") and raw_full.endswith("}"):
                open_len, close_len = 1, 1
            else:
                open_len, close_len = 0, 0

            if open_len > 0:
                self.setFormat(start, open_len, self.hide_format)

            inner_start = start + open_len
            inner_len = (end - close_len) - inner_start
            if inner_len > 0:
                inner_text = text[inner_start : end - close_len]
                if ":" in inner_text:
                    colon_pos = inner_text.find(":")
                    if colon_pos > 0:
                        self.setFormat(inner_start, colon_pos, self.chip_format)
                    self.setFormat(inner_start + colon_pos, inner_len - colon_pos, self.hide_format)
                else:
                    self.setFormat(inner_start, inner_len, self.chip_format)

            if close_len > 0:
                self.setFormat(end - close_len, close_len, self.hide_format)


def attach_chip_editor(editor: QTextEdit) -> TemplateChipHighlighter:
    """Convenience helper to attach both highlighter and chip key filter to a QTextEdit."""
    return TemplateChipHighlighter(editor)


def format_text_as_chips_html(text: str) -> str:
    """Convert text with variables into safe HTML with clean judicial chip spans."""
    if not text:
        return ""

    escaped = (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
    )

    from services.template_variable_service import parse_variable_tag

    def _chip_replacer(m):
        groups = [g for g in m.groups() if g]
        raw_tag = (groups[0] if groups else "").strip()
        raw_tag = re.sub(r"^[\U0001f3f7\ufe0f\s]+", "", raw_tag).strip()
        meta = parse_variable_tag(raw_tag)
        base_name = meta["name"] or raw_tag

        return (
            f'<span style="background-color: {COLOR_SURFACE_TINT}; color: {COLOR_PRIMARY}; '
            f'border: 1px solid {COLOR_LIGHT_BORDER}; border-radius: 6px; padding: 2px 8px; '
            f'font-weight: 600; font-size: 13px; margin: 0 2px; display: inline-block;">'
            f"{base_name}</span>"
        )

    html_with_chips = re.sub(
        r"\[\s*(?:\U0001f3f7\ufe0f?)?\s*([^\]]+?)\s*\]|\{\{\s*([^}]+?)\s*\}\}|\{([^{}]+?)\}",
        _chip_replacer,
        escaped,
    )

    return f'<div style="font-family: {FONT_FAMILY_CSS}; line-height: 1.7; color: {COLOR_TEXT_MAIN};">{html_with_chips}</div>'
