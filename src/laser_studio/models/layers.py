"""Model of the layers: the ordered list of LaserLayers and their settings.

Every change goes through LayersModel (update, add_layer, remove_layer, move_layer, load_list), which emits the
matching signal then `changed`. The views (layer table, canvas) and the generation read the model: no copy of the
settings exists elsewhere any more (e.g. the old image engraving power, copied into the window and able to
diverge from the layer).

Each change is written to the debug log (LASER_STUDIO_DEBUG=1, see core/debug_log.py): old and new value.
"""
import uuid

from PyQt6.QtCore import QObject, pyqtSignal

from laser_common.grbl.journal import exchange_logger
from laser_studio.core.debug_log import LOGGER_NAME
from laser_studio.i18n import tr
from laser_studio.models.change_log import ChangeLog

log = exchange_logger(f"{LOGGER_NAME}.modeles")

# Modes des calques : codes indépendants de la langue (voir layer_modes.py).
# ENGRAVE_MODE / CUT_MODE / MARK_MODE : noms historiques des codes.
from laser_studio.models.layer_modes import (  # noqa: E402
    LAYER_LASER_CMDS, LAYER_MODE_TR_KEYS, LAYER_MODES, MODE_CUT,
    MODE_FILL, MODE_MARK, MODE_PERF, normalize_mode, normalize_scan_angle,
)

ENGRAVE_MODE, CUT_MODE, MARK_MODE, PERF_MODE = MODE_FILL, MODE_CUT, MODE_MARK, MODE_PERF

DEFAULT_LAYER_COLORS = [
    "#ff3b30", "#34c759", "#0a84ff", "#ff9f0a",
    "#bf5af2", "#64d2ff", "#ffd60a", "#ff375f",
]

# Calques de base, toujours présents (voir LayersModel.ensure_base_layers) :
# rôle -> (clé du nom, couleur, mode, puissance, vitesse, passes, pas de
# remplissage). Leur nom est fixe (traduit) et ils ne peuvent pas être
# supprimés ; chaque profil matériau a une entrée pour chacun.
BASE_LAYER_ROLES = ("engrave", "cut", "mark")
BASE_LAYER_DEFAULTS = {
    "engrave": ("layers.default_name_engrave", DEFAULT_LAYER_COLORS[2], MODE_FILL, 35.0, 2000, 1, 0.10),
    "cut": ("layers.default_name_cut", DEFAULT_LAYER_COLORS[0], MODE_CUT, 90.0, 250, 1, 0.10),
    "mark": ("layers.default_name_mark", DEFAULT_LAYER_COLORS[1], MODE_MARK, 75.0, 2000, 1, 0.06),
}


# Réglages modifiables d'un calque, avec leur type. L'identifiant et le rôle
# ne se modifient pas (les objets du canevas sont rattachés par identifiant).
LAYER_FIELD_CASTS = {
    "name": str,
    "color": str,
    "mode": str,
    "power": float,
    "speed": int,
    "passes": int,
    "line_interval": float,
    "line_interval_linked": bool,
    "enabled": bool,
    "overscan": bool,
    "laser_cmd": str,
    "tabs": bool,
    "tab_count": int,
    "tab_width": float,
    "kerf": bool,
    "kerf_width": float,
    "lead": bool,
    "lead_radius": float,
    "perf_dash": float,
    "perf_gap": float,
    "ramp": bool,
    "ramp_power": float,
    "air": bool,
    "scan_angle": float,
    "by_object": bool,
}

# Ponts de maintien d'un calque de découpe (voir vector/tabs.py) : bornes des réglages.
TAB_COUNT_MAX = 20
TAB_WIDTH_MIN_MM, TAB_WIDTH_MAX_MM = 0.1, 10.0
# Compensation du kerf d'un calque de découpe (voir vector/kerf.py) : largeur de la saignée, en mm.
KERF_WIDTH_MIN_MM, KERF_WIDTH_MAX_MM = 0.01, 2.0
DEFAULT_KERF_WIDTH_MM = 0.15

# Arcs d'entrée et de sortie d'un calque de découpe (voir vector/lead.py) : rayon, en mm.
LEAD_RADIUS_MIN_MM, LEAD_RADIUS_MAX_MM = 0.2, 10.0
DEFAULT_LEAD_RADIUS_MM = 1.0

