"""Common contract of the mouse tools: the canvas talks to all of them the same way, without knowing the tool.

- Esc: `cancel()` cancels the gesture in progress (the tool stays active); nothing in progress, the canvas goes
  back to selection;
- Enter: `commit()` validates the gesture in progress (path finished, dimensions applied);
- Backspace, Ctrl+Z during a gesture: `undo_step()` removes the last point or digit;
- right click during a gesture: `commit()` if the tool can finish (`FINISH_ON_RIGHT_CLICK`), otherwise
  `cancel()`;
- `hint()`: the hint shown under the canvas (what to do now, which keys).

A tool without gesture in progress answers False to in_progress(), and the canvas handles the keys alone.
"""


class CanvasTool:
    """Mouse tool. `canvas`: VectorCanvasView."""

    FINISH_ON_RIGHT_CLICK = False

    def __init__(self, canvas):
        self.canvas = canvas

    def in_progress(self):
        """True if a gesture is started (Esc cancels it instead of leaving the tool).

        Returns:
            True if a gesture is started (Esc then cancels it instead of leaving the tool).
        """
        return False

    def cancel(self):
        """Abandon the gesture in progress."""

    def commit(self):
        """Validate the gesture in progress; False if there is nothing to validate.

        Returns:
            True if the gesture was validated, False if there is nothing to validate.
        """
        return False

    def undo_step(self):
        """Remove the last point (or typed digit) of the gesture in progress; nothing left, the gesture is
        abandoned.
        """
        self.cancel()

    def key(self, event):
        """Key typed during the gesture (dimensions: digits, Tab); True if it is taken.

        Args:
            event: Qt key event.

        Returns:
            True if the tool took the key.
        """
        return False

    def hint(self):
        """Hint of the tool, according to the step of the gesture ("": none).

        Returns:
            The translated hint for the current step, "" for none.
        """
        return ""
