"""
Draggable List Widget Component
QListWidget with smooth internal move Drag & Drop support and keyboard shortcuts.
"""
from PySide6.QtWidgets import QListWidget, QAbstractItemView
from PySide6.QtCore import Qt, Signal


class DraggableListWidget(QListWidget):
    """QListWidget with smooth internal move Drag & Drop support and keyboard shortcuts."""
    order_changed = Signal()
    edit_requested = Signal()
    delete_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)

    def dropEvent(self, event):
        super().dropEvent(event)
        self.order_changed.emit()

    def _move_current_row(self, delta: int):
        row = self.currentRow()
        target = row + delta
        if row < 0 or target < 0 or target >= self.count():
            return
        # Only reorder plain text items here (custom widget rows are handled by parent)
        if self.itemWidget(self.item(row)) is not None:
            return
        item = self.takeItem(row)
        self.insertItem(target, item)
        self.setCurrentRow(target)
        self.order_changed.emit()

    def keyPressEvent(self, event):
        mods = event.modifiers()
        key = event.key()
        if (mods & Qt.KeyboardModifier.AltModifier) and key == Qt.Key.Key_Up:
            self._move_current_row(-1)
            event.accept()
            return
        elif (mods & Qt.KeyboardModifier.AltModifier) and key == Qt.Key.Key_Down:
            self._move_current_row(1)
            event.accept()
            return
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_F2):
            if self.currentRow() >= 0:
                self.edit_requested.emit()
            event.accept()
            return
        elif key == Qt.Key.Key_Delete:
            if self.currentRow() >= 0:
                self.delete_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)
