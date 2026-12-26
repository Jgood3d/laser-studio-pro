"""Themes of Laser Studio Pro (palette + style sheet): Dark (default), Dark petrol blue, Light and Cortex. The
internal codes (new_dusk, new_dusk_petrol, new_dawn, cortex) remain those saved in the preferences; the old
removed themes are brought back to the closest one by normalize_theme_name.
"""
import re
import shutil
import tempfile
from pathlib import Path

from PyQt6.QtWidgets import (QAbstractSpinBox, QApplication, QLabel, QLineEdit, QProxyStyle, QSizePolicy,
                             QStyle, QStyleFactory)
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPalette

from laser_studio.core.paths import resource_candidates
from laser_studio.core.preferences import ui_preferences


# ---------------------------------------------------------------------------
# Définition des thèmes
# ---------------------------------------------------------------------------

DEFAULT_THEME = "new_dusk"

THEMES = {
    # Sombre (ex-New Dusk, thème par défaut) : gris-bleu doux (type Nord). Style « modern » : à plat,
    # coins arrondis, onglets soulignés, barres de défilement fines, icônes d'une couleur (voir _modern_stylesheet).
    "new_dusk": {
        "label_key": "theme.new_dusk",
        "mono_icons": True,             # icônes d'une seule couleur, comme VS Code (voir monochrome_svg)
        "modern": True,
        "window": "#2b303b",
        "base": "#232831",
        "alt": "#353b4a",
        "button": "#3b4252",
        "button_hover": "#434c5e",
        "border": "#4c566a",
        "text": "#d8dee9",
        "muted": "#9ea7b8",
        "accent": "#88c0d0",
        "accent_hover": "#9fcfdc",
        "on_accent": "#2b303b",
        "tooltip_bg": "#353b4a",
        "tooltip_fg": "#d8dee9",
        "link": "#88c0d0",
        "group_bg": "#2f3542",
        "input_bg": "#323846",
        "toolbar_bg": "#232831",
        "tab_bg": "#353b4a",
        "tab_separator": "#2f3542",
        "sidebar": "#232831",
        "panel_border": "#1e222a",
        "tab_selected": "#2b303b",
        "menu_bg": "#353b4a",
        "menu_sel": "#434c5e",
        "scroll": "#4c566a",
        "disabled": "#6a7385",
        "primary": "#5e81ac",
        "primary_hover": "#6d8fba",
        # Zones de dessin (canevas vectoriel, aperçus) : voir theme_color.
        "canvas": "#232831",
        "canvas_minor": "#2a303b",
        "canvas_grid": "#363d4c",
        "canvas_edge": "#6b7a94",
        "canvas_label": "#8a93a6",
    },
    # New Dusk Blue Petrol : la première version de New Dusk, sur les couleurs du thème Solarized Dark de VS Code
    # (bleu pétrole profond, panneaux plus sombres que la zone de travail, accent bleu, boutons sarcelle).
    "new_dusk_petrol": {
        "label_key": "theme.new_dusk_petrol",
        "mono_icons": True,             # icônes d'une seule couleur, comme VS Code (voir monochrome_svg)
        "modern": True,
        "window": "#002b36",
        "base": "#00212b",
        "alt": "#073642",
        "button": "#0a3d4a",
        "button_hover": "#0f4c5c",
        "border": "#0e4b5b",
        "text": "#cdd8da",
        "muted": "#90aaaf",
        "accent": "#047aa6",
        "accent_hover": "#1b93c0",
        "on_accent": "#ffffff",
        "tooltip_bg": "#073642",
        "tooltip_fg": "#cdd8da",
        "link": "#3b9be0",
        "group_bg": "#04303c",
        "input_bg": "#003847",
        "toolbar_bg": "#00212b",
        "tab_bg": "#004052",
        "tab_separator": "#003948",
        "sidebar": "#00212b",
        "panel_border": "#0e2931",
        "tab_selected": "#002b36",
        "menu_bg": "#073642",
        "menu_sel": "#005a70",
        "scroll": "#0f5466",
        "disabled": "#5a7278",
        "primary": "#15706d",
        "primary_hover": "#1d8a86",
        # Zones de dessin (canevas vectoriel, aperçus) : voir theme_color.
        "canvas": "#00212b",
        "canvas_minor": "#03303c",
        "canvas_grid": "#0a4050",
        "canvas_edge": "#2f7a8a",
        "canvas_label": "#6a949b",
    },
    # Version claire de New Dusk, sur les couleurs du thème Clair (gris doux plutôt que blanc pur).
    "new_dawn": {
        "label_key": "theme.new_dawn",
        "mono_icons": True,
        "modern": True,
        "window": "#f3f3f3",
        "base": "#ffffff",
        "alt": "#f5f5f5",
        "button": "#ffffff",
        "button_hover": "#e5f1fb",
        "border": "#adadad",
        "text": "#1a1a1a",
        "muted": "#666666",
        "accent": "#0078d4",
        "accent_hover": "#4aa3e8",
        "on_accent": "#ffffff",
        "tooltip_bg": "#ffffff",
        "tooltip_fg": "#1a1a1a",
        "link": "#0066cc",
        "group_bg": "#f9f9f9",
        "input_bg": "#ffffff",
        "toolbar_bg": "#ebebeb",
        "tab_bg": "#ebebeb",
        "tab_separator": "#dcdcdc",
        "sidebar": "#ebebeb",
        "panel_border": "#d6d6d6",
        "tab_selected": "#f3f3f3",
        "menu_bg": "#ffffff",
        "menu_sel": "#e5f1fb",
        "scroll": "#c0c0c0",
        "disabled": "#a0a0a0",
        "primary": "#0067b8",
        "primary_hover": "#005a9e",
        "canvas": "#f3f3f3",
        "canvas_minor": "#e6e6e6",
        "canvas_grid": "#d4d4d4",
        "canvas_edge": "#8a8a8a",
        "canvas_label": "#666666",
        "canvas_selection": "#1a1a1a",   # contour de sélection (blanc, invisible sur fond clair)
    },
    # Cortex (ex-Jarvis) — HUD sombre, cyan froid type interface d'assistance
    "cortex": {
        "label_key": "theme.cortex",
        "window": "#0a1218",
        "base": "#060d12",
        "alt": "#12202a",
        "button": "#152836",
        "button_hover": "#1c3548",
        "border": "#1e4a5c",
        "text": "#d4eef5",
        "muted": "#6a9aab",
        "accent": "#00c8e0",
        "accent_hover": "#5de8f5",
        "on_accent": "#061018",
        "tooltip_bg": "#12202a",
        "tooltip_fg": "#d4eef5",
        "link": "#7fd4ff",
        "group_bg": "#0f1a22",
        "input_bg": "#060d12",
        "toolbar_bg": "#0c1620",
        "tab_bg": "#12202a",
        "tab_selected": "#0a1218",
        "menu_bg": "#0f1a22",
        "menu_sel": "#1c3548",
        "scroll": "#1e4a5c",
        "disabled": "#4a6a78",
    },
}


