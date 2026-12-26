"""Translations of the puzzle."""

TEXTS = {
    "menu.tools.puzzle": {
        "fr": "Générateur de puzzle…",
        "en": "Puzzle generator…",
        "de": "Puzzle-Generator…",
        "es": "Generador de puzzle…",
    },
    "ui.vector_puzzle_generator": {
        "fr": "🧩 Puzzle",
        "en": "🧩 Puzzle",
        "de": "🧩 Puzzle",
        "es": "🧩 Puzzle",
    },
    "puzzle.description": {
        "fr": "À découper, sur une photo",
        "en": "To cut out, over a photo",
        "de": "Zum Ausschneiden, auf einem Foto",
        "es": "Para cortar, sobre una foto",
    },
    "ui.vector_puzzle_generator_tip": {
        "fr": "Créer une grille de puzzle découpée (pièces à ergots)",
        "en": "Create a cut jigsaw puzzle grid (pieces with tabs)",
        "de": "Ausgeschnittenes Puzzle-Gitter erzeugen (Teile mit Nasen)",
        "es": "Crear una rejilla de puzzle recortada (piezas con lengüetas)",
    },
    # --- Générateur de Puzzle ---
    "puzzle.title": {
        "fr": "Générateur de puzzle",
        "en": "Puzzle generator",
        "de": "Puzzle-Generator",
        "es": "Generador de puzzle",
    },
    "puzzle.error": {
        "fr": "Erreur puzzle",
        "en": "Puzzle error",
        "de": "Puzzle-Fehler",
        "es": "Error de puzzle",
    },
    "puzzle.empty": {
        "fr": "Aucune pièce générée.",
        "en": "No pieces generated.",
        "de": "Keine Teile erzeugt.",
        "es": "No se generaron piezas.",
    },
    "puzzle.done": {
        "fr": "Puzzle {nx}×{ny} — {count} pièces ({w:.1f}×{h:.1f} mm) généré sur le calque de découpe.",
        "en": "Puzzle {nx}×{ny} — {count} pieces ({w:.1f}×{h:.1f} mm) generated on the cut layer.",
        "de": "Puzzle {nx}×{ny} — {count} Teile ({w:.1f}×{h:.1f} mm) auf der Schnittebene erzeugt.",
        "es": "Puzzle {nx}×{ny} — {count} piezas ({w:.1f}×{h:.1f} mm) generado en la capa de corte.",
    },
    "puzzle.err.piece_too_small": {
        "fr": "Pièces trop petites ({side:.1f} mm). Réduisez le nombre de pièces (au moins 3 mm par pièce).",
        "en": "Pieces too small ({side:.1f} mm). Reduce the number of pieces (at least 3 mm per piece).",
        "de": "Teile zu klein ({side:.1f} mm). Verringern Sie die Anzahl der Teile (mindestens 3 mm pro Teil).",
        "es": "Piezas demasiado pequeñas ({side:.1f} mm). Reduzca el número de piezas (al menos 3 mm por pieza).",
    },
    "puzzle.err.tab_too_deep": {
        "fr": "Ergots trop profonds ({value:.0%}). Maximum 40 %.",
        "en": "Tabs too deep ({value:.0%}). Maximum 40%.",
        "de": "Nasen zu tief ({value:.0%}). Maximum 40 %.",
        "es": "Lengüetas demasiado profundas ({value:.0%}). Máximo 40 %.",
    },
    "puzzle.err.kerf_too_large": {
        "fr": "Trait trop large ({value:.2f} mm) pour des pièces de {side:.1f} mm.",
        "en": "Kerf too wide ({value:.2f} mm) for {side:.1f} mm pieces.",
        "de": "Schnittbreite zu groß ({value:.2f} mm) für Teile von {side:.1f} mm.",
        "es": "Ancho de corte demasiado grande ({value:.2f} mm) para piezas de {side:.1f} mm.",
    },
    "puzzle.err.grid": {
        "fr": "Grille invalide ({nx}×{ny}).",
        "en": "Invalid grid ({nx}×{ny}).",
        "de": "Ungültiges Raster ({nx}×{ny}).",
        "es": "Rejilla no válida ({nx}×{ny}).",
    },
    "puzzle.fit_image": {
        "fr": "Caler sur l'image",
        "en": "Fit to the image",
        "de": "An das Bild anpassen",
        "es": "Ajustar a la imagen",
    },
    "puzzle.fit_image_tip": {
        "fr": "Reprend la taille et la position de l'image : le puzzle se découpe juste dessus.",
        "en": "Takes the size and position of the image: the puzzle is cut right on it.",
        "de": "Übernimmt Größe und Position des Bildes: Das Puzzle wird genau darauf geschnitten.",
        "es": "Toma el tamaño y la posición de la imagen: el puzzle se corta justo encima.",
    },
    "puzzle.no_image_tip": {
        "fr": "Aucune image. Choisissez-en une avec « Choisir une image… », ou sélectionnez une image du canevas "
              "avant d'ouvrir le puzzle.",
        "en": "No image. Choose one with “Choose an image…”, or select an image on the canvas before opening the "
              "puzzle.",
        "de": "Kein Bild. Wählen Sie eines mit „Bild wählen…“ oder markieren Sie ein Bild auf der Arbeitsfläche, "
              "bevor Sie das Puzzle öffnen.",
        "es": "No hay ninguna imagen. Elija una con «Elegir una imagen…», o seleccione una imagen del lienzo antes "
              "de abrir el puzzle.",
    },
    # Image choisie dans la fenêtre du puzzle : montrée sous la découpe, importée avec elle
    "puzzle.choose_image": {
        "fr": "Choisir une image…",
        "en": "Choose an image…",
        "de": "Bild wählen…",
        "es": "Elegir una imagen…",
    },
    "puzzle.choose_image_tip": {
        "fr": "Choisissez la photo du puzzle : elle s'affiche sous la découpe, le puzzle se cale dessus, et "
              "« Importer » pose l'image et la découpe ensemble sur le canevas. Pour ce puzzle, elle remplace "
              "l'image du canevas.",
        "en": "Choose the puzzle photo: it is shown under the cut, the puzzle fits on it, and “Import” places the "
              "image and the cut together on the canvas. For this puzzle, it replaces the canvas image.",
        "de": "Wählen Sie das Foto des Puzzles: Es erscheint unter dem Schnitt, das Puzzle passt sich daran an, und "
              "„Importieren“ legt Bild und Schnitt zusammen auf die Arbeitsfläche. Für dieses Puzzle ersetzt es "
              "das Bild der Arbeitsfläche.",
        "es": "Elija la foto del puzzle: se muestra bajo el corte, el puzzle se ajusta a ella, e «Importar» coloca "
              "la imagen y el corte juntos en el lienzo. Para este puzzle, sustituye a la imagen del lienzo.",
    },
    "puzzle.remove_image": {
        "fr": "Retirer l'image : le puzzle revient à l'image du canevas, s'il y en a une.",
        "en": "Remove the image: the puzzle goes back to the canvas image, if there is one.",
        "de": "Bild entfernen: Das Puzzle nutzt wieder das Bild der Arbeitsfläche, falls vorhanden.",
        "es": "Quitar la imagen: el puzzle vuelve a la imagen del lienzo, si la hay.",
    },
    "puzzle.image_loading": {
        "fr": "Lecture de l'image…",
        "en": "Reading the image…",
        "de": "Bild wird gelesen…",
        "es": "Leyendo la imagen…",
    },
    "puzzle.image_missing": {
        "fr": "Image introuvable ou illisible : {name}",
        "en": "Image not found or unreadable: {name}",
        "de": "Bild nicht gefunden oder unlesbar: {name}",
        "es": "Imagen no encontrada o ilegible: {name}",
    },
    "puzzle.fitted": {
        "fr": "Calé sur l'image",
        "en": "Fitted to the image",
        "de": "An das Bild angepasst",
        "es": "Ajustado a la imagen",
    },
    # Sections repliables de la fenêtre
    "puzzle.section.size": {
        "fr": "Taille du puzzle",
        "en": "Puzzle size",
        "de": "Puzzlegröße",
        "es": "Tamaño del puzzle",
    },
    "puzzle.section.pieces": {
        "fr": "Pièces",
        "en": "Pieces",
        "de": "Teile",
        "es": "Piezas",
    },
    "puzzle.section.shape": {
        "fr": "Forme des pièces",
        "en": "Piece shape",
        "de": "Form der Teile",
        "es": "Forma de las piezas",
    },
    "puzzle.section.cut": {
        "fr": "Découpe et position",
        "en": "Cutting and position",
        "de": "Schnitt und Position",
        "es": "Corte y posición",
    },
    "puzzle.style": {
        "fr": "Style :",
        "en": "Style:",
        "de": "Stil:",
        "es": "Estilo:",
    },
    "puzzle.style_classic": {
        "fr": "Classique",
        "en": "Classic",
        "de": "Klassisch",
        "es": "Clásico",
    },
    "puzzle.style_classic_tip": {
        "fr": "Pièces à ergots : col étroit et tête ronde, comme un puzzle du commerce.",
        "en": "Pieces with tabs: narrow neck and round head, like a store-bought jigsaw.",
        "de": "Teile mit Nasen: schmaler Hals und runder Kopf, wie bei einem gekauften Puzzle.",
        "es": "Piezas con lengüetas: cuello estrecho y cabeza redonda, como un puzzle comprado.",
    },
    "puzzle.style_wavy": {
        "fr": "Ondulé",
        "en": "Wavy",
        "de": "Gewellt",
        "es": "Ondulado",
    },
    "puzzle.style_wavy_tip": {
        "fr": "Grille ondulée, sans ergot : plus simple à découper et à assembler.",
        "en": "Wavy grid without tabs: easier to cut and to assemble.",
        "de": "Gewelltes Raster ohne Nasen: einfacher zu schneiden und zusammenzusetzen.",
        "es": "Rejilla ondulada sin lengüetas: más fácil de cortar y de montar.",
    },
    "puzzle.pieces_mode": {
        "fr": "Choisir :",
        "en": "Choose:",
        "de": "Auswahl:",
        "es": "Elegir:",
    },
    "puzzle.mode_count": {
        "fr": "Par nombre",
        "en": "By number",
        "de": "Nach Anzahl",
        "es": "Por número",
    },
    "puzzle.mode_count_tip": {
        "fr": "Choisissez un nombre de pièces : la grille la plus proche de pièces carrées est calculée.",
        "en": "Choose a number of pieces: the grid closest to square pieces is computed.",
        "de": "Wählen Sie eine Anzahl von Teilen: Das Raster mit den quadratischsten Teilen wird berechnet.",
        "es": "Elija un número de piezas: se calcula la rejilla más cercana a piezas cuadradas.",
    },
    "puzzle.mode_grid": {
        "fr": "Colonnes × lignes",
        "en": "Columns × rows",
        "de": "Spalten × Zeilen",
        "es": "Columnas × filas",
    },
    "puzzle.count": {
        "fr": "Environ :",
        "en": "About:",
        "de": "Etwa:",
        "es": "Aproximadamente:",
    },
    "puzzle.count_other": {
        "fr": "Autre…",
        "en": "Other…",
        "de": "Andere…",
        "es": "Otro…",
    },
    "puzzle.count_other_label": {
        "fr": "Nombre de pièces :",
        "en": "Number of pieces:",
        "de": "Anzahl der Teile:",
        "es": "Número de piezas:",
    },
    "puzzle.grid_info": {
        "fr": "Grille {nx} × {ny} = {count} pièces de {pw} × {ph} mm",
        "en": "Grid {nx} × {ny} = {count} pieces of {pw} × {ph} mm",
        "de": "Raster {nx} × {ny} = {count} Teile von {pw} × {ph} mm",
        "es": "Rejilla {nx} × {ny} = {count} piezas de {pw} × {ph} mm",
    },
    "puzzle.cols": {
        "fr": "Colonnes :",
        "en": "Columns:",
        "de": "Spalten:",
        "es": "Columnas:",
    },
    "puzzle.rows": {
        "fr": "Lignes :",
        "en": "Rows:",
        "de": "Zeilen:",
        "es": "Filas:",
    },
    "puzzle.cut_layer": {
        "fr": "Calque de découpe :",
        "en": "Cut layer:",
        "de": "Schneide-Ebene:",
        "es": "Capa de corte:",
    },
    "puzzle.kerf": {
        "fr": "Largeur du trait (mm) :",
        "en": "Kerf (mm):",
        "de": "Schnittbreite (mm):",
        "es": "Ancho de corte (mm):",
    },
    "puzzle.kerf_tip": {
        "fr": "Largeur du trait du laser. Le contour extérieur est agrandi de la moitié du trait, pour que le "
              "puzzle fini ait la taille demandée.",
        "en": "Width of the laser cut. The outer outline is enlarged by half of it, so that the finished puzzle "
              "has the requested size.",
        "de": "Breite des Laserschnitts. Der äußere Umriss wird um die halbe Breite vergrößert, damit das fertige "
              "Puzzle die gewünschte Größe hat.",
        "es": "Ancho del corte del láser. El contorno exterior se agranda la mitad del corte, para que el puzzle "
              "terminado tenga el tamaño pedido.",
    },
    "puzzle.pos_x": {
        "fr": "Position X (mm) :",
        "en": "X position (mm):",
        "de": "X-Position (mm):",
        "es": "Posición X (mm):",
    },
    "puzzle.pos_y": {
        "fr": "Position Y (mm) :",
        "en": "Y position (mm):",
        "de": "Y-Position (mm):",
        "es": "Posición Y (mm):",
    },
    # Forme des ergots, en % du plus petit côté d'une pièce (clés = celles des réglages)
    "puzzle.tab_depth": {
        "fr": "Taille des ergots (%) :",
        "en": "Tab size (%):",
        "de": "Nasengröße (%):",
        "es": "Tamaño de las lengüetas (%):",
    },
    "puzzle.tab_span": {
        "fr": "Largeur de la tête (%) :",
        "en": "Head width (%):",
        "de": "Kopfbreite (%):",
        "es": "Ancho de la cabeza (%):",
    },
    "puzzle.neck_width": {
        "fr": "Largeur du col (%) :",
        "en": "Neck width (%):",
        "de": "Halsbreite (%):",
        "es": "Ancho del cuello (%):",
    },
    "puzzle.percent_tip": {
        "fr": "En pourcentage du plus petit côté d'une pièce : la forme reste la même quand la grille change.",
        "en": "As a percentage of the shortest side of a piece: the shape stays the same when the grid changes.",
        "de": "In Prozent der kürzesten Seite eines Teils: Die Form bleibt gleich, wenn sich das Raster ändert.",
        "es": "En porcentaje del lado más corto de una pieza: la forma no cambia cuando cambia la rejilla.",
    },
    "puzzle.irregularity": {
        "fr": "Irrégularité (%) :",
        "en": "Irregularity (%):",
        "de": "Unregelmäßigkeit (%):",
        "es": "Irregularidad (%):",
    },
    "puzzle.irregularity_tip": {
        "fr": "Décale les ergots le long des côtés et fait varier leur taille. 0 % : tous pareils et centrés.",
        "en": "Shifts the tabs along the sides and varies their size. 0%: all the same and centered.",
        "de": "Verschiebt die Nasen entlang der Seiten und variiert ihre Größe. 0 %: alle gleich und mittig.",
        "es": "Desplaza las lengüetas a lo largo de los lados y varía su tamaño. 0 %: todas iguales y centradas.",
    },
    "puzzle.reset_tip": {
        "fr": "Remet les réglages par défaut (nombre de pièces, forme, irrégularité, trait). La taille, la position, "
              "le tirage et le calque sont conservés.",
        "en": "Restores the default settings (number of pieces, shape, irregularity, kerf). The size, position, "
              "seed and layer are kept.",
        "de": "Setzt die Einstellungen auf die Standardwerte zurück (Anzahl der Teile, Form, Unregelmäßigkeit, "
              "Schnittbreite). Größe, Position, Variante und Ebene bleiben erhalten.",
        "es": "Restablece los ajustes por defecto (número de piezas, forma, irregularidad, ancho de corte). Se "
              "conservan el tamaño, la posición, la semilla y la capa.",
    },
    "puzzle.seed": {
        "fr": "Tirage :",
        "en": "Seed:",
        "de": "Variante:",
        "es": "Semilla:",
    },
    "puzzle.seed_tip": {
        "fr": "Même tirage et mêmes réglages : même puzzle. Notez-le pour refaire une pièce perdue.",
        "en": "Same seed and same settings: same puzzle. Write it down to remake a lost piece.",
        "de": "Gleiche Variante und gleiche Einstellungen: gleiches Puzzle. Notieren Sie sie, um ein verlorenes "
              "Teil nachzuschneiden.",
        "es": "Misma semilla y mismos ajustes: mismo puzzle. Anótela para rehacer una pieza perdida.",
    },
    "puzzle.new_seed": {
        "fr": "Autre tirage",
        "en": "New seed",
        "de": "Andere Variante",
        "es": "Otra semilla",
    },
    "puzzle.new_seed_tip": {
        "fr": "Un autre puzzle avec les mêmes réglages : sens, place et taille des ergots tirés à nouveau.",
        "en": "Another puzzle with the same settings: direction, place and size of the tabs drawn again.",
        "de": "Ein anderes Puzzle mit denselben Einstellungen: Richtung, Lage und Größe der Nasen neu ausgelost.",
        "es": "Otro puzzle con los mismos ajustes: sentido, posición y tamaño de las lengüetas sorteados de nuevo.",
    },
    "puzzle.legend.outline": {
        "fr": "Contour",
        "en": "Outline",
        "de": "Umriss",
        "es": "Contorno",
    },
    "puzzle.legend.edges": {
        "fr": "Coupes entre pièces",
        "en": "Cuts between pieces",
        "de": "Schnitte zwischen Teilen",
        "es": "Cortes entre piezas",
    },
    "puzzle.show_image": {
        "fr": "Image dessous",
        "en": "Image below",
        "de": "Bild darunter",
        "es": "Imagen debajo",
    },
    "puzzle.show_image_tip": {
        "fr": "Montre l'image sous la découpe : vous voyez où passent les coupes sur la photo.",
        "en": "Shows the image under the cut: you see where the cuts go on the photo.",
        "de": "Zeigt das Bild unter dem Schnitt: Sie sehen, wo die Schnitte im Foto verlaufen.",
        "es": "Muestra la imagen bajo el corte: verá por dónde pasan los cortes en la foto.",
    },
    "puzzle.show_numbers": {
        "fr": "Numéros",
        "en": "Numbers",
        "de": "Nummern",
        "es": "Números",
    },
    "puzzle.show_numbers_tip": {
        "fr": "Numérote les pièces dans l'aperçu, de gauche à droite et de haut en bas. Les numéros ne sont pas "
              "gravés.",
        "en": "Numbers the pieces in the preview, left to right and top to bottom. The numbers are not engraved.",
        "de": "Nummeriert die Teile in der Vorschau, von links nach rechts und von oben nach unten. Die Nummern "
              "werden nicht graviert.",
        "es": "Numera las piezas en la vista previa, de izquierda a derecha y de arriba abajo. Los números no se "
              "graban.",
    },
    "puzzle.zoom_fit": {
        "fr": "Cadrer le puzzle (double-clic)",
        "en": "Fit the puzzle (double-click)",
        "de": "Puzzle einpassen (Doppelklick)",
        "es": "Encuadrar el puzzle (doble clic)",
    },
    "puzzle.computing": {
        "fr": "Calcul de l'aperçu…",
        "en": "Computing the preview…",
        "de": "Vorschau wird berechnet…",
        "es": "Calculando la vista previa…",
    },
    "puzzle.status_ok": {
        "fr": "Aperçu à jour",
        "en": "Preview up to date",
        "de": "Vorschau aktuell",
        "es": "Vista previa actualizada",
    },
    "puzzle.preview_size": {
        "fr": "{count} pièces de {pw} × {ph} mm · {w} × {h} mm",
        "en": "{count} pieces of {pw} × {ph} mm · {w} × {h} mm",
        "de": "{count} Teile von {pw} × {ph} mm · {w} × {h} mm",
        "es": "{count} piezas de {pw} × {ph} mm · {w} × {h} mm",
    },
}
