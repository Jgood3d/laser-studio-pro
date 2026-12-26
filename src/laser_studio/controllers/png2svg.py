"""SVG created by the "Vectorisation d'image" (image vectorization) tab (Png2SvgTab): sending to the vector editor
and saving to a file.
"""

import os
import tempfile

from laser_common.files import atomic_write_text
from laser_studio.i18n import tr
from laser_studio.vector.svg_tree_import import import_svg_tree


class Png2SvgController:
    """Turn the SVG of the tab into objects of the vector editor, or save it.

    Same reading as the "Importer" (import) button (vector/svg_tree_import.py), through a temporary file: the
    converter only works in memory. Everything goes to the default SVG layer.

        png2svg = Png2SvgController(
            self, self.layer_manager,
            bed_height=lambda: self.machine.bed_h,
            add_to_vector_editor=self.vector_editor.add_objects,
        )
        tab.send_to_vector_requested.connect(png2svg.send_to_vector_editor)
        tab.export_requested.connect(png2svg.export_svg)

    `parent`: window of the messages. `layer_manager`: layers (the objects go to the default SVG layer).
    `bed_height()`: depth of the bed in mm. `add_to_vector_editor(objects)`: adds the objects to the editor and
    shows it.
    """

    def __init__(
        self, parent, layer_manager, bed_height, add_to_vector_editor, dialogs=None
    ):
        # Boîtes de dialogue (UserDialogs) : celles de la fenêtre, ou un objet
        # qui répond à la place de l'utilisateur dans les tests.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(parent)
        self._dialogs = dialogs
        self._layers = layer_manager
        self._bed_height = bed_height
        self._add_to_vector_editor = add_to_vector_editor

    def send_to_vector_editor(self, svg_text):
        """Add the objects of the SVG to the vector editor, then say so.

        Args:
            svg_text: SVG of the vectorisation.
        """
        if not self._layers.layers:
            self._dialogs.warning(tr("vector.no_layer_title"), tr("vector.no_layer_body"))
            return
        try:
            layer = self._layers.default_svg_layer()
            objects = self._svg_objects(svg_text, self._layer_for(svg_text, layer))
        except Exception as e:
            self._dialogs.error(tr("vector.svg_error_title"), tr("vector.svg_error").format(error=e))
            return
        if not objects:
            self._dialogs.info(tr("vector.svg_empty_title"), tr("vector.svg_empty"))
            return
        self._add_to_vector_editor(objects)
        names = {self._layers.get(obj.layer_id).name for obj in objects if self._layers.get(obj.layer_id)}
        self._dialogs.notify(tr("vector.svg_success").format(count=len(objects),
                                                             layer=", ".join(sorted(names)) or layer.name))

    def _layer_for(self, svg_text, cut_layer):
        """Layer of each role. Fills ("Remplissage" (fill) rendering): same reading as the "Importer" button, black
        on the engraving layer, red on the cutting one. Strokes only ("Contour" (outline) rendering, centre
        line): everything on the cutting layer, as a black stroke is a stroke to follow and not a surface to
        engrave.

        Args:
            svg_text: SVG of the vectorisation.
            cut_layer: default cutting layer.

        Returns:
            A function giving the layer identifier of a role.
        """
        if 'fill="none"' in svg_text:
            return lambda _role: cut_layer.id
        return lambda role: self._layers.layer_for_role(role).id if role else cut_layer.id

    def export_svg(self, svg_text):
        """Save the SVG into the file chosen by the user. Return the path, or None.

        Args:
            svg_text: SVG to save.

        Returns:
            The path of the file, or None.
        """
        path = self._dialogs.save_file(tr("png2svg.export_svg"), "vectorisation.svg", "SVG (*.svg)")
        if not path:
            return None
        if not path.lower().endswith(".svg"):
            path += ".svg"
        try:
            atomic_write_text(path, svg_text)
        except OSError as error:
            self._dialogs.error(tr("png2svg.export_svg"), str(error))
            return None
        self._dialogs.notify(tr("png2svg.export_success"))
        return path

    def _svg_objects(self, svg_text, layer_for):
        """Vector objects of the SVG, each on the layer of `layer_for(role)` (the importer reads a file: the text
        goes through a temporary file).

        Args:
            svg_text: SVG to read.
            layer_for: gives the layer identifier of a role.

        Returns:
            The vector objects.
        """
        fd, path = tempfile.mkstemp(suffix=".svg")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(svg_text)
            return import_svg_tree(path, layer_for, self._bed_height())
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