def page_colors(theme_name):
    """Colours of an embedded web page (Stencil Studio) for the theme `theme_name`: {bg, panel, panel2, line, fg,
    mut, acc, acc2, onacc}.

    Args:
        theme_name: theme code or alias.

    Returns:
        Dictionary of "#rrggbb" colours by role: bg, panel, panel2, line, fg, mut, acc, acc2, onacc.
    """
    c = THEMES[normalize_theme_name(theme_name)]
    return {"bg": c["base"], "panel": c["window"], "panel2": c["alt"], "line": c["border"], "fg": c["text"],
            "mut": c["muted"], "acc": c["accent"], "acc2": c["accent_hover"], "onacc": c["on_accent"]}


def theme_color(key, default):
    """Colour `key` of the chosen theme (drawing areas: "canvas", "canvas_grid"…), or `default` for a theme which
    does not define it: these themes keep their original colours.

    Args:
        key: name of a colour of the theme, such as "canvas".
        default: colour used by the themes that do not define it.

    Returns:
        The QColor.
    """
    return QColor(THEMES[current_theme_name()].get(key, default))


def _qcolor(hex_color: str) -> QColor:
    return QColor(hex_color)


def _build_palette(c: dict) -> QPalette:
    pal = QPalette()
    win, base, alt = _qcolor(c["window"]), _qcolor(c["base"]), _qcolor(c["alt"])
    text, btn, accent = _qcolor(c["text"]), _qcolor(c["button"]), _qcolor(c["accent"])
    on_acc, muted = _qcolor(c["on_accent"]), _qcolor(c["muted"])
    tip_bg, tip_fg = _qcolor(c["tooltip_bg"]), _qcolor(c["tooltip_fg"])
    link, disabled = _qcolor(c["link"]), _qcolor(c["disabled"])

    pal.setColor(QPalette.ColorRole.Window, win)
    pal.setColor(QPalette.ColorRole.WindowText, text)
    pal.setColor(QPalette.ColorRole.Base, base)
    pal.setColor(QPalette.ColorRole.AlternateBase, alt)
    pal.setColor(QPalette.ColorRole.ToolTipBase, tip_bg)
    pal.setColor(QPalette.ColorRole.ToolTipText, tip_fg)
    pal.setColor(QPalette.ColorRole.Text, text)
    pal.setColor(QPalette.ColorRole.Button, btn)
    pal.setColor(QPalette.ColorRole.ButtonText, text)
    pal.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
    pal.setColor(QPalette.ColorRole.Link, link)
    pal.setColor(QPalette.ColorRole.Highlight, accent)
    # Texte sur sélection : sombre si accent clair (dusk/warm), blanc sinon
    lum = 0.299 * accent.red() + 0.587 * accent.green() + 0.114 * accent.blue()
    pal.setColor(QPalette.ColorRole.HighlightedText, on_acc if lum > 140 else QColor(255, 255, 255))
    pal.setColor(QPalette.ColorRole.PlaceholderText, muted)
    pal.setColor(QPalette.ColorRole.Light, alt)
    pal.setColor(QPalette.ColorRole.Midlight, btn)
    pal.setColor(QPalette.ColorRole.Mid, _qcolor(c["border"]))
    pal.setColor(QPalette.ColorRole.Dark, _qcolor(c["border"]))
    pal.setColor(QPalette.ColorRole.Shadow, QColor(0, 0, 0))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        pal.setColor(QPalette.ColorGroup.Disabled, role, disabled)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Base, alt)
    return pal


# Icônes Breeze à plusieurs teintes, illisibles d'une seule couleur : remplacées par ces dessins au trait (22 px).
_MONO_STROKE = 'fill="none" stroke="#232629" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"'
_MONO_DRAWINGS = {
    "color-management": '<circle cx="8" cy="8.5" r="5"/><circle cx="14" cy="8.5" r="5"/>'
                        '<circle cx="11" cy="13.5" r="5"/>',
    "preferences-system": '<path d="M3 6h3M10 6h9M3 11h9M16 11h3M3 16h1M8 16h11"/><circle cx="8" cy="6" r="2"/>'
                          '<circle cx="14" cy="11" r="2"/><circle cx="6" cy="16" r="2"/>',
    "utilities-terminal": '<rect x="2.75" y="3.75" width="16.5" height="14.5" rx="2"/>'
                          '<path d="M6 9l3 2.5L6 14M11 14h5"/>',
    "applications-graphics": '<rect x="2.75" y="2.75" width="16.5" height="16.5" rx="2"/>'
                             '<circle cx="8" cy="8.5" r="2.5"/>'
                             '<path d="M10.5 16l3.5-6 3.5 6z"/>',
    "preferences-desktop-locale": '<circle cx="11" cy="11" r="8"/><ellipse cx="11" cy="11" rx="3.5" ry="8"/>'
                                  '<path d="M3 11h16M4.5 7h13M4.5 15h13"/>',
    "preferences-desktop-theme": '<circle cx="11" cy="11" r="8"/><path d="M11 3a8 8 0 0 1 0 16z" fill="#232629"/>',
    # Absentes du pack embarqué (icône du système sinon) :
    "camera-photo": '<path d="M2.75 7.5a1.5 1.5 0 0 1 1.5-1.5h2.5l1.5-2h5.5l1.5 2h2.5a1.5 1.5 0 0 1 1.5 1.5v9'
                    'a1.5 1.5 0 0 1-1.5 1.5h-13.5a1.5 1.5 0 0 1-1.5-1.5z"/><circle cx="11" cy="11.5" r="3.5"/>',
    "document-properties": '<path d="M5 2.75h8l4 4v12.5h-12z"/><path d="M13 2.75v4h4M8 11h6M8 14h6M8 17h4"/>',
}
_HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")


def has_mono_drawing(name):
    """Does the icon `name` have its own line drawing for themes with single colour icons?

    Args:
        name: icon name.

    Returns:
        True if a line drawing replaces the icon in single colour themes.
    """
    return name in _MONO_DRAWINGS


def mono_icons_active():
    """Does the chosen theme want single colour icons?

    Returns:
        True if the chosen theme uses single colour icons.
    """
    return bool(THEMES[current_theme_name()].get("mono_icons"))


def monochrome_svg(name, svg, color):
    """Breeze icon `name` (SVG text `svg`) entirely in the colour `color`: each colour of the drawing takes it,
    except for icons with several shades, redrawn as lines (_MONO_DRAWINGS).

    Args:
        name: icon name.
        svg: SVG text of the Breeze icon.
        color: "#rrggbb" colour to apply.

    Returns:
        The recoloured SVG text.
    """
    drawing = _MONO_DRAWINGS.get(name)
    if drawing:
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22">'
               f'<g {_MONO_STROKE}>{drawing}</g></svg>')
    return _HEX_COLOR.sub(color, svg)


