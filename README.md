# Patch : choix du tramage dans porte-clés, dessous de verre et guirlande

## Fichiers

```
src/laser_studio/
├── controllers/generators.py          # câblage algo → RasterObject (v13c)
├── vector/importers.py                # garland_to_objects(..., algo=)
├── vector/garland_raster.py           # doc mise à jour
├── ui/dialogs/keychain/dialog.py      # combo Tramage
├── ui/dialogs/coaster/dialog.py       # combo Tramage
├── ui/dialogs/garland/dialog.py       # combo Tramage
├── ui/app/main_window.py              # place_image(algo=) si chemin image fixe
└── i18n/texts/
    ├── generators.py                  # gen.raster_algo*
    ├── garland.py                     # garland.raster_algo*
    └── vector.py                      # gen.raster_algo* (complément)
```

## Installation

Copier les fichiers par-dessus votre arborescence `src/laser_studio/`.

Ce patch suppose le moteur **RasterObject** (images liées aux pièces, patch guirlande v13c).
`generators.py` pose `algo` sur chaque `RasterObject`.

Si vous êtes encore sur l’ancien chemin « image unique dans Graver une image »
(`_place_image`), conservez votre `generators.py` et ne prenez que :
dialogs + i18n + `main_window.py` (qui applique `image_settings.update(algorithm=algo)`).

## Comportement

Dans chaque générateur, en mode **Raster** :
- combo **Tramage de l’image**
- option par défaut : celui de l’onglet « Graver une image »
- sinon : Floyd-Steinberg, Jarvis, Stucki, Atkinson, Sierra, Bayer, Seuil, Niveaux de gris…
- mémorisé dans les réglages du générateur (`raster_algo`)
