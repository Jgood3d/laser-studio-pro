""""Compagnon" tab: files present on a Compagnon, sending of the current G-Code without engraving it, direct
engraving, renaming, deletion, history and resume of an interrupted engraving.

The network can be slow: each exchange runs in the background (CompagnonController.run_in_background) and its
result comes back through a signal. Before an engraving or a resume, a confirmation (part in place, someone near
the laser), as before any sending from Laser Studio. The view is ui/tabs/compagnon/.
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.compagnon import default_file_name
from laser_studio.compagnon.client import CompagnonError
from laser_studio.controllers.compagnon import error_text
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()


class CompagnonFilesController(QObject):
    """Signals: compagnons_changed(list); content_ready(Compagnon id, files, machines, engravings);
    thumbnail_ready(Compagnon id, file id, PNG bytes); message(translated text).
    """
    compagnons_changed = pyqtSignal(list)
    content_ready = pyqtSignal(str, list, list, list)
    thumbnail_ready = pyqtSignal(str, str, bytes)
    message = pyqtSignal(str)

    def __init__(self, compagnon, dialogs, current_gcode=lambda: "", confirm_gcode=lambda text: True,
                 thumbnail=lambda: None, parent=None):
        """`current_gcode()`: G-Code of the console; `confirm_gcode(text)`: checks before sending (outdated or risky
        G-Code, EngraverController.confirm_safe_gcode); `thumbnail()`: PNG thumbnail of the 2D preview, or None.

        Args:
            compagnon: Compagnon controller.
            dialogs: dialogs of the application.
            current_gcode: gives the G-Code of the console.
            confirm_gcode: checks a G-Code before sending.
            thumbnail: gives the PNG of the preview, or None.
            parent: Qt parent.
        """
        super().__init__(parent)
        self.compagnon = compagnon                     # CompagnonController : Compagnons appairés et clients
        self.dialogs = dialogs
        self._current_gcode = current_gcode
        self._confirm_gcode = confirm_gcode
        self._thumbnail = thumbnail
        self._estimate = (None, None)                  # (G-Code généré en dernier, durée estimée en secondes)
        compagnon.known_changed.connect(self.compagnons_changed)

    def remember_estimate(self, gcode_text, _lines, _power, seconds):
        """Estimated duration of the generated G-Code (JobController.generated), attached if it is sent as is.

        Args:
            gcode_text: G-Code generated.
            _lines: unused.
            _power: unused.
            seconds: estimated duration in seconds.
        """
        self._estimate = (gcode_text, seconds)

    def compagnons(self):
        """Paired Compagnons.

        Returns:
            The list of Compagnons.
        """
        return self.compagnon.known()

    def _client(self, compagnon_id):
        found = next((c for c in self.compagnon.known() if c["id"] == compagnon_id), None)
        return self.compagnon.client(found) if found else None

    def _background(self, work, then_refresh=None):
        """`work()` in the background; an error becomes a message; `then_refresh`: Compagnon to read again."""
        def task():
            try:
                work()
            except CompagnonError as e:
                log.warning("Compagnon : %s (%s)", e, e.code)
                self.message.emit(error_text(e))
                return
            if then_refresh:
                self._load(then_refresh)
        self.compagnon.run_in_background(task)

    def _load(self, compagnon_id):
        client = self._client(compagnon_id)
        if client is None:
            return
        try:
            self.content_ready.emit(compagnon_id, client.files(), client.machines(), client.jobs())
        except CompagnonError as e:
            log.warning("Compagnon : contenu illisible (%s)", e.code)
            self.message.emit(error_text(e))

    def refresh(self, compagnon_id):
        """Read the content of a Compagnon again.

        Args:
            compagnon_id: identifier of the Compagnon, empty to do nothing.
        """
        if compagnon_id:
            self.compagnon.run_in_background(lambda: self._load(compagnon_id))

    def thumbnail(self, compagnon_id, file_id):
        """Ask for the thumbnail of a file of a Compagnon (thumbnail_ready).

        Args:
            compagnon_id: identifier of the Compagnon.
            file_id: identifier of the file.
        """
        client = self._client(compagnon_id)
        if client is None:
            return

        def task():
            try:
                self.thumbnail_ready.emit(compagnon_id, file_id, client.thumbnail(file_id))
            except CompagnonError:
                log.info("Compagnon : miniature %s indisponible", file_id)
        self.compagnon.run_in_background(task)

    def start(self, compagnon_id, machine, file):
        """Engrave the file `file` (Compagnon sheet) on `machine`, after confirmation.

        Args:
            compagnon_id: identifier of the Compagnon.
            machine: machine dictionary.
            file: file dictionary.
        """
        if not self.dialogs.confirm_default_no(tr("compagnon.tab.start_title"), tr("compagnon.tab.start_question")
                                               .format(file=file["name"], machine=machine["name"])):
            return
        client = self._client(compagnon_id)
        self._background(lambda: (client.start_job(machine["id"], file["id"]),
                                  self.message.emit(tr("compagnon.tab.started").format(file=file["name"],
                                                                                       machine=machine["name"]))),
                         then_refresh=compagnon_id)

    def resume(self, compagnon_id, machine, job):
        """Resume the interrupted engraving `job` where it had stopped, after confirmation.

        Args:
            compagnon_id: identifier of the Compagnon.
            machine: machine dictionary.
            job: interrupted engraving.
        """
        question = tr("compagnon.tab.resume_question").format(file=job["name"], machine=machine["name"])
        if job.get("position_lost"):
            question += "\n\n" + tr("compagnon.tab.resume_home")
        if not self.dialogs.confirm_default_no(tr("compagnon.tab.resume_title"), question):
            return
        client = self._client(compagnon_id)
        self._background(lambda: client.resume_from(machine["id"], job["id"]), then_refresh=compagnon_id)

    def rename(self, compagnon_id, file):
        """Rename the file `file` on the Compagnon (name asked, prefilled with the current name).

        Args:
            compagnon_id: identifier of the Compagnon.
            file: file dictionary.
        """
        name = self.dialogs.ask_text(tr("compagnon.tab.rename_title"), tr("compagnon.tab.upload_name"), file["name"])
        if name is None or not name.strip() or name.strip() == file["name"]:
            return
        client = self._client(compagnon_id)
        self._background(lambda: client.rename_file(file["id"], name.strip()), then_refresh=compagnon_id)

    def delete(self, compagnon_id, file):
        """Delete a file on the Compagnon, after confirmation.

        Args:
            compagnon_id: identifier of the Compagnon.
            file: file dictionary.
        """
        if not self.dialogs.confirm_default_no(tr("compagnon.tab.delete_title"),
                                               tr("compagnon.tab.delete_question").format(file=file["name"])):
            return
        client = self._client(compagnon_id)
        self._background(lambda: client.delete_file(file["id"]), then_refresh=compagnon_id)

    def upload_info(self, gcode):
        """What goes with a G-Code sent to the Compagnon: thumbnail of the 2D preview and estimated duration (if it
        is the last generated G-Code). To call in the interface thread (preview capture).

        Args:
            gcode: G-Code to send.

        Returns:
            The `thumbnail` and `estimated_seconds`, each possibly None.
        """
        return {"thumbnail": self._thumbnail(),
                "estimated_seconds": self._estimate[1] if self._estimate[0] == gcode else None}

    def upload(self, compagnon_id):
        """Send the G-Code of the console to the Compagnon without engraving it: it joins the list of its files, to
        engrave later (tab, web page, mobile app). Name asked; checks before sending first.

        Args:
            compagnon_id: identifier of the Compagnon.
        """
        gcode = self._current_gcode()
        if not gcode.strip():
            self.message.emit(tr("compagnon.tab.no_gcode"))
            return
        if not self._confirm_gcode(gcode):
            return
        name = self.dialogs.ask_text(tr("compagnon.tab.upload_title"), tr("compagnon.tab.upload_name"),
                                     default_file_name())
        if name is None or not name.strip():
            return
        name = name.strip()
        info = self.upload_info(gcode)
        client = self._client(compagnon_id)
        self._background(lambda: (client.upload(gcode.encode("utf-8"), name=name, **info),
                                  self.message.emit(tr("compagnon.tab.uploaded").format(file=name))),
                         then_refresh=compagnon_id)
