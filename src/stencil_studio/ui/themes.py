"""Colours of the Stencil Studio page.

A dictionary `{bg, panel, panel2, line, fg, mut, acc, acc2, onacc}` passed to `window.setTheme()` of the
page. In Laser Studio Pro these colours come from its theme (`laser_studio.ui.app.theme.page_colors`); here is
only the default theme, that of the Studio started alone.
"""

# Thème sombre de LSP : couleurs par défaut de la fenêtre.
DEFAULT_THEME = {
    "bg": "#232323", "panel": "#303030", "panel2": "#3b3b3b", "line": "#4d4d4d",
    "fg": "#f2f2f2", "mut": "#a8a8a8", "acc": "#3a5b89", "acc2": "#6dbef9", "onacc": "#ffffff",
}

LOADING_TEXT = {"fr": "Chargement de Stencil Studio…", "en": "Loading Stencil Studio…",
                "de": "Stencil Studio wird geladen…", "es": "Cargando Stencil Studio…"}


def loading_text(language):
    """Text shown while the web page loads.

    Args:
        language: Language code (fr, en, de, es).

    Returns:
        The message, without "Loading" for an unknown language.
    """
    return LOADING_TEXT.get(language, "Stencil Studio…")

