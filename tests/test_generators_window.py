"""Fenêtre unique des générateurs (ui/dialogs/generators) : liste en groupes, en-tête, pied commun (un seul couple
« Importer » / « Annuler » pour tous, « Réinitialiser », état), contrat de page."""
import os
import sys
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QDesktopServices, QIcon, QShortcut
    from PyQt6.QtWidgets import QDialog, QLineEdit, QVBoxLayout
    from laser_studio.core import preferences
    from laser_studio.ui.help import doc_url
    from laser_studio.i18n import tr
    from laser_studio.ui.dialogs.generators import GeneratorsDialog, PageEntry, PageState
except ImportError:  # PyQt6 missing
    GeneratorsDialog = None


def fake_generator(parent):
    """Page sans contrat (ni page_state, ni reset_settings) : la fenêtre lui donne un état neutre."""
    dialog = QDialog(parent)
    dialog.field = QLineEdit()                                  # a setting
    QVBoxLayout(dialog).addWidget(dialog.field)
    return dialog


def contract_page(parent):
    """Page qui suit le contrat (PageState) : pas de boutons à elle, « Réinitialiser » géré."""
    dialog = QDialog(parent)
    dialog.page_state = PageState(dialog, reset_tip="Remet la taille")
    dialog.field = QLineEdit("réglé")
    dialog.reset_settings = lambda: dialog.field.setText("")
    QVBoxLayout(dialog).addWidget(dialog.field)
    return dialog