# Perforation (mode Perforation, voir vector/perforate.py) : longueur d'un trait et d'un vide, en mm.
PERF_LENGTH_MIN_MM, PERF_LENGTH_MAX_MM = 0.1, 50.0
DEFAULT_PERF_DASH_MM = 2.0
DEFAULT_PERF_GAP_MM = 1.0

# Rampe de puissance d'un calque de contour (voir gcode/vector._pass_power) : puissance finale, en %.
RAMP_POWER_MIN_PCT, RAMP_POWER_MAX_PCT = 1.0, 100.0
DEFAULT_RAMP_POWER_PCT = 100.0

DEFAULT_TAB_COUNT = 4
DEFAULT_TAB_WIDTH_MM = 0.5


def base_layer_name(role):
    """Fixed (translated) name of the base layer `role`.

    Args:
        role: base layer role.

    Returns:
        The translated name.
    """
    return tr(BASE_LAYER_DEFAULTS[role][0])


def mode_label(mode):
    """Translated label of mode `mode` (code), to display.

    Args:
        mode: mode code.

    Returns:
        The label.
    """
    key = LAYER_MODE_TR_KEYS.get(normalize_mode(mode))
    return tr(key) if key else str(mode)


def layer_label(layer):
    """"Name  [translated mode]" of a layer, for lists and messages.

    Args:
        layer: the `LaserLayer`.

    Returns:
        The label.
    """
    return f"{layer.name}  [{mode_label(layer.mode)}]"


def validated_settings(source, defaults=None):
    """Settings of `source` (dictionary) converted into their type.

    Keys that are not settings (id, role...) are ignored. An unusable value (type, unknown mode) is ignored, or
    replaced by that of `defaults` (a LaserLayer) if given.

    Args:
        source: dictionary of settings.
        defaults: `LaserLayer` replacing unusable values, or None.

    Returns:
        {setting: value}.
    """
    values = {}
    for key, cast in LAYER_FIELD_CASTS.items():
        if key not in source:
            continue
        try:
            value = cast(source[key])
            if key == "mode":
                value = normalize_mode(value)       # ancien libellé français -> code
                if value not in LAYER_MODES:
                    raise ValueError(value)
            elif key == "laser_cmd":
                value = value.strip().upper()
                if value not in LAYER_LASER_CMDS:
                    raise ValueError(value)
            elif key == "tab_count":
                value = min(max(0, int(value)), TAB_COUNT_MAX)
            elif key == "tab_width":
                value = float(value)
                if not value == value:                  # NaN
                    raise ValueError(value)
                value = min(max(value, TAB_WIDTH_MIN_MM), TAB_WIDTH_MAX_MM)
            elif key == "kerf_width":
                value = float(value)
                if not value == value:                  # NaN
                    raise ValueError(value)
                value = min(max(value, KERF_WIDTH_MIN_MM), KERF_WIDTH_MAX_MM)
            elif key == "lead_radius":
                value = float(value)
                if not value == value:                  # NaN
                    raise ValueError(value)
                value = min(max(value, LEAD_RADIUS_MIN_MM), LEAD_RADIUS_MAX_MM)
            elif key in ("perf_dash", "perf_gap"):
                value = float(value)
                if not value == value:                  # NaN
                    raise ValueError(value)
                value = min(max(value, PERF_LENGTH_MIN_MM), PERF_LENGTH_MAX_MM)
            elif key == "ramp_power":
                value = float(value)
                if not value == value:                  # NaN
                    raise ValueError(value)
                value = min(max(value, RAMP_POWER_MIN_PCT), RAMP_POWER_MAX_PCT)
            elif key == "scan_angle":
                value = normalize_scan_angle(value)     # [0, 180[ ; NaN / infini : refusé
            elif key == "passes":
                # 0 passe = aucune découpe/marquage généré. On refuse 0 et les
                # négatifs (souvent issus d'un ancien matériau pass_c=0 ou d'un
                # profil mal migré). Le spin UI est déjà borné à [1, 50].
                value = max(1, int(value))
        except (TypeError, ValueError):
            if defaults is not None:
                values[key] = getattr(defaults, key)
            continue
        values[key] = value
    return values