def _mono_icon_theme(color):
    """Copy of the bundled Breeze pack, of a single colour `color`, written once into the temporary folder; return
    the folder containing it (to add to the icon theme paths) and its name, or None.

    Args:
        color: "#rrggbb" colour of the icons.

    Returns:
        (folder to add to the icon search paths, theme name), or None if it cannot be built.
    """
    source = next((Path(b) / "breeze" for b in resource_candidates("icons")
                   if (Path(b) / "breeze" / "index.theme").is_file()), None)
    if source is None:
        return None
    name = f"mono-{color.lstrip('#')}"
    root = Path(tempfile.gettempdir()) / "laser-studio-theme" / "icons"
    target = root / name
    try:
        if not (target / "index.theme").is_file():
            for svg in source.rglob("*.svg"):
                out = target / svg.relative_to(source)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(monochrome_svg(svg.stem, svg.read_text(encoding="utf-8"), color), encoding="utf-8")
            index = (source / "index.theme").read_text(encoding="utf-8")
            (target / "index.theme").write_text(re.sub(r"(?m)^Name=.*$", f"Name={name}", index), encoding="utf-8")
    except OSError:
        shutil.rmtree(target, ignore_errors=True)    # copie incomplète : on garde les icônes Breeze
        return None
    return str(root), name


def _switch(on, track, knob):
    """Path of an SVG switch (30 × 16 px): track `track`, knob `knob` on the right if `on`. Written once into the
    temporary folder, like the chevrons (_chevron).

    Args:
        on: True for the knob on the right.
        track: "#rrggbb" colour of the track.
        knob: "#rrggbb" colour of the knob.

    Returns:
        The path of the SVG file, "" if it cannot be written.
    """
    x = 22 if on else 8
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="16" viewBox="0 0 30 16">'
           f'<rect x="0.5" y="0.5" width="29" height="15" rx="7.5" fill="{track}"/>'
           f'<circle cx="{x}" cy="8" r="5.5" fill="{knob}"/></svg>')
    return _temp_svg(f"switch-{int(on)}-{track.lstrip('#')}-{knob.lstrip('#')}", svg)


def _temp_svg(name, svg):
    """File `name`.svg of the temporary folder (written if missing), for url() of a style sheet; "" if writing fails
    (the element then shows without image rather than an error at startup).

    Args:
        name: file name without extension.
        svg: SVG text.

    Returns:
        The path with "/" separators, "" if writing fails.
    """
    folder = Path(tempfile.gettempdir()) / "laser-studio-theme"
    path = folder / f"{name}.svg"
    try:
        if not path.exists():
            folder.mkdir(exist_ok=True)
            path.write_text(svg, encoding="utf-8")
    except OSError:
        return ""
    return path.as_posix()


def _cross(color):
    """Path of a small SVG cross (closing of a tab) of colour `color` (_temp_svg)."""
    return _temp_svg(f"cross-{color.lstrip('#')}",
                     f'<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12">'
                     f'<path d="M3 3l6 6M9 3l-6 6" stroke="{color}" stroke-width="1.4" stroke-linecap="round"/></svg>')