@unittest.skipIf(GeneratorsDialog is None, "PyQt6 non importable ici")
class GeneratorsWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.window = GeneratorsDialog(None, [("box", "Boîte", QIcon(), fake_generator),
                                              ("puzzle", "Puzzle", QIcon(), fake_generator)], start="puzzle")
        self.addCleanup(self.window.deleteLater)

    def test_a_page_without_state_gets_a_neutral_one(self):
        page = self.window.page("puzzle")
        self.assertIsInstance(page.page_state, PageState)
        self.assertTrue(self.window.import_button.isEnabled())
        self.assertFalse(self.window.reset_button.isEnabled())
        self.assertEqual(self.window.current_key(), "puzzle")

    def test_import_follows_the_state_of_the_shown_generator(self):
        self.window.page("puzzle").page_state.update(ready=False)          # invalid settings
        self.assertFalse(self.window.import_button.isEnabled())
        self.window.list.setCurrentRow(0)                       # the box, valid
        self.assertTrue(self.window.import_button.isEnabled())
        self.window.list.setCurrentRow(1)
        self.assertFalse(self.window.import_button.isEnabled())
        self.window.page("puzzle").page_state.update(ready=True)
        self.assertTrue(self.window.import_button.isEnabled())

    def test_cancel_is_translated_and_comes_before_import(self):
        """Pas de bouton standard de Qt (il s'écrirait « Cancel » sans traducteur Qt) ; « Annuler » puis « Importer »
        sur tous les systèmes."""
        self.assertEqual(self.window.cancel_button.text(), tr("common.cancel"))
        self.window.show()
        self.addCleanup(self.window.hide)
        self.assertLess(self.window.cancel_button.x(), self.window.import_button.x())
        self.window.cancel_button.click()
        self.assertEqual(self.window.result(), QDialog.DialogCode.Rejected)

    def test_no_focus_frame_on_the_chosen_tool(self):
        self.assertIn("outline: 0", self.window.list.styleSheet())

    def test_tab_goes_from_the_list_to_the_settings_then_to_the_buttons(self):
        self.window.show()
        self.addCleanup(self.window.hide)
        for row in (0, 1):                                      # also for a page built after opening
            self.window.list.setCurrentRow(row)
            chain, widget = [], self.window.list
            for _ in range(5):
                widget = widget.nextInFocusChain()
                while (not (widget.focusPolicy() & Qt.FocusPolicy.TabFocus) or not widget.isVisible()
                       or not widget.isEnabled()):
                    widget = widget.nextInFocusChain()
                chain.append(widget)
            page = self.window.page(self.window.current_key())
            self.assertIs(chain[0], page.field)
            # "Reset" and help are greyed out here (no reset, no help page): Tab skips them; the header icons
            # come after the footer buttons.
            self.assertEqual(chain[1:4], [self.window.cancel_button, self.window.import_button,
                                          self.window.fullscreen_button])
            self.assertIs(chain[4], self.window.list)

    def test_page_settings_of_every_built_page(self):
        """Relevés à la fermeture : les pages construites qui ont des réglages ; une page en erreur est passée."""
        self.window.page("puzzle").settings = lambda: {"cols": 7}
        self.assertEqual(self.window.page_settings(), {"puzzle": {"cols": 7}})     # the box: not built
        self.window.page("box").settings = lambda: 1 / 0
        with self.assertLogs(level="ERROR"):
            self.assertEqual(self.window.page_settings(), {"puzzle": {"cols": 7}})

    def test_geometry_comes_back_on_a_current_screen(self):
        """Fenêtre fermée sur un écran débranché depuis : elle revient sur un écran actuel, à sa taille."""
        self.window.resize(500, 400)
        self.window.move(5000, 4000)
        state = self.window.geometry_state()
        other = GeneratorsDialog(None, [("box", "Boîte", QIcon(), fake_generator)], start="box")
        self.addCleanup(other.deleteLater)
        self.assertTrue(other.restore_geometry(state))
        self.assertEqual(other.size().width(), 500)
        self.assertTrue(other.screen().availableGeometry().intersects(other.frameGeometry()))

    def test_unreadable_geometry_falls_back_to_the_screen_size(self):
        size = self.window.size()
        for state in (None, b"pas une geometrie", "texte", 3):
            self.assertFalse(self.window.restore_geometry(state))
            self.assertEqual(self.window.size(), size)

    def test_import_validates_the_shown_generator(self):
        self.window.import_button.click()
        self.assertEqual(self.window.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(self.window.chosen, "puzzle")


@unittest.skipIf(GeneratorsDialog is None, "PyQt6 non importable ici")
class GeneratorsShellTests(unittest.TestCase):
    """Liste en groupes, en-tête, pied commun et contrat de page."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.helped = []
        pages = [PageEntry("library", "Bibliothèque", QIcon(), fake_generator, "Modèles prêts", "Modèles",
                           "aide/outil-bibliotheque/"),
                 PageEntry("box", "Boîte", QIcon(), fake_generator, "Boîte à encoches", "Créer"),
                 PageEntry("keychain", "Porte-clés", QIcon(), contract_page, "Prénom ou image", "Créer",
                           "aide/outil-porte-cles/")]
        self.window = GeneratorsDialog(None, pages, start="keychain", open_help=self.helped.append)
        self.addCleanup(self.window.deleteLater)

    def show(self, key):
        self.window.list.setCurrentRow(self.window._rows[key])
        return self.window.page(key)

    def test_two_groups_whose_titles_are_not_tools(self):
        items = [self.window.list.item(row) for row in range(self.window.list.count())]
        titles = [item for item in items if not item.flags() & Qt.ItemFlag.ItemIsSelectable]
        self.assertEqual([item.text() for item in titles], ["MODÈLES", "CRÉER"])
        self.window.list.setCurrentRow(0)                       # a title does not change the shown tool
        self.assertEqual(self.window.current_key(), "keychain")

    def test_header_shows_the_name_and_description_of_the_tool(self):
        self.show("box")
        self.assertEqual((self.window.header_title.text(), self.window.header_description.text()),
                         ("Boîte", "Boîte à encoches"))

    def test_ctrl_page_down_and_up_go_to_the_next_and_previous_tool(self):
        # Shortcuts triggered without activating the window: an active window would disturb the following tests.
        shortcuts = {s.key().toString(): s for s in self.window.findChildren(QShortcut)}
        shortcuts["Ctrl+PgDown"].activated.emit()                          # after the last one: the first
        self.assertEqual(self.window.current_key(), "library")
        shortcuts["Ctrl+PgDown"].activated.emit()                          # the "Create" title is skipped
        self.assertEqual(self.window.current_key(), "box")
        shortcuts["Ctrl+PgUp"].activated.emit()
        self.assertEqual(self.window.current_key(), "library")

    def test_narrow_window_shows_only_the_icons_with_tooltips(self):
        self.window.show()                                      # Qt only resizes a shown window
        self.addCleanup(self.window.hide)
        self.window.resize(1300, 700)
        self.assertTrue(self.window.is_rail())
        rail_width = self.window.list.width()
        row = self.window.list.itemWidget(self.window.list.item(self.window._rows["box"]))
        self.assertIn("Boîte à encoches", row.toolTip())
        self.assertTrue(row.texts.isHidden())
        self.window.resize(1500, 700)
        self.assertFalse(self.window.is_rail())
        self.assertGreater(self.window.list.width(), rail_width)
        self.assertFalse(row.texts.isHidden())

    def test_list_folds_with_its_arrow_and_stays_folded(self):
        """Flèche « ou Ctrl+B : la liste disparaît, l'outil prend la place ; retenu à l'ouverture suivante."""
        with preferences.in_memory():
            window = GeneratorsDialog(None, [("box", "Boîte", QIcon(), fake_generator),
                                             ("puzzle", "Puzzle", QIcon(), fake_generator)], start="box")
            self.addCleanup(window.deleteLater)
            window.show()                                       # Qt only lays out a shown window
            self.addCleanup(window.hide)
            window.resize(1500, 700)
            self.app.processEvents()
            self.app.processEvents()                            # full list instead of the icons: second layout
            width = window.stack.width()
            window.drawer.fold_button.click()
            self.app.processEvents()
            self.assertTrue(window.list.isHidden())
            self.assertGreater(window.stack.width(), width + 200)
            window.resize(1300, 700)                            # rail or not, the list stays folded
            self.assertTrue(window.list.isHidden())
            window._step(1)                                     # the tools are still reached with the keyboard
            self.assertEqual(window.current_key(), "puzzle")
            other = GeneratorsDialog(None, [("box", "Boîte", QIcon(), fake_generator)], start="box")
            self.addCleanup(other.deleteLater)
            self.assertTrue(other.list.isHidden())
            shortcuts = {s.key().toString(): s for s in window.findChildren(QShortcut)}
            shortcuts["Ctrl+B"].activated.emit()
            self.assertFalse(window.list.isHidden())

    def test_contract_page_drives_the_footer(self):
        page = self.show("keychain")
        state = page.page_state
        self.assertTrue(self.window.reset_button.isEnabled())
        self.assertEqual(self.window.reset_button.toolTip(), "Remet la taille")
        state.update(ready=False, status="Pièces trop petites", level="error")
        self.assertFalse(self.window.import_button.isEnabled())
        self.assertIn("Pièces trop petites", self.window.status_label.text())
        self.window.import_button.click()                       # greyed out: nothing happens, even when called
        self.window._import()
        self.assertIsNone(self.window.chosen)
        state.update(ready=True, import_text="Poser 10 porte-clés", status="Aperçu à jour", level="")
        self.assertEqual(self.window.import_button.text(), "Poser 10 porte-clés")
        self.assertEqual(self.window.status_label.text(), "Aperçu à jour")
        self.window.reset_button.click()
        self.assertEqual(page.field.text(), "")
        self.show("box")                                        # page without contract: neutral state, no reset
        self.assertEqual((self.window.import_button.text(), self.window.status_label.text()),
                         (tr("library.import"), ""))
        self.assertFalse(self.window.reset_button.isEnabled())
        self.assertEqual(self.window.reset_button.toolTip(), tr("generators.reset_unavailable"))
        self.show("keychain")
        self.window.import_button.click()
        self.assertEqual(self.window.chosen, "keychain")

    def test_help_opens_the_page_of_the_shown_tool(self):
        self.window.help_button.click()
        self.show("box")                                      # without a help page: button greyed out, F1 has no effect
        self.assertFalse(self.window.help_button.isEnabled())
        self.window._show_help()
        self.show("library")
        self.window.help_button.click()
        self.assertEqual(self.helped, ["aide/outil-porte-cles/", "aide/outil-bibliotheque/"])

    def test_help_opens_the_tool_page_of_the_site_in_the_browser(self):
        """Sans `open_help`, le bouton d'aide et F1 ouvrent la page de l'outil sur le site (jamais de vrai navigateur
        ici : QDesktopServices.openUrl est remplacé)."""
        window = GeneratorsDialog(None, [PageEntry("keychain", "Porte-clés", QIcon(), contract_page, "", "",
                                                   "aide/outil-porte-cles/")], start="keychain")
        self.addCleanup(window.deleteLater)
        with mock.patch.object(QDesktopServices, "openUrl", return_value=True) as open_url:
            window.help_button.click()
            f1 = [shortcut for shortcut in window.findChildren(QShortcut) if shortcut.key().toString() == "F1"]
            f1[0].activated.emit()
        self.assertEqual([call.args[0].toString() for call in open_url.call_args_list],
                         [doc_url("aide/outil-porte-cles/")] * 2)

    def test_help_gives_the_address_when_the_browser_does_not_open(self):
        from PyQt6.QtWidgets import QMessageBox
        from laser_studio.ui.help import open_documentation
        shown = []
        with mock.patch.object(QDesktopServices, "openUrl", return_value=False), \
                mock.patch.object(QMessageBox, "exec", lambda box: shown.append(box.text())):
            self.assertFalse(open_documentation("aide/outil-boite/"))
        self.assertEqual(len(shown), 1)
        self.assertIn(doc_url("aide/outil-boite/"), shown[0])

    def test_page_state_only_signals_real_changes(self):
        state = PageState()
        seen = []
        state.changed.connect(lambda: seen.append(1))
        state.update(ready=True, status="")                     # nothing changes
        state.update(ready=False)
        self.assertEqual(seen, [1])
        with self.assertRaises(ValueError):
            state.update(level="rouge")
        with self.assertRaises(AttributeError):
            state.update(texte="x")



@unittest.skipIf(GeneratorsDialog is None, "PyQt6 non importable ici")
class GeneratorsFormTests(unittest.TestCase):
    """EditorForms.generators : ce qu'il rend au contrôleur à la fermeture."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def test_cancel_reports_settings_and_a_page_refusing_its_settings_starts_fresh(self):
        from unittest import mock
        from laser_studio.models.layer_modes import MODE_CUT
        from laser_studio.models.layers import LaserLayer
        from laser_studio.ui.vector_editor import forms
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from job_fakes import memory_preferences
        memory_preferences(self)                               # the pages read the retained layer
        layers = [LaserLayer("Découpe", mode=MODE_CUT)]
        closed = []
        # Settings of an old version that make the garland page fail.
        requests = {"garland": (layers, {"text_height_mm": "trente"})}
        with mock.patch.object(forms, "_accepted", return_value=False), self.assertLogs(level="ERROR"):
            picked = forms.EditorForms(None).generators(
                "garland", requests, geometry=b"illisible",
                on_close=lambda *args: closed.append(args), fresh=lambda key: (layers, None))
        self.assertIsNone(picked)
        current, settings, geometry = closed[0]
        self.assertEqual(current, "garland")
        self.assertIn("garland", settings)                     # page rebuilt with its default values
        self.assertTrue(geometry)

    def test_tools_are_listed_in_two_groups_with_their_description_and_help(self):
        from unittest import mock
        from laser_studio.models.layer_modes import MODE_CUT
        from laser_studio.models.layers import LaserLayer
        from laser_studio.plugin_loader import tool_plugin
        from laser_studio.ui.vector_editor import forms
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from job_fakes import memory_preferences
        memory_preferences(self)
        layers = [LaserLayer("Découpe", mode=MODE_CUT)]
        # The library is not shown: its page is never built, its arguments are unused.
        requests = {"garland": (layers, None), "box": (layers, 400.0, 400.0, None), "library": (None, None, None)}
        windows = []
        with mock.patch.object(forms, "_accepted", side_effect=lambda dialog: windows.append(dialog) and False):
            forms.EditorForms(None).generators("box", requests)
        window = windows[0]
        self.addCleanup(window.deleteLater)
        lst = window.list
        texts = [lst.item(row).text() for row in range(lst.count())]
        self.assertEqual(texts[0], tr("generators.group_models").upper())       # the library, first
        self.assertEqual(texts[2], tr("generators.group_create").upper())
        self.assertEqual(window._keys, ["library", "box", "garland"])
        self.assertEqual(window.header_title.text(), tr("box.short_title"))       # short name
        self.assertEqual(window.header_description.text(), tr("box.description"))
        self.assertEqual(window._entries["garland"].help_page, tool_plugin("garland").help_page)


if __name__ == "__main__":
    unittest.main()
