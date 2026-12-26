"""User macros: a few lines of G-Code sent in one click from the job actions panel. Reading and writing of the YAML
file, checking of the macros, without Qt.

File (macros.yaml, in the application data folder):

    macros:
      - name: Shift +20 X +10 Y
        tooltip: Moves the head, laser off
        gcode: |
          G91
          G0 X20 Y10
          G90
      - name: Pointer 1 %
        confirm: true
        machines: [Atomstack A5]
        gcode: |
          M3 S10

`machines`: machine profiles where the macro shows up (all if absent). A macro that turns the laser on
(fires_laser) is always confirmed before sending, whether `confirm` is checked or not.
"""
import re
from dataclasses import dataclass, field

import yaml

from laser_common.grbl.streaming import gcode_lines

FILE_NAME = "macros.yaml"
FILE_HEADER = "# Macros de Laser Studio Pro : voir l'aide, https://jgood3d.github.io/laser-studio-pro/aide/macros/\n"

_WORD_RE = re.compile(r"([A-Z])\s*([-+]?\d*\.?\d+)")


class MacroError(ValueError):
    """Invalid file or macro. `code`: `macros.err.<code>` translation key, `info`: its fields."""

    def __init__(self, code, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class Macro:
    """User G-Code button. `confirm`: ask before sending; `machines`: profiles where it shows up (empty: all)."""
    name: str
    gcode: tuple = ()
    tooltip: str = ""
    confirm: bool = False
    machines: tuple = field(default_factory=tuple)

    @property
    def fires_laser(self):
        """True if the macro can turn the laser on (see the fires_laser function)."""
        return fires_laser(self.gcode)

    def shown_for(self, profile_name):
        """True if the macro shows up for the machine profile `profile_name` (always when there is no machine list).

        Args:
            profile_name: name of the machine profile.

        Returns:
            True if the macro is shown for it.
        """
        return not self.machines or profile_name in self.machines


def _strip_comments(line):
    return re.sub(r"\([^)]*\)", "", line.split(";", 1)[0]).upper()


def fires_laser(lines):
    """True if these lines can turn the laser on: M3 or M4 active with a power S > 0 (the power may come from a
    previous line, the command is modal). M5 turns off.

    Args:
        lines: G-Code lines, in order.

    Returns:
        True if the laser can fire.
    """
    on, power = False, 0.0
    for line in lines:
        for letter, value in _WORD_RE.findall(_strip_comments(line)):
            number = float(value)
            if letter == "S":
                power = number
            elif letter == "M" and number in (3.0, 4.0):
                on = True
            elif letter == "M" and number == 5.0:
                on = False
        if on and power > 0:
            return True
    return False


def _text(entry, key, index, required=False):
    value = entry.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise MacroError("bad_field", index=index, field=key)
    value = str(value).strip()
    if required and not value:
        raise MacroError("missing_field", index=index, field=key)
    return value


def macro_from_dict(entry, index=1):
    """Macro described by a dictionary of the file (`index`: its rank, for messages).

    Args:
        entry: one item of the YAML file.
        index: rank of the item, from 1, for the error messages.

    Returns:
        The `Macro`.

    Raises:
        MacroError: the entry is invalid.
    """
    if not isinstance(entry, dict):
        raise MacroError("not_a_macro", index=index)
    name = _text(entry, "name", index, required=True)
    raw = entry.get("gcode")
    if isinstance(raw, list) and all(isinstance(line, (str, int, float)) for line in raw):
        raw = "\n".join(str(line) for line in raw)
    if not isinstance(raw, str):
        raise MacroError("missing_field", index=index, field="gcode")
    # Commentaires de fin de ligne « ; … » retirés : GRBL n'en a pas besoin.
    lines = tuple(line.split(";", 1)[0].strip() for line in gcode_lines(raw))
    if not lines:
        raise MacroError("empty_gcode", index=index, name=name)
    machines = entry.get("machines") or ()
    if isinstance(machines, str):
        machines = (machines,)
    if not isinstance(machines, (list, tuple)) or not all(isinstance(m, str) for m in machines):
        raise MacroError("bad_field", index=index, field="machines")
    return Macro(name=name, gcode=lines, tooltip=_text(entry, "tooltip", index),
                 confirm=bool(entry.get("confirm", False)), machines=tuple(m.strip() for m in machines if m.strip()))


def load_macros(text):
    """Macros of the YAML text `text` (empty: none). Raise MacroError if the file or a macro is invalid.

    Args:
        text: content of the YAML file.

    Returns:
        The list of `Macro`.

    Raises:
        MacroError: the YAML or one macro is invalid.
    """
    try:
        data = yaml.safe_load(text) if text.strip() else None
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        raise MacroError("yaml", line=(mark.line + 1) if mark else 0) from error
    if data is None:
        return []
    entries = data.get("macros") if isinstance(data, dict) else data
    if entries is None:
        return []
    if not isinstance(entries, list):
        raise MacroError("not_a_list")
    return [macro_from_dict(entry, index) for index, entry in enumerate(entries, 1)]


class _Dumper(yaml.SafeDumper):
    """Multi-line G-Code written as a "|" block, readable and editable by hand."""


def _str_representer(dumper, value):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _str_representer)


def macro_to_dict(macro):
    """Macro in the form written to the YAML file, without the fields left at their default.

    Args:
        macro: the `Macro` to write.

    Returns:
        A dictionary ready for YAML.
    """
    entry = {"name": macro.name}
    if macro.tooltip:
        entry["tooltip"] = macro.tooltip
    if macro.confirm:
        entry["confirm"] = True
    if macro.machines:
        entry["machines"] = list(macro.machines)
    entry["gcode"] = "\n".join(macro.gcode) + "\n"
    return entry


def dump_macros(macros):
    """YAML text of the macros (read back identically by load_macros).

    Args:
        macros: the `Macro` objects, in order.

    Returns:
        The whole file content, header included.
    """
    body = yaml.dump({"macros": [macro_to_dict(m) for m in macros]}, Dumper=_Dumper, allow_unicode=True,
                     sort_keys=False, default_flow_style=False, width=120)
    return FILE_HEADER + body
