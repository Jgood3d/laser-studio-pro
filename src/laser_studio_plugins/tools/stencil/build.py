"""Stencil Studio : réglages de la page et pose des contours exportés, rangés dans les calques comme un export de
la page web (CUT, FRAME, ENGRAVE, LAYER_n)."""
import json
import os
from contextlib import suppress

from laser_studio.plugin_api import stencil_export_objects, tr, ui_preferences

# Réglages de l'ancienne entrée « Stencil Studio (nouvelle version, essai) », repris à la première ouverture.
OLD_SETTINGS_KEY = "stencil_qt/settings"


def request(ctx, saved):
    if saved is None:
        try:
            saved = json.loads(ui_preferences().get(OLD_SETTINGS_KEY) or "null")
        except (TypeError, ValueError):            # illisibles : la page repart de ses valeurs de départ
            saved = None
    return (saved if isinstance(saved, dict) else None,)


def build(ctx, choice):
    """Lit le SVG écrit par la page (`choice.path`, dossier temporaire supprimé ensuite) et pose ses objets, en une
    étape d'annulation."""
    path = getattr(choice, "path", None)
    if not path:
        return
    try:
        objects, summary = stencil_export_objects(ctx, path)
    except Exception as error:  # SVG illisible ou vide : message, rien n'est posé
        ctx.dialogs.warning(tr("stencil.title"), tr("stencil.import_failed").format(error=error))
        return
    finally:
        with suppress(OSError):
            os.remove(path)
            os.rmdir(os.path.dirname(path))
    if ctx.import_objects(objects):
        ctx.dialogs.notify(summary)
