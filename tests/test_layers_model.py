"""Modèle des calques (models/layers.py) : toute modification passe par
LayersModel, qui émet ses signaux et l'écrit dans le journal de débogage.
Le tableau des calques (LayerManagerWidget) suit le modèle."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import QEvent, Qt
    from PyQt6.QtGui import QFocusEvent
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QWidget
    from laser_studio.models.layers import LAYER_MODES, LayersModel, LaserLayer
    from laser_studio.ui.tabs.layers.layer_table import LayerManagerWidget
except ImportError:  # PyQt6 manquant
    LayersModel = None

LOGGER = "laser_studio.gravure.modeles"


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class LayersModelTests(unittest.TestCase):
    def make(self):
        model = LayersModel()
        events = []
        model.layer_changed.connect(lambda i, c: events.append(("changed", i, c)))
        model.layer_added.connect(lambda i: events.append(("added", i)))
        model.layer_removed.connect(lambda i: events.append(("removed", i)))
        model.layers_reordered.connect(lambda: events.append(("reordered",)))
        model.layers_reset.connect(lambda: events.append(("reset",)))
        model.changed.connect(lambda: events.append(("any",)))
        return model, events

    def test_old_name_still_works(self):
        self.assertIs(LayersModel, LayersModel)

    def test_update_emits_only_what_changed(self):
        model, events = self.make()
        engrave = model.engrave_layer()
        changes = model.update(engrave.id, power=80, speed=engrave.speed)
        self.assertEqual(changes, {"power": 80.0})
        self.assertEqual(events, [("changed", engrave.id, {"power": 80.0}), ("any",)])

    def test_update_without_change_emits_nothing(self):
        model, events = self.make()
        engrave = model.engrave_layer()
        self.assertEqual(model.update(engrave.id, power=engrave.power), {})
        self.assertEqual(events, [])

    def test_values_are_converted_and_invalid_ones_ignored(self):
        model, _events = self.make()
        engrave = model.engrave_layer()
        model.update(engrave.id, speed="1200", power="abc", mode="Inconnu")
        self.assertEqual(engrave.speed, 1200)
        self.assertEqual(engrave.power, 35.0)
        self.assertEqual(engrave.mode, "engrave_fill")

    def test_unknown_setting_is_a_programming_error(self):
        model, _events = self.make()
        with self.assertRaises(KeyError):
            model.update(model.layers[0].id, puissance=80)

    def test_unknown_layer_is_ignored(self):
        model, events = self.make()
        with self.assertLogs(LOGGER, "WARNING"):
            self.assertEqual(model.update("nope", power=10), {})
        self.assertEqual(events, [])

    def test_every_change_is_logged_with_old_and_new_value(self):
        model, _events = self.make()
        engrave = model.engrave_layer()
        with self.assertLogs(LOGGER, "INFO") as logs:
            model.update(engrave.id, power=80)
        self.assertIn("power 35.0 -> 80.0", logs.output[0])
        self.assertIn(engrave.name, logs.output[0])

    def test_add_remove_move_emit_their_signal(self):
        model, events = self.make()
        layer = model.add_layer()
        self.assertEqual(events[-2:], [("added", layer.id), ("any",)])
        self.assertEqual(model.move_layer(layer.id, -1), len(model.layers) - 2)
        self.assertEqual(events[-2:], [("reordered",), ("any",)])
        model.remove_layer(layer.id)
        self.assertEqual(events[-2:], [("removed", layer.id), ("any",)])
        self.assertIsNone(model.get(layer.id))

    def test_load_list_resets_and_repairs_corrupted_values(self):
        model, events = self.make()
        model.load_list([{"id": "a1", "name": "X", "mode": "Découpe", "power": "abc", "speed": "x"}])
        self.assertEqual(events, [("reset",), ("any",)])
        layer = model.get("a1")
        defaults = LaserLayer()
        self.assertEqual((layer.power, layer.speed), (defaults.power, defaults.speed))
        self.assertEqual({layer.role for layer in model.layers}, {"engrave", "cut", "mark"})

    def test_engrave_layer_is_the_first_fill_layer(self):
        model, _events = self.make()
        self.assertEqual(model.engrave_layer().mode, "engrave_fill")
        model.update(model.engrave_layer().id, mode="cut")
        self.assertIs(model.engrave_layer(), model.layers[0])   # plus de remplissage : le premier


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class EngraveLayerChoiceTests(unittest.TestCase):
    """Calque de la gravure des images choisi dans l'onglet image : c'est lui
    que lit la génération (engrave_layer)."""

    def make(self):
        model = LayersModel()
        photo = model.add_layer()
        model.update(photo.id, mode="engrave_fill", power=60)
        chosen = []
        model.engrave_layer_selected.connect(chosen.append)
        return model, photo, chosen

    def test_chosen_layer_is_the_engrave_layer(self):
        model, photo, chosen = self.make()
        self.assertIs(model.engrave_layer(), model.layers[0])      # par défaut : le premier
        with self.assertLogs(LOGGER, "INFO"):
            self.assertTrue(model.select_engrave_layer(photo.id))
        self.assertIs(model.engrave_layer(), photo)
        self.assertEqual(chosen, [photo.id])
        self.assertFalse(model.select_engrave_layer(photo.id))      # déjà choisi : rien
        self.assertEqual(chosen, [photo.id])

    def test_a_layer_that_does_not_engrave_cannot_be_chosen(self):
        model, _photo, chosen = self.make()
        cut = next(layer for layer in model.layers if layer.mode == "cut")
        with self.assertLogs(LOGGER, "WARNING"):
            self.assertFalse(model.select_engrave_layer(cut.id))
        self.assertEqual(chosen, [])

    def test_back_to_the_first_engrave_layer_when_the_choice_disappears(self):
        model, photo, _chosen = self.make()
        model.select_engrave_layer(photo.id)
        model.update(photo.id, mode="cut")                         # ne grave plus
        self.assertIs(model.engrave_layer(), model.layers[0])
        model.update(photo.id, mode="engrave_fill")
        self.assertIs(model.engrave_layer(), photo)
        model.remove_layer(photo.id)
        self.assertIs(model.engrave_layer(), model.layers[0])


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class LayerModeCodeTests(unittest.TestCase):
    """Modes : des codes indépendants de la langue ; les anciens libellés
    français (projets, profils, matériaux d'avant 2.6) sont convertis."""

    def test_base_layers_use_codes(self):
        self.assertEqual([layer.mode for layer in LayersModel().layers], ["engrave_fill", "cut", "mark"])

    def test_old_french_labels_are_converted_when_loading(self):
        model = LayersModel()
        model.load_list([{"id": "a", "name": "A", "mode": "Gravure Remplie"},
                         {"id": "b", "name": "B", "mode": "Découpe"},
                         {"id": "c", "name": "C", "mode": "Marquage (Contour)"}])
        self.assertEqual([model.get(i).mode for i in "abc"], ["engrave_fill", "cut", "mark"])

    def test_old_french_label_is_converted_by_update(self):
        model = LayersModel()
        model.update(model.layers[0].id, mode="Découpe")
        self.assertEqual(model.layers[0].mode, "cut")

    def test_mode_is_shown_translated(self):
        from laser_studio.i18n import tr
        from laser_studio.models.layers import layer_label
        engrave = LayersModel().engrave_layer()
        self.assertEqual(layer_label(engrave), f"{engrave.name}  [{tr('layers.mode.fill')}]")


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class TypedFieldLogTests(unittest.TestCase):
    """Un texte saisi au clavier : le modèle suit chaque frappe, le journal
    n'écrit qu'une ligne à la fin de la saisie."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_typing_a_layer_name_gives_one_log_line(self):
        model = LayersModel()
        layer = model.add_layer()
        with self.assertLogs(LOGGER, "INFO") as logs:
            for text in ("L", "Lo", "Log", "Logo"):
                model.update(layer.id, name=text)
            self.assertEqual(layer.name, "Logo")          # le modèle suit chaque frappe
            model.flush_log()                              # fin de la saisie
        name_lines = [line for line in logs.output if " name " in line]
        self.assertEqual(len(name_lines), 1)
        self.assertIn("name 'Calque 4' -> 'Logo'", name_lines[0])

    def test_typing_start_gcode_gives_one_log_line(self):
        from laser_studio.models.grbl import GrblConfig
        grbl = GrblConfig()
        with self.assertLogs(LOGGER, "INFO") as logs:
            for text in ("G", "G2", "G21"):
                grbl.update(start_gcode=text)
            grbl.update(smax=500)                          # réglage ordinaire : tout de suite
            grbl.flush_log()
        self.assertEqual(len([line for line in logs.output if "start_gcode" in line]), 1)
        self.assertTrue(any("smax 1000 -> 500" in line for line in logs.output))


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class LayerTableFollowsModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        model = LayersModel()
        widget = LayerManagerWidget(model, focal_getter=lambda: 0.1)
        self.addCleanup(widget.deleteLater)
        return model, widget

    def test_change_made_elsewhere_is_shown(self):
        """Matériau, profil machine, matrice : le tableau affiche la valeur."""
        model, widget = self.make()
        engrave = model.engrave_layer()
        model.update(engrave.id, power=80, enabled=False)
        editors = widget._editors[engrave.id]
        self.assertEqual(editors["power"].value(), 80.0)
        self.assertFalse(editors["enabled"].isChecked())

    def test_typing_in_the_table_updates_the_model(self):
        model, widget = self.make()
        engrave = model.engrave_layer()
        widget._editors[engrave.id]["power"].setValue(65)
        self.assertEqual(engrave.power, 65.0)

    def test_reload_rebuilds_the_rows(self):
        model, widget = self.make()
        model.load_list(model.to_list() + [{"id": "zz", "name": "Extra", "mode": "cut"}])
        self.assertEqual(widget.table.rowCount(), 4)
        self.assertIn("zz", widget._editors)

    def test_widget_relays_model_changes(self):
        model, widget = self.make()
        received = []
        widget.layers_changed.connect(lambda: received.append(True))
        model.update(model.layers[0].id, passes=3)
        self.assertEqual(received, [True])


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class LayerDetailsPanelTests(unittest.TestCase):
    """« Configurer » : la liste garde l'essentiel, le volet montre les réglages du calque choisi selon son mode."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        model = LayersModel()
        widget = LayerManagerWidget(model, focal_getter=lambda: 0.1)
        self.addCleanup(widget.deleteLater)
        return model, widget

    def shown(self, widget, layer_id):
        """Clés des réglages du volet visibles pour ce calque."""
        form = widget._editors[layer_id]["form"]
        return {key for row, (key, _l, _m) in enumerate(widget.DETAIL_ROWS, start=1) if form.isRowVisible(row)}

    def test_list_has_seven_columns_with_active_visible(self):
        _model, widget = self.make()
        self.assertEqual(widget.table.columnCount(), 7)
        self.assertEqual(widget.COLUMN_KEYS[-1], "layers.col.active")

    def test_only_the_settings_of_the_mode_are_shown(self):
        model, widget = self.make()
        fill, cut = model.layers[0], model.layers[1]                 # calques de base : gravure, découpe
        self.assertEqual(self.shown(widget, fill.id),
                         {"line_interval", "scan_angle", "overscan", "by_object", "laser_cmd", "air"})
        self.assertEqual(self.shown(widget, cut.id), {"tabs", "tab_width", "kerf", "lead", "ramp", "laser_cmd", "air"})
        model.update(cut.id, mode="perforate")              # changement de mode : le volet suit
        self.assertEqual(self.shown(widget, cut.id), {"perf_dash", "perf_gap", "ramp", "laser_cmd", "air"})

    def test_panel_follows_the_chosen_layer(self):
        model, widget = self.make()
        self.assertEqual(widget.details.currentIndex(), 0)
        widget.table.setCurrentCell(2, 1)
        self.assertEqual(widget.details.currentIndex(), 2)
        # Un focus rendu sans geste (fenêtre réactivée en y revenant à la souris, champ voisin d'un champ disparu,
        # menu refermé) ne choisit pas le calque : le survol changeait la ligne choisie.
        power = widget._editors[model.layers[1].id]["power"]
        for reason in (Qt.FocusReason.ActiveWindowFocusReason, Qt.FocusReason.OtherFocusReason,
                       Qt.FocusReason.PopupFocusReason):
            widget.eventFilter(power, QFocusEvent(QEvent.Type.FocusIn, reason))
            self.assertEqual(widget.table.currentRow(), 2, reason)
        # Un champ de la ligne pris au clic ou par Tab choisit le calque.
        for row, reason in ((1, Qt.FocusReason.TabFocusReason), (0, Qt.FocusReason.MouseFocusReason)):
            editor = widget._editors[model.layers[row].id]["power"]
            widget.eventFilter(editor, QFocusEvent(QEvent.Type.FocusIn, reason))
            self.assertEqual((widget.table.currentRow(), widget.details.currentIndex()), (row, row))

    def test_hovering_a_row_does_not_choose_it(self):
        model, widget = self.make()
        widget.resize(1400, 500)
        widget.show()
        self.addCleanup(widget.hide)
        for part in [widget.table, *widget.table.findChildren(QWidget)]:
            part.setMouseTracking(True)          # comme sous le thème de l'application : survol suivi
        widget.table.setCurrentCell(0, 1)
        for key in ("name", "power", "mode"):
            field = widget._editors[model.layers[2].id][key]
            QTest.mouseMove(field, field.rect().center())
            self.assertEqual(widget.table.currentRow(), 0, key)
        QTest.mouseClick(widget._editors[model.layers[2].id]["name"], Qt.MouseButton.LeftButton)
        self.assertEqual(widget.table.currentRow(), 2)

    def test_panel_is_anchored_at_the_top(self):
        model, widget = self.make()
        widget.resize(1400, 1300)
        widget.show()
        self.addCleanup(widget.hide)
        layer = model.layers[0]
        widget.table.setCurrentCell(0, 1)
        for mode in LAYER_MODES:
            model.update(layer.id, mode=mode)
            self.app.processEvents()
            editors = widget._editors[layer.id]
            form = editors["form"]
            title = editors["title"].geometry()
            first = next(form.itemAt(row, form.ItemRole.FieldRole).geometry()
                         for row in range(1, form.rowCount()) if form.isRowVisible(row))
            self.assertLess(title.top(), 20, mode)
            self.assertLess(first.top() - title.bottom(), 40, mode)      # le premier réglage juste sous le titre

    def test_chosen_layer_stays_chosen_after_a_move_and_new_one_is_chosen(self):
        model, widget = self.make()
        widget.table.setCurrentCell(1, 1)
        moved = model.layers[1].id
        widget.on_move(1)
        self.assertEqual(model.layers[widget.table.currentRow()].id, moved)
        self.assertEqual(widget.details.currentIndex(), widget.table.currentRow())
        widget.on_add()
        self.assertEqual(widget.table.currentRow(), len(model.layers) - 1)
        self.assertEqual(widget.details.count(), len(model.layers))

    def test_title_follows_the_name(self):
        model, widget = self.make()
        layer = model.add_layer()
        model.update(layer.id, name="Logo")
        self.assertIn("Logo", widget._editors[layer.id]["title"].text())


if __name__ == "__main__":
    unittest.main()
