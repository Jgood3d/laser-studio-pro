"""Materials and filter of the settings panel of an image (ImageSettingsPanel), connected to its model.

connect_settings_actions(panel, image_settings, library, dialogs, parent)
"""
from laser_studio.i18n import tr
from laser_studio.ui.vector_editor.image.cartoon_dialog import CartoonFilterDialog
from laser_studio.ui.vector_editor.image.charcoal_dialog import CharcoalFilterDialog
from laser_studio.ui.vector_editor.image.settings_panel import FILTER_CARTOON, FILTER_CHARCOAL

# Filtre de la liste -> sa fenêtre de réglages. Un seul filtre à la fois : la fenêtre met l'autre à 0.
FILTER_DIALOGS = {FILTER_CARTOON: CartoonFilterDialog, FILTER_CHARCOAL: CharcoalFilterDialog}


def connect_settings_actions(settings, image_settings, library, dialogs, parent):
    """Materials and filter of the panel `settings` (ImageSettingsPanel) bound to `image_settings` (ImageSettings):
    list of materials (`library`: ImageMaterials), "+" / "−" buttons, "Apply a filter". Used for the images of
    the vector editor (`parent`: parent of the windows).

    Args:
        settings: ImageSettingsPanel.
        image_settings: ImageSettings model.
        library: ImageMaterials holding the materials of the user.
        dialogs: UserDialogs used to ask the user.
        parent: parent widget of the dialogs.
    """
    # Matière choisie par l'utilisateur (pas par programme) : pose ses réglages de correction de l'image
    # (fond, négatif, tons, netteté, algorithme).
    settings.set_user_materials(library.user_names())

    def choose_material(_index):
        key = settings.material_combo.material()
        image_settings.choose_material(key, library.get(key))

    def save_material():
        """"+": the current settings become a material of the user (a supplied material is never modified: the same
        name creates one of one's own).
        """
        title = tr("img.mat_save_title")
        name = dialogs.ask_text(title, tr("img.mat_save_label"), library.user_name(image_settings.material))
        name = (name or "").strip()
        if not name:
            return
        if name in library.user_names() and not dialogs.confirm(title, tr("img.mat_replace_confirm").format(name=name)):
            return
        key = library.save_user(name, image_settings.material_preset())
        if key is None:
            dialogs.warning(title, tr("img.mat_save_failed"))
            return
        settings.set_user_materials(library.user_names())
        image_settings.update(material=key)

    def delete_material():
        """"−": delete the displayed user material; the current settings stay as they are."""
        key = image_settings.material
        if not library.is_user(key):
            return
        title = tr("img.mat_delete_tip")
        if not dialogs.confirm_yes_no(title, tr("img.mat_delete_confirm").format(name=library.user_name(key))):
            return
        if not library.delete_user(key):
            dialogs.warning(title, tr("img.mat_save_failed"))
            return
        settings.set_user_materials(library.user_names())
        image_settings.update(material="")

    settings.material_combo.activated.connect(choose_material)
    settings.material_save_requested.connect(save_material)
    settings.material_delete_requested.connect(delete_material)
    # « Appliquer un filtre » : Effet BD et Fusain ouvrent leur fenêtre (aperçu en direct, Annuler remet l'image) ;
    # « Aucun » retire l'effet. Fenêtre NON modale : un bureau comme GNOME accroche une fenêtre modale à
    # la fenêtre principale (la déplacer entraînait et redimensionnait la fenêtre principale).
    open_dialog = []                                    # [(nom du filtre, fenêtre)] : au plus une

    def choose_filter(name):
        if open_dialog and open_dialog[0][0] == name:    # déjà ouverte : ramenée devant
            open_dialog[0][1].raise_()
            open_dialog[0][1].activateWindow()
            return
        if open_dialog:
            open_dialog[0][1].accept()                   # fermée sans remettre l'ancien réglage
        if name in FILTER_DIALOGS:
            dialog = FILTER_DIALOGS[name](image_settings, parent)
            dialog.finished.connect(lambda _result: open_dialog.clear())
            open_dialog.append((name, dialog))
            dialog.show()
        else:
            image_settings.update(cartoon_radius=0, charcoal_radius=0)

    settings.filter_requested.connect(choose_filter)
