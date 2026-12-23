"""Outils de l'éditeur vectoriel (boîte, puzzle, boules de Noël, porte-clés, dessous de verre, guirlande…) et
gabarit de placement. Les outils sont des plugins (laser_studio_plugins/tools/, voir plugin_api.py) : ils
partagent une fenêtre (EditorForms.generators), la bibliothèque comprise ; le gabarit a la sienne.
Le contrôleur prépare le ToolContext, demande à l'outil les arguments de sa fenêtre puis lui fait fabriquer
ses pièces. Il garde, d'un lancement à l'autre (préférences de l'interface), les réglages de chaque outil, le
dernier outil affiché et la taille de la fenêtre, quelle que soit la façon de la fermer (Importer, Annuler,
Échap, croix) :

    generators/settings/<clé de l'outil>   réglages de l'outil (JSON) ; illisibles : ignorés
    generators/last                        dernier outil affiché
    generators/geometry                    taille, position et plein écran de la fenêtre

    generators = GeneratorsController(editor, layout, forms, image_frame=..., busy=busy_cursor)
    actions.generator_requested.connect(generators.open_generators)        # « box », « puzzle »…
"""
import json
import threading
from contextlib import nullcontext

from PyQt6.QtCore import QCoreApplication

from laser_studio.core.debug_log import get_logger
from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.plugin_api import ToolContext
from laser_studio.plugin_loader import tool_plugin, tool_plugins
from laser_studio.vector import jig as jig_geometry
from laser_studio.vector import serial_duplicate as serial_dup
from laser_studio.vector.importers import jig_to_objects
from laser_studio.vector.serial_apply import object_bounds


log = get_logger()
_preloaded = False                   # préchargement déjà lancé (une fois par lancement)
SETTINGS_KEY = "generators/settings/{key}"
LAST_KEY = "generators/last"
GEOMETRY_KEY = "generators/geometry"


def _load_settings(key):
    """Réglages enregistrés de l'outil `key` (dict), ou None : absents, illisibles ou d'un autre format."""
    raw = ui_preferences().get(SETTINGS_KEY.format(key=key))
    if not isinstance(raw, str) or not raw:
        return None
    try:
        settings = json.loads(raw)
    except ValueError:
        log.warning("Réglages enregistrés de l'outil %s illisibles : ignorés", key)
        return None
    return settings if isinstance(settings, dict) else None


