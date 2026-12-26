"""Settings of Stencil Studio for the Qt window, read from the Python module `settings_spec.py`.

That module is copied from the web page by `tools/stencil_spec_sync.py`: the list of settings (`SPEC`: key,
type, label, default value, bounds, options, group), the modes (`MODES`, with their icon), the groups shown
per mode (`MODE_COMMON`, `MODE_EXTRA`, `MODE_NOT`, `MODE_ROWS`) and the tooltips (`TIPS`). Both interfaces
thus have the same settings and the same default values (which are not always those of `core.Params`: the
page always sends all its settings).

    spec = load()
    spec.defaults()["dot_gamma"]          # 1.2, as in the page
    spec.request_params(state)            # what the page sends in "params"
    spec.groups_for("halftone")           # groups shown for this mode, in the order of the page
"""
import re
from dataclasses import dataclass
from functools import lru_cache

from . import settings_spec
from .models.frame import is_full


COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}")


def decimals(step):
    """Decimals shown by a field whose step is `step` (0.05 -> 2, 1 -> 0)."""
    return 0 if step == int(step) else len(f"{step:.6g}".split(".")[1])


@dataclass
class Spec:
    """Description of the settings of the web page (see `load`)."""

    groups: list          # [{"g": nom du groupe, "items": [réglage, ...]}]
    modes: list           # [{"id", "label", "tip", "ic" (tracé SVG 24 px)}]
    mode_common: list
    mode_extra: dict
    mode_not: dict
    mode_rows: dict
    tips: dict
    presets: dict         # styles prédéfinis : nom -> réglages
    preset_mode: dict     # style -> mode où il est proposé
    advanced: list        # réglages avancés, masqués sauf « afficher les réglages avancés » (ADV)
    preset_skip: list     # réglages que « mes réglages enregistrés » ne gardent pas (PRESET_SKIP)
    no_reset: list        # réglages jamais comptés comme modifiés (NO_RESET)
    box_messages: dict    # avertissements du caisson : code -> texte (BOXMSG)
    default_open: list    # groupes ouverts au départ, les autres repliés (DEF_OPEN)

    def items(self):
        """Every setting.

        Returns:
            The descriptions of all groups, in order.
        """
        return [item for group in self.groups for item in group["items"]]

    def item(self, key):
        """Description of a setting.

        Args:
            key: Key of the setting.

        Returns:
            Its dictionary.

        Raises:
            StopIteration: Unknown key.
        """
        return next(item for item in self.items() if item["k"] == key)

    def defaults(self):
        """Starting value of every setting, as in the page (`DEFAULTS`).

        Returns:
            The values by key.
        """
        return {item["k"]: item.get("def") for item in self.items()}

    def request_params(self, state):
        """"params" of a request, as the page builds it (`getParams`): every setting except those of the interface.

        Args:
            state: Current settings; a missing one takes its default.

        Returns:
            The values by key.
        """
        return {item["k"]: state.get(item["k"], item.get("def")) for item in self.items() if not item.get("ui")}

    def groups_for(self, mode):
        """Groups shown for a mode, in the order of the page (`groupOK`).

        Args:
            mode: Output mode; an unknown one is taken as "stencil".

        Returns:
            The list of groups.
        """
        mode = mode if any(m["id"] == mode for m in self.modes) else "stencil"
        return [g for g in self.groups
                if g["g"] not in self.mode_not.get(mode, [])
                and (g["g"] in self.mode_common or g["g"] in self.mode_extra.get(mode, []))]

    def row_shown(self, key, mode):
        """Tell whether a setting is shown in a mode (settings specific to some modes, `MODE_ROWS`).

        Args:
            key: Key of the setting.
            mode: Output mode.

        Returns:
            True if shown.
        """
        return key not in self.mode_rows or mode in self.mode_rows[key]

    def is_modified(self, key, value):
        """Tell whether a setting differs from its starting value (`isMod` of the page).

        Args:
            key: Key of the setting.
            value: Current value.

        Returns:
            True if modified.
        """
        default = self.item(key).get("def")
        if isinstance(default, (int, float)) and not isinstance(default, bool):
            try:
                return abs(float(value) - default) > 1e-9
            except (TypeError, ValueError):
                return True
        return value != default

    def clean(self, key, value):
        """Make a value valid for a setting, as its field shows it.

        A number is brought back within its bounds and rounded like its field (percentages included), an unknown
        choice or colour takes the starting value, a text is cut to its maximum length. The type is checked by the
        caller.

        Args:
            key: Key of the setting.
            value: Value of the right type.

        Returns:
            The valid value.
        """
        item = self.item(key)
        kind = item["t"]
        if kind in ("range", "number"):
            factor = 100 if item.get("fmt") == "pct" else 1
            step = float(item.get("step", 1) or 1) * factor
            places = decimals(step) if kind == "range" else max(decimals(step), 1)
            value = min(float(item.get("max", 1e9)), max(float(item.get("min", -1e9)), float(value)))
            value = round(round(value * factor, places) / factor, 6)
            return int(value) if isinstance(item.get("def"), int) and value == int(value) else value
        if kind == "select":
            return value if value in [opt[0] for opt in item.get("opts", [])] else item.get("def")
        if kind == "color":
            return value if COLOR_RE.fullmatch(str(value)) else item.get("def")
        if kind == "text" and item.get("maxlen"):
            return value[:int(item["maxlen"])]
        return value

    def presets_for(self, mode):
        """Styles offered in "Start from a style" for a mode (`PRESET_MODE`), in the order of the list.

        Args:
            mode: Output mode.

        Returns:
            The names of the presets.
        """
        return [value for value, _label in self.item("preset")["opts"]
                if value and self.preset_mode.get(value) == mode]

    def row_states(self, state):
        """Settings that do not apply with the other settings, as in the page (`refreshDisabled`).

        The groups and rows specific to a mode are apart (`groups_for`, `row_shown`).

        Args:
            state: Current settings.

        Returns:
            The pair (greyed, hidden): two sets of keys.
        """
        s, o = state, state.get("output")
        disabled, hidden = set(), set()

        def dis(key, on):
            if on:
                disabled.add(key)

        def hid(key, on):
            if on:
                hidden.add(key)
        dis("threshold", s.get("auto_threshold"))
        dis("aspect", s.get("shape") == "circle")
        picks = [t.strip() for t in str(s.get("ml_picks") or "").split(",")
                 if re.fullmatch(r"#[0-9a-fA-F]{6}", t.strip())]
        dis("ml_color_auto", o == "layers" and s.get("ml_sep") == "color" and len(picks) >= 2)
        for key in ("custom_w", "custom_h"):
            dis(key, s.get("shape") == "circle" or s.get("aspect") != "custom")
        dis("margin", not s.get("isolate"))
        for key in ("rot", "zoom", "img_mm"):
            dis(key, is_full(s))
        for key in ("hang_style", "hang_hole_mm", "hang_tab_mm"):
            dis(key, s.get("hang") == "none")
        no_text = not s.get("text_top") and not s.get("text_bottom")
        text_shape = s.get("shape") in ("circle", "oval", "rect", "rrect")
        for key in ("text_top", "text_bottom"):
            dis(key, not text_shape)
        for key in ("text_size_mm", "text_spacing", "text_bridge_mm"):
            dis(key, no_text or not text_shape)
        dis("lightcolor", not s.get("backlight"))
        dis("outline_mm", not s.get("isolate"))
        is_stencil = o == "stencil" or not any(m["id"] == o for m in self.modes)
        for i in self.items():
            k = i["k"]
            if i.get("local"):
                hid(k, not is_stencil or s.get("mode") != "local")
            if i.get("st") and not i.get("local"):
                hid(k, not is_stencil and not (o == "lowpoly" and i.get("sl")))
            if i.get("ml"):
                hid(k, o != "layers" or (i.get("mlcol") and s.get("ml_sep") != "color") or i.get("mlorder")
                    or (i.get("mlpin") and not s.get("ml_pins")) or (i.get("mlbg") and s.get("ml_bg") != "own")
                    or (i.get("mleng") and not s.get("ml_engrave")))
            if i.get("qr"):
                hid(k, o != "qr" or (i.get("qrk") and i["qrk"] != s.get("qr_kind"))
                    or (i.get("qrcut") and s.get("qr_mode") != "cut"))
            if i.get("lp"):
                hid(k, o != "lowpoly" or (i.get("lpsolid") and s.get("lp_style") != "solid"))
            if i.get("ni"):
                hid(k, o == "engrave")
            if i.get("ht"):
                hid(k, o not in ("halftone", "lines"))
            if i.get("dt"):
                hid(k, o != "halftone")
            if i.get("ln"):
                hid(k, o != "lines")
            if i.get("eg"):
                hid(k, o != "engrave")
            if i.get("bs"):
                hid(k, s.get("box_style") == "fingers")
            if i.get("bf"):
                hid(k, s.get("box_style") != "fingers")
            if i.get("sf"):
                hid(k, s.get("box_support") not in ("foot", "both"))
            if i.get("sk"):
                hid(k, s.get("box_support") not in ("wall", "both"))
        return disabled, hidden


@lru_cache(maxsize=1)
def load():
    """Settings read from `settings_spec.py`.

    Returns:
        The `Spec`, always the same object.
    """
    d = settings_spec
    return Spec(groups=d.SPEC, modes=d.MODES, mode_common=d.MODE_COMMON, mode_extra=d.MODE_EXTRA,
                mode_not=d.MODE_NOT, mode_rows=d.MODE_ROWS, tips=d.TIPS, presets=d.PRESETS,
                preset_mode=d.PRESET_MODE, advanced=d.ADV, preset_skip=d.PRESET_SKIP, no_reset=d.NO_RESET,
                box_messages=d.BOXMSG, default_open=d.DEF_OPEN)
