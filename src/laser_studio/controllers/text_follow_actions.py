"""Text following the outline of another object, and medal text (one at the top, one at the bottom of a closed
outline), editor side: selection, undo step, realignment when the guide moves. The computation is in
vector/text_follow.py.

    text_follow = TextFollowActions(editor)      # editor.text_follow
    text_follow.follow_selection()               # selected text + object (Shift + click)
    text_follow.resync_linked(moved_objects)     # objects_moved signal of the canvas
"""
from laser_studio.i18n import tr
from laser_studio.models.vector_objects import TextObject
from laser_studio.vector import text_follow


class TextFollowActions:
    """`editor`: VectorEditorController (selection, document, canvas, input boxes, signals)."""

    def __init__(self, editor):
        self.editor = editor

    def follow_selection(self):
        """"Texte sur contour" (text on outline) command: make the selected text follow the outline of the other
        selected object, then open its settings (position, side, distance); a text which already followed an
        outline is only realigned.
        """
        editor = self.editor
        pair = text_follow.text_follow_pair(editor.selected_objects())
        resync = bool(pair and getattr(pair[0], "follow_points", None))
        text = self.follow()
        if text is None:
            editor.dialogs.info(tr("vector.text_follow_title"), tr("vector.text_follow_need_two"))
            return
        editor.properties_changed.emit(text)
        if resync:
            editor.status.emit(tr("vector.text_resynced"))
        else:
            editor.edit_dialog(editor.canvas.item_for(text), text)

    def follow(self):
        """Make the selected text follow the outline of the other selected object. The outline is COPIED into the
        text: the guide is not modified (it can be kept for cutting or deleted). If the text already followed an
        outline, its settings are kept. Return the text, or None if the selection does not fit.

        Returns:
            The text object, or None.
        """
        editor = self.editor
        pair = text_follow.text_follow_pair(editor.selected_objects())
        if pair is None:
            return None
        text, guide = pair
        points = text_follow.follow_path(guide)
        if points is None:
            return None
        editor.canvas.push_undo_snapshot()
        text_follow.apply_follow(text, guide, points, keep_settings=text_follow.follows_a_path(text))
        editor.document.notify_changed([text])
        editor.canvas.select_objects([text])
        return text

    def resync(self, text, push_undo=True):
        """Copy the outline of the guide into the text again (the guide moved or changed size), keeping position,
        side and distance. False if the guide no longer exists.

        Args:
            text: text object that follows an outline.
            push_undo: False to add no undo step.

        Returns:
            False if the guide no longer exists.
        """
        editor = self.editor
        guide = text_follow.linked_guide(text, editor.document.objects)
        points = text_follow.follow_path(guide) if guide is not None else None
        if points is None:
            return False
        if push_undo:
            editor.canvas.push_undo_snapshot()
        text_follow.apply_follow(text, guide, points, keep_settings=True)
        editor.document.notify_changed([text])
        return True

    def resync_selected(self):
        """Action search: realign the chosen texts which follow the outline of an object."""
        for obj in self.editor.selected_objects():
            if isinstance(obj, TextObject):
                self.resync(obj)

    def resync_linked(self, guides):
        """Realign, without new undo step, the texts linked to the objects `guides` (moved or modified with the
        mouse). Return the number of realigned texts.

        Args:
            guides: objects that were moved or modified.

        Returns:
            The number of texts realigned.
        """
        ids = {obj.id for obj in guides if not isinstance(obj, TextObject)}
        texts = [obj for obj in self.editor.document.objects
                 if isinstance(obj, TextObject) and getattr(obj, "follow_guide_id", None) in ids]
        return sum(1 for text in texts if self.resync(text, push_undo=False))

    def medal(self):
        """Medal text: one text at the top and one at the bottom, inside the selected closed outline."""
        editor = self.editor
        guide = text_follow.medal_guide(editor.selected_objects())
        if guide is None:
            editor.dialogs.info(tr("vector.medal_title"), tr("vector.medal_need_guide"))
            return
        values = editor.forms.medal(editor.layers)
        if values is None:
            return
        points = text_follow.closed_follow_path(guide)
        editor.canvas.push_undo_snapshot()
        created = text_follow.medal_texts(guide, points, **values)
        for obj in created:
            editor.document.add(obj)
        if created:
            editor.canvas.select_objects(created)