class GeneratorsController:
    """`editor` : VectorEditorController (calques, machine, messages, sélection, ajout des objets) ;
    `layout` : LayoutController (taille de feuille, imbrication) ; `forms` : EditorForms. État de l'interface lu
    à chaque usage : `image_frame()` (x, y, largeur, hauteur) en mm de l'image à graver, pour caler le puzzle, ou
    None ; `busy()` : curseur d'attente pendant un calcul long ; `job_offset()` / `set_job_offset(x, y)` :
    « Position du job » (porte-clés, dessous de verre)."""

    def __init__(self, editor, layout, forms, image_frame=lambda: None, busy=nullcontext,
                 job_offset=None, set_job_offset=None):
        self.editor = editor
        self.layers = editor.layers
        self.machine = editor.machine
        self.dialogs = editor.dialogs
        self.layout = layout
        self.forms = forms
        self._image_frame = image_frame
        self._job_offset = job_offset        # () -> (X, Y) de « Position du job », en mm
        self._set_job_offset = set_job_offset  # (X, Y) -> change « Position du job »
        self._busy = busy
        self.settings = {}                   # derniers réglages de chaque outil, par clé (lus à la première demande)
        self.jig_settings = None
        last = ui_preferences().get(LAST_KEY)
        self.last_generator = last if isinstance(last, str) and last else None   # outil affiché à la fermeture

    def commands(self):
        """Commandes de l'onglet (VectorEditorTab.command) que ce contrôleur traite."""
        return {"generators": self.open_generators, "jig": self.open_jig_generator,
                **{kind: (lambda kind=kind: self.open_generators(kind))
                   for kind in (tool.key for tool in tool_plugins())}}

    def preload(self):
        """Lance, dans un fil d'exécution à part, le travail que les outils font d'avance (ToolPlugin.preload :
        vignettes de la bibliothèque), une seule fois par lancement de l'application. Une erreur est notée au
        journal : l'outil la refera à l'ouverture. Renvoie le fil lancé, ou None."""
        global _preloaded
        if _preloaded:
            return None
        _preloaded = True

        def run():
            for tool in tool_plugins():
                if tool.preload is None:
                    continue
                try:
                    tool.preload()
                except Exception:  # préchargement facultatif : jamais d'arrêt pour lui
                    log.exception("Préchargement de l'outil %s", tool.key)
        # Pas de fil « daemon » : Python le tuerait à la sortie en plein calcul Qt (police, tracé), ce qui fait
        # avorter le programme. On l'attend avant que QApplication disparaisse (fermeture dans les premières
        # secondes), et Python l'attend aussi à la fin de l'interpréteur (tests).
        thread = threading.Thread(target=run, name="preload-tools")
        thread.start()
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(thread.join)
        return thread

    def context(self):
        """Ce que l'application prête aux outils (plugin_api.ToolContext), avec l'état actuel de l'interface."""
        return ToolContext(self.editor, self.layout, busy=self._busy, image_frame=self._image_frame,
                           job_offset=self._job_offset, set_job_offset=self._set_job_offset)

    def open_generators(self, kind=None):
        """Fenêtre des générateurs, ouverte sur `kind` (la clé d'un outil ; par défaut le dernier utilisé) ;
        l'outil validé fabrique ses pièces et les ajoute à l'éditeur. Un outil dont `request` renvoie None n'a pas
        de page ; demandé directement, il affiche son message `unavailable`."""
        if not self.editor.require_layers():
            return
        ctx = self.context()
        requests = {tool.key: tool.request(ctx, self.saved_settings(tool.key)) for tool in tool_plugins()}
        requests = {key: request for key, request in requests.items() if request is not None}
        if kind is not None and kind not in requests:
            tool = tool_plugin(kind)
            if tool is not None and tool.unavailable:
                self.dialogs.info(tr(tool.title), tr(tool.unavailable))
            return
        # Première ouverture : le premier générateur, pas une page « pour commencer » (bibliothèque).
        last = self.last_generator if self.last_generator in requests else None
        start = kind or last or next((key for key in requests if not tool_plugin(key).start),
                                     next(iter(requests), None))

        def fresh(key):
            self.settings[key] = None            # réglages refusés par l'outil : remplacés à la fermeture
            return tool_plugin(key).request(ctx, None)

        picked = self.forms.generators(start, requests, geometry=ui_preferences().get(GEOMETRY_KEY),
                                       on_close=self._closed, fresh=fresh)
        if picked is None:
            return
        kind, choice = picked
        self.last_generator = kind
        self.remember_settings(kind, choice.settings)
        tool_plugin(kind).build(ctx, choice)

    def saved_settings(self, key):
        """Derniers réglages de l'outil `key` : ceux de cette session, sinon ceux enregistrés, sinon None."""
        if key not in self.settings:
            self.settings[key] = _load_settings(key)
        return self.settings[key]

    def remember_settings(self, key, settings):
        """Garde les réglages de l'outil `key` pour la prochaine ouverture, et pour le prochain lancement s'ils
        s'écrivent en JSON (sinon : cette session seulement)."""
        if settings is None:
            return
        self.settings[key] = settings
        try:
            ui_preferences().set(SETTINGS_KEY.format(key=key), json.dumps(settings))
        except (TypeError, ValueError):
            log.warning("Réglages de l'outil %s non enregistrables : gardés pour cette session", key)

    def _closed(self, current, page_settings, geometry):
        """Fenêtre fermée, de quelque façon que ce soit : rien de ce qui a été réglé n'est perdu."""
        for key, settings in page_settings.items():
            self.remember_settings(key, settings)
        self.last_generator = current
        ui_preferences().set(LAST_KEY, current)
        if geometry:
            ui_preferences().set(GEOMETRY_KEY, geometry)

    def open_jig_generator(self):
        """Gabarit de placement : une plaque à découper avec une poche par objet (dimensions de la sélection, plus
        un jeu), pour poser les porte-clés, décapsuleurs, stylos... toujours au même endroit avant de les graver.
        Avec les mêmes colonnes et espacements que « Dupliquer en série », chaque exemplaire tombe dans sa poche."""
        if not self.editor.require_layers():
            return
        objects = self.editor.selected_objects()
        box = serial_dup.union_bounds([object_bounds(o) for o in objects]) if objects else None
        choice = self.forms.jig(self.layers.layers, (box[2] - box[0]) if box else 0.0,
                                (box[3] - box[1]) if box else 0.0, box is not None,
                                self.machine.bed_w, self.machine.bed_h, self.jig_settings)
        if choice is None:
            return
        self.jig_settings = choice.settings
        try:
            jig = jig_geometry.build_jig(choice.params)
        except jig_geometry.JigError as e:
            self.dialogs.warning(tr("jig.title"), generator_error_text("jig", e, generic_key=f"jig.err.{e.code}"))
            return
        mode = choice.position_mode
        if mode == "around" and box:
            origin_x, origin_y = jig_geometry.plate_origin_around(jig, box[0], box[1])
        elif mode == "beside" and box:
            origin_x, origin_y = box[2] + 10.0, box[1]
        else:
            origin_x, origin_y = choice.position_xy
        new_objects = jig_to_objects(jig, choice.cut_layer, origin_x, origin_y, choice.with_base)
        self.editor.add_objects(new_objects, show=False)
        message = tr("jig.done").format(count=jig.count, pw=f"{jig.pocket_w:.1f}", ph=f"{jig.pocket_h:.1f}",
                                        w=f"{jig.plate_w:.1f}", h=f"{jig.plate_h:.1f}")
        total_w = jig.plate_w * (2 if choice.with_base else 1) + (10.0 if choice.with_base else 0.0)
        if (origin_x < 0 or origin_y < 0 or origin_x + total_w > self.machine.bed_w
                or origin_y + jig.plate_h > self.machine.bed_h):
            message += "\n\n" + tr("jig.out_of_bed").format(bed_w=f"{self.machine.bed_w:.0f}",
                                                           bed_h=f"{self.machine.bed_h:.0f}")
        self.dialogs.info(tr("jig.title"), message)
