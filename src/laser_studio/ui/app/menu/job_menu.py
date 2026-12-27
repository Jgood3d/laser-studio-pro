"""Job menu: generate, frame (rectangle or closest), send to laser, pause and resume, with their keyboard shortcuts."""

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class JobMenu(QMenu):
    """Actions of AppActions.job_actions (F5 generate, then estimate and queue, F6 frame, Shift+F6 closest frame,
    Ctrl+Enter send, F7 pause, F8 resume), the live camera view, then the emergency stop (F9).
    """

    def __init__(self, actions, parent=None):
        super().__init__(tr("menu.job"), parent)
        generate, frame, frame_contour, send, pause, resume = actions.job_actions
        self.addAction(generate)
        self.addAction(actions.estimate)
        self.addAction(actions.job_queue)
        self.addSeparator()
        for action in (frame, frame_contour, send):
            self.addAction(action)
        self.addSeparator()
        for action in (pause, resume):
            self.addAction(action)
        self.addAction(actions.camera_live)   # follow the engraving on screen
        self.addSeparator()
        self.addAction(actions.emergency_stop)