class LaserLayer:
    """A layer = a color + a set of laser settings, as in LightBurn.

    `role`: "engrave", "cut" or "mark" for the three base layers (fixed name, not deletable), None for an added
    layer.

    A LaserLayer is read freely; it is only modified through LayersModel.update, so that each change is reported.
    """

    def __init__(self, name="Calque", color="#ff3b30", mode=MODE_CUT,
                 power=80.0, speed=300, passes=1, line_interval=0.10,
                 enabled=True, layer_id=None, line_interval_linked=False, role=None,
                 overscan=True, laser_cmd="", tabs=False, tab_count=DEFAULT_TAB_COUNT,
                 tab_width=DEFAULT_TAB_WIDTH_MM, kerf=False, kerf_width=DEFAULT_KERF_WIDTH_MM,
                 lead=False, lead_radius=DEFAULT_LEAD_RADIUS_MM,
                 perf_dash=DEFAULT_PERF_DASH_MM, perf_gap=DEFAULT_PERF_GAP_MM,
                 ramp=False, ramp_power=DEFAULT_RAMP_POWER_PCT, air=False, scan_angle=0.0, by_object=False,
                 ephemeral=False):
        self.id = layer_id or uuid.uuid4().hex[:8]
        self.role = role
        self.name = name
        self.color = color
        self.mode = normalize_mode(mode)    # cf. LAYER_MODES (codes)
        self.power = float(power)           # %
        self.speed = int(speed)             # mm/min
        self.passes = max(1, int(passes))   # 0 passe = aucune découpe générée
        self.line_interval = float(line_interval)  # mm (pas du remplissage)
        # Si True, line_interval suit automatiquement la taille du spot
        # (MachineConfig.focal) à chaque changement — voir LayersTab.link_all_to_focal.
        self.line_interval_linked = bool(line_interval_linked)
        self.enabled = bool(enabled)
        # Surbalayage : appliqué à ce calque seulement si l'option est aussi activée dans Configuration
        # GRBL (réglage global : elle en donne le mode et la distance). Sans effet hors gravure remplie.
        self.overscan = bool(overscan)
        # Commande laser propre au calque ("" : celle de Configuration GRBL, voir LAYER_LASER_CMDS).
        self.laser_cmd = laser_cmd if laser_cmd in LAYER_LASER_CMDS else ""
        # Ponts de maintien (calque de découpe) : `tabs` les active (le nombre et la largeur sont conservés
        # quand on le désactive) ; nombre par contour extérieur fermé et largeur en mm le long du tracé.
        # Sans effet hors découpe.
        self.tabs = bool(tabs)
        self.tab_count = min(max(0, int(tab_count)), TAB_COUNT_MAX)
        self.tab_width = min(max(float(tab_width), TAB_WIDTH_MIN_MM), TAB_WIDTH_MAX_MM)
        # Compensation du kerf (calque de découpe) : `kerf` l'active, `kerf_width` (mm) est la largeur de la
        # saignée du laser ; les contours sont décalés de la moitié. Sans effet hors découpe.
        self.kerf = bool(kerf)
        self.kerf_width = min(max(float(kerf_width), KERF_WIDTH_MIN_MM), KERF_WIDTH_MAX_MM)
        # Arcs d'entrée et de sortie (calque de découpe) : `lead` les active, `lead_radius` (mm) est le rayon
        # du quart de cercle tangent au contour, posé sur la chute. Sans effet hors découpe.
        self.lead = bool(lead)
        self.lead_radius = min(max(float(lead_radius), LEAD_RADIUS_MIN_MM), LEAD_RADIUS_MAX_MM)
        # Perforation (mode Perforation) : longueur d'un trait coupé et d'un vide, en mm. Sans effet
        # dans les autres modes.
        self.perf_dash = min(max(float(perf_dash), PERF_LENGTH_MIN_MM), PERF_LENGTH_MAX_MM)
        self.perf_gap = min(max(float(perf_gap), PERF_LENGTH_MIN_MM), PERF_LENGTH_MAX_MM)
        # Rampe de puissance (découpe, perforation, marquage) : `ramp` l'active, `ramp_power` (%) est la
        # puissance de la dernière passe ; celle du calque est la première. Sans effet à une seule passe.
        self.ramp = bool(ramp)
        self.ramp_power = min(max(float(ramp_power), RAMP_POWER_MIN_PCT), RAMP_POWER_MAX_PCT)
        # Air assist : soufflage allumé (M8) pendant ce calque, éteint (M9) après. Tous les modes.
        self.air = bool(air)
        # Gravure remplie objet par objet : chaque objet (ou paquet d'objets qui se chevauchent) est balayé seul au
        # lieu d'un balayage de tout le calque ; évite de parcourir le plateau entre des objets éloignés.
        self.by_object = bool(by_object)
        # Calque éphémère (plaques d'un relief en couches importé de Stencil Studio) : gardé dans le projet et
        # l'historique, jamais mémorisé dans le profil machine ni dans un matériau : il disparaît au démarrage suivant.
        self.ephemeral = bool(ephemeral)
        # Sens de balayage de la gravure remplie : angle (degrés, sens trigonométrique depuis l'axe X, ramené dans
        # [0, 180[) des lignes. 0 = horizontales (historique), 90 = verticales, 45 = diagonale montante, ou tout
        # angle libre. Sans effet hors gravure remplie (voir models.layer_modes.SCAN_ANGLE_PRESETS).
        try:
            self.scan_angle = normalize_scan_angle(scan_angle)
        except (TypeError, ValueError):
            self.scan_angle = 0.0

    def to_dict(self):
        """Settings of the layer as a dictionary.

        Returns:
            A copy of the settings.
        """
        return dict(self.__dict__)

    @staticmethod
    def from_dict(d):
        """Layer rebuilt from a to_dict() dictionary (old values are repaired).

        Args:
            d: dictionary of settings.

        Returns:
            The `LaserLayer`.
        """
        layer = LaserLayer()
        layer.__dict__.update(d)
        # Anciens projets / profils pouvaient avoir passes=0 (matériau sans
        # découpe). On force au minimum 1 pour que la génération produise
        # bien les contours si le calque est actif.
        try:
            layer.passes = max(1, int(layer.passes))
        except (TypeError, ValueError):
            layer.passes = 1
        layer.mode = normalize_mode(getattr(layer, "mode", MODE_CUT))
        return layer