def _chevron(direction, color):
    """Path of an SVG chevron ("up" or "down" arrow of numeric fields) of colour `color`. A Qt style sheet cannot
    colour an image: one small file per colour (_temp_svg).

    Args:
        direction: "up" or "down".
        color: "#rrggbb" colour.

    Returns:
        The path of the SVG file, "" if it cannot be written.
    """
    points = "1,6 5,2 9,6" if direction == "up" else "1,2 5,6 9,2"
    return _temp_svg(f"chevron-{direction}-{color.lstrip('#')}",
                     f'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="8" viewBox="0 0 10 8">'
                     f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="1.6" '
                     f'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def _more_arrow(direction, color):
    """Path of an SVG double arrow "»" (`direction`: "right" or "down") of colour `color`: the button of the
    toolbars which holds the actions without room (qt_toolbar_ext_button), drawn in the text colour.

    Args:
        direction: "right" or "down".
        color: "#rrggbb" colour.

    Returns:
        The path of the SVG file, "" if it cannot be written.
    """
    points = ("2,3 6,8 2,13", "8,3 12,8 8,13") if direction == "right" else ("3,2 8,6 13,2", "3,8 8,12 13,8")
    lines = "".join(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="1.6" '
                    f'stroke-linecap="round" stroke-linejoin="round"/>' for p in points)
    return _temp_svg(f"more-{direction}-{color.lstrip('#')}",
                     f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
                     f"{lines}</svg>")


def contrast_ratio(color_a, color_b):
    """WCAG contrast ratio between two "#rrggbb" colours (1 to 21; 4.5 for text, 3 for an outline).

    Args:
        color_a: "#rrggbb" colour.
        color_b: "#rrggbb" colour.

    Returns:
        The ratio from 1 to 21, whatever the order.
    """
    def luminance(hex_color):
        channels = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
        r, g, b = (ch / 12.92 if ch <= 0.03928 else ((ch + 0.055) / 1.055) ** 2.4 for ch in channels)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    high, low = sorted((luminance(color_a), luminance(color_b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def focus_color(c):
    """Colour of the focus outline: the light accent if it shows on the background (contrast 3), otherwise the text.

    Args:
        c: colour dictionary of a theme of THEMES.

    Returns:
        The "#rrggbb" colour.
    """
    return c["accent_hover"] if contrast_ratio(c["accent_hover"], c["window"]) >= 3 else c["text"]


def _build_stylesheet(c: dict) -> str:
    """Common style sheet parameterized by the colours of the theme."""
    return f"""
    * {{
        color: {c["text"]};
    }}
    QMainWindow, QDialog, QWidget {{
        background-color: {c["window"]};
        color: {c["text"]};
    }}
    QMenuBar {{
        background-color: {c["toolbar_bg"]};
        color: {c["text"]};
        border-bottom: 1px solid {c["border"]};
        spacing: 2px;
    }}
    QMenuBar::item {{
        background: transparent;
        color: {c["text"]};
        padding: 4px 10px;
    }}
    QMenuBar::item:selected, QMenuBar::item:pressed {{
        background-color: {c["menu_sel"]};
        color: {c["text"]};
    }}
    QMenu {{
        background-color: {c["menu_bg"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        padding: 4px;
    }}
    QMenu::item {{
        color: {c["text"]};
        padding: 6px 28px 6px 12px;
        background-color: transparent;
    }}
    QMenu::item:selected {{
        background-color: {c["menu_sel"]};
        color: {c["text"]};
    }}
    QMenu::separator {{
        height: 1px;
        background: {c["border"]};
        margin: 4px 8px;
    }}
    QToolBar {{
        background-color: {c["toolbar_bg"]};
        color: {c["text"]};
        border: none;
        border-bottom: 1px solid {c["border"]};
        spacing: 4px;
        padding: 2px;
    }}
    QToolBar QToolButton {{
        background-color: transparent;
        color: {c["text"]};
        border: 1px solid transparent;
        border-radius: 4px;
        padding: 4px;
    }}
    QToolBar QToolButton:hover {{
        background-color: {c["button_hover"]};
        border: 1px solid {c["border"]};
    }}
    QToolBar QToolButton:pressed, QToolBar QToolButton:checked {{
        background-color: {c["accent"]};
        border: 1px solid {c["accent_hover"]};
        color: {c["on_accent"]};
    }}
    QStatusBar {{
        background-color: {c["window"]};
        color: {c["text"]};
        border-top: 1px solid {c["border"]};
    }}
    QTabWidget::pane {{
        background-color: {c["base"]};
        border: 1px solid {c["border"]};
        top: -1px;
    }}
    QTabBar::tab {{
        background-color: {c["tab_bg"]};
        color: {c["text"]};
        padding: 7px 16px;
        border: 1px solid {c["border"]};
        border-bottom: none;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        margin-right: 2px;
    }}
    QTabBar::tab:selected {{
        background-color: {c["tab_selected"]};
        color: {c["text"]};
        font-weight: 600;
    }}
    QTabBar::tab:hover:!selected {{
        background-color: {c["button_hover"]};
    }}
    QGroupBox {{
        background-color: {c["group_bg"]};
        border: 1px solid {c["border"]};
        border-radius: 6px;
        margin-top: 10px;
        padding-top: 14px;
        font-weight: 600;
        color: {c["text"]};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 12px;
        padding: 0 4px;
        color: {c["text"]};
        background-color: {c["group_bg"]};
    }}
    QLabel {{
        background-color: transparent;
        color: {c["text"]};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox,
    QComboBox, QListView, QTreeView, QTableView, QAbstractItemView {{
        background-color: {c["input_bg"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 3px;
        padding: 3px 6px;
        selection-background-color: {c["accent"]};
        selection-color: {c["on_accent"]};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
    QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
        border: 1px solid {c["accent"]};
    }}
    QComboBox QAbstractItemView {{
        background-color: {c["menu_bg"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        selection-background-color: {c["menu_sel"]};
        selection-color: {c["text"]};
    }}
    QTableView, QTreeView {{
        /* Pas de marge intérieure : elle décalerait les cellules par rapport
           à la ligne d'en-tête. */
        padding: 0px;
    }}
    QHeaderView {{
        /* L'en-tête est aussi un QAbstractItemView : sans ceci, il reçoit la
           marge et la bordure des champs de saisie et se décale par rapport
           aux colonnes. */
        padding: 0px;
        border: none;
    }}
    QHeaderView::section {{
        background-color: {c["alt"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        padding: 4px 8px;
    }}
    QPushButton {{
        background-color: {c["button"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 4px;
        padding: 4px 8px;
        min-width: 1.2em;
    }}
    QPushButton:hover {{
        background-color: {c["button_hover"]};
        border: 1px solid {c["accent"]};
        color: {c["text"]};
    }}
    QPushButton:pressed {{
        background-color: {c["accent"]};
        color: {c["on_accent"]};
    }}
    QPushButton:disabled {{
        background-color: {c["alt"]};
        color: {c["disabled"]};
        border: 1px solid {c["border"]};
    }}
    QPushButton:checked {{
        background-color: {c["accent"]};
        border: 1px solid {c["accent_hover"]};
        color: {c["on_accent"]};
    }}
    QPushButton[role="primary"] {{
        background-color: {c.get("primary", c["accent"])};
        border: 1px solid {c.get("primary", c["accent"])};
        color: #ffffff;
        font-weight: bold;
    }}
    QPushButton[role="primary"]:hover {{
        background-color: {c.get("primary_hover", c["accent_hover"])};
    }}
    QPushButton[role="primary"]:disabled {{
        background-color: {c["alt"]};
        border: 1px solid {c["border"]};
        color: {c["disabled"]};
    }}
    /* Arrêt d'urgence (barre d'outils) : rouge dans tous les thèmes, reconnaissable d'un coup d'œil. */
    QPushButton[role="danger"] {{
        background-color: #d32f2f;
        border: 1px solid #b71c1c;
        color: #ffffff;
        font-weight: bold;
        padding: 4px 14px;
    }}
    QPushButton[role="danger"]:hover {{
        background-color: #b71c1c;
    }}
    QCheckBox, QRadioButton {{
        color: {c["text"]};
        background-color: transparent;
        spacing: 6px;
    }}
    /* Cases à cocher toujours visibles (sinon invisibles sur fond sombre : Ponts, Kerf, Actif…) :
       cadre contrasté ; cochée = remplie de la couleur d'accent. */
    QCheckBox::indicator {{
        width: 14px;
        height: 14px;
        border: 1px solid {c["muted"]};
        border-radius: 3px;
        background-color: {c["input_bg"]};
    }}
    QCheckBox::indicator:hover {{
        border: 1px solid {c["accent_hover"]};
    }}
    QCheckBox::indicator:checked {{
        background-color: {c["accent_hover"]};
        border: 1px solid {c["accent_hover"]};
    }}
    QCheckBox::indicator:disabled {{
        border: 1px solid {c["border"]};
        background-color: {c["alt"]};
    }}
    QCheckBox::indicator:checked:disabled {{
        background-color: {c["disabled"]};
        border: 1px solid {c["disabled"]};
    }}
    QAbstractSpinBox {{
        background-color: {c["input_bg"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 3px;
        padding: 2px 18px 2px 4px;
        min-height: 18px;
    }}
    QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
        background-color: {c["button"]};
        border-left: 1px solid {c["border"]};
        width: 16px;
        subcontrol-origin: border;
    }}
    QAbstractSpinBox::up-button {{
        subcontrol-position: top right;
        border-top-right-radius: 2px;
    }}
    QAbstractSpinBox::down-button {{
        subcontrol-position: bottom right;
        border-bottom-right-radius: 2px;
    }}
    QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{
        background-color: {c["button_hover"]};
    }}
    QAbstractSpinBox::up-button:pressed, QAbstractSpinBox::down-button:pressed {{
        background-color: {c["accent"]};
    }}
    /* Flèches : chevrons dessinés (les triangles en bordures s'affichaient en carrés blancs) */
    QAbstractSpinBox::up-arrow {{
        image: url({_chevron("up", c["text"])});
        width: 10px;
        height: 8px;
    }}
    QAbstractSpinBox::down-arrow {{
        image: url({_chevron("down", c["text"])});
        width: 10px;
        height: 8px;
    }}
    QAbstractSpinBox::up-arrow:disabled {{
        image: url({_chevron("up", c["disabled"])});
    }}
    QAbstractSpinBox::down-arrow:disabled {{
        image: url({_chevron("down", c["disabled"])});
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {c["border"]};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {c["accent"]};
        width: 14px;
        height: 14px;
        margin: -5px 0;
        border-radius: 7px;
    }}
    QProgressBar {{
        background-color: {c["alt"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 3px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        background-color: {c["accent"]};
        border-radius: 2px;
    }}
    QScrollBar:vertical {{
        background: {c["window"]};
        width: 12px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {c["scroll"]};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {c["border"]};
    }}
    QScrollBar:horizontal {{
        background: {c["window"]};
        height: 12px;
        margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background: {c["scroll"]};
        border-radius: 4px;
        min-width: 24px;
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{
        width: 0;
        height: 0;
    }}
    QSplitter::handle {{
        background-color: {c["border"]};
    }}
    QToolTip {{
        background-color: {c["tooltip_bg"]};
        color: {c["tooltip_fg"]};
        border: 1px solid {c["border"]};
        padding: 4px;
    }}
    QDockWidget {{
        color: {c["text"]};
    }}
    QDockWidget::title {{
        background-color: {c["alt"]};
        color: {c["text"]};
        padding: 4px;
    }}
    /* Navigation au clavier : le widget qui a le focus reste visible dans tous les thèmes (contour de
       contraste suffisant, voir focus_color), y compris les onglets, cases, boutons radio et curseurs. */
    QCheckBox, QRadioButton, QSlider {{
        border: 1px solid transparent;
        border-radius: 4px;
    }}
    QPushButton:focus, QToolButton:focus, QCheckBox:focus, QRadioButton:focus, QSlider:focus {{
        border: 1px solid {focus_color(c)};
    }}
    QTabBar::tab:focus {{
        text-decoration: underline;
    }}
"""


def _modern_stylesheet(c: dict) -> str:
    """Complement of the "modern" themes (New Dusk), applied after the common sheet: flat (few borders, separations
    by backgrounds), rounded corners, tabs underlined with the accent as in VS Code, airier fields and buttons,
    thin scroll bars, rounded menus and bubbles.

    Args:
        c: colour dictionary of a theme of THEMES.

    Returns:
        The Qt style sheet text.
    """
    return f"""
    QMenuBar {{
        border-bottom: none;
        padding: 2px 4px;
    }}
    QMenuBar::item {{
        padding: 5px 10px;
        border-radius: 5px;
    }}
    QMenu {{
        border: 1px solid {c["border"]};
        border-radius: 8px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 6px 28px 6px 12px;
        border-radius: 5px;
    }}
    QToolBar {{
        border-bottom: none;
        padding: 4px;
        spacing: 6px;
    }}
    QToolBar QToolButton {{
        border: none;
        border-radius: 6px;
        padding: 5px;
    }}
    QToolBar QToolButton:hover {{
        border: none;
    }}
    QStatusBar {{
        background-color: {c["toolbar_bg"]};
        border-top: none;
        color: {c["muted"]};
    }}
    /* Onglets à la manière de VS Code : bande d'onglets, séparateurs fins, onglet actif de la couleur de la
       zone de travail, coins du haut arrondis ; pas de flèches de défilement (molette pour défiler). */
    QTabWidget::pane {{
        border: none;
        background-color: {c["tab_selected"]};
    }}
    QTabWidget::tab-bar {{
        left: 0px;
    }}
    QTabBar {{
        background-color: {c["tab_bg"]};
        qproperty-drawBase: 0;
        qproperty-usesScrollButtons: 0;
    }}
    QTabBar::tab {{
        background-color: {c["tab_bg"]};
        color: {c["muted"]};
        padding: 8px 12px;
        border: none;
        border-right: 1px solid {c.get("tab_separator", c["border"])};
        border-radius: 0px;
        margin: 0px;
    }}
    QTabBar::tab:selected {{
        background-color: {c["tab_selected"]};
        color: {c["text"]};
        border-right: 1px solid transparent;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
    }}
    QTabBar::tab:hover:!selected {{
        color: {c["text"]};
    }}
    QTabBar::scroller {{
        width: 0px;
    }}
    QTabBar::close-button {{
        image: url({_cross(c["muted"])});
        subcontrol-position: right;
        margin-left: 2px;
        margin-right: 6px;
        border-radius: 4px;
    }}
    QTabBar::close-button:hover {{
        image: url({_cross(c["text"])});
        background-color: {c["button_hover"]};
    }}
    /* Panneaux latéraux (propriétés, listes de catégories) : plus sombres que la zone de travail, à plat. */
    QWidget[role="sidebar"] {{
        background-color: {c.get("sidebar", c["base"])};
    }}
    /* Panneau du bas (graveur) : cadres à plat et serrés, comme le terminal de VS Code. */
    QWidget[role="bottom_panel"] QGroupBox {{
        border: none;
        border-right: 1px solid {c.get("panel_border", c["border"])};
        border-radius: 0px;
        margin-top: 10px;
        padding: 12px 6px 4px 6px;
    }}
    QWidget[role="bottom_panel"] QGroupBox::title {{
        left: 6px;
    }}
    QListWidget[role="sidebar"] {{
        border: none;
        border-right: 1px solid {c.get("panel_border", c["border"])};
        border-radius: 0px;
    }}
    QGroupBox {{
        border: 1px solid {c["border"]};
        border-radius: 8px;
        margin-top: 14px;
        padding: 16px 8px 8px 8px;
    }}
    QGroupBox::title {{
        left: 10px;
        padding: 0 6px;
        color: {c["muted"]};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QAbstractSpinBox {{
        border: 1px solid {c["border"]};
        border-radius: 6px;
        padding: 4px 8px;
        min-height: 20px;
    }}
    QAbstractSpinBox {{
        padding-right: 20px;
    }}
    QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
        background-color: transparent;
        border: none;
        width: 18px;
    }}
    QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{
        background-color: {c["button_hover"]};
    }}
    QAbstractSpinBox::up-button {{
        border-top-right-radius: 5px;
    }}
    QAbstractSpinBox::down-button {{
        border-bottom-right-radius: 5px;
    }}
    QLineEdit:hover, QComboBox:hover, QAbstractSpinBox:hover {{
        border: 1px solid {c["scroll"]};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QAbstractSpinBox:focus {{
        border: 1px solid {c["accent_hover"]};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}
    /* Styler la zone de la flèche efface celle de Qt : on remet le même chevron que les champs numériques. */
    QComboBox::down-arrow {{
        image: url({_chevron("down", c["text"])});
        width: 10px;
        height: 8px;
    }}
    QComboBox::down-arrow:disabled {{
        image: url({_chevron("down", c["disabled"])});
    }}
    QComboBox QAbstractItemView {{
        border-radius: 6px;
        padding: 4px;
    }}
    QListView, QTreeView, QTableView {{
        border: 1px solid {c["border"]};
        border-radius: 6px;
        background-color: {c["base"]};
        alternate-background-color: {c["group_bg"]};
    }}
    QAbstractItemView::item:hover {{
        background-color: {c["alt"]};
    }}
    QAbstractItemView::item:selected {{
        background-color: {c["menu_sel"]};
        color: {c["text"]};
    }}
    QHeaderView::section {{
        background-color: {c["base"]};
        color: {c["muted"]};
        border: none;
        border-bottom: 1px solid {c["border"]};
        padding: 6px 8px;
        font-weight: 600;
    }}
    QPushButton {{
        background-color: {c["button"]};
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 6px 14px;
    }}
    QPushButton:hover {{
        background-color: {c["button_hover"]};
        border: 1px solid transparent;
    }}
    QPushButton:default, QPushButton[role="primary"] {{
        background-color: {c["primary"]};
        color: #ffffff;
    }}
    QPushButton:default:hover, QPushButton[role="primary"]:hover {{
        background-color: {c["primary_hover"]};
    }}
    QPushButton:pressed, QPushButton:checked {{
        background-color: {c["accent"]};
        border: 1px solid transparent;
        color: {c["on_accent"]};
    }}
    QPushButton:focus {{
        border: 1px solid {focus_color(c)};
    }}
    QPushButton:disabled {{
        background-color: {c["alt"]};
        border: 1px solid transparent;
    }}
    /* Cases à cocher en interrupteurs (marche / arrêt), dessinés en SVG : voir _switch */
    QCheckBox::indicator {{
        width: 30px;
        height: 16px;
        border: none;
        background: transparent;
        image: url({_switch(False, c["scroll"], c["text"])});
    }}
    QCheckBox::indicator:hover {{
        border: none;
        image: url({_switch(False, c["muted"], c["text"])});
    }}
    QCheckBox::indicator:checked {{
        border: none;
        background: transparent;
        image: url({_switch(True, c["accent"], "#ffffff")});
    }}
    QCheckBox::indicator:checked:hover {{
        image: url({_switch(True, c["accent_hover"], "#ffffff")});
    }}
    QCheckBox::indicator:disabled {{
        border: none;
        background: transparent;
        image: url({_switch(False, c["alt"], c["disabled"])});
    }}
    QCheckBox::indicator:checked:disabled {{
        border: none;
        background: transparent;
        image: url({_switch(True, c["disabled"], c["alt"])});
    }}
    QRadioButton::indicator {{
        width: 14px;
        height: 14px;
        border: 1px solid {c["muted"]};
        border-radius: 8px;
        background-color: {c["input_bg"]};
    }}
    QRadioButton::indicator:checked {{
        border: 4px solid {c["accent_hover"]};
        background-color: {c["text"]};
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {c["alt"]};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {c["accent"]};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {c["text"]};
        border: 3px solid {c["accent_hover"]};
        width: 10px;
        height: 10px;
        margin: -6px 0;
        border-radius: 8px;
    }}
    /* Barre d'avancement : fine, mais assez haute pour son texte (« Gravure : 42 % »). */
    QProgressBar {{
        border: none;
        border-radius: 6px;
        background-color: {c["alt"]};
        color: {c["text"]};
        min-height: 18px;
        max-height: 20px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        border-radius: 6px;
        background-color: {c["accent"]};
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 2px;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 10px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {c["scroll"]};
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
        background: {c["muted"]};
    }}
    QScrollBar::add-page, QScrollBar::sub-page {{
        background: transparent;
    }}
    QSplitter::handle {{
        background-color: {c["base"]};
    }}
    QSplitter::handle:hover {{
        background-color: {c["accent"]};
    }}
    QToolTip {{
        border: 1px solid {c["border"]};
        border-radius: 6px;
        padding: 6px 8px;
    }}
"""


def normalize_theme_name(theme_name) -> str:
    """Normalize the value read in QSettings / the menu to a THEMES code.

    Under Windows, QSettings may return unexpected types or labels; the FR/EN aliases are also accepted. The
    removed themes (dark, light, dusk, warm, neon, retro80) give the closest one: Dark or Light.

    Args:
        theme_name: code, alias or label read from the settings or the menu, or None.

    Returns:
        A code of THEMES, DEFAULT_THEME if unknown.
    """
    if theme_name is None:
        return DEFAULT_THEME
    name = str(theme_name).strip().lower()
    aliases = {
        "sombre": "new_dusk", "new-dusk": "new_dusk", "new dusk": "new_dusk",
        "sombre bleu pétrole": "new_dusk_petrol", "new dusk blue petrol": "new_dusk_petrol",
        "clair": "new_dawn", "new-dawn": "new_dawn", "new dawn": "new_dawn",
        "hud": "cortex", "jarvis": "cortex", "ironman": "cortex",       # « jarvis » : ancien nom de Cortex
        # Thèmes retirés : le plus proche.
        "light": "new_dawn",
        "dark": "new_dusk", "dusk": "new_dusk", "warm": "new_dusk", "warm dim": "new_dusk", "warm_dim": "new_dusk",
        "neon": "new_dusk", "laser": "new_dusk", "retro80": "new_dusk", "retro": "new_dusk",
        "synthwave": "new_dusk", "80s": "new_dusk",
    }
    name = aliases.get(name, name)
    return name if name in THEMES else DEFAULT_THEME


# Police des thèmes modernes : la première installée (Inter est sous Linux le plus souvent, Segoe UI sous Windows).
MODERN_FONTS = ("Inter", "Segoe UI Variable Text", "Segoe UI", "SF Pro Text", "Cantarell", "Noto Sans")
_system_font = None


def _apply_font(app, modern):
    """Font of the modern themes, or that of the system (found again when going back to another theme)."""
    global _system_font
    if _system_font is None:
        _system_font = QFont(app.font())
    font = QFont(_system_font)
    if modern:
        installed = set(QFontDatabase.families())
        family = next((name for name in MODERN_FONTS if name in installed), None)
        if family:
            font.setFamily(family)
    app.setFont(font)


def _rgba(hex_color, alpha):
    """Colour `#rrggbb` as rgba(), of opacity `alpha` (0 to 1), for the style sheet."""
    color = QColor(hex_color)
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {alpha})"


def _shell_stylesheet(c: dict) -> str:
    """Header of the window (badge, project name, steps as buttons, ui/app/header.py) and left toolbar of the editor
    (`tool_rail`), for all themes.

    Args:
        c: colour dictionary of a theme of THEMES.

    Returns:
        The Qt style sheet text.
    """
    sidebar = c.get("sidebar", c["base"])
    edge = c.get("panel_border", c["border"])
    warn = warning_color(c["window"])
    return f"""
    QToolBar#header_bar {{
        background-color: {sidebar};
        border: none;
        padding: 0px;
        spacing: 0px;
    }}
    QWidget#app_header {{
        background-color: {sidebar};
        border-bottom: 1px solid {edge};
    }}
    QToolBar#main_toolbar {{
        background-color: {sidebar};
        border: none;
        border-bottom: 1px solid {edge};
    }}
    QWidget#toolbar_spacer {{
        background: transparent;
    }}
    QLabel#app_badge {{
        background-color: {c["accent"]};
        color: {c["on_accent"]};
        font-weight: 700;
        font-size: 13px;
        border-radius: 7px;
        min-width: 38px;
        max-width: 38px;
        min-height: 34px;
        max-height: 34px;
    }}
    QToolButton#header_menu {{
        background: transparent;
        border: none;
        border-radius: 6px;
        font-size: 18px;
        padding: 2px 8px;
    }}
    QToolButton#header_menu:hover {{
        background-color: {c["button_hover"]};
    }}
    QToolButton#header_menu::menu-indicator {{
        image: none;
        width: 0px;
    }}
    QLineEdit#project_name {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 4px;
        font-weight: 600;
        font-size: 14px;
        padding: 0px 2px;
    }}
    QLineEdit#project_name:hover {{
        border-color: {c["border"]};
    }}
    QLineEdit#project_name:focus {{
        background-color: {c["input_bg"]};
        border-color: {c["accent"]};
    }}
    QLabel#project_subtitle {{
        color: {c["muted"]};
        font-size: 11px;
        padding-left: 3px;
    }}
    QWidget#step_bar {{
        background-color: {c["base"]};
        border: 1px solid {edge};
        border-radius: 8px;
    }}
    QWidget#step_bar QWidget {{
        background: transparent;
    }}
    QToolButton#step_button {{
        background: transparent;
        border: none;
        border-radius: 6px;
        padding: 6px 16px;
        color: {c["muted"]};
    }}
    QToolButton#step_button:hover {{
        color: {c["text"]};
    }}
    QToolButton#step_button:checked {{
        background-color: {_rgba(c["accent"], 0.22)};
        color: {c["text"]};
        font-weight: 600;
    }}
    QToolButton#step_button[closable="true"] {{
        padding-right: 6px;
    }}
    QToolButton#step_close {{
        background: transparent;
        border: none;
        border-radius: 4px;
        color: {c["muted"]};
        padding: 2px 6px;
        margin-right: 4px;
    }}
    QToolButton#step_close:hover {{
        background-color: {c["button_hover"]};
        color: {c["text"]};
    }}
    QToolBar#tool_rail {{
        background-color: {sidebar};
        border: none;
        border-right: 1px solid {edge};
        padding: 8px 6px;
        spacing: 4px;
    }}
    QToolBar#tool_rail QToolButton {{
        background: transparent;
        border: none;
        border-radius: 8px;
        padding: 7px;
        margin: 1px 0px;
    }}
    QToolBar#tool_rail QToolButton:hover {{
        background-color: {c["button_hover"]};
    }}
    QToolBar#tool_rail QToolButton:checked {{
        background-color: {_rgba(c["accent"], 0.22)};
    }}
    QToolBar#tool_rail::separator {{
        background-color: {edge};
        height: 1px;
        margin: 6px 8px;
    }}
    QToolBar#edit_bar {{
        background: transparent;
        border: none;
        spacing: 2px;
    }}
    QToolBar#edit_bar QToolButton {{
        background: transparent;
        border: none;
        border-radius: 6px;
        padding: 4px 6px;
    }}
    QToolBar#edit_bar QToolButton[popupMode="2"] {{
        padding-right: 16px;
    }}
    QToolBar#edit_bar QToolButton:hover {{
        background-color: {c["button_hover"]};
    }}
    QToolBar#edit_bar QToolButton:checked {{
        background-color: {_rgba(c["accent"], 0.22)};
    }}
    QToolBar#edit_bar::separator {{
        background-color: {edge};
        width: 1px;
        margin: 6px 4px;
    }}
    QLabel#status_hint {{
        color: {c["muted"]};
    }}
    QLabel#canvas_hint {{
        background-color: {sidebar};
        border-top: 1px solid {edge};
        color: {c["muted"]};
        padding: 4px 10px;
    }}
    /* Champ dont la valeur empêche le calcul (propriété « error », ex. porte-clés) : encadré rouge, même au focus,
       dans tous les thèmes (même rouge que l'arrêt d'urgence). */
    QAbstractSpinBox[error="true"], QAbstractSpinBox[error="true"]:focus, QAbstractSpinBox[error="true"]:hover,
    QLineEdit[error="true"], QLineEdit[error="true"]:focus, QLineEdit[error="true"]:hover,
    QPlainTextEdit[error="true"], QPlainTextEdit[error="true"]:focus,
    QTableView[error="true"], QTableView[error="true"]:focus,
    QComboBox[error="true"], QComboBox[error="true"]:focus, QComboBox[error="true"]:hover {{
        border: 2px solid #d32f2f;
    }}
    /* Raison de l'erreur, écrite sous le champ en cause (boîte) : même rouge. */
    QLabel[error="true"] {{
        color: #d32f2f;
    }}
    /* Avertissement d'une page (texte réduit, gravure près du bord…) : ambre lisible sur le fond (au moins 4,5:1). */
    QLabel[warning="true"] {{
        color: {warn};
    }}
    """


def warning_color(window):
    """Amber of the warnings, contrasted at least 4.5:1 with the `window` background (light or dark).

    Args:
        window: "#rrggbb" background colour.

    Returns:
        The "#rrggbb" amber.
    """
    return "#e5c07b" if QColor(window).lightness() < 128 else "#8a5300"


# Épaisseur du bouton « » » des barres d'outils, en px.
TOOLBAR_EXTENSION_EXTENT = 20
def _toolbar_extension_stylesheet(c: dict) -> str:
    """"»" button of too short toolbars: without the padding of their buttons (theme, compact density), so that its
    arrow is drawn, in the text colour (_ThemeStyle gives it 20 px). Added last.

    Args:
        c: colour dictionary of a theme of THEMES.

    Returns:
        The Qt style sheet text.
    """
    return f"""
    QToolBar QToolButton#qt_toolbar_ext_button, QToolBar QToolButton#qt_toolbar_ext_button[popupMode="2"] {{
        padding: 0px;
        margin: 0px;
        qproperty-icon: url({_more_arrow("right", c["text"])});
        qproperty-iconSize: 16px;
    }}
    QToolBar#tool_rail QToolButton#qt_toolbar_ext_button {{
        qproperty-icon: url({_more_arrow("down", c["text"])});
    }}
    """


# Surface disponible de l'écran (px de haut, barre des tâches ôtée) sous laquelle la densité compacte s'applique
# d'elle-même : portable 15" réglé à 125 ou 150 % (816 ou 672 px), 1366 × 768 (728 px).
COMPACT_SCREEN_HEIGHT = 900
# Densité compacte : mêmes sélecteurs que les feuilles des thèmes, marges réduites, ajoutée après elles. Champs, cadres,
# onglets, menus et barres d'outils (rail, barre d'édition, étapes de l'en-tête) ; les couleurs ne changent pas.
_COMPACT_STYLESHEET = """
    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QAbstractSpinBox { padding: 2px 6px; min-height: 18px; }
    QAbstractSpinBox { padding-right: 18px; }
    QGroupBox { margin-top: 10px; padding: 10px 6px 4px 6px; }
    QToolBar { padding: 2px; spacing: 4px; }
    QTabBar::tab { padding: 5px 10px; }
    QMenuBar::item { padding: 3px 8px; }
    QToolBar#tool_rail { padding: 4px 4px; spacing: 2px; }
    QToolBar#tool_rail QToolButton { padding: 4px; margin: 0px; }
    QToolBar#edit_bar QToolButton { padding: 3px 5px; }
    QToolButton#step_button { padding: 4px 12px; }
"""


def compact_density():
    """True if the main screen offers less than COMPACT_SCREEN_HEIGHT px of height: the interface then takes the
    compact density, without setting.

    Returns:
        True if the main screen is lower than COMPACT_SCREEN_HEIGHT; False without screen.
    """
    # shortcut: écran principal, lu à chaque application du thème ; une fenêtre passée sur un autre écran garde sa
    # densité jusqu'au prochain démarrage (à revoir si on le demande : signal screenChanged de la fenêtre).
    screen = QApplication.primaryScreen()
    return screen is not None and screen.availableGeometry().height() < COMPACT_SCREEN_HEIGHT


# Marge à gauche des chiffres d'un champ numérique, en px (celui des autres champs est à 8 px du bord).
SPIN_TEXT_MARGIN = 8


class _ThemeStyle(QProxyStyle):
    """Fusion, with disabled icons in the "disabled" colour of the theme, half transparent: Fusion left them almost
    as visible as the enabled ones (dark on light, light on dark). Applies to all icons (icon theme, Qt style,
    files); those drawn by ui/utils.py already take this colour.
    """

    def __init__(self):
        super().__init__(QStyleFactory.create("Fusion"))

    def polish(self, target):
        # Libellé d'un formulaire (QFormLayout.addRow le lie à son champ) : il prend la hauteur de la rangée, son
        # texte se centre sur le champ au lieu de rester en haut, plus petit que lui.
        if isinstance(target, QLabel) and target.buddy() is not None:
            policy = target.sizePolicy()
            policy.setVerticalPolicy(QSizePolicy.Policy.Expanding)
            target.setSizePolicy(policy)
        # Chiffres d'un champ numérique : la même marge à gauche que le texte des autres champs (le style ignore
        # le « padding » de la feuille de style pour le texte d'un QAbstractSpinBox).
        if isinstance(target, QAbstractSpinBox) and (edit := target.findChild(QLineEdit)) is not None:
            edit.setTextMargins(SPIN_TEXT_MARGIN, 0, 0, 0)
        return super().polish(target)

    def pixelMetric(self, metric, option=None, widget=None):
        # Bouton « » » des barres d'outils : 12 px chez Fusion, trop peu pour être vu et cliqué.
        if metric == QStyle.PixelMetric.PM_ToolBarExtensionExtent:
            return TOOLBAR_EXTENSION_EXTENT
        return super().pixelMetric(metric, option, widget)

    def generatedIconPixmap(self, mode, pixmap, option):
        if mode != QIcon.Mode.Disabled or pixmap.isNull():
            return super().generatedIconPixmap(mode, pixmap, option)
        result = pixmap.copy()
        painter = QPainter(result)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)    # garde la forme
        color = QApplication.palette().color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText)
        color.setAlphaF(0.6)
        painter.fillRect(result.rect(), color)
        painter.end()
        return result


def apply_app_theme(app: QApplication, theme_name: str):
    """Apply a named theme to the whole application.

    Args:
        app: the QApplication.
        theme_name: theme code or alias.

    Returns:
        The theme code actually applied.
    """
    app.setStyle(_ThemeStyle())
    name = normalize_theme_name(theme_name)
    colors = THEMES[name]
    # Réinitialise d'abord pour éviter qu'un ancien stylesheet « clair »
    # reste partiellement actif après redémarrage.
    app.setStyleSheet("")
    app.setPalette(_build_palette(colors))
    style = _build_stylesheet(colors)
    if colors.get("modern"):
        style += _modern_stylesheet(colors)
    style += _shell_stylesheet(colors)
    if compact_density():
        style += _COMPACT_STYLESHEET
    style += _toolbar_extension_stylesheet(colors)
    app.setStyleSheet(style)
    _apply_font(app, colors.get("modern"))
    # Icônes : pack Cortex (cyan) uniquement pour ce thème ; sinon Breeze.
    apply_icon_theme_for_ui(name)
    return name


def available_themes():
    """Ordered list (code, i18n key) of the themes offered in the menu.

    Returns:
        List of (theme code, text key of its label).
    """
    order = ("new_dusk", "new_dusk_petrol", "new_dawn", "cortex")
    return [(code, THEMES[code]["label_key"]) for code in order]


def current_theme_name():
    """Code of the chosen theme (app_theme setting), normalized.

    Returns:
        The code of THEMES.
    """
    return normalize_theme_name(ui_preferences().get("app_theme", DEFAULT_THEME))


def apply_saved_theme(app: QApplication):
    """Apply the theme saved in the preferences (Dark, "new_dusk", by default).

    The value is normalized then written again cleanly, to replace old labels or unexpected types returned under
    Windows.

    Args:
        app: the QApplication.

    Returns:
        The theme code applied.
    """
    name = current_theme_name()
    ui_preferences().set("app_theme", name)
    return apply_app_theme(app, name)


def _ensure_icon_search_path():
    """Add resources/icons to the Qt icon theme paths (only once)."""
    for base in map(Path, resource_candidates("icons")):
        if (base / "breeze" / "index.theme").is_file() or (base / "cortex" / "index.theme").is_file():
            paths = [str(base)] + [p for p in QIcon.themeSearchPaths() if p != str(base)]
            QIcon.setThemeSearchPaths(paths)
            return True
    return False


def apply_icon_theme_for_ui(theme_name: str) -> bool:
    """Choose the icon pack according to the UI theme.

    - cortex → "cortex" pack (cyan HUD icons), if present;
    - otherwise → "breeze" (default pack).

    Forces nothing if a real desktop theme (other than hicolor/breeze/cortex) is already active: the choice of
    the Linux user is left.

    Args:
        theme_name: theme code or alias.

    Returns:
        True if an icon theme was set, False if the desktop theme is kept or no pack is found.
    """
    name = normalize_theme_name(theme_name)
    if THEMES[name].get("mono_icons"):
        # Choisi exprès pour ses icônes d'une seule couleur : remplace aussi un thème d'icônes du bureau.
        mono = _mono_icon_theme(THEMES[name]["text"])
        if mono:
            root, mono_name = mono
            QIcon.setThemeSearchPaths([root] + [p for p in QIcon.themeSearchPaths() if p != root])
            QIcon.setThemeName(mono_name)
            return True
    wanted = "cortex" if name == "cortex" else "breeze"
    current = QIcon.themeName() or ""
    # Thème système utilisateur : ne pas l'écraser, sauf pour basculer
    # entre nos packs embarqués breeze ↔ cortex.
    if current and current not in ("", "hicolor", "breeze", "cortex", "jarvis") and not current.startswith("mono-"):
        return False
    if not _ensure_icon_search_path():
        return False
    for base in map(Path, resource_candidates("icons")):
        if (base / wanted / "index.theme").is_file():
            QIcon.setThemeName(wanted)
            return True
    # Repli : Breeze si cortex absent
    if wanted == "cortex":
        for base in map(Path, resource_candidates("icons")):
            if (base / "breeze" / "index.theme").is_file():
                QIcon.setThemeName("breeze")
                return True
    return False


def install_breeze_icon_theme():
    """Activate the bundled icon theme at startup (Breeze, or Cortex if the saved UI theme is cortex).

    Under Linux, if a system theme is already configured, it is not overwritten. The pack lives in
    resources/icons/<breeze|cortex>/, looked for like the images of the application (see
    core.paths.resource_candidates).

    Returns:
        The result of apply_icon_theme_for_ui() for the saved theme.
    """
    return apply_icon_theme_for_ui(current_theme_name())
