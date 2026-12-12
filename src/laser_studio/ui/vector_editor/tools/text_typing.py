"""Outil Texte (T) : un clic sur le canevas ouvre une zone de saisie à cet endroit, on tape directement. Entrée,
Échap ou un clic ailleurs terminent (Maj+Entrée : nouvelle ligne) ; le texte devient un objet texte, réglé ensuite
d'un double-clic (fenêtre Texte : police, arc, texte sur un tracé).

Pendant la saisie, le canevas laisse les touches à la zone de saisie (lettres d'outils, Espace et Suppr compris).
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import QGraphicsTextItem

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import TextObject
from laser_studio.ui.vector_editor.tools.base import CanvasTool

EDITOR_COLOR = "#ffcc66"


class TextTypingTool(CanvasTool):
    """`canvas` : VectorCanvasView ; le texte fini part par son signal text_typed(texte, x_mm, y_mm)."""

    def __init__(self, canvas):
        super().__init__(canvas)
        self.editor = None             # QGraphicsTextItem de la saisie en cours

    def in_progress(self):
        return self.editor is not None

    def hint(self):
        return tr("hint.text_2") if self.editor is not None else tr("hint.text_1")

    def cancel(self):
        """Échap termine la saisie en gardant ce qui est tapé (rien de tapé : rien n'est créé)."""
        self.commit()

    def commit(self):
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
        """Retour arrière : laissé à la zone de saisie (handle_key) ; n'arrive pas ici pendant la frappe."""

    def handle_key(self, event):
        """Touche pendant la saisie : Entrée termine (Maj+Entrée : nouvelle ligne), Échap termine ; le reste va à la
        zone de saisie. True si la touche est prise ici."""
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) \
                and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.commit()
            return True
        if event.key() == Qt.Key.Key_Escape:
            self.commit()
            return True
        return False

    def press(self, event):
        """Clic : dans la zone de saisie, le curseur y va (Qt) ; ailleurs, la saisie se termine, ou commence ici.
        True si le clic est pris."""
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
        # Le clic marque le coin bas-gauche du texte, comme la position d'un objet texte.
        self.editor.setPos(scene_pos.x(), scene_pos.y() - self.editor.boundingRect().height())
        self.editor.setFocus(Qt.FocusReason.MouseFocusReason)
        event.accept()
        return True
