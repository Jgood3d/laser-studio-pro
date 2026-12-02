"""Onglet « Compagnon » de Laser Studio (lot 4d) : contrôleur (lecture, gravure et reprise après confirmation,
suppression, erreurs traduites, miniatures) et vue (tableaux, boutons, réponse pour un autre Compagnon ignorée).
Faux client et travail « en arrière-plan » exécuté sur place : résultats déterministes."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.compagnon import known  # noqa: E402
from laser_studio.compagnon.client import CompagnonError  # noqa: E402
from laser_studio.core.preferences import MemoryStore, Preferences  # noqa: E402

try:
    from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
    from PyQt6.QtGui import QColor, QPixmap
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.compagnon import CompagnonController
    from laser_studio.controllers.compagnon_files import CompagnonFilesController
    from laser_studio.i18n import tr
    from laser_studio.ui.tabs.compagnon import CompagnonTab
    from laser_studio.ui.tabs.compagnon.tab import local_time, size_text
except ImportError:  # PyQt6 absent
    CompagnonTab = None

FILE = {"id": "f1", "name": "Carré", "created": "2026-12-01T20:05:00+00:00", "lines": 6, "has_thumbnail": True,
        "bounds": {"xmin": 10.0, "ymin": 5.0, "xmax": 50.0, "ymax": 25.0}, "estimated_seconds": 75.0}
MACHINE = {"id": "m1", "name": "Phecda"}
JOBS = [{"id": "j2", "name": "Carré", "machine_id": "m1", "status": "interrupted", "started": FILE["created"],
         "duration_s": 12.0, "position_lost": True},
        {"id": "j1", "name": "Carré", "machine_id": "m1", "status": "finished", "started": FILE["created"],
         "duration_s": 60.0, "position_lost": False}]


class FakeClient:
    calls = []

    def __init__(self, *_args):
        self.fail = None

    def files(self):
        return [FILE]

    def machines(self):
        return [MACHINE]

    def jobs(self, machine_id=None):
        return JOBS

    def thumbnail(self, file_id):
        return b"png"

    def start_job(self, machine_id, file_id):
        FakeClient.calls.append(("start", machine_id, file_id))
        if file_id == "occupe":
            raise CompagnonError("machine_busy", "une gravure est déjà en cours", 409)

    def resume_from(self, machine_id, job_id):
        FakeClient.calls.append(("resume", machine_id, job_id))

    def delete_file(self, file_id):
        FakeClient.calls.append(("delete", file_id))

    def rename_file(self, file_id, name):
        FakeClient.calls.append(("rename", file_id, name))

    def upload(self, gcode, name=None, thumbnail=None, **info):
        FakeClient.calls.append(("upload", gcode, name, thumbnail, info))
        return {"id": "f2", "name": name}


class Dialogs:
    def __init__(self, answer, name="Plaque"):
        self.answer, self.questions, self.name = answer, [], name

    def ask_text(self, _title, _label, text=""):
        self.proposed = text
        return self.name

    def confirm_default_no(self, _title, text):
        self.questions.append(text)
        return self.answer


@unittest.skipIf(CompagnonTab is None, "PyQt6 absent")
class CompagnonTabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        FakeClient.calls = []
        self.prefs = Preferences(MemoryStore())
        known.remember(self.prefs, {"id": "abc", "name": "Atelier", "host": "h", "port": 8443, "fingerprint": "F",
                                    "token": "t"})
        self.compagnon = CompagnonController(self.prefs, None, client_factory=FakeClient, run=lambda task: task())
        self.events = []

    def controller(self, answer=True, name="Plaque", gcode="G1 X10\n", safe=True, thumbnail=None):
        self.dialogs = Dialogs(answer, name)
        files = CompagnonFilesController(self.compagnon, self.dialogs, current_gcode=lambda: gcode,
                                         confirm_gcode=lambda text: safe, thumbnail=lambda: thumbnail)
        for name in ("content_ready", "thumbnail_ready", "message"):
            getattr(files, name).connect(lambda *args, n=name: self.events.append((n, args)))
        return files

    def test_helpers(self):
        self.assertEqual(size_text(FILE["bounds"]), "40,0 × 20,0 mm")
        self.assertEqual(size_text(None), "")
        self.assertTrue(local_time(FILE["created"]).startswith("01/12/2026"))
        self.assertEqual(local_time("pas une date"), "")

    def test_refresh_and_thumbnail(self):
        files = self.controller()
        files.refresh("abc")
        files.thumbnail("abc", "f1")
        self.assertEqual(self.events, [("content_ready", ("abc", [FILE], [MACHINE], JOBS)),
                                       ("thumbnail_ready", ("abc", "f1", b"png"))])

    def test_start_needs_confirmation(self):
        self.controller(answer=False).start("abc", MACHINE, FILE)
        self.assertEqual(FakeClient.calls, [])
        files = self.controller(answer=True)
        files.start("abc", MACHINE, FILE)
        self.assertEqual(FakeClient.calls, [("start", "m1", "f1")])
        self.assertIn("Carré", self.dialogs.questions[0])
        self.assertEqual([name for name, _ in self.events], ["message", "content_ready"])   # puis relu

    def test_refusal_is_translated(self):
        self.controller().start("abc", MACHINE, {**FILE, "id": "occupe"})
        self.assertEqual(self.events, [("message", (tr("compagnon.err.other").format(
            message="une gravure est déjà en cours"),))])

    def test_resume_warns_when_the_position_was_lost(self):
        files = self.controller()
        files.resume("abc", MACHINE, JOBS[0])
        self.assertIn(tr("compagnon.tab.resume_home"), self.dialogs.questions[0])
        self.assertEqual(FakeClient.calls, [("resume", "m1", "j2")])

    def test_delete(self):
        self.controller(answer=True).delete("abc", FILE)
        self.assertEqual(FakeClient.calls, [("delete", "f1")])

    def test_upload_current_gcode(self):
        files = self.controller(thumbnail=b"png")
        files.remember_estimate("G1 X10\n", 1, 0.0, 42.0)           # durée du G-Code généré
        files.upload("abc")
        self.assertTrue(self.dialogs.proposed.startswith("Laser Studio "))   # nom proposé, modifiable
        self.assertEqual(FakeClient.calls, [("upload", b"G1 X10\n", "Plaque", b"png", {"estimated_seconds": 42.0})])
        self.assertEqual(files.upload_info("G1 X10\n"), {"thumbnail": b"png", "estimated_seconds": 42.0})
        self.assertEqual(self.events[0], ("message", (tr("compagnon.tab.uploaded").format(file="Plaque"),)))
        self.assertEqual(self.events[1][0], "content_ready")              # liste relue : le fichier y apparaît

    def test_upload_estimate_only_for_the_generated_gcode(self):
        files = self.controller(gcode="G1 X99\n")
        files.remember_estimate("G1 X10\n", 1, 0.0, 42.0)           # G-Code modifié depuis : durée inconnue
        files.upload("abc")
        self.assertEqual(FakeClient.calls[0][3:], (None, {"estimated_seconds": None}))

    def test_upload_stops_early(self):
        self.controller(gcode="  \n").upload("abc")
        self.assertEqual(self.events, [("message", (tr("compagnon.tab.no_gcode"),))])
        self.controller(safe=False).upload("abc")                     # G-Code périmé ou risqué, refusé
        self.controller(name=None).upload("abc")                      # nom annulé
        self.controller(name="   ").upload("abc")
        self.assertEqual(FakeClient.calls, [])

    def test_rename(self):
        files = self.controller(name="  Carré 40 mm ")
        files.rename("abc", FILE)
        self.assertEqual(self.dialogs.proposed, "Carré")                 # prérempli avec le nom actuel
        self.assertEqual(FakeClient.calls, [("rename", "f1", "Carré 40 mm")])
        self.assertEqual(self.events[-1][0], "content_ready")              # liste relue
        for unchanged in ("Carré", None, "  "):                            # même nom, annulé, vide : rien
            self.controller(name=unchanged).rename("abc", FILE)
        self.assertEqual(len(FakeClient.calls), 1)

    def test_view(self):
        tab = CompagnonTab()
        requests, thumbnails = [], []
        tab.start_requested.connect(lambda *args: requests.append(("start",) + args))
        tab.resume_requested.connect(lambda *args: requests.append(("resume",) + args))
        tab.thumbnail_needed.connect(lambda *args: thumbnails.append(args))
        selected = []
        tab.compagnon_selected.connect(selected.append)
        tab.set_compagnons([{"id": "abc", "name": "Atelier"}])
        self.assertEqual(selected, ["abc"])
        tab.set_content("autre", [FILE], [MACHINE], JOBS)            # réponse pour un autre Compagnon : ignorée
        self.assertEqual(tab.files_table.rowCount(), 0)
        tab.set_content("abc", [FILE], [MACHINE], JOBS)
        self.assertEqual((tab.files_table.rowCount(), tab.jobs_table.rowCount()), (1, 2))
        self.assertEqual(tab.jobs_table.item(0, 3).text(), tr("compagnon.tab.status_interrupted"))
        self.assertEqual(tab.files_table.item(0, 1).text(), "Carré")      # colonne 0 : l'aperçu
        self.assertEqual(thumbnails, [("abc", "f1")])
        self.assertFalse(tab.start_button.isEnabled())               # rien de choisi
        tab.files_table.selectRow(0)
        self.assertTrue(tab.start_button.isEnabled())
        tab.start_button.click()
        tab.jobs_table.selectRow(1)
        self.assertFalse(tab.resume_button.isEnabled())              # gravure terminée : rien à reprendre
        tab.jobs_table.selectRow(0)
        tab.resume_button.click()
        self.assertEqual(requests, [("start", "abc", MACHINE, FILE), ("resume", "abc", MACHINE, JOBS[0])])
        pixmap = QPixmap(8, 8)
        pixmap.fill(QColor("red"))
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buffer, "PNG")
        tab.set_thumbnail("abc", "f1", bytes(data))
        self.assertFalse(tab.files_table.item(0, 0).icon().isNull())
        renames = []
        tab.rename_requested.connect(lambda *args: renames.append(args))
        tab.files_table.selectRow(0)
        tab.rename_button.click()
        tab.files_table.itemDoubleClicked.emit(tab.files_table.item(0, 0))
        self.assertEqual(renames, [("abc", FILE), ("abc", FILE)])
        uploads = []
        tab.upload_requested.connect(uploads.append)
        tab.upload_button.click()
        self.assertEqual(uploads, ["abc"])
        tab.set_compagnons([])
        self.assertEqual(tab.message_label.text(), tr("compagnon.tab.none"))
        self.assertFalse(tab.upload_button.isEnabled())


if __name__ == "__main__":
    unittest.main()
