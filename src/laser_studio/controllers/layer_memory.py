"""Memory of the layers per machine: settings (speed, power, passes...) saved in each machine profile and applied
again to the layers model (models/layers.py).
"""

from laser_studio.models.layers import validated_settings

# Réglages repris d'un profil machine quand on CHANGE de machine en cours de
# session (le nom, la couleur et l'identité des calques ne bougent pas : les
# objets du canevas y sont rattachés par identifiant), avec leur type.
LAYER_SETTING_CASTS = (
    ("mode", str),
    ("power", float),
    ("speed", int),
    ("passes", int),
    ("line_interval", float),
    ("line_interval_linked", bool),
    ("enabled", bool),
    ("overscan", bool),
    ("laser_cmd", str),
    ("tabs", bool),
    ("tab_count", int),
    ("tab_width", float),
    ("kerf", bool),
    ("kerf_width", float),
    ("lead", bool),
    ("lead_radius", float),
    ("perf_dash", float),
    ("perf_gap", float),
    ("ramp", bool),
    ("ramp_power", float),
    ("air", bool),
    ("scan_angle", float),
    ("by_object", bool),
)


def settings_from(source, defaults=None):
    """Settings of LAYER_SETTING_CASTS present in `source`, converted to their type (see
    models.layers.validated_settings).

    Args:
        source: dictionary that may hold layer settings.
        defaults: values used for the missing or invalid ones.

    Returns:
        The validated settings.
    """
    keys = {key for key, _cast in LAYER_SETTING_CASTS}
    return validated_settings({k: v for k, v in source.items() if k in keys}, defaults)


def apply_saved_layers(layer_manager, saved_layers, full=False):
    """Apply the layers remembered in a machine profile. Return True if there were any (False: nothing changed).

    full=True (startup): replaces the list of layers entirely (LayersModel.load_list, which replaces corrupted
    values). full=False (machine change during the session): only takes the settings back, applied to the
    existing layers, found by identifier then, failing that, by position. Layers are neither added, removed nor
    renamed: otherwise canvas objects would lose their layer and would no longer be engraved. A profile without
    remembered layers (old profile) changes nothing.

    Args:
        layer_manager: layers of the application.
        saved_layers: layer dictionaries of the machine profile.
        full: True to replace the whole list.

    Returns:
        True if there were remembered layers.
    """
    if not saved_layers or not isinstance(saved_layers, list):
        return False
    saved_layers = [d for d in saved_layers if isinstance(d, dict)]
    if not saved_layers:
        return False
    if full:
        layer_manager.load_list(saved_layers)
    else:
        by_id = {d.get("id"): d for d in saved_layers}
        for i, layer in enumerate(list(layer_manager.layers)):
            d = by_id.get(layer.id) or (
                saved_layers[i] if i < len(saved_layers) else None
            )
            if d:
                layer_manager.update(layer.id, **settings_from(d))
    return True
