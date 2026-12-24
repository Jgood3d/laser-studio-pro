"""Boîtes de dialogue posées à l'utilisateur par les contrôleurs : messages,
confirmations, choix de fichier.

Les contrôleurs ne créent pas de QMessageBox / QFileDialog eux-mêmes : ils
reçoivent un UserDialogs. Dans les tests, on leur passe un objet qui a les
mêmes méthodes et qui répond à la place de l'utilisateur.

    dialogs = UserDialogs(window)
    if dialogs.confirm(tr("gen.confirm_title"), texte):
        ...
    dialogs.notify(tr("project.save_success"))     # réussite : barre d'état, sans fenêtre à fermer
"""
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QColorDialog, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QInputDialog, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QVBoxLayout)

from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin

_YES = QMessageBox.StandardButton.Yes
_NO = QMessageBox.StandardButton.No
_CANCEL = QMessageBox.StandardButton.Cancel


class UserDialogs:
    """Boîtes de dialogue modales, centrées sur `parent`."""

    def __init__(self, parent=None):
        self.parent = parent

    def info(self, title, text):
        QMessageBox.information(self.parent, title, text)

    def notify(self, text):
        """Une réussite (projet enregistré, import, export…) : message dans la barre d'état de la fenêtre, le
        texte complet en infobulle, sans fenêtre à fermer. Sans barre d'état (fenêtre à part), une boîte."""
        window = self.parent.window() if self.parent is not None else None
        status_bar = getattr(window, "statusBar", None)
        bar = status_bar() if callable(status_bar) else None
        if bar is not None and hasattr(bar, "show_log"):
            bar.show_log(text)
        else:
            QMessageBox.information(self.parent, "", text)

    def countdown(self, seconds):
        """Compte à rebours avant la gravure (ui/dialogs/countdown) : True à la fin, False si annulé. Rien à
        attendre si `seconds` vaut 0."""
        if seconds <= 0:
            return True
        from laser_studio.ui.dialogs.countdown import CountdownDialog   # chargé au premier compte à rebours
        return CountdownDialog(seconds, self.parent).exec() == QDialog.DialogCode.Accepted

    def warning(self, title, text):
        QMessageBox.warning(self.parent, title, text)

    def error(self, title, text):
        QMessageBox.critical(self.parent, title, text)

    def confirm(self, title, text):
        """Question Oui / Annuler, Oui par défaut. True si Oui."""
        return QMessageBox.question(self.parent, title, text, _YES | _CANCEL, _YES) == _YES

    def confirm_default_no(self, title, text):
        """Question Oui / Non, Non par défaut (action à risque : lancer un job,
        écrire la configuration du graveur). True si Oui."""
        return QMessageBox.question(self.parent, title, text, _YES | _NO, _NO) == _YES

    def confirm_yes_no(self, title, text):
        """Question Oui / Non, bouton par défaut choisi par Qt (suppression
        d'un élément). True si Oui."""
        return QMessageBox.question(self.parent, title, text, _YES | _NO) == _YES

    def ask_yes_no(self, title, text):
        """Avertissement Oui / Non, sans bouton par défaut. True si Oui."""
        return QMessageBox.warning(self.parent, title, text, _YES | _NO) == _YES

    def ask_save(self, title, text):
        """Question Oui / Non / Annuler avant de quitter un projet modifié, Oui par défaut : True (enregistrer),
        False (abandonner) ou None (annulé)."""
        answer = QMessageBox.question(self.parent, title, text, _YES | _NO | _CANCEL, _YES)
        return {_YES: True, _NO: False}.get(answer)

    def save_file(self, title, default_name, file_filter):
        """Chemin choisi pour enregistrer, ou "" si annulé."""
        path, _ = QFileDialog.getSaveFileName(self.parent, title, default_name, file_filter)
        return path

    def open_file(self, title, file_filter):
        """Fichier choisi à ouvrir, ou "" si annulé."""
        path, _ = QFileDialog.getOpenFileName(self.parent, title, "", file_filter)
        return path

    def open_folder(self, title):
        """Dossier choisi, ou "" si annulé."""
        return QFileDialog.getExistingDirectory(self.parent, title)

    def ask_text(self, title, label, text=""):
        """Texte saisi (non nettoyé), ou None si annulé ; `text` : texte proposé au départ."""
        args = (self.parent, title, label)
        answer, ok = QInputDialog.getText(*args, text=text) if text else QInputDialog.getText(*args)
        return answer if ok else None

    def ask_lines(self, title, label, text=""):
        """Texte de plusieurs lignes (paramètres des croquis), ou None si annulé."""
        answer, ok = QInputDialog.getMultiLineText(self.parent, title, label, text)
        return answer if ok else None

    def ask_number(self, title, label, value, minimum, maximum, decimals=1):
        """Nombre saisi (entre `minimum` et `maximum`), ou None si annulé."""
        number, ok = QInputDialog.getDouble(self.parent, title, label, value, minimum, maximum, decimals)
        return number if ok else None

    def ask_values(self, title, fields):
        """Plusieurs nombres dans une seule fenêtre. `fields` : [(libellé, valeur, minimum, maximum, décimales)] ;
        0 décimale donne un nombre entier. Renvoie la liste des valeurs, ou None si annulé."""
        return ValuesDialog(title, fields, self.parent).values()

    def ask_camera_background(self, tag_height_mm, thickness_mm, offset_mm, presets):
        """« Réglages du fond caméra » : épaisseur, décalage X / Y et tableau de préréglages par épaisseur
        ({mm entier: (x, y)}). Renvoie (épaisseur, x, y, préréglages), ou None si annulé."""
        from laser_studio.ui.dialogs.camera.background_settings import CameraBackgroundDialog
        return CameraBackgroundDialog(tag_height_mm, thickness_mm, offset_mm, presets, self.parent).answer()

    def ask_material(self, title, label, material_color, burn_color):
        """Nouveau profil matériau : (nom, couleur de la matière, couleur de la gravure), couleurs en « #rrggbb »
        (au départ `material_color` et `burn_color`) ; None si annulé."""
        return MaterialDialog(title, label, material_color, burn_color, self.parent).answer()

    def ask_material_colors(self, title, material_color, burn_color, reset_colors):
        """Couleurs d'un profil matériau : (couleur de la matière, couleur de la gravure) en « #rrggbb », au départ
        `material_color` et `burn_color` ; « Rétablir » remet `reset_colors` (les deux couleurs d'origine).
        None si annulé."""
        answer = MaterialDialog(title, None, material_color, burn_color, self.parent, reset_colors).answer()
        return None if answer is None else answer[1:]

    def choose(self, title, text, choices):
        """Choix entre plusieurs réponses, plus Annuler. `choices` : liste de (clé, libellé), le premier
        étant le bouton par défaut. Renvoie la clé choisie, ou None si annulé (bouton ou Échap)."""
        return ChoiceDialog(title, text, choices, self.parent).choose()


