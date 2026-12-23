"""Fenêtres de saisie de l'éditeur vectoriel, vues par les contrôleurs : chaque méthode ouvre une fenêtre
(texte, médaille, générateurs et bibliothèque, imbrication, série, gabarit) et renvoie ce que l'utilisateur a
choisi,
en valeurs simples, ou None s'il a annulé.

Les contrôleurs (controllers/vector_editor.py, generators.py, layout.py) ne construisent aucune fenêtre :
ils reçoivent un EditorForms, comme ils reçoivent UserDialogs pour les messages. Dans les tests, on leur
passe un objet qui a les mêmes méthodes et répond à la place de l'utilisateur.

    forms = EditorForms(window)
    picked = forms.generators("box", {"box": (layers.layers, bed_w, bed_h, saved), ...})
    if picked is not None:
        kind, choice = picked
"""
from types import SimpleNamespace

from PyQt6.QtWidgets import QApplication, QDialog

from laser_studio.ui.dialogs.circular_array import CircularArrayDialog
from laser_studio.ui.dialogs.jig import JigDialog
from laser_studio.ui.dialogs.nesting import NestingDialog
from laser_studio.ui.dialogs.serial_duplicate import SerialDuplicateDialog
from laser_studio.ui.vector_editor.assign_layer_dialog import AssignLayerDialog
from laser_studio.ui.vector_editor.medal_dialog import MedalTextDialog
from laser_studio.ui.vector_editor.resize_dialog import GroupResizeDialog
from laser_studio.ui.vector_editor.text_dialog import TextInsertDialog
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.plugin_loader import tool_plugins
from laser_studio.ui.utils import palette_icon


log = get_logger()


def _without_emoji(label):
    """Libellé sans son emoji de tête (📦, 🧩), qui ferait doublon avec l'icône."""
    return label.split(" ", 1)[-1] if label and not label[0].isalnum() else label


def _accepted(dialog):
    return dialog.exec() == QDialog.DialogCode.Accepted


