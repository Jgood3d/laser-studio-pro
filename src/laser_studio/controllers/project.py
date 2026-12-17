"""Projet complet (.lsp, du JSON ; les anciens .json s'ouvrent toujours) : enregistrement, ouverture,
projets récents et sauvegarde automatique périodique."""

import base64
import hashlib
import json
import os
from io import BytesIO

from PIL import Image

from laser_common.files import atomic_write_json, background_json, get_background_writer
from laser_studio.core.paths import get_autosave_dir
from laser_studio.i18n import tr
from laser_studio.core.preferences import ui_preferences
from laser_studio.core.debug_log import get_logger

log = get_logger()

AUTOSAVE_FILENAME = "laser_studio_pro_autosave.json"
# Extension des projets Laser Studio Pro ; le contenu reste du JSON, et un ancien projet .json s'ouvre toujours.
PROJECT_EXTENSION = ".lsp"
# Projets récents gardés dans le menu Fichier.
# Image d'un projet : 89 Mpx (Image.MAX_IMAGE_PIXELS de PIL), soit 400 x 400 mm à 23 lignes/mm.
MAX_PROJECT_IMAGE_PIXELS = 89_478_485
MAX_RECENT_PROJECTS = 10
# Projet sans fichier : seul ce qui n'est gardé nulle part ailleurs compte comme du travail à enregistrer (la machine,
# ses calques et ses matériaux sont mémorisés avec son profil).
UNSAVED_WORK_KEYS = ("vector_objects", "vector_guides", "vector_parameters", "relief", "raw_image_b64")


