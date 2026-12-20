"""Recherche d'une action par son nom (F3) : correspondance du texte (models/action_search.py), entrées relevées dans
la vraie fenêtre (ui/app/search_entries.py), clavier et fermeture (ui/dialogs/action_search.py).

Les actions, outils et boutons existants doivent tous y être : un test échoue quand il en manque un. Rien de ce qui
déplace le graveur ou allume le laser ne doit partir d'ici."""
import os
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_studio.models.action_search import Entry, search, words

try:
    from PyQt6.QtCore import QEvent, Qt
    from PyQt6.QtGui import QAction, QKeyEvent
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QAbstractButton, QApplication
    from laser_studio.controllers.action_search import ActionSearchController
    from laser_studio.core import preferences
    from laser_studio.i18n import language, tr
    from laser_studio.models import machine_state as ms
    from laser_studio.plugin_loader import tool_plugins
    from laser_studio.ui.app import main_window
    from laser_studio.ui.app.search_entries import SearchEntries
    from laser_studio.ui.vector_editor import command_catalog as catalog
    from job_fakes import destroy_window
except ImportError:  # PyQt6, Pillow manquants
    main_window = None


def entry(label, place="Préparer", **kw):
    return Entry(label, place, lambda: None, **kw)


class SearchTests(unittest.TestCase):
    def found(self, query, *labels, synonyms=""):
        return [e.label for e in search([entry(label) for label in labels], query, synonyms)]

    def test_accents_capitals_and_ligatures_do_not_count(self):
        self.assertEqual(words("Édition des Nœuds"), ["edition", "des", "noeuds"])
        self.assertEqual(self.found("NOEUDS ed", "Éditer les nœuds", "Nœud dur"), ["Éditer les nœuds"])
        self.assertEqual(self.found("GRÖSSE", "Größe ändern"), ["Größe ändern"])

    def test_best_match_first(self):
        self.assertEqual(self.found("cadrer", "Recadrer l'image", "Cadrer au plus près", "Cadrer"),
                         ["Cadrer au plus près", "Cadrer", "Recadrer l'image"])

    def test_close_words(self):
        self.assertEqual(self.found("découper", "Ciseaux", "Cercle", synonyms="couper découper | rond cercle"), [])
        self.assertEqual(self.found("découper", "Ciseaux", "Cercle", synonyms="découper ciseaux | rond cercle"),
                         ["Ciseaux"])

    def test_place_counts_but_comes_last(self):
        entries = [entry("Homing", "Graver"), entry("Graver le contour", "Job")]
        self.assertEqual([e.label for e in search(entries, "graver")], ["Graver le contour", "Homing"])

    def test_one_letter_only_matches_the_start_of_words(self):
        self.assertEqual(self.found("r", "Cercle", "Rectangle"), ["Rectangle"])

    def test_nothing_typed_keeps_the_order(self):
        self.assertEqual(self.found(" ", "B", "A"), ["B", "A"])
        self.assertEqual(self.found("zzz", "B", "A"), [])


