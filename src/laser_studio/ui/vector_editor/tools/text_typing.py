"""Text tool (T): a click on the canvas opens an input area at that place, one types directly. Enter, Esc or a click
elsewhere finishes (Shift+Enter: new line); the text becomes a text object, adjusted afterwards with a double
click (Text window: font, arc, text on a path).

While typing, the canvas leaves the keys to the input area (tool letters, Space and Delete included).
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import QGraphicsTextItem

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import TextObject
from laser_studio.ui.vector_editor.tools.base import CanvasTool

EDITOR_COLOR = "#ffcc66"


class TextTypingTool(CanvasTool):
    """`canvas`: VectorCanvasView; the finished text goes through its signal text_typed(text, x_mm, y_mm)."""

    def __init__(self, canvas):
        super().__init__(canvas)
        self.editor = None             # QGraphicsTextItem of the current entry

    def in_progress(self):
        """True while text is being typed.

        Returns:
            True while text is being typed.
        """
        return self.editor is not None

    def hint(self):
        """Hint of the Text tool.

        Returns:
            The translated hint of the Text tool.
        """
        return tr("hint.text_2") if self.editor is not None else tr("hint.text_1")

    def cancel(self):
        """Esc ends the input keeping what is typed (nothing typed: nothing is created)."""
        self.commit()

    def commit(self):
        """Finish the input and emit the typed text, if any.

        Returns:
            False if no input was open, True otherwise.
        """
        if self.editor is None:
            return False
        editor, self.editor = self.editor, None
        text = editor.toPlainText().strip("\n")
        box = editor.sceneBoundingRect()
        self.canvas.scene_obj.removeItem(editor)
        self.canvas.setFocus(Qt.FocusReason.OtherFocusReason)
        if text.strip():
            x_mm, y_mm = self.canvas.scene_to_mm(box.bottomLeft())
            self.canvas.text_typed.emit(text, x_mm, y_mm)
        return True

    def undo_step(self):
        """Backspace: left to the input area (handle_key); does not get here while typing."""

    def handle_key(self, event):
        """Key while typing: Enter finishes (Shift+Enter: new line), Esc finishes; the rest goes to the input area.
        True if the key is taken here.

        Args:
            event: Qt key event.

        Returns:
            True if the key is taken here.
        """
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) \
                and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.commit()
            return True
        if event.key() == Qt.Key.Key_Escape:
            self.commit()
            return True
        return False

    def press(self, event):
        """Click: in the input area, the cursor goes there (Qt); elsewhere, the input ends, or starts here. True if
        the click is taken.

        Args:
            event: Qt mouse event.

        Returns:
            True if the click is taken.
        """
        canvas = self.canvas
        scene_pos = canvas.mapToScene(event.position().toPoint())
        if self.editor is not None:
            if self.editor.sceneBoundingRect().contains(scene_pos):
                return False
            self.commit()
            event.accept()
            return True
        self.editor = QGraphicsTextItem()
        font = QFont(TextObject().font_family)
        font.setPixelSize(max(6, round(TextObject().size_mm * canvas.px_per_mm)))
        self.editor.setFont(font)
        self.editor.setDefaultTextColor(QColor(EDITOR_COLOR))
        self.editor.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.editor.setZValue(1600)
        canvas.scene_obj.addItem(self.editor)
        # The click marks the bottom left corner of the text, like the position of a text object.
        self.editor.setPos(scene_pos.x(), scene_pos.y() - self.editor.boundingRect().height())
        self.editor.setFocus(Qt.FocusReason.MouseFocusReason)
        event.accept()
        return True