class EditorForms:
    """Fenêtres modales, centrées sur `parent`."""

    def __init__(self, parent=None):
        self.parent = parent

    # -- objets du canevas

    # `before_apply()` : appelé une fois la fenêtre validée, avant que ses réglages soient appliqués à l'objet
    # (la fenêtre l'a remis dans son état d'origine) : c'est là que l'appelant prend l'étape d'annulation.

    def text(self, layers, obj, on_preview, is_new=False, before_apply=lambda: None):
        """Réglages du texte `obj`, avec aperçu en direct (`on_preview()`). Validé : les réglages sont
        appliqués à `obj` et renvoie True ; annulé : `obj` revient à son état d'origine, renvoie False."""
        dialog = TextInsertDialog(layers, text_obj=obj, parent=self.parent, is_new=is_new, on_preview=on_preview)
        if not dialog.exec():
            return False
        before_apply()
        dialog.get_object()
        return True

    def svg_properties(self, layers, obj, title, before_apply=lambda: None):
        """Calque d'un tracé importé : appliqué à `obj` si validé (renvoie True)."""
        dialog = AssignLayerDialog(layers, svg_obj=obj, title=title, parent=self.parent)
        if not dialog.exec():
            return False
        before_apply()
        dialog.apply_to(obj)
        return True

    def medal(self, layers):
        """Textes de médaille : arguments de text_follow.medal_texts (textes, police, taille, marge, calque),
        ou None."""
        dialog = MedalTextDialog(layers, parent=self.parent)
        return dialog.values() if dialog.exec() else None

    def crop_image(self, image, box, mm_per_px, on_accept):
        """Fenêtre de recadrage d'une image du canevas, non modale (GNOME accrocherait une fenêtre
        modale à la fenêtre principale) ; validée, `on_accept(cadre)` (None : image entière)."""
        from laser_studio.ui.vector_editor.image.crop_dialog import CropDialog   # import ici : seulement à l'ouverture

        dialog = CropDialog(image, box, mm_per_px, self.parent)
        dialog.accepted.connect(lambda: on_accept(dialog.box()))
        dialog.show()
        return dialog

    def dither_comparison(self, thumbnails, on_choose):
        """Vignettes des algorithmes de tramage ; un clic appelle `on_choose(algorithme)`."""
        from laser_studio.ui.dialogs.dither_comparison import DitherComparisonDialog   # import ici : à l'ouverture

        dialog = DitherComparisonDialog(self.parent, thumbnails)
        dialog.algorithm_chosen.connect(on_choose)
        dialog.exec()

    def group_resize(self, width_mm, height_mm):
        """Nouvelle taille (largeur, hauteur) en mm de la sélection, à partir de sa taille actuelle, ou None."""
        dialog = GroupResizeDialog(width_mm, height_mm, self.parent)
        return dialog.size_mm() if _accepted(dialog) else None

    # -- générateurs

    def generators(self, start, requests, geometry=None, on_close=None, fresh=None):
        """Fenêtre unique des générateurs, ouverte sur `start` (« library », « box », « puzzle », « ornament »,
        « keychain »). `requests` : arguments de chaque générateur, par clé (un générateur absent n'a pas de
        page) :

        - library : (catégories, taille des vignettes, rappel de la taille choisie) ;
        - box : (layers, bed_w, bed_h, saved) ;
        - puzzle : (layers, bed_w, bed_h, saved, target_image_rect) ;
        - ornament : (layers, saved, sheet) ;
        - keychain : (layers, saved, job_offset : (X, Y) actuels de « Position du job », ou None, feuille de la
          planche (largeur, hauteur)) ;
        - garland : (layers, saved).

        Renvoie (clé, choix) pour le générateur validé, ou None si annulé :

        - library : (modèle, variantes, textes) ;
        - box : params, cut_layer, engrave_layer, decors, settings ;
        - puzzle : params (position comprise), cut_layer, settings ;
        - ornament : balls (liste de (prénom, params), au moins une), font (famille, gras, italique),
          sheet (largeur, hauteur), cut_layer, engrave_layer, settings ;
        - keychain : params, font, cut_layer, engrave_layer, settings, job_offset (X, Y voulus, ou None), sheet_entries
          (liste de SheetEntry de la planche, ou None : un seul porte-clés), plan (planche de l'aperçu, ou None),
          gap (mm entre pièces) ;
        - garland : params, font, cut_layer, engrave_layer, settings.

        `geometry` : taille et position enregistrées de la fenêtre (octets), ou None. `on_close(outil affiché,
        {clé: réglages des pages construites}, géométrie)` est appelé à chaque fermeture (Importer, Annuler, Échap,
        croix), avant le retour. `fresh(clé)` : arguments de l'outil sans ses réglages gardés, pour refaire une
        page qui ne se construit pas avec eux (réglages d'une ancienne version)."""
        # Importé ici : la fenêtre (et celle du porte-clés, qui charge ses polices) n'est chargée qu'à l'usage.
        from laser_studio.ui.dialogs.generators import GeneratorsDialog, PageEntry

        tools = [tool for tool in tool_plugins() if tool.key in requests]
        choices = {tool.key: tool.choice for tool in tools}

        def build(parent, make, key):
            try:
                return make(parent, *requests[key])
            except Exception:  # réglages gardés illisibles pour cet outil : la page repart de ses valeurs par défaut
                if fresh is None:
                    raise
                log.exception("Page de l'outil %s refaite sans ses réglages gardés", key)
                return make(parent, *fresh(key))

        # Deux groupes : les points de départ (« pour commencer » : la bibliothèque) puis les outils qui créent.
        pages = [PageEntry(tool.key, _without_emoji(tr(tool.short_title or tool.title)),
                           palette_icon(tool.icon, QApplication.palette()),
                           lambda parent, make=tool.dialog, key=tool.key: build(parent, make, key),
                           description=tr(tool.description) if tool.description else "",
                           group=tr("generators.group_models" if tool.start else "generators.group_create"),
                           help_page=tool.help_page)
                 for tool in sorted(tools, key=lambda tool: not tool.start)]
        dialog = GeneratorsDialog(self.parent, pages, start)
        dialog.restore_geometry(geometry)
        accepted = _accepted(dialog)
        if on_close is not None:
            on_close(dialog.current_key(), dialog.page_settings(), dialog.geometry_state())
        if not accepted or dialog.chosen is None:
            return None
        return dialog.chosen, choices[dialog.chosen](dialog.page(dialog.chosen))

    def jig(self, layers, obj_w, obj_h, has_selection, bed_w, bed_h, saved):
        """Gabarit : params, position_mode, position_xy, with_base, cut_layer, settings."""
        dialog = JigDialog(self.parent, layers, obj_w, obj_h, has_selection, bed_w, bed_h, saved)
        if not _accepted(dialog):
            return None
        return SimpleNamespace(params=dialog.jig_params(), position_mode=dialog.position_mode(),
                               position_xy=dialog.position_xy(), with_base=dialog.with_base(),
                               cut_layer=dialog.cut_layer_id(), settings=dialog.settings())

    # -- mise en page

    def nesting(self, bed_w, bed_h, n_selected, n_candidates, saved):
        """Imbrication : scope ("selection" ou "all"), options (feuille, marges, angles…), settings."""
        dialog = NestingDialog(self.parent, bed_w, bed_h, n_selected, n_candidates, saved)
        if not _accepted(dialog):
            return None
        return SimpleNamespace(scope=dialog.scope(), options=dialog.options(), settings=dialog.settings())

    def serial(self, texts, n_objects, width, height, bed_w, bed_h, saved):
        """Duplication en série : params, settings."""
        dialog = SerialDuplicateDialog(self.parent, texts, n_objects, width, height, bed_w, bed_h, saved)
        if not _accepted(dialog):
            return None
        return SimpleNamespace(params=dialog.params(), settings=dialog.settings())

    def circular_array(self, saved):
        """Réseau circulaire : réglages choisis (count, radius_mm, sweep_deg, rotate_copies), ou None."""
        dialog = CircularArrayDialog(self.parent, saved)
        return dialog.settings() if _accepted(dialog) else None