@unittest.skipIf(main_window is None, "PyQt6 / Pillow non importables ici")
class WindowSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls._memory = preferences.in_memory()
        cls.stores = cls._memory.__enter__()
        cls._language = language._current_lang
        language._current_lang = "fr"
        cls._autosave = mock.patch("laser_studio.controllers.project.get_autosave_dir",
                                   return_value=tempfile.mkdtemp())
        cls._autosave.start()
        cls.win = main_window.FullLaserStudio()
        cls.win.show()
        cls.win.activateWindow()
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls._autosave.stop()
        destroy_window(cls)
        language._current_lang = cls._language
        cls._memory.__exit__(None, None, None)

    def setUp(self):
        self.entries = SearchEntries(self.win).all()
        self.canvas = self.win.vector_canvas
        self.addCleanup(self._reset)

    def _reset(self):
        if self.win.action_search.panel is not None:
            self.win.action_search.panel.reject()
        if self.canvas.nodes.active:
            self.canvas.nodes.exit()
        if self.canvas.sketch.active:
            self.canvas.command_requested.emit("sketch_exit")
        self.canvas.set_draw_tool(None)
        self.canvas.document.remove_all(list(self.canvas.objects))
        self.win.tabs.show(self.win.tab_vector_editor)
        self.app.processEvents()

    def sources(self):
        return [e.source for e in self.entries]

    def named(self, label, place=""):
        return next(e for e in self.entries if e.label == label and place in e.place)

    def open(self, key=Qt.Key.Key_F3, modifier=Qt.KeyboardModifier.NoModifier):
        QTest.keyClick(self.app.focusWidget() or self.app.activeWindow(), key, modifier)
        self.app.processEvents()
        return self.win.action_search.panel

    # -- rien ne manque

    def test_every_editor_command_is_listed(self):
        commands = {*self.win.vector_editor.commands(), *self.win.vector_generators.commands(),
                    *self.win.vector_layout.commands()}
        self.assertEqual(commands - set(catalog.COMMANDS) - catalog.INTERNAL, set(),
                         "commande de l'éditeur absente de command_catalog.py")
        self.assertEqual((set(catalog.COMMANDS) | catalog.INTERNAL) - commands, set(), "commande qui n'existe plus")

    def test_every_action_of_the_application_is_listed(self):
        actions, listed = self.win.app_actions, self.sources()
        missing = [a.text() for a in actions.findChildren(QAction)
                   if a not in listed and a not in (actions.version, actions.search)]
        self.assertEqual(missing, [])
        for action in (actions.estimate, actions.job_queue, actions.fullscreen):      # dans aucun menu
            self.assertIn(action, listed)

    def test_every_tool_is_listed(self):
        names = {e.label for e in self.entries}
        for tool in tool_plugins():
            self.assertTrue(any(tool.key == key for key in catalog.INTERNAL))
        menu = next(a.menu() for a in self.win.app_menu_bar.actions() if a.menu().title() == tr("menu.tools"))
        for action in menu.actions():
            if not action.isSeparator():
                self.assertIn(action.text(), names)
        for action in self.win.tab_vector_editor.draw_buttons.values():
            self.assertIn(action, self.sources())

    def test_every_machine_button_is_listed_or_known(self):
        panel, listed = self.win.machine_panel, self.sources()
        jog = panel.jog_panel
        pause, resume, _reset, stop = jog.realtime_commands.realtime_buttons
        # Déjà au menu Job, ou montrés ensemble (flèches de déplacement, console).
        elsewhere = {pause, resume, stop, jog.send_button, panel.job_actions_panel.buttons["frame"],
                     panel.job_actions_panel.buttons["frame_contour"], *jog.jog_buttons,
                     *panel.connection_panel.console.findChildren(QAbstractButton)}
        missing = [b.text() or b.toolTip() for b in panel.findChildren(QAbstractButton)
                   if b not in listed and b not in elsewhere]
        self.assertEqual(missing, [])

    def test_names_are_readable_and_distinct(self):
        pairs = [(e.label, e.place) for e in self.entries]
        self.assertEqual([p for p in set(pairs) if pairs.count(p) > 1], [])
        for e in self.entries:
            self.assertTrue(words(e.label), e)
            self.assertNotRegex(e.label + e.place, r"\w+\.\w+_\w+|search\.|vector\.", "texte sans traduction")

    # -- sécurité

    def test_nothing_moves_the_engraver_or_fires_the_laser(self):
        """Toutes les entrées de la machine, même possibles, ne font que montrer leur bouton."""
        panel, jobs = self.win.machine_panel, self.win.app_actions.job_actions
        direct = {panel.connection_panel.connect_button, panel.connection_panel.refresh_button,
                  panel.connection_panel.help_button, panel.job_actions_panel.buttons["macros"]}
        dangerous = [e for e in self.entries
                     if e.source in (jobs[1], jobs[2], jobs[3], jobs[5])
                     or isinstance(e.source, QAbstractButton) and panel.isAncestorOf(e.source)
                     and e.source not in direct]
        self.assertGreater(len(dangerous), 10)
        clicked = []
        with mock.patch.object(self.win.engraver, "grbl") as grbl, \
                mock.patch.object(QAbstractButton, "click", side_effect=lambda *a: clicked.append("click")), \
                mock.patch.object(QAction, "trigger", side_effect=lambda *a: clicked.append("trigger")):
            for e in dangerous:
                self.assertTrue(e.shows, e.label)
                e.run()
                # Le clavier n'est pas sur le bouton montré : Espace ou Entrée ne l'actionnerait pas.
                self.assertNotIsInstance(self.app.focusWidget(), QAbstractButton, e.label)
        self.assertEqual((clicked, grbl.method_calls), ([], []))

    def test_macro_buttons_are_only_shown(self):
        jobs = self.win.machine_panel.job_actions_panel
        jobs.set_macros([(0, "Air comprimé pendant toute la découpe", "M8", False), (1, "Pointer", "M3 S10", True)])
        self.addCleanup(jobs.set_macros, [])
        found = [e for e in SearchEntries(self.win).all() if e.source in jobs.macro_buttons]
        self.assertEqual([(e.label, e.shows) for e in found],
                         [("Air comprimé pendant toute la découpe", True), ("Pointer", True)])

    def test_possible_or_not_is_checked_again_when_run(self):
        ran, status, reasons = [], [], ["", "graveur en alarme"]
        controller = ActionSearchController(list, None, status.append)
        e = Entry("Pause", "Job", lambda: ran.append(1), why=lambda: reasons.pop(0))
        self.assertTrue(controller.run(e))
        self.assertFalse(controller.run(e))
        self.assertEqual((ran, status), ([1], ["« Pause » : graveur en alarme"]))

    def test_reason_follows_the_state(self):
        delete = self.named("Dupliquer")
        self.assertEqual(delete.reason, "aucun objet choisi")
        self._square()
        self.assertEqual(delete.why(), "")
        self.assertEqual(self.named("Homing ($H)").reason, "graveur non connecté")
        self.assertEqual(self.win.connection.state, ms.DISCONNECTED)

    # -- clavier

    def _square(self):
        self.canvas.shape_requested.emit("Carré", 50, 50)
        self.app.processEvents()
        self.canvas.items.select([self.canvas.objects[-1]])

    def test_opens_in_every_context(self):
        self.win.tabs.show(self.win.tab_vector_editor)
        tab, shift = self.win.tab_vector_editor, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier

        def nodes():
            self._square()
            tab.command.emit("nodes")
            self.assertTrue(self.canvas.nodes.active)

        def sketch():
            tab.command.emit("sketch_new")
            self.assertTrue(self.canvas.sketch.active)

        def drawing():
            tab.draw_buttons["polygon"].trigger()
            spot = self.canvas.viewport().rect().center()
            QTest.mouseClick(self.canvas.viewport(), Qt.MouseButton.LeftButton, pos=spot)

        for context in (lambda: None, self._square, nodes, sketch, drawing,
                        lambda: self.win.tabs.show(self.win.tab_vector_2d)):
            for key, modifier in ((Qt.Key.Key_F3, Qt.KeyboardModifier.NoModifier), (Qt.Key.Key_P, shift)):
                with self.subTest(context=getattr(context, "__name__", ""), key=key):
                    context()
                    if self.canvas.isVisible():
                        self.canvas.setFocus()
                    before = self.app.focusWidget()
                    tool = self.canvas.draw_tool
                    panel = self.open(key, modifier)
                    self.assertIsNotNone(panel)
                    QTest.keyClick(panel.edit, Qt.Key.Key_Escape)
                    self.app.processEvents()
                    self.assertIsNone(self.win.action_search.panel)
                    self.assertIs(self.app.focusWidget(), before)            # rendu tel quel
                    self.assertEqual(self.canvas.draw_tool, tool)         # le dessin en cours n'a pas bougé
                    self._reset()

    def test_enter_runs_on_release_only(self):
        self._square()
        self.canvas.setFocus()
        panel = self.open()
        QTest.keyClicks(panel.edit, "dupliquer")
        self.assertEqual(panel.current().label, "Dupliquer")
        press = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
        self.app.sendEvent(panel.edit, press)
        self.assertEqual(len(self.canvas.objects), 1)
        QTest.keyRelease(panel.edit, Qt.Key.Key_Return)
        self.app.processEvents()
        self.assertEqual(len(self.canvas.objects), 2)
        self.assertIsNone(self.win.action_search.panel)

    def test_impossible_action_stays_and_does_nothing(self):
        panel = self.open()
        QTest.keyClicks(panel.edit, "tout supprimer")
        self.assertEqual(panel.current().reason, "le dessin est vide")
        QTest.keyClick(panel.edit, Qt.Key.Key_Return)
        self.assertIs(self.win.action_search.panel, panel)

    def test_arrows_move_the_choice(self):
        panel = self.open()
        QTest.keyClicks(panel.edit, "zoom")
        first = panel.current()
        QTest.keyClick(panel.edit, Qt.Key.Key_Down)
        self.assertIsNot(panel.current(), first)
        QTest.keyClick(panel.edit, Qt.Key.Key_Up)
        self.assertIs(panel.current(), first)

    def test_emergency_stop_works_during_the_search(self):
        stop, calls = self.win.app_actions.emergency_stop, []
        self.win.app_actions.emergency_stop_requested.connect(lambda: calls.append(1))
        with mock.patch.object(self.win.engraver, "emergency_stop"):
            stop.setEnabled(True)
            self.addCleanup(stop.setEnabled, False)
            panel = self.open()
            QTest.keyClick(panel.edit, Qt.Key.Key_F9)
        self.assertEqual(calls, [1])


if __name__ == "__main__":
    unittest.main()
