"""Textes de l'interface : aperçu 3D des pièces plates (porte-clés, boules de Noël). Clé -> {langue: texte} ; voir
i18n/translations.py. La matière, l'export PNG et l'aide à la souris sont ceux de la boîte (clés « box.* »)."""

TEXTS = {
    "plate3d.thickness": {
        "fr": "Épaisseur",
        "en": "Thickness",
        "de": "Dicke",
        "es": "Grosor",
    },
    "plate3d.thickness_tip": {
        "fr": "Épaisseur de la plaque, pour l'aperçu seulement : elle ne change ni les contours ni le G-Code.",
        "en": "Sheet thickness, for the preview only: it changes neither the outlines nor the G-code.",
        "de": "Plattendicke, nur für die Vorschau: sie ändert weder die Konturen noch den G-Code.",
        "es": "Grosor de la plancha, solo para la vista previa: no cambia ni los contornos ni el G-code.",
    },
    "plate3d.default_png": {
        "fr": "apercu-3d.png",
        "en": "preview-3d.png",
        "de": "vorschau-3d.png",
        "es": "vista-previa-3d.png",
    },
    "plate3d.batch_first": {
        "fr": "Lot : l'aperçu 3D montre le premier prénom ({name}).",
        "en": "Batch: the 3D preview shows the first name ({name}).",
        "de": "Serie: Die 3D-Vorschau zeigt den ersten Namen ({name}).",
        "es": "Lote: la vista previa 3D muestra el primer nombre ({name}).",
    },
    "plate3d.empty": {
        "fr": "Rien à afficher en 3D.",
        "en": "Nothing to show in 3D.",
        "de": "Nichts in 3D anzuzeigen.",
        "es": "Nada que mostrar en 3D.",
    },
    "plate3d.tab_plan": {
        "fr": "Plan",
        "en": "Flat layout",
        "de": "Zuschnitt",
        "es": "Plano",
    },
    "plate3d.material": {
        "fr": "Matériau",
        "en": "Material",
        "de": "Material",
        "es": "Material",
    },
    "plate3d.export_png": {
        "fr": "Exporter en PNG",
        "en": "Export as PNG",
        "de": "Als PNG exportieren",
        "es": "Exportar como PNG",
    },
    "plate3d.png_filter": {
        "fr": "Image PNG (*.png)",
        "en": "PNG image (*.png)",
        "de": "PNG-Bild (*.png)",
        "es": "Imagen PNG (*.png)",
    },
    "plate3d.tab_3d": {
        "fr": "3D",
        "en": "3D",
        "de": "3D",
        "es": "3D",
    },
    "plate3d.view3d_hint": {
        "fr": "Glisser : tourner · Molette : zoom · Double-clic : vue de départ",
        "en": "Drag: rotate · Wheel: zoom · Double-click: reset view",
        "de": "Ziehen: drehen · Mausrad: Zoom · Doppelklick: Ausgangsansicht",
        "es": "Arrastrar: girar · Rueda: zoom · Doble clic: vista inicial",
    },
    "plate3d.material_plywood": {
        "fr": "Contreplaqué",
        "en": "Plywood",
        "de": "Sperrholz",
        "es": "Contrachapado",
    },
    "plate3d.material_birch": {
        "fr": "Bouleau clair",
        "en": "Light birch",
        "de": "Helle Birke",
        "es": "Abedul claro",
    },
    "plate3d.material_oak": {
        "fr": "Chêne",
        "en": "Oak",
        "de": "Eiche",
        "es": "Roble",
    },
    "plate3d.material_walnut": {
        "fr": "Noyer",
        "en": "Walnut",
        "de": "Nussbaum",
        "es": "Nogal",
    },
    "plate3d.material_mdf": {
        "fr": "MDF",
        "en": "MDF",
        "de": "MDF",
        "es": "MDF",
    },
    "plate3d.material_acrylic_black": {
        "fr": "Acrylique noir",
        "en": "Black acrylic",
        "de": "Acryl schwarz",
        "es": "Acrílico negro",
    },
    "plate3d.material_acrylic_clear": {
        "fr": "Acrylique transparent",
        "en": "Clear acrylic",
        "de": "Acryl transparent",
        "es": "Acrílico transparente",
    },
}
