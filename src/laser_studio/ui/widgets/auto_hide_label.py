"""Label which hides when its text is empty."""
from PyQt6.QtWidgets import QLabel


class AutoHideLabel(QLabel):
    """QLabel which hides by itself when its text is empty and reappears as soon as it contains something. Avoids
    keeping an empty hole in the layout for temporary status labels (e.g. "Generating…") which are empty most of
    the time.
    """

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        # Ne masque que si vide : appeler setVisible(True) sur un label sans
        # parent l'afficherait comme une fenêtre isolée avant son layout.
        if not text:
            self.hide()

    def setText(self, text):
        """Set the text and hide the label if it is empty.

        Args:
            text: text to show, "" to hide the label.
        """
        super().setText(text)
        self.setVisible(bool(text))
