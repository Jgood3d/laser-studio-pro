"""Undo / redo of the settings, frame and subject, as in the web page.

Same as `histSnap`, `histCommit`, `undo` and `redo`: each state is a snapshot (JSON text); a state identical
to the previous one is not stacked; at most 100 steps.

    history = History()
    history.reset(snapshot)                 # new image: history cleared
    history.commit(snapshot)                # after a series of changes (the window groups them over 450 ms)
    previous = history.undo(snapshot)       # state to restore, or None
"""
import json

MAX_STEPS = 100


def snapshot(state, frame, subject_box=None, bridges=None, guides=None):
    """Snapshot of the settings, frame, subject rectangle, hand placed bridges and low poly guides.

    Args:
        state: Settings of the page.
        frame: Frame `{cx, cy, w}`.
        subject_box: Rectangle of the subject, or None.
        bridges: Hand placed bridges, or None.
        guides: Low poly guides `{pts, edges}`, or None.

    Returns:
        The snapshot as JSON text with sorted keys.
    """
    return json.dumps({"S": state, "F": frame, "B": subject_box, "MB": bridges or [],
                       "GV": guides or {"pts": [], "edges": []}}, sort_keys=True)


class History:
    """Stacks of the states to undo and redo."""

    def __init__(self):
        self.reset(None)

    def reset(self, current):
        """Clear the history.

        Args:
            current: Current snapshot, or None.
        """
        self.undo_stack, self.redo_stack, self.current = [], [], current

    def commit(self, state):
        """Record a new state: stacked if it differs from the previous one, which empties "redo".

        Args:
            state: Current snapshot.
        """
        if self.current is None:
            self.current = state
            return
        if state == self.current:
            return
        self.undo_stack.append(self.current)
        del self.undo_stack[:-MAX_STEPS]
        self.redo_stack.clear()
        self.current = state

    def undo(self, state):
        """Go back one step, after recording the current state.

        Args:
            state: Current snapshot.

        Returns:
            The snapshot to restore, or None.
        """
        self.commit(state)
        if not self.undo_stack:
            return None
        self.redo_stack.append(self.current)
        self.current = self.undo_stack.pop()
        return self.current

    def redo(self, state):
        """Redo the last undone step, after recording the current state.

        Args:
            state: Current snapshot.

        Returns:
            The snapshot to restore, or None.
        """
        self.commit(state)
        if not self.redo_stack:
            return None
        self.undo_stack.append(self.current)
        self.current = self.redo_stack.pop()
        return self.current

    def can_undo(self):
        """Tell whether there is a state to go back to.

        Returns:
            True if "undo" is possible.
        """
        return bool(self.undo_stack)

    def can_redo(self):
        """Tell whether there is a state to redo.

        Returns:
            True if "redo" is possible.
        """
        return bool(self.redo_stack)
