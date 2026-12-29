"""Question asked when a change of order puts a cut before an engraving: a part already cut may move.

    guard = OrderGuard(document, layers, grbl, dialogs)
    guard.accepts(order_before)          # objects moved in the list, when the job follows it (GrblConfig.object_order)
    guard.confirm_list_order()           # "Graver dans l'ordre de la liste" just ticked
    guard.accepts_layer_move(id, -1)     # Layers tab, when cuts are not automatically done last (safe_cut_order)

With the default settings (order of the layers, cuts last), nothing is ever asked.
"""
from laser_studio.i18n import tr
from laser_studio.models.layer_modes import MODE_CUT


class OrderGuard:
    """`document`: VectorDocument; `layers`: LayersModel; `grbl`: GrblConfig; `dialogs`: UserDialogs."""

    def __init__(self, document, layers, grbl, dialogs):
        self.document = document
        self.layers = layers
        self.grbl = grbl
        self.dialogs = dialogs

    def _modes(self, obj):
        """Modes of the enabled layers of an object, None for an image."""
        if obj.is_ignored():
            return set()
        used = [self.layers.get(layer_id) for layer_id, _path in obj.engraving_parts()]
        return {layer.mode for layer in used if layer is not None and layer.enabled} | (
            {None} if obj.raster_parts() else set())

    def _inversions(self, order):
        """Pairs (cut, engraving) of the objects where the cut comes first: higher in the list, so further in
        `order`. A group which engraves and cuts is a whole part: its own cut counts for nothing here."""
        modes = [(id(obj), self._modes(obj)) for obj in order]
        return {(cut, engraved) for index, (engraved, below) in enumerate(modes) if below - {MODE_CUT}
                for cut, above in modes[index + 1:] if above == {MODE_CUT}}

    def _confirm(self):
        return self.dialogs.confirm_default_no(tr("order.cut_first_title"), tr("order.cut_first_question"))

    def accepts(self, before):
        """After a move in the list: ask if a cut has just gone before an engraving.

        Args:
            before: order of the objects before the move.

        Returns:
            False if the user refuses the new order.
        """
        if not self.grbl.object_order:
            return True
        return not self._inversions(self.document.objects) - self._inversions(before) or self._confirm()

    def confirm_list_order(self):
        """The job has just been set to follow the list: ask if a cut comes before an engraving there; refused, the
        order of the layers comes back."""
        if self.grbl.object_order and self._inversions(self.document.objects) and not self._confirm():
            self.grbl.update(object_order=False)

    def accepts_layer_move(self, layer_id, delta):
        """Before a move in the Layers tab: ask if a cutting layer is about to go before an engraving layer. Only
        layers used by the drawing count.

        Args:
            layer_id: layer about to move.
            delta: -1 up, +1 down.

        Returns:
            False if the user refuses the move.
        """
        if self.grbl.safe_cut_order or self.grbl.object_order:
            return True                                  # cuts done last anyway, or order of the list
        order = self.layers.layers
        index = next((i for i, layer in enumerate(order) if layer.id == layer_id), None)
        if index is None or not 0 <= index + delta < len(order):
            return True
        first, second = (order[index], order[index + delta]) if delta < 0 else (order[index + delta], order[index])
        used = {part_layer for obj in self.document.objects if not obj.is_ignored()
                for part_layer, _path in obj.engraving_parts()}
        risky = (first.mode == MODE_CUT and second.mode != MODE_CUT and first.enabled and second.enabled
                 and {first.id, second.id} <= used)
        return not risky or self._confirm()
