"""Onglet « Compagnon » : fichiers présents sur un Compagnon, envoi du G-Code actuel sans le graver, gravure
directe, renommage, suppression, historique et reprise d'une gravure interrompue.

Le réseau peut être lent : chaque échange tourne en arrière-plan (CompagnonController.run_in_background) et
son résultat revient par signal. Avant une gravure ou une reprise, une confirmation (pièce en place, personne près du laser),
comme avant tout envoi depuis Laser Studio. La vue est ui/tabs/compagnon/.
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.compagnon import default_file_name
from laser_studio.compagnon.client import CompagnonError
from laser_studio.controllers.compagnon import error_text
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()


class CompagnonFilesController(QObject):
    """Signaux : compagnons_changed(liste) ; content_ready(id du Compagnon, fichiers, machines, gravures) ;
    thumbnail_ready(id du Compagnon, id du fichier, octets PNG) ; message(texte traduit)."""
    compagnons_changed = pyqtSignal(list)
    content_ready = pyqtSignal(str, list, list, list)
    thumbnail_ready = pyqtSignal(str, str, bytes)
    message = pyqtSignal(str)

    def __init__(self, compagnon, dialogs, current_gcode=lambda: "", confirm_gcode=lambda text: True,
                 thumbnail=lambda: None, parent=None):
        """`current_gcode()` : G-Code de la console ; `confirm_gcode(texte)` : vérifications avant envoi (G-Code
        périmé ou risqué, EngraverController.confirm_safe_gcode) ; `thumbnail()` : miniature PNG de l'aperçu 2D,
        ou None."""
        super().__init__(parent)
        self.compagnon = compagnon                     # CompagnonController : Compagnons appairés et clients
        self.dialogs = dialogs
        self._current_gcode = current_gcode
        self._confirm_gcode = confirm_gcode
        self._thumbnail = thumbnail
        self._estimate = (None, None)                  # (G-Code généré en dernier, durée estimée en secondes)
        compagnon.known_changed.connect(self.compagnons_changed)

    def remember_estimate(self, gcode_text, _lines, _power, seconds):
        """Durée estimée du G-Code généré (JobController.generated), jointe s'il est envoyé tel quel."""
        self._estimate = (gcode_text, seconds)

    def compagnons(self):
        return self.compagnon.known()

    def _client(self, compagnon_id):
        found = next((c for c in self.compagnon.known() if c["id"] == compagnon_id), None)
        return self.compagnon.client(found) if found else None

    def _background(self, work, then_refresh=None):
        """`work()` en arrière-plan ; une erreur devient un message ; `then_refresh` : Compagnon à relire."""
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
        if compagnon_id:
            self.compagnon.run_in_background(lambda: self._load(compagnon_id))

    def thumbnail(self, compagnon_id, file_id):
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
        """Grave le fichier `file` (fiche du Compagnon) sur `machine`, après confirmation."""
        if not self.dialogs.confirm_default_no(tr("compagnon.tab.start_title"), tr("compagnon.tab.start_question")
                                               .format(file=file["name"], machine=machine["name"])):
            return
        client = self._client(compagnon_id)
        self._background(lambda: (client.start_job(machine["id"], file["id"]),
                                  self.message.emit(tr("compagnon.tab.started").format(file=file["name"],
                                                                                       machine=machine["name"]))),
                         then_refresh=compagnon_id)

    def resume(self, compagnon_id, machine, job):
        """Reprend la gravure interrompue `job` là où elle s'était arrêtée, après confirmation."""
        question = tr("compagnon.tab.resume_question").format(file=job["name"], machine=machine["name"])
        if job.get("position_lost"):
            question += "\n\n" + tr("compagnon.tab.resume_home")
        if not self.dialogs.confirm_default_no(tr("compagnon.tab.resume_title"), question):
            return
        client = self._client(compagnon_id)
        self._background(lambda: client.resume_from(machine["id"], job["id"]), then_refresh=compagnon_id)

    def rename(self, compagnon_id, file):
        """Renomme le fichier `file` sur le Compagnon (nom demandé, prérempli avec le nom actuel)."""
        name = self.dialogs.ask_text(tr("compagnon.tab.rename_title"), tr("compagnon.tab.upload_name"), file["name"])
        if name is None or not name.strip() or name.strip() == file["name"]:
            return
        client = self._client(compagnon_id)
        self._background(lambda: client.rename_file(file["id"], name.strip()), then_refresh=compagnon_id)

    def delete(self, compagnon_id, file):
        if not self.dialogs.confirm_default_no(tr("compagnon.tab.delete_title"),
                                               tr("compagnon.tab.delete_question").format(file=file["name"])):
            return
        client = self._client(compagnon_id)
        self._background(lambda: client.delete_file(file["id"]), then_refresh=compagnon_id)

    def upload_info(self, gcode):
        """Ce qui accompagne un G-Code envoyé au Compagnon : miniature de l'aperçu 2D et durée estimée (si c'est
        le G-Code généré en dernier). À appeler dans le thread de l'interface (capture de l'aperçu)."""
        return {"thumbnail": self._thumbnail(),
                "estimated_seconds": self._estimate[1] if self._estimate[0] == gcode else None}

    def upload(self, compagnon_id):
        """Envoie le G-Code de la console au Compagnon sans le graver : il rejoint la liste de ses fichiers, à
        graver plus tard (onglet, page web, appli mobile). Nom demandé ; vérifications avant envoi d'abord."""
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