def _describe(layer):
    return f"« {layer.name} » ({layer.id})"


class LayersModel(QObject):
    """Ordered list of the layers. The order of the list is also the execution order of the layers in the G-Code.

    Signals, emitted after the change:
    - layer_changed(id, {setting: new value}): only the settings that really changed (no emission if nothing
      changes);
    - layer_added(id), layer_removed(id), layers_reordered();
    - layers_reset(): list entirely reloaded (project, machine profile);
    - changed(): after each of the previous signals, for whoever only wants to know that "the layers changed";
    - engrave_layer_selected(id): layer of the image engraving chosen ("Calque de gravure" (engraving layer) list
      of the image tab).
    """

    layer_changed = pyqtSignal(str, dict)
    layer_added = pyqtSignal(str)
    layer_removed = pyqtSignal(str)
    layers_reordered = pyqtSignal()
    layers_reset = pyqtSignal()
    changed = pyqtSignal()
    engrave_layer_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        # Calque de la gravure des images choisi par l'utilisateur (None :
        # le premier calque de gravure, voir engrave_layer).
        self._engrave_layer_id = None
        # Les trois calques de base : la gravure (mode remplissage) en première
        # position, calque proposé par défaut pour la gravure des images
        # (tramage / séparation couleur), puis la découpe et le marquage.
        self.layers = [self.new_base_layer(role) for role in BASE_LAYER_ROLES]
        self._log = ChangeLog(self)

    # Réglages saisis au clavier : une ligne de journal à la fin de la saisie.
    TYPED_FIELDS = ("name",)

    def flush_log(self):
        """Write the typing in progress to the log right away."""
        self._log.flush()

    # -- lecture -----------------------------------------------------------

    @staticmethod
    def new_base_layer(role):
        """Base layer `role` with its default settings.

        Args:
            role: base layer role.

        Returns:
            The `LaserLayer`.
        """
        key, color, mode, power, speed, passes, interval = BASE_LAYER_DEFAULTS[role]
        return LaserLayer(name=tr(key), color=color, mode=mode, power=power, speed=speed,
                          passes=passes, line_interval=interval, role=role)

    def is_base_layer(self, layer):
        """True if `layer` is one of the three base layers.

        Args:
            layer: a layer.

        Returns:
            True for a base layer.
        """
        return getattr(layer, "role", None) in BASE_LAYER_ROLES

    def get(self, layer_id):
        """Layer of identifier `layer_id`, or None.

        Args:
            layer_id: layer identifier.

        Returns:
            The layer, or None.
        """
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        return None

    def engrave_layer(self):
        """Layer of the image engraving (dithering, color separation): the chosen layer (select_engrave_layer) if it
        still exists and still engraves ("Gravure Remplie" (filled engraving) mode); otherwise the first layer in
        filled engraving mode, failing that the first layer, or None if there is no layer.

        Returns:
            The layer, or None.
        """
        chosen = self.get(self._engrave_layer_id)
        if chosen is not None and chosen.mode == ENGRAVE_MODE:
            return chosen
        for layer in self.layers:
            if layer.mode == ENGRAVE_MODE:
                return layer
        return self.layers[0] if self.layers else None

    def select_engrave_layer(self, layer_id):
        """Choose the layer of the image engraving (a layer in "Gravure Remplie" (filled engraving) mode). Return
        True if the choice changed.

        Args:
            layer_id: layer identifier.

        Returns:
            True if the choice changed.
        """
        layer = self.get(layer_id)
        if layer is None or layer.mode != ENGRAVE_MODE:
            log.warning("Calques : calque de gravure ignoré : %r", layer_id)
            return False
        if self.engrave_layer() is layer and self._engrave_layer_id == layer_id:
            return False
        self._engrave_layer_id = layer_id
        log.info("Calques : calque de gravure des images -> %s", _describe(layer))
        self.engrave_layer_selected.emit(layer_id)
        return True

    def layer_for_role(self, role):
        """Base layer of role `role` ("engrave", "cut", "mark"), otherwise the default SVG layer.

        Args:
            role: "engrave", "cut" or "mark".

        Returns:
            The layer.
        """
        for layer in self.layers:
            if getattr(layer, "role", None) == role:
                return layer
        return self.default_svg_layer()

    def default_svg_layer(self):
        """Default layer of SVG imports (classic import and PNG -> SVG): the first layer in cutting mode. Failing
        that, the first layer.

        Returns:
            The layer, or None without layers.
        """
        for layer in self.layers:
            if layer.mode == MODE_CUT:
                return layer
        return self.layers[0] if self.layers else None

    def to_list(self):
        """All the layers as dictionaries, in order.

        Returns:
            List of dictionaries.
        """
        return [layer.to_dict() for layer in self.layers]

    def persistent_list(self):
        """Like to_list, without the ephemeral layers: what the machine profile remembers.

        Returns:
            List of dictionaries.
        """
        return [layer.to_dict() for layer in self.layers if not getattr(layer, "ephemeral", False)]

    def colors_by_name(self):
        """Color of each layer, by name (the first layer of a given name): colors of the 2D preview.

        Returns:
            {name: color}.
        """
        colors = {}
        for layer in self.layers:
            colors.setdefault(layer.name, layer.color)
        return colors

    # -- modification ------------------------------------------------------

    def update(self, layer_id, **fields):
        """Change the settings of a layer. Values are converted into their type; an unusable value is ignored.
        Return the settings that changed ({setting: new value}), empty if nothing changed (no signal is then
        emitted).

        Args:
            layer_id: layer identifier.
            **fields: settings to change.

        Returns:
            The changed settings.

        Raises:
            KeyError: unknown setting name.
        """
        unknown = set(fields) - set(LAYER_FIELD_CASTS)
        if unknown:
            raise KeyError(f"Réglages de calque inconnus : {sorted(unknown)}")
        layer = self.get(layer_id)
        if layer is None:
            log.warning("Calques : calque %s introuvable, modification ignorée : %s", layer_id, fields)
            return {}
        changes, before = {}, {}
        for key, value in validated_settings(fields).items():
            old = getattr(layer, key, None)
            if old != value:
                before[key] = old
                setattr(layer, key, value)
                changes[key] = value
        if changes:
            self._log.now(f"Calques : {_describe(layer)}",
                          {k: v for k, v in changes.items() if k not in self.TYPED_FIELDS}, before)
            for key in self.TYPED_FIELDS:
                if key in changes:
                    self._log.later((layer.id, key), lambda layer=layer: f"Calques : {_describe(layer)}",
                                    key, before[key], changes[key])
            self.layer_changed.emit(layer.id, changes)
            self.changed.emit()
        return changes

    def add_layer(self, line_interval=None, line_interval_linked=False):
        """Add a layer at the end of the list, with the next default color, and return it.

        Args:
            line_interval: line spacing, or None for the default.
            line_interval_linked: spacing linked to the laser focal.

        Returns:
            The new layer.
        """
        idx = len(self.layers)
        color = DEFAULT_LAYER_COLORS[idx % len(DEFAULT_LAYER_COLORS)]
        kwargs = {"line_interval_linked": line_interval_linked}
        if line_interval is not None:
            kwargs["line_interval"] = line_interval
        layer = LaserLayer(name=f"Calque {idx + 1}", color=color, **kwargs)
        self.layers.append(layer)
        log.info("Calques : ajout de %s : %s", _describe(layer), layer.to_dict())
        self.layer_added.emit(layer.id)
        self.changed.emit()
        return layer

    def append_layer(self, layer):
        """Add an already set layer (`LaserLayer`, e.g. plate imported from Stencil Studio) and return it.

        Args:
            layer: `LaserLayer` to add.

        Returns:
            The same layer.
        """
        self.layers.append(layer)
        log.info("Calques : ajout de %s : %s", _describe(layer), layer.to_dict())
        self.layer_added.emit(layer.id)
        self.changed.emit()
        return layer

    def remove_layer(self, layer_id):
        """Remove the layer `layer_id`, unless it cannot be removed.

        Args:
            layer_id: layer identifier.
        """
        layer = self.get(layer_id)
        if layer is None:
            return
        self.layers = [layer for layer in self.layers if layer.id != layer_id]
        log.info("Calques : suppression de %s", _describe(layer))
        self.layer_removed.emit(layer_id)
        self.changed.emit()

    def move_layer(self, layer_id, delta):
        """Shift a layer by `delta` positions in the list (-1 = up, +1 = down). Return the new index, or None if the
        layer cannot be found / is already at the end.

        Args:
            layer_id: layer identifier.
            delta: positions to move.

        Returns:
            The new index, or None.
        """
        idx = next((i for i, layer in enumerate(self.layers) if layer.id == layer_id), None)
        if idx is None:
            return None
        new_idx = idx + delta
        if new_idx < 0 or new_idx >= len(self.layers):
            return None
        layer = self.layers.pop(idx)
        self.layers.insert(new_idx, layer)
        log.info("Calques : %s déplacé de la position %d à %d", _describe(layer), idx + 1, new_idx + 1)
        self.layers_reordered.emit()
        self.changed.emit()
        return new_idx

    def load_list(self, data):
        """Replace the whole list (opened project, machine profile at startup).

        A corrupted value is replaced by that of a new layer, rather than crashing on opening. The three base
        layers are then guaranteed (ensure_base_layers).

        Args:
            data: list of layer dictionaries, or None.
        """
        layers = []
        for d in data or []:
            if not isinstance(d, dict):
                continue
            layer = LaserLayer.from_dict(d)
            for key, value in validated_settings(d, defaults=LaserLayer()).items():
                setattr(layer, key, value)
            layers.append(layer)
        self.layers = layers
        self.ensure_base_layers()
        log.info("Calques : liste rechargée (%d calques)", len(self.layers))
        for layer in self.layers:
            log.info("Calques :   %s %s", _describe(layer),
                     {k: getattr(layer, k) for k in LAYER_FIELD_CASTS if k != "name"})
        self.layers_reset.emit()
        self.changed.emit()

    def ensure_base_layers(self):
        """Guarantee the three base layers (engraving, cutting, marking), with their fixed name. Called by
        load_list, before its signal.

        Layers saved before roles (project, machine profile): the first layer without role of the right mode
        becomes the base layer, and takes its fixed name (its identifier does not change: the canvas objects
        attached to it keep it). If there is none, the base layer is added with its default settings.
        """
        for role in BASE_LAYER_ROLES:
            layer = next((layer for layer in self.layers if getattr(layer, "role", None) == role), None)
            if layer is None:
                mode = BASE_LAYER_DEFAULTS[role][2]
                layer = next((layer for layer in self.layers
                              if getattr(layer, "role", None) is None and layer.mode == mode), None)
                if layer is None:
                    layer = self.new_base_layer(role)
                    self.layers.append(layer)
                layer.role = role
            layer.name = base_layer_name(role)
