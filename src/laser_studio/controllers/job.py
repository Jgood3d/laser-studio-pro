"""Job de gravure : paramètres, contrôles avant génération, génération du
G-Code dans un thread, gravure en relief, estimation rapide, export et import du G-Code,
matrice de test et motif aller/retour.

Le G-Code lui-même est calculé par le paquet gcode/ (sans Qt), dans les
threads de controllers/workers.py. Ce contrôleur ne touche pas aux widgets : il lit
les modèles qu'on lui donne, pose ses questions par UserDialogs et publie ses
résultats par signaux, que la fenêtre affiche.

    job = JobController(layers, grbl, machine, placement, document, UserDialogs(window))
    job.generated.connect(job_display.show_generated)
    job.generate()
"""
import dataclasses
import time
import traceback

import numpy as np
from PyQt6.QtCore import QCoreApplication, QEvent, QObject, pyqtSignal

from laser_studio.gcode import MATRIX_CUT, MATRIX_ENGRAVE, MATRIX_RELIEF, bidir_test_gcode, image_origin
from laser_studio.gcode.raster import image_overscan_margin, image_scan_angle
from laser_studio.gcode.scan_frame import scan_margin
from laser_studio.gcode.raster_objects import item_bounds, raster_extent, render_item, swept_row_lengths
from laser_studio.gcode.common import OVERSCAN_FIXED, OVERSCAN_PERCENT
from laser_studio.gcode.compute_time import compute_seconds, pc_slowness
from laser_studio.gcode.params import JobParams
from laser_studio.gcode.relief import CUT_SILHOUETTE, relief_cut_polygon
from laser_studio.gcode.rotary import RotaryConfig, RotaryError, machine_gcode
from laser_common.gcode.timing import MachineLimits, straight_lines_seconds
from laser_common.grbl.commands import parse_grbl_settings
from laser_studio.gcode.test_matrix import matrix_cell_at
from laser_studio.i18n import tr
from laser_studio.i18n.durations import duration_text
from laser_studio.models.layer_modes import (
    MODE_CUT, MODE_FILL, layer_laser_cmd, layer_overscan_enabled, layer_scan_angle,
)
from laser_studio.vector import placement
from laser_studio.models.layers import BASE_LAYER_DEFAULTS, layer_label
from laser_studio.vector.layer_data import extract_raster_items, extract_vector_layer_data
from laser_studio.gcode import preflight
from laser_studio.gcode.preview import parse_preview_cached
from laser_studio.models.vector_objects import IGNORED_LAYER_ID
from laser_studio.vector import path_checks
from laser_studio.vector.path_checks import path_issues, remove_duplicates
from laser_studio.controllers.image_object_actions import remembered_algorithm
from laser_studio.controllers.workers import AdvancedGCodeWorker, PreviewWorker, ReliefGCodeWorker, TestMatrixWorker
from laser_studio.image.gain_test import build_gain_test_array
from laser_studio.core.debug_log import get_logger

log = get_logger()

# Bornes de la vitesse (mm/min) et de la puissance (%) de gravure d'une image.
ENGRAVE_SPEED_RANGE = (10, 20000)
ENGRAVE_POWER_RANGE = (0, 100)
# Bornes de la découpe de l'ancien mode SVG.
CUT_SPEED_RANGE = (10, 5000)
CUT_POWER_RANGE = (0, 100)
CUT_PASSES_RANGE = (0, 99)


# Au-delà de cette durée estimée (secondes), le calcul automatique attend un clic sur « Calculer le G-Code ».
AUTO_LIMIT_S = 10.0


def _same_inputs(a, b):
    """Deux calculs donneraient le même G-Code : mêmes réglages, mêmes contours, mêmes images."""
    if a is None or b is None or a[:2] != b[:2] or len(a[2]) != len(b[2]):
        return False
    for one, other in zip(a[2], b[2]):
        one, other = dict(vars(one)), dict(vars(other))
        if not all(np.array_equal(one.pop(name), other.pop(name)) for name in ("gray", "alpha")) or one != other:
            return False
    return True


def _clamp(value, bounds):
    low, high = bounds
    return min(max(int(value), low), high)


def estimate_duration_text(seconds):
    """Durée de l'estimation rapide (sans la marge des accélérations, comme le dit son message), au même
    format que partout : i18n.durations.duration_text."""
    return duration_text(seconds)