class ProjectController:
    """Fichier du projet : format, boîtes Enregistrer / Ouvrir, projets
    récents, sauvegarde automatique et sa récupération.

    Il ne connaît pas les champs de la fenêtre : un projet est un
    dictionnaire, que la fenêtre fournit et réapplique.

        project = ProjectController(
            self, capture=state.capture_project, restore=state.restore_project,
            show_recent_projects=..., log_to_console=...,
        )
        actions.save_project_requested.connect(project.save)

    `capture(deferred=False)` : (état du projet en dictionnaire, image source PIL ou
    None) ; `deferred` : les longs calculs sont laissés au thread d'écriture (sauvegarde automatique).
    `restore(data, image)` : réapplique un projet ouvert (image PIL ou None).
    `show_recent_projects(paths)` : met à jour le menu Fichier.
    `log_to_console(text)` : message pour l'utilisateur (barre d'état).
    `dialogs` : UserDialogs (par défaut, celles de `parent`). `show_name(nom, chemin)` : nom du projet (vide :
    sans titre) et fichier où il est enregistré ("" : pas encore), à afficher en tête de la fenêtre.
    `clear()` : vide la fenêtre pour « Nouveau ». `finish_edits()` : valide une saisie en cours (texte tapé sur le
    canevas, champ) avant de regarder si le projet est modifié.
    """

    def __init__(
        self, parent, capture, restore, show_recent_projects, log_to_console, dialogs=None,
        show_name=lambda name, path: None, clear=lambda: None, finish_edits=lambda: None,
    ):
        # Boîtes de dialogue (UserDialogs) : celles de la fenêtre, ou un objet
        # qui répond à la place de l'utilisateur dans les tests.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(parent)
        self._dialogs = dialogs
        self._capture = capture
        self._restore = restore
        self._show_recent_projects = show_recent_projects
        self._log_to_console = log_to_console
        self._show_name = show_name
        self._clear = clear
        self._finish_edits = finish_edits
        self.name = ""             # nom du projet, enregistré avec lui ; proposé comme nom de fichier
        self.path = ""             # fichier où il a été enregistré ou d'où il a été ouvert
        # Empreinte du dernier contenu enregistré, ouvert ou neuf ; None : inconnue, donc modifié (récupération).
        self._saved = None

    def set_name(self, name):
        """Nom du projet, saisi en tête de la fenêtre."""
        self.name = name.strip()
        self._show_name(self.name, self.path)

    def _set_file(self, path, name=""):
        """Projet enregistré dans, ou ouvert depuis, `path` ; sans `name`, le nom du fichier."""
        self.path = path
        self.name = name or (os.path.splitext(os.path.basename(path))[0] if path else "")
        self._show_name(self.name, self.path)

    # -- format

    def data(self, encode_image=True):
        """Projet en dictionnaire, prêt pour le JSON. encode_image=False
        laisse « raw_image_b64 » à None : l'encodage PNG + base64, de loin
        le plus lent, est alors fait par l'appelant (voir autosave)."""
        data, image = self._capture()
        data["project_name"] = self.name
        data["raw_image_b64"] = None
        if image and encode_image:
            data["raw_image_b64"] = self.encode_image(image)
        return data

    @staticmethod
    def encode_image(image):
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    @staticmethod
    def decode_image(text):
        """Image en niveaux de gris, depuis son PNG en base64. Sa taille est lue dans l'en-tête avant tout
        décodage : un projet reçu d'un tiers ne peut pas saturer la mémoire avec une image géante (PIL ne
        refuse qu'au-delà du double de Image.MAX_IMAGE_PIXELS)."""
        image = Image.open(BytesIO(base64.b64decode(text)))
        if image.width * image.height > MAX_PROJECT_IMAGE_PIXELS:
            raise ValueError(tr("project.image_too_large").format(width=image.width, height=image.height))
        return image.convert("L")

    # -- modifié ou non

    @staticmethod
    def _fingerprint(data):
        """Une empreinte par partie du projet, pour comparer sans garder une copie des images."""
        return {key: hashlib.sha1(json.dumps(value, sort_keys=True).encode()).digest() for key, value in data.items()}

    def mark_saved(self, data=None):
        """Le contenu actuel (ou `data`, ce qui vient d'être écrit) est la référence : projet non modifié."""
        try:
            self._saved = self._fingerprint(self.data() if data is None else data)
        except Exception:
            log.exception("Projet : contenu illisible, considéré comme modifié")
            self._saved = None

    def is_modified(self):
        """Ce qui serait enregistré diffère de ce qui l'a été en dernier. Dans le doute, vrai."""
        try:
            current = self._fingerprint(self.data())
        except Exception:
            log.exception("Projet : contenu illisible, considéré comme modifié")
            return True
        if self._saved is None or self.path:
            return current != self._saved
        return any(current.get(key) != self._saved.get(key) for key in UNSAVED_WORK_KEYS)

    def confirm_leave(self):
        """Avant de remplacer ou de fermer le projet : s'il est modifié, propose de l'enregistrer. False : on ne
        touche à rien (Annuler, ou enregistrement annulé ou en échec)."""
        self._finish_edits()
        if not self.is_modified():
            return True
        answer = self._dialogs.ask_save(tr("project.unsaved_title"), tr("project.unsaved_body"))
        return self.save() if answer else answer is not None

    def new(self):
        """« Nouveau » : projet vide ; la machine, les calques et les matériaux restent. False si refusé."""
        if not self.confirm_leave():
            return False
        self._clear()
        self._set_file("")
        self.mark_saved()
        return True

    # -- enregistrer, ouvrir

    def save(self):
        """Ctrl+S : enregistre le projet sans question, dans le dossier de son fichier, sous le nom saisi en tête
        de la fenêtre (changer ce nom est la façon de renommer). Un ancien projet .json est écrit en .lsp à côté,
        l'original reste intact. Jamais enregistré : la boîte de save_as. True s'il l'a été."""
        if not self.path:
            return self.save_as()
        name = self.name or os.path.splitext(os.path.basename(self.path))[0]
        path = os.path.join(os.path.dirname(self.path), name + PROJECT_EXTENSION)
        if os.path.normcase(os.path.abspath(path)) != os.path.normcase(os.path.abspath(self.path)) \
                and os.path.exists(path) and not self._dialogs.confirm_default_no(
                    tr("project.save_title"), tr("project.overwrite").format(name=os.path.basename(path))):
            return False                       # nouveau nom déjà pris par un autre projet : pas sans accord
        return self._write(path)

    def save_as(self):
        """« Enregistrer sous », ou Entrée dans le nom du projet : la boîte d'enregistrement, ce nom proposé. True
        s'il l'a été (False : annulé ou erreur, le nom et le fichier du projet n'ont pas changé)."""
        if self.path:     # le nom saisi, dans le dossier du projet (un ancien .json : en .lsp, à côté)
            default = os.path.join(os.path.dirname(self.path), (self.name or os.path.splitext(
                os.path.basename(self.path))[0]) + PROJECT_EXTENSION)
        else:
            default = f"{self.name}{PROJECT_EXTENSION}" if self.name else ""
        path = self._dialogs.save_file(tr("project.save_title"), default, tr("project.save_filter"))
        if not path:
            return False
        if not os.path.splitext(path)[1]:     # nom tapé sans extension : certaines boîtes ne l'ajoutent pas
            path += PROJECT_EXTENSION
            # La boîte n'a pas pu demander pour ce nom-là : un projet du même nom ne s'écrase pas sans accord.
            if os.path.exists(path) and not self._dialogs.confirm_default_no(
                    tr("project.save_title"), tr("project.overwrite").format(name=os.path.basename(path))):
                return False
        return self._write(path)

    def _write(self, path):
        try:
            data = self.data()
            atomic_write_json(path, data, indent=4)
            self._set_file(path, self.name)
            self.mark_saved({**data, "project_name": self.name})      # sans nom : celui du fichier, à l'instant
            self._add_to_recent_projects(path)
            self.discard_autosave()
            self._dialogs.notify(tr("project.save_success"))
            return True
        except Exception as e:
            self._dialogs.error(tr("laser.error"), tr("project.save_error").format(error=e))
            return False

    def open(self):
        """Ouvre un projet choisi dans une boîte de dialogue."""
        path = self._dialogs.open_file(tr("project.open_title"), tr("project.file_filter"))
        if path:
            self.open_path(path)

    def open_path(self, path):
        """Ouvre le projet `path` (menu « Projets récents », fichier déposé ou reçu du système...), après la
        question si le projet en cours est modifié. Renvoie True s'il est ouvert."""
        if not self.confirm_leave() or not self._load(path):
            return False
        self._add_to_recent_projects(path)
        return True

    def _load(self, path):
        """Remplace le projet en cours par celui de `path`. Illisible : un message, et rien n'a changé."""
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            encoded = data.get("raw_image_b64")
            image = self.decode_image(encoded) if encoded else None
            self._restore(data, image)
            self._set_file(path, data.get("project_name") or "")
            self.mark_saved()
            self._dialogs.notify(tr("project.load_success"))
        except Exception as e:
            self._dialogs.error(tr("laser.error"), tr("project.load_error").format(error=e))
            return False
        return True

    # -- projets récents

    @staticmethod
    def _recent_projects():
        return ui_preferences().get_list("recent_projects")

    def _add_to_recent_projects(self, path):
        recents = self._recent_projects()
        if path in recents:
            recents.remove(path)
        recents.insert(0, path)
        ui_preferences().set("recent_projects", recents[:MAX_RECENT_PROJECTS])
        self.refresh_recent_projects()

    def refresh_recent_projects(self):
        """Projets récents encore présents sur le disque, dans le menu."""
        self._show_recent_projects(
            [path for path in self._recent_projects() if os.path.exists(path)]
        )

    # -- sauvegarde automatique

    def autosave(self):
        """Sauvegarde silencieuse de l'état courant, appelée
        périodiquement. Ne doit jamais interrompre l'utilisateur : une
        erreur ici est simplement ignorée."""
        try:
            path = os.path.join(get_autosave_dir(), AUTOSAVE_FILENAME)
            writer = get_background_writer()
            # Une erreur de la sauvegarde précédente (disque plein...) est
            # signalée UNE fois dans la console, au lieu d'être ignorée.
            error = writer.pop_error(path)
            if error is not None:
                self._log_to_console(
                    tr("project.autosave_failed").format(error=error)
                )
            # Ici, seulement la collecte de l'état (rapide) et une copie de
            # l'image (quelques ms) ; les nœuds des tracés, l'encodage PNG /
            # base64, le JSON et l'écriture se font dans le thread d'écriture.
            data, image = self._capture(deferred=True)
            data["project_name"] = self.name
            data["raw_image_b64"] = None
            image = image.copy() if image else None

            def produce():
                if image is not None:
                    data["raw_image_b64"] = self.encode_image(image)
                return background_json(data)

            writer.submit(path, produce)
        except Exception:
            log.exception("Sauvegarde automatique du projet impossible")

    def discard_autosave(self):
        """Oublie la sauvegarde automatique (projet enregistré, ou fermeture
        voulue sans enregistrer)."""
        try:
            path = os.path.join(get_autosave_dir(), AUTOSAVE_FILENAME)
            # Annule aussi une écriture en cours, pour qu'elle ne recrée pas
            # le fichier juste après un enregistrement.
            get_background_writer().discard(path)
        except Exception:
            log.warning("Sauvegarde automatique non oubliée", exc_info=True)

    def offer_autosave_recovery(self):
        """Au démarrage : propose de récupérer la dernière sauvegarde
        automatique, si l'application a été fermée anormalement (plantage,
        coupure de courant) avant un enregistrement."""
        path = os.path.join(get_autosave_dir(), AUTOSAVE_FILENAME)
        if not os.path.exists(path):
            return
        if not self._dialogs.confirm_default_no(tr("project.autosave_recovery_title"),
                                                tr("project.autosave_recovery_body")):
            self.discard_autosave()
            return
        if not self.confirm_leave() or not self._load(path):
            return                     # récupération ratée : la sauvegarde reste pour un nouvel essai
        # Récupéré, mais pas encore enregistré : modifié, sans fichier ni le nom de la sauvegarde automatique, qui
        # reste jusqu'à l'enregistrement ou la fermeture (un second plantage perdrait tout).
        autosave_name = os.path.splitext(AUTOSAVE_FILENAME)[0]
        self._set_file("", "" if self.name == autosave_name else self.name)
        self._saved = None
