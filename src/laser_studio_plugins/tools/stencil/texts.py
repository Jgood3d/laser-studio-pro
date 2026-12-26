"""Traductions de Stencil Studio dans la fenêtre des générateurs : clé -> {langue: texte}, ajoutées à celles de
l'application par plugin_loader. Les textes de la page elle-même sont dans le catalogue du Studio
(stencil_studio/locales/)."""

TEXTS = {
    "stencil.title": {
        "fr": "Stencil Studio",
        "en": "Stencil Studio",
        "de": "Stencil Studio",
        "es": "Stencil Studio",
    },
    # La version web garde « Stencil Studio » (menu.tools.stencil_studio) : celle-ci se distingue dans le menu.
    "menu.tools.stencil": {
        "fr": "Stencil Studio (nouvelle version)…",
        "en": "Stencil Studio (new version)…",
        "de": "Stencil Studio (neue Version)…",
        "es": "Stencil Studio (nueva versión)…",
    },
    "stencil.description": {
        "fr": "Photo ou dessin à découper",
        "en": "Photo or drawing to cut",
        "de": "Foto oder Zeichnung zum Schneiden",
        "es": "Foto o dibujo para cortar",
    },
    "stencil.import_failed": {
        "fr": "Les contours n'ont pas pu être ajoutés à l'éditeur : {error}",
        "en": "The outlines could not be added to the editor: {error}",
        "de": "Die Konturen konnten dem Editor nicht hinzugefügt werden: {error}",
        "es": "No se pudieron añadir los contornos al editor: {error}",
    },
}