class JobController(QObject):
    """Préparation et génération du job.

    Modèles : `layers` (LayersModel), `grbl` (GrblConfig), `machine`
    (MachineConfig), `placement` (JobPlacement : position, lignes/mm par défaut des
    images, optimisation du chemin), `document` (VectorDocument : objets de l'éditeur
    vectoriel, images comprises). `dialogs` : UserDialogs.

    Signaux :
    - started() : génération lancée (le thread démarre) ;
    - progress(pct) ;
    - generated(gcode, nb_lignes, puissance_moyenne, durée) : G-Code prêt
      (job, matrice de test ou motif aller/retour) ;
    - failed(texte) : la génération a échoué dans le thread ;
    - stopped() : calcul arrêté sans résultat (cancel, ou échec d'un calcul automatique, dit dans le bloc
      Lancement) : le G-Code affiché reste celui d'avant ;
    - settings_changed() : quelque chose qui change le G-Code vient de changer ;
    - reading(bool) : un fichier G-Code importé est en cours de lecture (True), ou ne l'est plus (False : montré
      par imported, ou abandonné) ;
    - imported(gcode, chemin) : fichier G-Code importé ;
    - log(texte) : ligne pour la console ;
    - status(texte) : message pour la barre d'état ;
    - gcode_stale_changed(périmé) : le G-Code généré ne correspond plus aux réglages (un calque, la
      configuration GRBL, le placement ou un objet du dessin a changé depuis) : à régénérer ;
    - relief_cell_applied(vitesse, puissance) : clic sur une case d'une matrice de test en relief : ses réglages
      sont à reprendre dans l'onglet « Gravure en relief » (ReliefController.apply_cell).
    """

    started = pyqtSignal()
    progress = pyqtSignal(int)
    # G-Code en `object` et pas en `str` : Qt recopierait les dizaines de Mo d'une photo pour chaque abonné.
    generated = pyqtSignal(object, int, float, float)
    failed = pyqtSignal(str)
    stopped = pyqtSignal()
    settings_changed = pyqtSignal()
    reading = pyqtSignal(bool)
    imported = pyqtSignal(str, str)
    cleared = pyqtSignal()
    log = pyqtSignal(str)
    status = pyqtSignal(str)
    gcode_stale_changed = pyqtSignal(bool)
    # Problème qui empêche de calculer (texte traduit, et où le régler : "prepare", "layers", "grbl" ou "") :
    # affiché dans le bloc Lancement au lieu d'une fenêtre ; ("", "") quand il n'y en a plus.
    problem_changed = pyqtSignal(str, str)
    relief_cell_applied = pyqtSignal(int, int)

    # Réglages GRBL sans effet sur le G-Code généré : leur changement ne le rend pas périmé.
    GCODE_NEUTRAL_GRBL = {"frame_power_pct", "grbl_settings", "countdown_s"}

    def __init__(self, layers, grbl, machine, placement, document, dialogs, *, parent=None):
        super().__init__(parent)
        self.layers = layers
        self.grbl = grbl
        self.machine = machine
        self.placement = placement
        self.document = document
        self.dialogs = dialogs
        # Réglages de découpe de l'ancien mode SVG (supprimé) : encore lus et écrits dans les projets et les
        # profils matériaux (sp_c / pw_c / pass_c), et par un clic sur une matrice de découpe.
        self.cut_speed = 300
        self.cut_power = 90
        self.cut_passes = 2
        # Dernière matrice de test générée : un clic sur une de ses cases dans
        # l'aperçu 2D en applique les réglages (voir apply_matrix_cell).
        self.last_test_matrix_params = None
        self.worker = None
        self.matrix_worker = None
        self.gain_test_worker = None
        self.relief_worker = None
        # G-Code du dernier job généré, et s'il ne correspond plus aux réglages (is_stale). Une matrice, un motif
        # de test ou un fichier importé ne dépendent pas des réglages suivis : jamais marqués.
        self._job_gcode = None
        self._stale = False
        # Points à signaler avant l'envoi du dernier job généré (launch_notes) : calculés à la génération
        # (_pending_notes), repris par le job quand il est prêt (_set_job_gcode).
        self._pending_notes = []
        self._launch_notes = []
        self.problem = ("", "")
        # Calcul en cours (dessin ou relief) : `_ticket` change à chaque départ et à chaque arrêt ; un résultat qui
        # arrive avec un vieux ticket est jeté. Les threads sont gardés jusqu'à leur fin (_ending).
        self.running = ""                        # "", "drawing" ou "relief"
        self._ticket = 0
        self._reading = False                     # un G-Code importé se lit dans un thread
        self._ending = []
        self._changed_meanwhile = False          # un réglage a changé pendant le calcul d'un relief
        # Calcul automatique (generate(auto=True)) : jamais de fenêtre, et la page affichée ne change pas.
        self.automatic = False
        self.too_long_s = 0.0                    # durée estimée du calcul automatique refusé car trop long
        self.asking = False                      # le problème affiché est une question de ce calcul-là
        self._accepted = {}                      # réponses données aux questions du calcul, pour la session
        self._inputs = None                      # ce qui a servi au dernier G-Code du dessin (_same_inputs)
        self._starting = None                    # idem, pour le calcul en cours
        self._slowness = None                    # lenteur du poste, corrigée par chaque calcul
        self._expected_s = self._started_at = 0.0
        self._outdated = set()                   # G-Code remplacés alors qu'ils étaient périmés (is_stale)
        self.imported.connect(self.clear_problem)
        self.cleared.connect(self.clear_problem)
        self.generated.connect(lambda *_result: self._set_job_gcode(None))
        self.imported.connect(lambda *_args: self._set_job_gcode(None))
        for signal in (layers.changed, placement.changed):
            signal.connect(self.mark_stale)
        for signal in (document.object_added, document.object_removed, document.objects_changed,
                       document.objects_reset, document.order_changed):
            # Entrer dans des nœuds et en sortir sans rien modifier ne change pas la gravure.
            signal.connect(lambda *_args: None if document.unchanged else self.mark_stale())
        # Vitesse maximale : question avant le calcul, et durée estimée.
        machine.changed.connect(lambda changes: self.mark_stale() if "max_speed" in changes else None)
        grbl.changed.connect(lambda changes: self.mark_stale() if set(changes) - self.GCODE_NEUTRAL_GRBL else None)

    # -- G-Code périmé

    def mark_stale(self, *_args):
        """Un réglage du job a changé : le G-Code généré (s'il y en a un) est à régénérer, et le problème affiché
        a peut-être disparu (il revient au calcul suivant s'il est toujours là). Un calcul du dessin en cours ne
        sert plus à rien : il est arrêté."""
        self.clear_problem()
        self._changed_meanwhile = True
        if self.running == "drawing":
            self.cancel()
        if self._job_gcode is not None and not self._stale:
            self._stale = True
            self.gcode_stale_changed.emit(True)
        self.settings_changed.emit()

    def is_stale(self, gcode_text):
        """Vrai si `gcode_text` est un job généré ici et que les réglages ont changé depuis : le dernier, ou un plus
        ancien (« Répéter »). Faux pour un G-Code importé, retouché à la main ou d'une matrice."""
        if self._stale and gcode_text == self._job_gcode:
            return True
        return any(len(gcode_text) == length for length, _hash in self._outdated) \
            and (len(gcode_text), hash(gcode_text)) in self._outdated

    def needs_calculation(self, gcode_text):
        """Vrai si le calcul automatique peut remplacer `gcode_text` (la console) : rien encore, ou un job du dessin
        périmé. Jamais un relief, une matrice, un G-Code importé ou retouché."""
        return not gcode_text.strip() or (self._inputs is not None and self.is_stale(gcode_text))

    def _set_job_gcode(self, gcode_text):
        if self._stale and self._job_gcode is not None:
            self._outdated.add((len(self._job_gcode), hash(self._job_gcode)))
        if gcode_text is not None:
            self._outdated.discard((len(gcode_text), hash(gcode_text)))
        self._inputs = None
        self._job_gcode = gcode_text
        self._launch_notes = list(self._pending_notes) if gcode_text is not None else []
        if self._stale:
            self._stale = False
            self.gcode_stale_changed.emit(False)

    def clear(self):
        """« Nouveau » ou projet ouvert : plus de G-Code de la pièce précédente, même celui qui se calcule encore."""
        self.cancel()
        self._new_ticket()                        # un fichier importé pas encore montré ne l'est plus
        for worker in (self.matrix_worker, self.gain_test_worker, self.relief_worker):
            if worker is not None:
                worker.blockSignals(True)
        # Ceux déjà émis par le thread attendent leur tour : livrés maintenant, ils sont effacés avec le reste.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.MetaCall.value)
        self.last_test_matrix_params = None
        self._set_job_gcode(None)
        self._outdated.clear()
        self.cleared.emit()

    def is_empty(self):
        """Vrai si le dessin n'a rien à graver (les objets du calque « Ignoré » ne comptent pas)."""
        return all(o.is_ignored() for o in self.document.closed_objects())

    # -- calcul en cours

    @property
    def computing(self):
        """Vrai pendant tout calcul de G-Code : dessin, relief, matrice ou grille de test. Rien ne part au graveur."""
        return bool(self.running) or any(
            worker is not None and worker.isRunning() for worker in (self.matrix_worker, self.gain_test_worker))

    def cancel(self):
        """Arrête le calcul du dessin ou du relief (« Annuler », réglage changé, autre calcul) : son résultat est
        jeté, le G-Code affiché reste. Le thread s'arrête de lui-même en une fraction de seconde. Renvoie True s'il
        y avait un calcul à arrêter."""
        self.automatic = False
        if not self.running:
            return False
        self._learn(finished=False)
        worker = self.relief_worker if self.running == "relief" else self.worker
        self.running = ""
        self._new_ticket()
        worker.blockSignals(True)
        worker.requestInterruption()
        self.stopped.emit()
        return True

    def shutdown(self):
        """Fermeture de l'application : calcul arrêté, threads attendus (détruits en route, Qt s'arrête net)."""
        self.cancel()
        for worker in self._ending:
            worker.requestInterruption()
            worker.wait(5000)
        self._ending = []

    def _start(self, worker, kind):
        """Lance le thread `worker` ("drawing" ou "relief"). Ses signaux portent le ticket de ce calcul : émis avant
        un arrêt et livrés après, ils sont ignorés."""
        # Le thread précédent (arrêté, ou fini à l'instant) est gardé jusqu'à sa vraie fin : Qt plante si on le détruit
        # avant.
        self._ending = [old for old in self._ending if not old.isFinished()] + [worker]
        ticket = self._new_ticket()
        self.running, self._changed_meanwhile, self._started_at = kind, False, time.monotonic()
        worker.finished.connect(lambda *result: self._finished(ticket, result))
        worker.progress.connect(lambda pct: self.progress.emit(pct) if ticket == self._ticket else None)
        worker.error.connect(lambda text: self._failed(ticket, text))
        # La fenêtre affiche l'aperçu dès le lancement (il se remplit à la fin).
        self.started.emit()
        worker.start()

    def _finished(self, ticket, result):
        if ticket != self._ticket:
            return
        self._learn(finished=True)
        kind, self.running = self.running, ""
        self.generated.emit(*result)                     # oublie le G-Code suivi…
        self._set_job_gcode(result[0])                   # … celui-ci est suivi, à jour
        if kind == "drawing":
            self._inputs = self._starting
        if self._changed_meanwhile:
            self.mark_stale()

    def _failed(self, ticket, text):
        if ticket != self._ticket:
            return
        self.running = ""
        if not self.automatic:
            self.failed.emit(text)
            return
        log.error("Calcul automatique : %s", text)
        self.stopped.emit()
        self.report_problem(tr("gen.failed_body").format(error=text.split("\n", 1)[0]))

    def _learn(self, finished):
        """Corrige la lenteur du poste d'après un calcul du dessin : fini, sa durée réelle ; arrêté, au moins le temps
        déjà passé."""
        if self.running != "drawing" or self._expected_s < 0.5:          # trop court pour mesurer quelque chose
            return
        real = (time.monotonic() - self._started_at) / self._expected_s
        if finished or real > self._slowness:
            self._slowness = real

    # -- réglages de la gravure d'une image et de l'ancienne découpe SVG

    # La gravure d'une image (tramage, séparation couleur) utilise la vitesse
    # et la puissance du calque de gravure (LayersModel.engrave_layer). Elles
    # sont LUES dans le calque à chaque usage : il n'en existe pas de copie
    # qui pourrait diverger du calque affiché.

    @property
    def engrave_speed(self):
        """Vitesse (mm/min) de la gravure d'une image, entière, ramenée dans
        ENGRAVE_SPEED_RANGE."""
        layer = self.layers.engrave_layer()
        speed = layer.speed if layer else BASE_LAYER_DEFAULTS["engrave"][4]
        return _clamp(speed, ENGRAVE_SPEED_RANGE)

    @property
    def engrave_power(self):
        """Puissance (%) de la gravure d'une image, entière, ramenée dans
        ENGRAVE_POWER_RANGE."""
        layer = self.layers.engrave_layer()
        power = layer.power if layer else BASE_LAYER_DEFAULTS["engrave"][3]
        return _clamp(power, ENGRAVE_POWER_RANGE)

    @property
    def image_overscan_enabled(self):
        """True si le surbalayage s'applique à la gravure d'une image : activé
        dans Configuration GRBL ET pour le calque de gravure."""
        return layer_overscan_enabled(self.layers.engrave_layer(), self.grbl.overscan_enabled)

    @property
    def image_laser_cmd(self):
        """Commande laser ("M4" ou "M3") de la gravure d'une image : celle du
        calque de gravure, sinon celle de Configuration GRBL."""
        return layer_laser_cmd(self.layers.engrave_layer(), self.grbl.laser_cmd)

    def set_engrave_settings(self, speed, power):
        """Écrit la vitesse (mm/min) et la puissance (%) de la gravure d'une
        image dans le calque de gravure (ex. case de la matrice de test,
        ancien projet sans calques). Valeurs entières, ramenées dans
        ENGRAVE_SPEED_RANGE et ENGRAVE_POWER_RANGE."""
        layer = self.layers.engrave_layer()
        if layer is not None:
            self.layers.update(layer.id, speed=_clamp(speed, ENGRAVE_SPEED_RANGE),
                               power=_clamp(power, ENGRAVE_POWER_RANGE))

    def set_cut_settings(self, speed, power, passes):
        """Vitesse (mm/min), puissance (%) et passes de la découpe de l'ancien
        mode SVG. Valeurs entières, ramenées dans CUT_SPEED_RANGE,
        CUT_POWER_RANGE et CUT_PASSES_RANGE."""
        self.cut_speed = _clamp(speed, CUT_SPEED_RANGE)
        self.cut_power = _clamp(power, CUT_POWER_RANGE)
        self.cut_passes = _clamp(passes, CUT_PASSES_RANGE)

    def to_project(self):
        """Réglages de gravure et de découpe au format d'un projet enregistré. La gravure d'image suit son
        calque (enregistré avec les calques) ; ses valeurs restent écrites pour les anciennes versions."""
        return {"speed_engrave": self.engrave_speed, "power_engrave": self.engrave_power,
                "speed_cut": self.cut_speed, "power_cut": self.cut_power, "passes_cut": self.cut_passes}

    def load_project(self, data):
        """Réapplique les réglages d'un projet. Ancien projet sans calques : sa vitesse et sa puissance de
        gravure d'image vont dans le calque de gravure ; avec des calques, ce sont eux qui font foi."""
        if "layers" not in data:
            self.set_engrave_settings(data.get("speed_engrave", 2000), data.get("power_engrave", 30))
        self.set_cut_settings(data.get("speed_cut", 300), data.get("power_cut", 90), data.get("passes_cut", 2))

    def engrave_layer_label(self):
        """Nom et mode du calque de la gravure image, ex. « Gravure  [Gravure Remplie] »."""
        layer = self.layers.engrave_layer()
        return layer_label(layer) if layer else ""

    def check_engrave_layer(self):
        """Avant de graver une image : s'il n'y a aucun calque en mode Gravure
        Remplie, le premier calque sert, et un message le signale."""
        layer = self.layers.engrave_layer()
        if layer is None or layer.mode != MODE_FILL:
            self.status.emit(tr("vector.no_engrave_layer"))

    # -- paramètres

    def overscan_margin(self, width_mm):
        """Marge à gauche (mm) laissée au surbalayage devant un dessin vectoriel importé de largeur
        `width_mm` (voir vector/placement.py) ; 0 si le surbalayage est désactivé."""
        percent = self.overscan_mode_value() == OVERSCAN_PERCENT
        return placement.overscan_margin(self.grbl.overscan_enabled, percent, self.grbl.overscan_dist_mm,
                                         self.grbl.overscan_pct, width_mm)

    def image_frame_vector(self):
        """(x, y, largeur, hauteur) en mm de l'image d'un ancien projet (onglet « Graver une image ») dans le repère
        des objets vectoriels (dont l'origine est celle du job : décalage, ou centre). Marge de surbalayage
        comprise. Sert à la poser sur le canevas à la même place."""
        params = self.build_params()
        ix, iy = image_origin(params)
        vx, vy = params.vector_origin()
        return float(ix - vx), float(iy - vy), float(params.width_mm), float(params.height_mm)

    def machine_limits(self):
        """Limites de la machine pour estimer les durées (gcode.timing.MachineLimits, en dictionnaire) :
        réglages lus avec « Lire la config » ($110/$111, $120/$121, $11), sinon vitesse maximale et
        accélération de « Paramètres du graveur »."""
        settings = parse_grbl_settings(self.grbl.grbl_settings)
        return MachineLimits.from_grbl_settings(settings, self.machine.max_speed, self.machine.accel).to_dict()

    def overscan_mode_value(self):
        """Mode de surbalayage sous une forme indépendante de la langue : les
        libellés du menu sont traduits, le générateur compare à
        OVERSCAN_PERCENT."""
        return OVERSCAN_PERCENT if self.grbl.overscan_mode == 1 else OVERSCAN_FIXED

    def _overscan_values(self):
        return {
            'enable_overscan': self.grbl.overscan_enabled,
            'overscan_mode': self.overscan_mode_value(),
            'overscan_dist': self.grbl.overscan_dist_mm,
            'overscan_pct': self.grbl.overscan_pct,
            # Décalage des lignes retour (mm), propre à la machine.
            'scan_offset_mm': self.grbl.scan_offset_mm,
        }

    def build_params(self):
        """Paramètres de génération du G-Code (gcode.params.JobParams, voir gcode.job.build_job_gcode)."""
        return JobParams(
            **self.placement.geometry(),
            speed_engrave=self.engrave_speed,
            power_engrave=self.engrave_power,
            laser_cmd=self.grbl.laser_cmd,
            s_max=self.grbl.smax,
            # Gravure d'image : commande et surbalayage de son calque de gravure.
            image_laser_cmd=self.image_laser_cmd,
            image_overscan=self.image_overscan_enabled,
            image_air=bool(getattr(self.layers.engrave_layer(), "air", False)),
            image_scan_angle=layer_scan_angle(self.layers.engrave_layer()) if self.layers.engrave_layer() else 0.0,
            algo=remembered_algorithm(),           # image sans tramage propre (ancien projet)
            homing=self.grbl.homing_enabled,
            start_gcode=self.grbl.start_gcode,
            end_gcode=self.grbl.end_gcode,
            # Graver avant de découper ; intérieurs avant extérieurs (voir vector/order.py).
            safe_cut_order=self.grbl.safe_cut_order,
            piece_by_piece=self.grbl.piece_by_piece,
            merge_edges=self.grbl.merge_edges,
            # Durée estimée comme GRBL planifie ses déplacements (gcode.timing).
            machine_limits=self.machine_limits(),
            lines_mm=self.placement.lines_mm,
            **self._overscan_values(),
        )

    # -- génération du job

    def generate(self, auto=False):
        """Contrôle le job (taille, vitesses, surbalayage, confirmations), puis
        lance la génération dans un thread. Renvoie True si elle a démarré.

        `auto` : calcul que l'utilisateur n'a pas demandé (controllers/auto_compute.py). Il n'ouvre aucune fenêtre :
        une question ou une erreur va dans le bloc Lancement (problem_changed), sauf une question à laquelle
        l'utilisateur a déjà répondu pour la même situation. Trop long (AUTO_LIMIT_S), il ne démarre pas et
        `too_long_s` donne sa durée estimée ; dessin inchangé depuis le dernier calcul, le G-Code redevient à jour
        sans rien recalculer."""
        self.too_long_s, self.asking = 0.0, False
        if self.running == "drawing":
            if self.automatic and not auto:              # ce calcul-là est déjà en cours : il devient demandé
                self.automatic = False
                self.started.emit()
            return True
        self.cancel()
        self.automatic = auto
        try:
            return self._generate()
        except Exception as e:
            error_text = f"{e}\n\n{traceback.format_exc()}"
            if auto:
                log.error("Calcul automatique : %s", error_text)
                self.report_problem(tr("gen.failed_body").format(error=e))
                return False
            self.log.emit(f"\n; ERREUR AVANT GÉNÉRATION :\n; {error_text}")
            self.dialogs.error(tr("laser.error"), tr("gen.start_failed").format(error=error_text))
            return False

    def report_problem(self, text, target=""):
        """Le calcul s'arrête sur `text` : dans le bloc Lancement (problem_changed), et dans la barre d'état et le
        journal (log), pour qu'il reste une trace quand le bloc n'est pas affiché."""
        self.problem = (text, target)
        self.log.emit(text)
        self.problem_changed.emit(text, target)

    def clear_problem(self, *_args):
        if self.problem[0]:
            self.problem = ("", "")
            self.problem_changed.emit("", "")

    def launch_notes(self, gcode_text):
        """Points à vérifier avant d'envoyer `gcode_text` (phrases déjà traduites), en plus de ceux du graveur :
        ceux relevés à la génération (objets sur un calque désactivé, petits contours intérieurs découpés sans
        pont) et le dépassement du plateau. Vide pour un autre G-Code que le dernier job généré (matrice,
        fichier importé, G-Code modifié à la main : ses coordonnées ne sont pas celles du job)."""
        if gcode_text is None or gcode_text != self._job_gcode:
            return []
        return list(self._launch_notes) + self._bed_notes(gcode_text)

    def _bed_notes(self, gcode_text):
        if RotaryConfig.from_settings(self.grbl).active:
            return []                      # axe rotatif : Y fait le tour de l'objet, pas de limite de plateau
        try:
            extent = preflight.segments_extent(parse_preview_cached(gcode_text).burn_segments)
        except Exception:                  # un contrôle de plus ne doit jamais empêcher d'envoyer le job
            log.warning("Contrôle du plateau : G-Code illisible", exc_info=True)
            return []
        over = preflight.outside_bed(extent, self.machine.bed_w, self.machine.bed_h)
        if not over:
            return []
        sides = ", ".join(f"{tr('laser.side_' + side)} {value:.1f} mm" for side, value in over.items())
        return [tr("laser.check_outside_bed").format(
            sides=sides, bed_w=self.machine.bed_w, bed_h=self.machine.bed_h)]

    def _disabled_layer_names(self, objects):
        """Calques désactivés qui portent des objets du dessin (dans l'ordre des calques)."""
        used = {layer_id for obj in objects for layer_id, _path in obj.engraving_parts()}
        return [layer.name for layer in self.layers.layers
                if not layer.enabled and layer.id in used and layer.id != IGNORED_LAYER_ID]

    def _generation_notes(self, objects, layers_data):
        """Points à signaler au lancement, relevés dans le dessin au moment de générer."""
        notes = []
        by_id = {layer.id: layer for layer in self.layers.layers}
        disabled = {}
        for obj in objects:
            for layer_id, _path in obj.engraving_parts():
                layer = by_id.get(layer_id)
                if layer_id != IGNORED_LAYER_ID and layer is not None and layer_id not in layers_data:
                    disabled[layer.name] = disabled.get(layer.name, 0) + 1
        for name, count in disabled.items():
            notes.append(tr("laser.check_disabled_layer").format(name=name, count=count))
        for data in layers_data.values():
            layer = data["layer"]
            if layer.get("mode") != MODE_CUT or layer.get("tabs"):
                continue
            small = preflight.small_inner_contours(data["polygons"])
            if small:
                notes.append(tr("laser.check_small_inner").format(
                    name=layer["name"], count=len(small), size=preflight.SMALL_INNER_MM))
        return notes

    def _check_vector_paths(self, layers_data):
        """Tracés en double ou presque fermés (vector/path_checks.py) : la génération s'arrête sur une question
        (retirer les doublons, continuer tel quel, ou annuler) ; rien n'est demandé si tout est en ordre.
        Renvoie False si l'utilisateur annule. Les doublons retirés le sont de ce G-Code seulement, le dessin
        n'est pas modifié."""
        issues = path_issues(layers_data)
        if not issues:
            return True
        lines = []
        for issue in issues:
            if issue["duplicates"]:
                lines.append(tr("gen.paths_line_duplicates").format(name=issue["name"], count=issue["duplicates"]))
            if issue["nearly_closed"]:
                lines.append(tr("gen.paths_line_open").format(
                    name=issue["name"], count=issue["nearly_closed"], gap=path_checks.MAX_GAP_MM))
        has_duplicates = any(issue["duplicates"] for issue in issues)
        if self.automatic and tuple(lines) not in self._accepted:
            self.asking = True
            self.report_problem(tr("gen.auto_paths").format(lines="\n".join(lines)))
            return False
        choices = [("remove", tr("gen.paths_remove"))] if has_duplicates else []
        choices.append(("keep", tr("gen.paths_keep")))
        answer = self._accepted[tuple(lines)] if self.automatic else self.dialogs.choose(
            tr("gen.paths_title"), tr("gen.paths_body").format(lines="\n".join(lines)), choices)
        if answer is None:
            return False
        self._accepted[tuple(lines)] = answer
        if answer == "remove":
            removed = remove_duplicates(layers_data)
            log.info("Génération : %d tracé(s) en double retiré(s) du G-Code", removed)
        return True

    def _fits_bed(self, job_w, job_h, tab_dims):
        """Vrai si un travail de job_w x job_h mm tient sur le plateau ; sinon un avertissement (qui cite l'onglet
        `tab_dims` où régler la taille) et faux."""
        bed_w, bed_h = self.machine.bed_w, self.machine.bed_h
        rotary = RotaryConfig.from_settings(self.grbl)
        if rotary.active:
            # Axe rotatif : Y fait le tour de l'objet, la course de la machine n'est pas la limite.
            if job_w > bed_w or job_h > rotary.circumference_mm:
                self.dialogs.warning(tr("rotary.too_tall_title"), tr("rotary.too_tall_body").format(
                    job_w=job_w, job_h=job_h, bed_w=bed_w, circumference=rotary.circumference_mm))
                return False
        elif job_w > bed_w or job_h > bed_h:
            self.dialogs.warning(
                tr("gen.too_big_title"),
                tr("gen.too_big_body").format(
                    job_w=job_w, job_h=job_h, bed_w=bed_w, bed_h=bed_h,
                    tab_machine=tr("tab.machine_params"), tab_dims=tab_dims,
                ),
            )
            return False
        return True

    def _generate(self):
        self.clear_problem()
        max_speed_limit = self.machine.max_speed
        speeds_to_check = [(tr("gen.speed_row_engrave"), self.engrave_speed)]
        for layer in self.layers.layers:
            if layer.enabled:
                speeds_to_check.append((tr("gen.speed_row_layer").format(name=layer.name), layer.speed))
        over_limit = [(name, spd) for name, spd in speeds_to_check if spd > max_speed_limit]
        if over_limit:
            details = "\n".join(f"  • {name} : {spd:.0f} mm/min" for name, spd in over_limit)
            question = (max_speed_limit, details)
            if self.automatic:
                if question not in self._accepted:
                    self.asking = True
                    self.report_problem(tr("gen.auto_speed").format(limit=max_speed_limit, details=details), "layers")
                    return False
            elif not self.dialogs.ask_yes_no(
                    tr("gen.speed_limit_title"),
                    tr("gen.speed_limit_body").format(
                        limit=max_speed_limit, details=details, tab_machine=tr("tab.machine_params"),
                    )):
                return False
            self._accepted[question] = True

        # Les objets du calque « Ignoré » ne sont ni gravés ni découpés : pas comptés.
        objects = [o for o in self.document.closed_objects() if not o.is_ignored()]
        params = self.build_params()

        # Extraction géométrique des calques vectoriels (texte/formes) : se fait
        # ici dans le thread principal (Qt requis), le résultat est du texte/nombres
        # purs, sans risque pour le thread qui va s'en servir.
        vector_layers_data = extract_vector_layer_data(objects, self.layers, optimize_path=self.placement.optimize_path)
        if not self._check_vector_paths(vector_layers_data):
            return False
        self._pending_notes = self._generation_notes(objects, vector_layers_data)
        # Images du canevas : chacune gravée à sa place, avec ses réglages.
        raster_items = extract_raster_items(objects)
        if not raster_items and not any(data["polygons"] for data in vector_layers_data.values()):
            # Un G-Code vide passait à « Graver » sans rien dire : on dit pourquoi, et on reste ici.
            disabled = self._disabled_layer_names(objects)
            if disabled:
                self.report_problem(tr("gen.nothing_disabled").format(names=", ".join(disabled)), "layers")
            else:
                self.report_problem(tr("gen.nothing_title") + "\n" + tr("gen.nothing_body"), "prepare")
            return False
        if raster_items:
            self.check_engrave_layer()
            if params.image_overscan_enabled:
                extent = raster_extent(raster_items, params)
                widest = max(item_bounds(i)[2] - item_bounds(i)[0] for i in raster_items)
                overscan = scan_margin(params.overscan_for(widest), image_scan_angle(params))[0]
                if extent is not None and extent[0] - overscan < 0:
                    self.report_problem(tr("gen.raster_overscan_title") + "\n" + tr("gen.raster_overscan_body").format(
                        overscan=overscan, start=extent[0] - overscan, tab_grbl=tr("tab.grbl_config")), "grbl")
                    return False

        if params.enable_overscan:
            vec_overscan_check = params.overscan_for(params.width_mm)
            base_x = params.vector_origin()[0]
            for data in vector_layers_data.values():
                layer = data["layer"]
                if layer["mode"] != MODE_FILL or not data["polygons"] or not layer_overscan_enabled(layer, True):
                    continue
                min_x = min(p[0] for poly in data["polygons"] for p in poly)
                # Balayage incliné du calque : dépassement en X de distance x |cos angle|.
                vec_overscan_check = scan_margin(params.overscan_for(params.width_mm), layer_scan_angle(layer))[0]
                if base_x + min_x - vec_overscan_check < 0:
                    self.report_problem(tr("gen.overscan_vec_title") + "\n" + tr("gen.overscan_vec_body").format(
                        name=layer['name'], overscan=vec_overscan_check,
                        start=base_x + min_x - vec_overscan_check, tab_grbl=tr("tab.grbl_config")), "grbl")
                    return False

        self._starting = (params, vector_layers_data, raster_items)
        if self.automatic and self._stale and _same_inputs(self._inputs, self._starting):
            self._stale = False                          # changement annulé, ou sans effet sur la gravure
            self.gcode_stale_changed.emit(False)
            return False
        if self._slowness is None:
            self._slowness = pc_slowness()
        self._expected_s = compute_seconds(vector_layers_data, raster_items, params)
        if self.automatic and self._expected_s * self._slowness > AUTO_LIMIT_S:
            self.too_long_s = self._expected_s * self._slowness
            return False
        self.worker = AdvancedGCodeWorker(None, params, vector_layers_data,
                                          layer_colors=self.layers.colors_by_name(), raster_items=raster_items)
        self._start(self.worker, "drawing")
        return True

    # -- gravure en relief

    def relief_params(self, settings):
        """Paramètres du G-Code d'un relief (gcode.params.JobParams) : le placement du job, la commande laser, le
        surbalayage et le balayage du calque de gravure, mais la taille, la résolution, la vitesse et la puissance
        de `settings` (ReliefSettings)."""
        return dataclasses.replace(
            self.build_params(), width_mm=settings.width_mm, height_mm=settings.height_mm,
            speed_engrave=settings.speed, power_engrave=settings.power, lines_mm=settings.lines_mm, algo="")

    def generate_relief(self, level_map, settings, tab_title, silhouette=None):
        """Contrôle le relief puis lance la génération de son G-Code dans un thread. `level_map` : carte des
        couches (image.relief.to_levels) ; `settings` : ReliefSettings ; `tab_title` : nom de l'onglet, cité dans
        les messages. `silhouette` : contour de la découpe en forme de silhouette (image.relief.silhouette_outline).
        Comme pour le job : taille comparée au plateau, vitesse à la limite de la machine, surbalayage qui ne doit
        pas sortir du plateau. Renvoie True si la génération a démarré."""
        try:
            return self._generate_relief(level_map, settings, tab_title, silhouette)
        except Exception as e:
            error_text = f"{e}\n\n{traceback.format_exc()}"
            self.log.emit(f"\n; ERREUR AVANT GÉNÉRATION :\n; {error_text}")
            self.dialogs.error(tr("laser.error"), tr("gen.start_failed").format(error=error_text))
            return False

    def _generate_relief(self, level_map, settings, tab_title, silhouette=None):
        self._pending_notes = []
        if not self._fits_bed(settings.width_mm, settings.height_mm, tab_title):
            return False
        if settings.speed > self.machine.max_speed and not self.dialogs.ask_yes_no(
                tr("gen.speed_limit_title"),
                tr("gen.speed_limit_body").format(
                    limit=self.machine.max_speed, tab_machine=tr("tab.machine_params"),
                    details=f"  • {tr('gen.speed_row_engrave')} : {settings.speed:.0f} mm/min")):
            return False
        params = self.relief_params(settings)
        if params.image_overscan_enabled:
            # Même contrôle que pour une image : la marge de surbalayage ne doit pas sortir du plateau à gauche.
            overscan = image_overscan_margin(params)[0]
            start = image_origin(params)[0] - overscan
            if start < 0:
                self.dialogs.error(
                    tr("gen.overscan_title"),
                    tr("gen.overscan_body").format(
                        overscan=overscan, offset=params.offset_x, start=start,
                        tab_dims=tab_title, tab_grbl=tr("tab.grbl_config")))
                return False
        cut = None
        if settings.cut:
            cut = self._relief_cut(settings, params, silhouette)
            if cut is None:
                return False
        self.cancel()
        self.relief_worker = ReliefGCodeWorker(level_map, params, settings.passes_per_level,
                                               layer_colors=self.layers.colors_by_name(), cut=cut,
                                               hatch=settings.hatch)
        self._start(self.relief_worker, "relief")
        return True

    def _relief_cut(self, settings, params, silhouette=None):
        """Découpe autour du relief (voir gcode.relief.relief_gcode) : réglages du premier calque de découpe
        (vitesse, puissance, passes, kerf, ponts, arcs d'entrée), forme et marge de `settings`. Renvoie None, avec
        un message, s'il n'y a pas de calque de découpe ou si le contour sort du plateau."""
        layer = self.layers.layer_for_role("cut")
        if layer is None or layer.mode != MODE_CUT:
            self.dialogs.warning(tr("relief.cut_no_layer_title"), tr("relief.cut_no_layer_body"))
            return None
        x0, y0 = image_origin(params)
        if settings.cut_shape == CUT_SILHOUETTE:
            if not silhouette:
                self.dialogs.warning(tr("relief.cut_no_layer_title"), tr("relief.cut_no_silhouette_body"))
                return None
            outline = [(x0 + x, y0 + y) for x, y in silhouette]
        else:
            outline = relief_cut_polygon(settings.cut_shape, x0, y0, params.width_mm, params.height_mm,
                                         settings.cut_margin_mm)
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        rotary = RotaryConfig.from_settings(self.grbl)
        bed_w, bed_h = self.machine.bed_w, self.machine.bed_h
        if min(xs) < 0 or max(xs) > bed_w or (not rotary.active and (min(ys) < 0 or max(ys) > bed_h)):
            self.dialogs.warning(tr("relief.cut_outside_title"), tr("relief.cut_outside_body").format(
                x_min=min(xs), x_max=max(xs), y_min=min(ys), y_max=max(ys), bed_w=bed_w, bed_h=bed_h))
            return None
        return {"layer": layer.to_dict(), "shape": settings.cut_shape, "margin": settings.cut_margin_mm,
                "outline": silhouette}

    # -- estimation rapide

    def estimate(self):
        """Estimation RAPIDE du temps de gravure/découpe, sans générer le
        G-Code complet : utile pour ajuster vitesse/résolution avant de
        lancer un calcul complet (qui peut prendre du temps sur une grande
        image). Approximatif : compte l'accélération à chaque ligne de l'image, pas les G0 ni les virages."""
        total_seconds = 0.0
        details = []

        # Images du canevas : comme à la génération, chaque image tramée à sa résolution, chaque ligne balayée de
        # son premier à son dernier pixel gravé (lignes vides sautées), plus le surbalayage de chaque côté ; chaque
        # ligne part et s'arrête (demi-tour) : accélération et freinage comptés.
        linked = extract_raster_items([o for o in self.document.closed_objects() if not o.is_ignored()])
        if linked:
            params = self.build_params()
            angle = image_scan_angle(params)
            t = 0.0
            for item in linked:
                arr, _x, _y, w_mm, _h = render_item(item, params.lines_mm, params.algo, angle)
                overscan = params.overscan_for(w_mm) if params.image_overscan_enabled else 0.0
                lengths = swept_row_lengths(arr, w_mm) + 2 * overscan
                t += straight_lines_seconds(lengths, self.engrave_speed, self.machine_limits()["accel_x"])
            total_seconds += t
            details.append(tr("gen.raster_count").format(n=len(linked)) + " : " + estimate_duration_text(t))

        # Ce qui sera gravé, calque par calque : chaque objet d'un simple groupe sur son calque, rien pour un
        # objet du calque « Ignoré ».
        parts = [part for o in self.document.closed_objects() for part in o.engraving_parts()]
        for layer in self.layers.layers:
            if not layer.enabled:
                continue
            paths = [path for layer_id, path in parts if layer_id == layer.id]
            if not paths:
                continue
            if layer.mode == MODE_FILL:
                total_area = sum(p.boundingRect().width() * p.boundingRect().height() for p in paths)
                length_est = total_area / max(layer.line_interval, 0.02)
                t = (length_est / max(layer.speed, 1)) * 60.0
            else:
                total_len = sum(p.length() for p in paths)
                t = (total_len / max(layer.speed, 1)) * 60.0 * max(layer.passes, 1)
            total_seconds += t
            details.append(tr("gcode.layer_details").format(name=layer.name, duration=estimate_duration_text(t)))

        if total_seconds == 0.0:
            self.dialogs.info(tr("gcode.estimate_title"), tr("gcode.nothing_to_estimate"))
            return
        self.dialogs.info(
            tr("gcode.estimate_title_full"),
            tr("gcode.estimate_details").format(
                details="\n".join(details), total=estimate_duration_text(total_seconds)),
        )

    # -- export et import

    def export_gcode(self, extension, gcode_text):
        """Enregistre `gcode_text` dans un fichier choisi par l'utilisateur
        (extension « .gcode », « .nc »…). Renvoie le chemin, ou "" si rien n'a
        été enregistré."""
        if not gcode_text.strip():
            self.dialogs.warning(tr("gcode.empty_title"), tr("gcode.empty_export"))
            return ""
        # Axe rotatif : le fichier enregistré est celui de la machine (Y converti).
        try:
            gcode_text = machine_gcode(gcode_text, RotaryConfig.from_settings(self.grbl))
        except RotaryError as error:
            self.dialogs.error(tr("rotary.error_title"), tr("rotary.error_body").format(reason=error))
            return ""
        path = self.dialogs.save_file(
            tr("gcode.export_title").format(extension=extension),
            f"job_laser{extension}",
            tr("gcode.file_filter").format(extension=extension),
        )
        if not path:
            return ""
        if not path.lower().endswith(extension):
            path += extension
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(gcode_text)
        except Exception as e:
            self.dialogs.error(tr("gcode.export_error_title"), tr("gcode.export_error").format(error=e))
            return ""
        self.dialogs.notify(tr("gcode.export_success").format(path=path))
        return path

    def import_gcode(self):
        """Importe un fichier G-Code existant (généré par un autre outil :
        LaserGRBL, le multi-générateur kpc29laser/MGL, un export G-Code de
        LightBurn, etc.) pour l'afficher et le visualiser, sans passer par la
        génération interne. Émet imported(gcode, chemin) une fois son aperçu lu, dans un thread."""
        path = self.dialogs.open_file(tr("gcode.import_title"), tr("gcode.import_filter"))
        if not path:
            return
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                gcode_text = f.read()
        except Exception as e:
            self.dialogs.error(tr("gcode.export_error_title"), tr("gcode.import_error").format(error=e))
            return
        self.cancel()
        # L'aperçu est lu dans un thread, puis le fichier est montré (imported). Un calcul lancé, un autre import ou
        # « Nouveau » d'ici là change le ticket : ce fichier n'est alors plus montré.
        ticket = self._new_ticket()
        worker = PreviewWorker(gcode_text, self.layers.colors_by_name())
        self._ending = [old for old in self._ending if not old.isFinished()] + [worker]
        worker.finished.connect(lambda: self._import_read(ticket, gcode_text, path))
        self._reading = True
        self.reading.emit(True)
        worker.start()

    def _import_read(self, ticket, gcode_text, path):
        if ticket == self._ticket:
            self._reading = False
            self.reading.emit(False)
            self.imported.emit(gcode_text, path)

    def _new_ticket(self):
        """Nouveau ticket : les résultats attendus jusqu'ici seront jetés ; une lecture de G-Code en cours est
        abandonnée (reading(False)). Renvoie le ticket."""
        self._ticket += 1
        if self._reading:
            self._reading = False
            self.reading.emit(False)
        return self._ticket

    # -- motifs de test

    def generate_bidir_test(self):
        """Génère le motif de calibrage du décalage aller/retour (voir
        gcode.calibration.bidir_test_gcode) avec la vitesse, la puissance et
        la résolution actuelles."""
        if self.grbl.overscan_enabled:
            overscan = self.grbl.overscan_dist_mm if self.grbl.overscan_mode == 0 else 2.5
        else:
            overscan = 0.0
        geometry = self.placement.geometry()
        params = {
            'origin_pos': geometry['origin_pos'],
            'offset_x': geometry['offset_x'],
            'offset_y': geometry['offset_y'],
            'speed_engrave': self.engrave_speed,
            'power_engrave': self.engrave_power,
            's_max': self.grbl.smax,
            'laser_cmd': self.grbl.laser_cmd,
            'homing': self.grbl.homing_enabled,
            'start_gcode': self.grbl.start_gcode,
            'end_gcode': self.grbl.end_gcode,
            'overscan_dist': overscan,
            'line_pitch_mm': 1.0 / max(self.placement.lines_mm, 0.1),
            'machine_limits': self.machine_limits(),
        }
        self.cancel()
        result = bidir_test_gcode(params)
        # La matrice de test mémorisée ne correspond plus au G-Code affiché.
        self.last_test_matrix_params = None
        self.generated.emit(*result)
        self.dialogs.info(tr("gen.bidir_test_title"), tr("gen.bidir_test_body"))

    def generate_gain_test(self, lines_mm=None, mirror=False):
        """Génère la grille de test du gain de point (verre peint, onglet
        Séparation) : une ligne par valeur du curseur « Gain de point » (0 à
        20), une colonne par ton (0 à 100 %), avec la résolution, la vitesse,
        la puissance et la machine actuelles. Une fois gravée, on repère la
        ligne dont les cases passent régulièrement du noir au clair, et on
        règle le curseur sur la valeur écrite à gauche. Renvoie True si la
        génération a démarré (False : grille plus grande que le plateau). `lines_mm`, `mirror` : ceux de l'image
        de la Séparation (par défaut, la résolution du job, sans miroir)."""
        lines_mm = self.placement.lines_mm if lines_mm is None else lines_mm
        arr, w_mm, h_mm = build_gain_test_array(lines_mm, mirror=mirror)
        bed_w, bed_h = self.machine.bed_w, self.machine.bed_h
        if w_mm > bed_w or h_mm > bed_h:
            self.dialogs.warning(
                tr("sep.gain_test_title"),
                tr("sep.gain_test_too_big").format(w=w_mm, h=h_mm, bed_w=bed_w, bed_h=bed_h))
            return False
        params = dataclasses.replace(self.build_params(), width_mm=w_mm, height_mm=h_mm, lines_mm=lines_mm,
                                     algo="Floyd-Steinberg")
        self.cancel()
        self.gain_test_worker = AdvancedGCodeWorker(arr, params, None)
        self.gain_test_worker.finished.connect(self._on_gain_test_ready)
        self.gain_test_worker.error.connect(self.failed)
        self.gain_test_worker.start()
        return True

    def _on_gain_test_ready(self, gcode, n_lines, avg_power, seconds):
        header = (
            "; --- TEST DU GAIN DE POINT ---\n"
            "; Lignes de haut en bas : gain 0, 5, 10, 15, 20. "
            "Colonnes : 0 % (peinture intacte) a 100 % (verre degage).\n"
            "; Repere la ligne dont les cases passent regulierement du noir au clair,\n"
            "; puis regle le curseur Gain de point sur la valeur ecrite a gauche de cette ligne.\n"
        )
        self.generated.emit(header + gcode, n_lines + header.count("\n"), avg_power, seconds)
        self.dialogs.info(tr("sep.gain_test_title"), tr("sep.gain_test_done"))

    def generate_test_matrix(self, page_params, engraving, image_test=False, build_tile=None, relief=False):
        """Lance la génération de la matrice de test.

        page_params : réglages de la page Matrice de test (TestMatrixPage.matrix_params).
        engraving : True pour vitesse x puissance, False pour vitesse x passes.
        relief : True pour vitesse x puissance en relief (chaque case est un escalier de profondeur) ; prime sur
        `engraving`, et le test à partir d'une image n'existe pas dans ce mode.
        image_test, build_tile : test à partir d'une image, chaque case gravant
        la zone build_tile(lignes_mm) (None si impossible, message affiché).
        Renvoie True si la génération a démarré."""
        params = dict(page_params)
        if relief:
            mode, engraving, image_test = MATRIX_RELIEF, False, False
        else:
            mode = MATRIX_ENGRAVE if engraving else MATRIX_CUT
        # Mode indépendant de la langue : le générateur et apply_matrix_cell comparent un code.
        params.update({'mode': mode, 's_max': self.grbl.smax, 'machine_limits': self.machine_limits()})
        params.update(self._overscan_values())
        # Test à partir d'une image : chaque case grave la zone choisie au lieu d'un carré plein.
        if engraving and image_test:
            tile = build_tile(params['lines_mm'])
            if tile is None:
                return False
            params['image_tile'] = tile
            params['cell_w'] = tile['w_mm']
            params['cell_h'] = tile['h_mm']
        self.last_test_matrix_params = dict(params)

        self.cancel()
        self.matrix_worker = TestMatrixWorker(params)
        self.matrix_worker.finished.connect(self.generated)
        self.matrix_worker.start()
        return True

    def apply_matrix_cell(self, x_mm, y_mm):
        """Clic sur l'aperçu 2D : si le G-Code affiché est la dernière matrice
        de test générée, applique la puissance et la vitesse (ou le nombre de
        passes) de la case cliquée aux réglages de gravure ou de découpe (en relief : à ceux de l'onglet « Gravure
        en relief », par relief_cell_applied)."""
        params = self.last_test_matrix_params
        if not params:
            return
        try:
            cell = matrix_cell_at(params, x_mm, y_mm)
            if cell is None:
                return
            speed, value = cell
            if params.get('mode', MATRIX_ENGRAVE) == MATRIX_RELIEF:
                self.relief_cell_applied.emit(speed, value)
                self.log.emit(f">>> Case matrice appliquée : {speed} mm/min, {value}% (relief)")
            elif params.get('mode', MATRIX_ENGRAVE) == MATRIX_ENGRAVE:
                self.set_engrave_settings(speed, value)
                self.log.emit(f">>> Case matrice appliquée : {speed} mm/min, {value}% (gravure)")
            else:
                self.set_cut_settings(speed, round(params.get('single_power', self.cut_power)), value)
                self.log.emit(f">>> Case matrice appliquée : {speed} mm/min, {value} passe(s) (découpe)")
        except Exception:  # un clic hors matrice ou une erreur de calcul ne doit jamais planter l'appli
            log.warning("Clic sur la matrice de test : case non appliquée", exc_info=True)