class ChoiceDialog(QDialog):
    """Question et une réponse par bouton, empilés sur toute la largeur dans l'ordre donné (les libellés
    restent lisibles en entier, quel que soit le style du bureau), puis Annuler."""

    def __init__(self, title, text, choices, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.key = None
        layout = QVBoxLayout(self)
        label = QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label)
        self.buttons = {}
        for index, (key, choice) in enumerate(choices):
            button = QPushButton(choice)
            button.setAutoDefault(index == 0)
            button.setDefault(index == 0)
            button.clicked.connect(lambda _checked=False, k=key: self._pick(k))
            layout.addWidget(button)
            self.buttons[key] = button
        cancel = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        cancel.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        cancel.rejected.connect(self.reject)
        layout.addWidget(cancel)
        self.setMinimumWidth(380)

    def _pick(self, key):
        self.key = key
        self.accept()

    def choose(self):
        return self.key if self.exec() == QDialog.DialogCode.Accepted else None


class ValuesDialog(QDialog):
    """Un champ numérique par ligne (libellé à gauche), OK et Annuler ; le premier champ a le focus, sa valeur
    choisie, pour taper directement."""

    def __init__(self, title, fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        form = QFormLayout(self)
        self.spins = []
        for label, value, minimum, maximum, decimals in fields:
            spin = (int_spin(int(minimum), int(maximum), value) if decimals == 0
                    else double_spin(minimum, maximum, value, decimals))
            form.addRow(label, spin)
            self.spins.append(spin)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        if self.spins:
            self.spins[0].setFocus()
            self.spins[0].selectAll()

    def values(self):
        if self.exec() != QDialog.DialogCode.Accepted:
            return None
        return [spin.value() for spin in self.spins]


class MaterialDialog(QDialog):
    """Nom d'un nouveau profil matériau et ses deux couleurs pour l'aperçu de « Graver » : la matière, et ce que
    devient la matière brûlée. Chaque couleur est un bouton qui la montre et ouvre le choix de couleur.
    Sans `label`, pas de nom (couleurs d'un profil existant) ; avec `reset_colors` (matière, gravure), un bouton
    « Rétablir » remet ces couleurs."""

    def __init__(self, title, label, material_color, burn_color, parent=None, reset_colors=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        form = QFormLayout(self)
        self.name_edit = QLineEdit()
        if label is not None:
            form.addRow(label, self.name_edit)
        self.colors = {}
        for key, color, text, tip in (("material_color", material_color, "material.color_material",
                                       "material.color_material_tip"),
                                      ("burn_color", burn_color, "material.color_burn", "material.color_burn_tip")):
            button = QPushButton()
            button.setToolTip(tr(tip))
            button.setAccessibleName(tr(text))
            button.clicked.connect(lambda _checked=False, k=key: self._pick(k))
            form.addRow(tr(text), button)
            self.colors[key] = button
            self._show(key, color)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        if reset_colors is not None:
            reset = buttons.addButton(QDialogButtonBox.StandardButton.RestoreDefaults)
            reset.setText(tr("material.colors_reset"))
            reset.setToolTip(tr("material.colors_reset_tip"))
            reset.clicked.connect(lambda: [self._show(key, color) for key, color in zip(self.colors, reset_colors)])
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.setMinimumWidth(380)

    def _show(self, key, color):
        """Le bouton prend la couleur `color` et l'écrit (lisible sur tous les thèmes)."""
        button = self.colors[key]
        button.setProperty("color", color)
        text = "#000000" if QColor(color).lightness() > 128 else "#ffffff"
        button.setText(color)
        button.setStyleSheet(f"background-color: {color}; color: {text};")

    def _pick(self, key):
        color = QColorDialog.getColor(QColor(self.colors[key].property("color")), self, self.windowTitle())
        if color.isValid():
            self._show(key, color.name())

    def answer(self):
        if self.exec() != QDialog.DialogCode.Accepted:
            return None
        return (self.name_edit.text(), self.colors["material_color"].property("color"),
                self.colors["burn_color"].property("color"))
