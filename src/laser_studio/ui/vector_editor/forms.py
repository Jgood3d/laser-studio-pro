"""Input windows of the vector editor, as seen by the controllers: each method opens a window (text, medal,
generators and library, nesting, series, jig) and returns what the user chose, as plain values, or None if
cancelled.

The controllers (controllers/vector_editor.py, generators.py, layout.py) build no window: they receive an
EditorForms, as they receive UserDialogs for messages. In tests, they are given an object which has the same
methods and answers in place of the user.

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
    """Label without its leading emoji (📦, 🧩), which would duplicate the icon."""
    return label.split(" ", 1)[-1] if label and not label[0].isalnum() else label


def _accepted(dialog):
    return dialog.exec() == QDialog.DialogCode.Accepted


class EditorForms:
    """Modal windows, centred on `parent`."""

    def __init__(self, parent=None):
        self.parent = parent

    # -- objets du canevas

    # `before_apply()` : appelé une fois la fenêtre validée, avant que ses réglages soient appliqués à l'objet
    # (la fenêtre l'a remis dans son état d'origine) : c'est là que l'appelant prend l'étape d'annulation.

    def text(self, layers, obj, on_preview, is_new=False, before_apply=lambda: None):
        """Settings of the text `obj`, with live preview (`on_preview()`). Validated: the settings are applied to
        `obj` and True is returned; cancelled: `obj` goes back to its original state, False is returned.

        Args:
            layers: LayersModel of the document.
            obj: text object being edited.
            on_preview: called after each change of the live preview.
            is_new: True for a text that has just been inserted.
            before_apply: called before the validated settings are applied.

        Returns:
            True if validated, False if cancelled (the object is then restored).
        """
        dialog = TextInsertDialog(layers, text_obj=obj, parent=self.parent, is_new=is_new, on_preview=on_preview)
        if not dialog.exec():
            return False
        before_apply()
        dialog.get_object()
        return True

    def svg_properties(self, layers, obj, title, before_apply=lambda: None):
        """Layer of an imported path: applied to `obj` if validated (return True).

        Args:
            layers: LayersModel of the document.
            obj: imported path object.
            title: title of the dialog.
            before_apply: called before the choice is applied.

        Returns:
            True if validated and applied, False if cancelled.
        """
        dialog = AssignLayerDialog(layers, svg_obj=obj, title=title, parent=self.parent)
        if not dialog.exec():
            return False
        before_apply()
        dialog.apply_to(obj)
        return True

    def medal(self, layers):
        """Medal texts: arguments of text_follow.medal_texts (texts, font, size, margin, layer), or None.

        Args:
            layers: LayersModel of the document.

        Returns:
            The arguments of `text_follow.medal_texts`, or None if cancelled.
        """
        dialog = MedalTextDialog(layers, parent=self.parent)
        return dialog.values() if dialog.exec() else None

    def crop_image(self, image, box, mm_per_px, on_accept):
        """Crop window of a canvas image, not modal (GNOME would attach a modal window to the main window);
        validated, `on_accept(frame)` (None: whole image).

        Args:
            image: image to crop.
            box: current crop frame, None for the whole image.
            mm_per_px: size of one image pixel in mm.
            on_accept: called with the new frame, None for the whole image.

        Returns:
            The CropDialog, shown but not modal.
        """
        from laser_studio.ui.vector_editor.image.crop_dialog import CropDialog   # import ici : seulement à l'ouverture

        dialog = CropDialog(image, box, mm_per_px, self.parent)
        dialog.accepted.connect(lambda: on_accept(dialog.box()))
        dialog.show()
        return dialog

    def dither_comparison(self, thumbnails, on_choose):
        """Thumbnails of the dithering algorithms; a click calls `on_choose(algorithm)`.

        Args:
            thumbnails: previews of the image with each dithering algorithm.
            on_choose: called with the clicked algorithm.
        """
        from laser_studio.ui.dialogs.dither_comparison import DitherComparisonDialog   # import ici : à l'ouverture

        dialog = DitherComparisonDialog(self.parent, thumbnails)
        dialog.algorithm_chosen.connect(on_choose)
        dialog.exec()

    def group_resize(self, width_mm, height_mm):
        """New size (width, height) in mm of the selection, from its current size, or None.

        Args:
            width_mm: current width of the selection in mm.
            height_mm: current height of the selection in mm.

        Returns:
            The new size (width, height) in mm, or None if cancelled.
        """
        dialog = GroupResizeDialog(width_mm, height_mm, self.parent)
        return dialog.size_mm() if _accepted(dialog) else None

    # -- générateurs

    def generators(self, start, requests, geometry=None, on_close=None, fresh=None):
        """Single window of the generators, opened on `start` ("library", "box", "puzzle", "ornament", "keychain").
        `requests`: arguments of each generator, by key (a missing generator has no page):

        - library: (categories, thumbnail size, callback of the chosen size);
        - box: (layers, bed_w, bed_h, saved);
        - puzzle: (layers, bed_w, bed_h, saved, target_image_rect);
        - ornament: (layers, saved, sheet);
        - keychain: (layers, saved, job_offset: current (X, Y) of "Position du job" (job position), or None,
          sheet of the batch (width, height));
        - garland: (layers, saved).

        Return (key, choice) for the validated generator, or None if cancelled:

        - library: (model, variants, texts);
        - box: params, cut_layer, engrave_layer, decors, settings;
        - puzzle: params (position included), cut_layer, settings;
        - ornament: balls (list of (first name, params), at least one), font (family, bold, italic), sheet
          (width, height), cut_layer, engrave_layer, settings;
        - keychain: params, font, cut_layer, engrave_layer, settings, job_offset (wanted X, Y, or None),
          sheet_entries (list of SheetEntry of the sheet, or None: a single keychain), plan (sheet of the
          preview, or None), gap (mm between parts);
        - garland: params, font, cut_layer, engrave_layer, settings.

        `geometry`: saved size and position of the window (bytes), or None. `on_close(shown tool, {key: settings
        of the built pages}, geometry)` is called at each closing (Import, Cancel, Esc, cross), before returning.
        `fresh(key)`: arguments of the tool without its saved settings, to rebuild a page which cannot be built
        with them (settings of an old version).

        Args:
            start: key of the generator shown first.
            requests: arguments of each generator page, by key.
            geometry: saved size and position of the window as bytes, or None.
            on_close: called at each closing with the shown tool, the settings of the built pages and the
                geometry.
            fresh: returns the arguments of a tool without its saved settings, to rebuild a page that fails
                to build.

        Returns:
            The pair (key, choice) of the validated generator, or None if cancelled.
        """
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
        """Jig: params, position_mode, position_xy, with_base, cut_layer, settings.

        Args:
            layers: LayersModel of the document.
            obj_w: width of the object to hold in mm.
            obj_h: height of the object to hold in mm.
            has_selection: True if objects are selected.
            bed_w: bed width in mm.
            bed_h: bed height in mm.
            saved: settings kept from the previous use.

        Returns:
            A namespace (params, position_mode, position_xy, with_base, cut_layer, settings), or None if
            cancelled.
        """
        dialog = JigDialog(self.parent, layers, obj_w, obj_h, has_selection, bed_w, bed_h, saved)
        if not _accepted(dialog):
            return None
        return SimpleNamespace(params=dialog.jig_params(), position_mode=dialog.position_mode(),
                               position_xy=dialog.position_xy(), with_base=dialog.with_base(),
                               cut_layer=dialog.cut_layer_id(), settings=dialog.settings())

    # -- mise en page

    def nesting(self, bed_w, bed_h, n_selected, n_candidates, saved):
        """Nesting: scope ("selection" or "all"), options (sheet, margins, angles…), settings.

        Args:
            bed_w: bed width in mm.
            bed_h: bed height in mm.
            n_selected: number of selected objects.
            n_candidates: number of objects that can be nested.
            saved: settings kept from the previous use.

        Returns:
            A namespace (scope "selection" or "all", options, settings), or None if cancelled.
        """
        dialog = NestingDialog(self.parent, bed_w, bed_h, n_selected, n_candidates, saved)
        if not _accepted(dialog):
            return None
        return SimpleNamespace(scope=dialog.scope(), options=dialog.options(), settings=dialog.settings())

    def serial(self, texts, n_objects, width, height, bed_w, bed_h, saved):
        """Serial duplication: params, settings.

        Args:
            texts: texts of the selection that can vary between copies.
            n_objects: number of objects duplicated.
            width: width of the selection in mm.
            height: height of the selection in mm.
            bed_w: bed width in mm.
            bed_h: bed height in mm.
            saved: settings kept from the previous use.

        Returns:
            A namespace (params, settings), or None if cancelled.
        """
        dialog = SerialDuplicateDialog(self.parent, texts, n_objects, width, height, bed_w, bed_h, saved)
        if not _accepted(dialog):
            return None
        return SimpleNamespace(params=dialog.params(), settings=dialog.settings())

    def circular_array(self, saved):
        """Circular array: chosen settings (count, radius_mm, sweep_deg, rotate_copies), or None.

        Args:
            saved: settings kept from the previous use.

        Returns:
            The settings (count, radius_mm, sweep_deg, rotate_copies), or None if cancelled.
        """
        dialog = CircularArrayDialog(self.parent, saved)
        return dialog.settings() if _accepted(dialog) else None
