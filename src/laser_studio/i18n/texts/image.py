"""Interface texts: engraving an image, color separation, PNG → SVG vectorization, 2D view. Key -> {language: text};
see i18n/translations.py.
"""

TEXTS = {

    # --- Canvas images (settings, cropping, filters) ---
    "img.empty_title": {
        "fr": "Aucune image : glissez-déposez un fichier ici, ou", "en": "No image yet: drop a file here, or",
        "de": "Noch kein Bild: Datei hierher ziehen, oder", "es": "Ninguna imagen: suelte un archivo aquí, o",
    },
    "img.empty_open": {
        "fr": "Ouvrir une image", "en": "Open an image", "de": "Bild öffnen", "es": "Abrir una imagen",
    },
    "img.load": {
        "fr": "Charger une image\n(ou glisser-déposer)", "en": "Load an image\n(or drag and drop)",
        "de": "Bild laden\n(oder per Drag & Drop)", "es": "Cargar imagen\n(o arrastrar y soltar)",
    },
    "img.delete": {
        "fr": "Supprimer l'image", "en": "Delete Image",
        "de": "Bild löschen", "es": "Eliminar imagen",
    },
    "img.rotate_left": {
        "fr": "Pivoter l'image de 90° vers la gauche", "en": "Rotate Image 90° Left",
        "de": "Bild um 90° nach links drehen", "es": "Girar la imagen 90° a la izquierda",
    },
    "img.rotate_right": {
        "fr": "Pivoter l'image de 90° vers la droite", "en": "Rotate Image 90° Right",
        "de": "Bild um 90° nach rechts drehen", "es": "Girar la imagen 90° a la derecha",
    },
    "img.mirror_h": {
        "fr": "Miroir horizontal", "en": "Horizontal Mirror",
        "de": "Horizontal spiegeln", "es": "Espejo horizontal",
    },
    "img.mirror_v": {
        "fr": "Miroir vertical", "en": "Vertical Mirror",
        "de": "Vertikal spiegeln", "es": "Espejo vertical",
    },
    "img.invert": {
        "fr": "Inverser les couleurs (négatif)", "en": "Invert colors (negative)",
        "de": "Farben invertieren (Negativ)", "es": "Invertir colores (negativo)",
    },
    "img.material_bg": {
        "fr": "Préréglage d'image :",
        "en": "Image preset:",
        "de": "Bildvoreinstellung:",
        "es": "Preajuste de imagen:",
    },
    "img.material_placeholder": {
        "fr": "Choisir un préréglage…",
        "en": "Choose a preset…",
        "de": "Voreinstellung wählen…",
        "es": "Elegir un preajuste…",
    },
    "img.material_bg_tooltip": {
        "fr": "Préréglage d'image : il règle le fond (donc « Inverser les couleurs »), la luminosité, le contraste, le gamma, la netteté et le tramage. Vous pouvez ensuite tout modifier à la main. Ni la puissance ni la vitesse ne changent (elles restent dans le calque), ni le miroir.\nUne image que vous n'avez jamais retouchée reçoit le préréglage proposé par le matériau du projet.\nPréréglage à fond sombre : le laser éclaircit ce qu'il brûle (négatif activé, les zones claires sont gravées). Préréglage à fond clair : il le noircit (négatif désactivé, les zones sombres sont gravées).\n« + » enregistre vos réglages comme préréglage personnel, sans modifier ceux fournis ; « − » supprime un de vos préréglages.",
        "en": "Image preset: it sets the background (so \"Invert colors\"), brightness, contrast, gamma, sharpness and dithering. You can then change everything by hand. Neither power nor speed change (they stay in the layer), nor the mirror.\nAn image you have never adjusted gets the preset suggested by the project material.\nDark-background preset: the laser lightens what it burns (negative on, light areas are engraved). Light-background preset: it darkens it (negative off, dark areas are engraved).\n\"+\" saves your settings as your own preset, without changing the built-in ones; \"−\" deletes one of your presets.",
        "de": "Bildvoreinstellung: Sie stellt den Untergrund (also „Farben invertieren“), Helligkeit, Kontrast, Gamma, Schärfe und Rasterung ein. Danach können Sie alles von Hand ändern. Leistung und Geschwindigkeit bleiben unverändert (sie liegen in der Ebene), ebenso der Spiegel.\nEin Bild, das Sie nie angepasst haben, erhält die vom Projektmaterial vorgeschlagene Voreinstellung.\nVoreinstellung mit dunklem Untergrund: Der Laser hellt Gebranntes auf (Negativ an, helle Bereiche werden graviert). Voreinstellung mit hellem Untergrund: Er dunkelt es ab (Negativ aus, dunkle Bereiche werden graviert).\n„+“ speichert Ihre Einstellungen als eigene Voreinstellung, ohne die mitgelieferten zu ändern; „−“ löscht eine Ihrer Voreinstellungen.",
        "es": "Preajuste de imagen: ajusta el fondo (y por tanto «Invertir colores»), brillo, contraste, gamma, nitidez y tramado. Después puede cambiarlo todo a mano. No cambian ni la potencia ni la velocidad (quedan en la capa), ni el espejo.\nUna imagen que usted nunca ha retocado recibe el preajuste propuesto por el material del proyecto.\nPreajuste de fondo oscuro: el láser aclara lo que quema (negativo activado, se graban las zonas claras). Preajuste de fondo claro: lo oscurece (negativo desactivado, se graban las zonas oscuras).\n«+» guarda sus ajustes como preajuste propio, sin modificar los incluidos; «−» elimina uno de sus preajustes.",
    },
    "img.mat.wood": {
        "fr": "Bois clair",
        "en": "Light wood",
        "de": "Helles Holz",
        "es": "Madera clara",
    },
    "img.mat.leather": {
        "fr": "Cuir",
        "en": "Leather",
        "de": "Leder",
        "es": "Cuero",
    },
    "img.mat.cork": {
        "fr": "Liège",
        "en": "Cork",
        "de": "Kork",
        "es": "Corcho",
    },
    "img.mat.tile_titanium_white": {
        "fr": "Carrelage blanc + blanc de titane",
        "en": "White tile + titanium white",
        "de": "Weiße Fliese + Titanweiß",
        "es": "Azulejo blanco + blanco de titanio",
    },
    "img.mat.slate": {
        "fr": "Ardoise",
        "en": "Slate",
        "de": "Schiefer",
        "es": "Pizarra",
    },
    "img.mat.aluminium_anodized": {
        "fr": "Aluminium anodisé",
        "en": "Anodized aluminium",
        "de": "Eloxiertes Aluminium",
        "es": "Aluminio anodizado",
    },
    "img.mat.stainless": {
        "fr": "Inox (avec produit de marquage)",
        "en": "Stainless steel (with marking spray)",
        "de": "Edelstahl (mit Markierspray)",
        "es": "Acero inoxidable (con spray de marcado)",
    },
    "img.mat.acrylic_clear": {
        "fr": "Acrylique transparent",
        "en": "Clear acrylic",
        "de": "Klares Acryl",
        "es": "Acrílico transparente",
    },
    "img.mat.acrylic_black": {
        "fr": "Acrylique noir",
        "en": "Black acrylic",
        "de": "Schwarzes Acryl",
        "es": "Acrílico negro",
    },
    "img.mat.glass": {
        "fr": "Verre",
        "en": "Glass",
        "de": "Glas",
        "es": "Vidrio",
    },
    "img.mat.glass_painted_black": {
        "fr": "Verre peint noir",
        "en": "Glass painted black",
        "de": "Schwarz lackiertes Glas",
        "es": "Vidrio pintado de negro",
    },
    "img.mat.tile_black_paint": {
        "fr": "Carrelage blanc peint en noir",
        "en": "White tile painted black",
        "de": "Weiße Fliese, schwarz lackiert",
        "es": "Azulejo blanco pintado de negro",
    },
    "img.mat_save_tip": {
        "fr": "Enregistrer les réglages actuels (fond, négatif, luminosité, contraste, gamma, netteté, tramage) comme préréglage personnel. Les préréglages fournis ne sont jamais modifiés.",
        "en": "Save the current settings (background, negative, brightness, contrast, gamma, sharpness, dithering) as your own preset. The built-in presets are never changed.",
        "de": "Aktuelle Einstellungen (Untergrund, Negativ, Helligkeit, Kontrast, Gamma, Schärfe, Rasterung) als eigene Voreinstellung speichern. Die mitgelieferten Voreinstellungen werden nie geändert.",
        "es": "Guardar los ajustes actuales (fondo, negativo, brillo, contraste, gamma, nitidez, tramado) como preajuste propio. Los preajustes incluidos nunca se modifican.",
    },
    "img.mat_delete_tip": {
        "fr": "Supprimer le préréglage",
        "en": "Delete the preset",
        "de": "Voreinstellung löschen",
        "es": "Eliminar el preajuste",
    },
    "img.mat_save_title": {
        "fr": "Enregistrer le préréglage",
        "en": "Save the preset",
        "de": "Voreinstellung speichern",
        "es": "Guardar el preajuste",
    },
    "img.mat_save_label": {
        "fr": "Nom du préréglage :",
        "en": "Preset name:",
        "de": "Name der Voreinstellung:",
        "es": "Nombre del preajuste:",
    },
    "img.mat_replace_confirm": {
        "fr": "Le préréglage « {name} » existe déjà. Le remplacer ?",
        "en": "The preset \"{name}\" already exists. Replace it?",
        "de": "Die Voreinstellung „{name}“ gibt es schon. Ersetzen?",
        "es": "El preajuste «{name}» ya existe. ¿Reemplazarlo?",
    },
    "img.mat_delete_confirm": {
        "fr": "Supprimer le préréglage « {name} » ? Les réglages actuels de l'image ne changent pas.",
        "en": "Delete the preset \"{name}\"? The current image settings are not changed.",
        "de": "Die Voreinstellung „{name}“ löschen? Die aktuellen Bildeinstellungen bleiben unverändert.",
        "es": "¿Eliminar el preajuste «{name}»? Los ajustes actuales de la imagen no cambian.",
    },
    "img.mat_save_failed": {
        "fr": "Impossible d'enregistrer le préréglage (nom vide ou fichier non accessible en écriture).",
        "en": "Could not save the preset (empty name or file not writable).",
        "de": "Die Voreinstellung konnte nicht gespeichert werden (leerer Name oder Datei nicht beschreibbar).",
        "es": "No se pudo guardar el preajuste (nombre vacío o archivo no escribible).",
    },
    "sep.gain_test_btn": {
        "fr": "Tester l'engraissement du point…",
        "en": 'Test the dot gain…',
        "de": 'Punktzuwachs testen…',
        "es": 'Probar la ganancia de punto…',
    },
    "sep.gain_test_tip": {
        "fr": "Génère dans « Graver » une grille de test à graver sur votre verre, pour trouver la bonne valeur de l'engraissement du point.",
        "en": 'Generates in “Engrave” a test grid to engrave on your glass, to find the right dot gain value.',
        "de": 'Erzeugt in „Gravieren“ ein Testraster für Ihr Glas, um den richtigen Punktzuwachs zu finden.',
        "es": 'Genera en «Grabar» una cuadrícula de prueba para grabar en su vidrio y encontrar el valor correcto de la ganancia de punto.',
    },
    "sep.gain_test_title": {
        "fr": "Test de l'engraissement du point",
        "en": 'Dot gain test',
        "de": 'Punktzuwachs-Test',
        "es": 'Prueba de la ganancia de punto',
    },
    "sep.gain_test_too_big": {
        "fr": "La grille de test ({w:.0f} x {h:.0f} mm) dépasse la surface de travail de la machine ({bed_w:.0f} x {bed_h:.0f} mm).",
        "en": "The test grid ({w:.0f} x {h:.0f} mm) is larger than the machine's work area ({bed_w:.0f} x {bed_h:.0f} mm).",
        "de": "Das Testraster ({w:.0f} x {h:.0f} mm) ist größer als die Arbeitsfläche der Maschine ({bed_w:.0f} x {bed_h:.0f} mm).",
        "es": "La cuadrícula de prueba ({w:.0f} x {h:.0f} mm) supera la superficie de trabajo de la máquina ({bed_w:.0f} x {bed_h:.0f} mm).",
    },
    "sep.gain_test_done": {
        "fr": "La grille est prête (aperçu 2D et console).\n\nGravez-la sur votre verre avec la résolution, la vitesse et la puissance habituelles. Elle comporte une ligne par valeur de l'engraissement (0, 5, 10, 15 et 20, écrites à gauche) et 11 colonnes, de 0 % (peinture intacte) à 100 % (verre dégagé).\n\nPlacez le verre devant la lumière et choisissez la ligne dont les cases passent régulièrement du noir au clair (la case à 50 % doit paraître à mi-chemin). Réglez ensuite « Engraissement du point (%) » sur la valeur de cette ligne.",
        "en": "The grid is ready (2D preview and console).\n\nEngrave it on your glass with your usual resolution, speed and power. It has one row per dot gain value (0, 5, 10, 15 and 20, written on the left) and 11 columns, from 0 % (paint untouched) to 100 % (glass fully cleared).\n\nHold the glass in front of a light and pick the row whose cells go evenly from black to light (the 50 % cell should look halfway). Then set “Dot gain (%)” to that row's value.",
        "de": 'Das Raster ist fertig (2D-Vorschau und Konsole).\n\nGravieren Sie es mit Ihrer üblichen Auflösung, Geschwindigkeit und Leistung auf Ihr Glas. Es hat eine Zeile pro Punktzuwachs-Wert (0, 5, 10, 15 und 20, links geschrieben) und 11 Spalten, von 0 % (Farbe unberührt) bis 100 % (Glas vollständig freigelegt).\n\nHalten Sie das Glas vor eine Lichtquelle und wählen Sie die Zeile, deren Felder gleichmäßig von Schwarz zu Hell übergehen (das 50-%-Feld sollte genau in der Mitte wirken). Stellen Sie dann „Punktzuwachs (%)“ auf den Wert dieser Zeile ein.',
        "es": 'La cuadrícula está lista (vista previa 2D y consola).\n\nGrábela en su vidrio con su resolución, velocidad y potencia habituales. Tiene una fila por valor de ganancia de punto (0, 5, 10, 15 y 20, escritos a la izquierda) y 11 columnas, de 0 % (pintura intacta) a 100 % (vidrio totalmente despejado).\n\nColoque el vidrio frente a la luz y elija la fila cuyas casillas pasan de forma uniforme del negro al claro (la casilla del 50 % debe verse a medio camino). Después ajuste «Ganancia de punto (%)» al valor de esa fila.',
    },
    # --- Sharpness ---
    "img.sharpness": {
        "fr": "Netteté :",
        "en": "Sharpness:",
        "de": "Schärfe:",
        "es": "Nitidez:",
    },
    "img.sharpness_tip": {
        "fr": "Accentue les contours avant le tramage (masque flou) : les petits détails, visages et textes ressortent mieux à la gravure. 0 = aucun effet. Au-delà de 60, des halos peuvent apparaître : vérifiez dans l'aperçu.",
        "en": "Sharpens edges before dithering (unsharp mask): small details, faces and text stand out better when engraved. 0 = no effect. Above 60, halos may appear: check the preview.",
        "de": "Verstärkt die Kanten vor der Rasterung (Unscharf-Maskierung): feine Details, Gesichter und Texte treten beim Gravieren besser hervor. 0 = keine Wirkung. Über 60 können Lichthöfe entstehen: prüfen Sie die Vorschau.",
        "es": "Realza los bordes antes del tramado (máscara de enfoque): los detalles pequeños, rostros y textos destacan mejor al grabar. 0 = sin efecto. Por encima de 60 pueden aparecer halos: compruebe la vista previa.",
    },
    # --- Crop ---
    "img.crop_tip": {
        "fr": "Recadrer l'image", "en": "Crop the image", "de": "Bild zuschneiden", "es": "Recortar la imagen",
    },
    "img.crop_title": {
        "fr": "Recadrer l'image", "en": "Crop the image", "de": "Bild zuschneiden", "es": "Recortar la imagen",
    },
    "img.crop_hint": {
        "fr": "Tracez le cadre à garder. Glissez dans le cadre pour le déplacer, sur un coin ou un bord pour le redimensionner. La taille gravée suit le cadre, à la même échelle.",
        "en": "Draw the frame to keep. Drag inside the frame to move it, on a corner or edge to resize it. The engraved size follows the frame, at the same scale.",
        "de": "Zeichnen Sie den zu behaltenden Rahmen. Im Rahmen ziehen zum Verschieben, an einer Ecke oder Kante zum Ändern der Größe. Die Gravurgröße folgt dem Rahmen im gleichen Maßstab.",
        "es": "Dibuje el marco que se conserva. Arrastre dentro del marco para moverlo, en una esquina o un borde para cambiar su tamaño. El tamaño grabado sigue al marco, a la misma escala.",
    },
    "img.crop_keep_ratio": {
        "fr": "Garder les proportions", "en": "Keep proportions", "de": "Seitenverhältnis beibehalten",
        "es": "Mantener las proporciones",
    },
    "img.crop_whole": {
        "fr": "Toute l'image", "en": "Whole image", "de": "Ganzes Bild", "es": "Toda la imagen",
    },
    "img.crop_trim": {
        "fr": 'Retirer les marges',
        "en": 'Remove margins',
        "de": 'Ränder entfernen',
        "es": 'Quitar los márgenes',
    },
    "img.crop_trim_tip": {
        "fr": "Met le cadre au plus près du dessin, sans les bords vides (blancs) de l'image.",
        "en": 'Fits the frame to the drawing, without the blank (white) edges of the image.',
        "de": 'Legt den Rahmen eng um die Zeichnung, ohne die leeren (weißen) Ränder des Bildes.',
        "es": 'Ajusta el marco al dibujo, sin los bordes vacíos (blancos) de la imagen.',
    },
    "img.crop_size": {
        "fr": "{w} × {h} px", "en": "{w} × {h} px", "de": "{w} × {h} px", "es": "{w} × {h} px",
    },
    "img.crop_format": {
        "fr": "Format :", "en": "Format:", "de": "Format:", "es": "Formato:",
    },
    "img.crop_format_free": {
        "fr": "Libre", "en": "Free", "de": "Frei", "es": "Libre",
    },
    "img.crop_format_image": {
        "fr": "Proportions de l'image", "en": "Image proportions", "de": "Bildproportionen",
        "es": "Proporciones de la imagen",
    },
    "img.crop_format_square": {
        "fr": "Carré 1:1", "en": "Square 1:1", "de": "Quadrat 1:1", "es": "Cuadrado 1:1",
    },
    "img.crop_format_photo": {
        "fr": "3:2 (photo 10 × 15)", "en": "3:2 (4 × 6 in photo)", "de": "3:2 (Foto 10 × 15)",
        "es": "3:2 (foto 10 × 15)",
    },
    "img.crop_format_custom": {
        "fr": "Personnalisé…", "en": "Custom…", "de": "Benutzerdefiniert…", "es": "Personalizado…",
    },
    "img.crop_rotate": {
        "fr": "Pivoter le format", "en": "Rotate the format", "de": "Format drehen", "es": "Girar el formato",
    },
    "img.crop_rotate_tip": {
        "fr": "Passe de paysage à portrait : 4:3 devient 3:4, 16:9 devient 9:16.",
        "en": "Switches between landscape and portrait: 4:3 becomes 3:4, 16:9 becomes 9:16.",
        "de": "Wechselt zwischen Quer- und Hochformat: 4:3 wird 3:4, 16:9 wird 9:16.",
        "es": "Pasa de horizontal a vertical: 4:3 pasa a ser 3:4, 16:9 pasa a ser 9:16.",
    },
    # --- Filters: cartoon effect ---
    "img.filter": {
        "fr": "Appliquer un filtre :", "en": "Apply a filter:", "de": "Filter anwenden:", "es": "Aplicar un filtro:",
    },
    "img.filter_none": {
        "fr": "Aucun", "en": "None", "de": "Keiner", "es": "Ninguno",
    },
    "img.filter_cartoon": {
        "fr": "Effet BD", "en": "Comic effect", "de": "Comic-Effekt", "es": "Efecto cómic",
    },
    "img.filter_charcoal": {
        "fr": "Fusain", "en": "Charcoal", "de": "Kohle", "es": "Carboncillo",
    },
    "img.filter_tip": {
        "fr": "Filtre appliqué à l'image avant le tramage, un seul à la fois. « Effet BD » et « Fusain » ouvrent leurs réglages ; choisir le filtre actif à nouveau permet de les modifier.",
        "en": "Filter applied to the image before dithering, one at a time. \"Comic effect\" and \"Charcoal\" open their settings; choosing the active filter again lets you change them.",
        "de": "Filter, der vor der Rasterung auf das Bild angewendet wird, immer nur einer. „Comic-Effekt“ und „Kohle“ öffnen ihre Einstellungen; den aktiven Filter erneut wählen, um sie zu ändern.",
        "es": "Filtro aplicado a la imagen antes del tramado, uno a la vez. «Efecto cómic» y «Carboncillo» abren sus ajustes; elegir de nuevo el filtro activo permite cambiarlos.",
    },
    "img.charcoal_title": {
        "fr": "Fusain", "en": "Charcoal", "de": "Kohle", "es": "Carboncillo",
    },
    "img.charcoal_intro": {
        "fr": "Transforme l'image en dessin au fusain : traits gras sur les contours, ombres estompées.",
        "en": "Turns the image into a charcoal drawing: bold strokes on the outlines, smudged shadows.",
        "de": "Verwandelt das Bild in eine Kohlezeichnung: kräftige Striche an den Konturen, verwischte Schatten.",
        "es": "Convierte la imagen en un dibujo al carboncillo: trazos gruesos en los contornos, sombras difuminadas.",
    },
    "img.charcoal_radius": {
        "fr": "Rayon du trait", "en": "Stroke radius", "de": "Strichradius", "es": "Radio del trazo",
    },
    "img.charcoal_black": {
        "fr": "Noirceur", "en": "Blackness", "de": "Schwärze", "es": "Negrura",
    },
    "img.charcoal_smudge": {
        "fr": "Estompage", "en": "Smudging", "de": "Verwischen", "es": "Difuminado",
    },
    "img.charcoal_radius_tip": {
        "fr": "Fusain : épaisseur des traits, en mm sur la pièce. Petit rayon : traits fins et détaillés ; grand rayon : traits larges et simplifiés.",
        "en": "Charcoal: stroke thickness, in mm on the piece. Small radius: thin, detailed strokes; large radius: broad, simplified strokes.",
        "de": "Kohle: Strichstärke in mm auf dem Werkstück. Kleiner Radius: feine, detailreiche Striche; großer Radius: breite, vereinfachte Striche.",
        "es": "Carboncillo: grosor de los trazos, en mm sobre la pieza. Radio pequeño: trazos finos y detallados; radio grande: trazos anchos y simplificados.",
    },
    "img.charcoal_black_tip": {
        "fr": "Fusain : intensité du trait. Bas : crayon pâle et fin ; haut : fusain gras et très noir.",
        "en": "Charcoal: stroke intensity. Low: pale, thin pencil; high: bold, very black charcoal.",
        "de": "Kohle: Intensität des Strichs. Niedrig: blasser, feiner Bleistift; hoch: kräftige, tiefschwarze Kohle.",
        "es": "Carboncillo: intensidad del trazo. Bajo: lápiz pálido y fino; alto: carboncillo grueso y muy negro.",
    },
    "img.charcoal_smudge_tip": {
        "fr": "Fusain : part des tons de la photo qui remplit les ombres, comme un fusain passé au doigt. 0 % : traits seuls sur fond blanc ; haut : plus de modelé.",
        "en": "Charcoal: share of the photo's tones that fills the shadows, like charcoal rubbed with a finger. 0%: strokes only on a white background; high: more shading.",
        "de": "Kohle: Anteil der Fototöne, der die Schatten füllt, wie mit dem Finger verwischte Kohle. 0 %: nur Striche auf weißem Grund; hoch: mehr Schattierung.",
        "es": "Carboncillo: parte de los tonos de la foto que rellena las sombras, como un carboncillo difuminado con el dedo. 0 %: solo trazos sobre fondo blanco; alto: más sombreado.",
    },
    "img.cartoon_title": {
        "fr": "Effet BD", "en": "Comic effect", "de": "Comic-Effekt", "es": "Efecto cómic",
    },
    "img.cartoon_intro": {
        "fr": "Noircit le bord des traits pour donner un effet Bande Dessinée.",
        "en": "Darkens the edges of lines to give a comic book effect.",
        "de": "Schwärzt die Ränder der Linien für einen Comic-Effekt.",
        "es": "Oscurece el borde de los trazos para dar un efecto de cómic.",
    },
    "img.cartoon_radius": {
        "fr": "Rayon du masque", "en": "Mask radius", "de": "Maskenradius", "es": "Radio de la máscara",
    },
    "img.cartoon_black": {
        "fr": "Pourcentage de noir", "en": "Percent black", "de": "Schwarzanteil", "es": "Porcentaje de negro",
    },
    "img.cartoon_radius_tip": {
        "fr": "Effet bande dessinée : noircit le bord des traits. Rayon du masque, en mm sur la pièce : la zone à laquelle chaque point est comparé. Petit rayon : traits fins ; grand rayon : traits épais et aplats noirs.",
        "en": "Comic effect: darkens the edges of lines. Mask radius, in mm on the piece: the area each point is compared with. Small radius: thin lines; large radius: thick lines and black areas.",
        "de": "Comic-Effekt: schwärzt die Ränder der Linien. Maskenradius in mm auf dem Werkstück: der Bereich, mit dem jeder Punkt verglichen wird. Kleiner Radius: feine Linien; großer Radius: dicke Linien und schwarze Flächen.",
        "es": "Efecto cómic: oscurece el borde de los trazos. Radio de la máscara, en mm sobre la pieza: la zona con la que se compara cada punto. Radio pequeño: trazos finos; radio grande: trazos gruesos y zonas negras.",
    },
    "img.cartoon_black_tip": {
        "fr": "Effet bande dessinée : part de l'image qui devient noire (les points les plus sombres par rapport à leur voisinage). Plus haut : plus de noir autour des traits.",
        "en": "Comic effect: share of the image that turns black (the points darkest compared with their surroundings). Higher: more black around the lines.",
        "de": "Comic-Effekt: Anteil des Bildes, der schwarz wird (die im Vergleich zur Umgebung dunkelsten Punkte). Höher: mehr Schwarz um die Linien.",
        "es": "Efecto cómic: parte de la imagen que se vuelve negra (los puntos más oscuros respecto a su entorno). Más alto: más negro alrededor de los trazos.",
    },
    # --- Original image size ---
    "image.natural_size": {
        "fr": "Image insérée à sa taille d'origine : {w:.1f} x {h:.1f} mm ({dpi:.0f} DPI).",
        "en": "Image inserted at its original size: {w:.1f} x {h:.1f} mm ({dpi:.0f} DPI).",
        "de": "Bild in Originalgröße eingefügt: {w:.1f} x {h:.1f} mm ({dpi:.0f} DPI).",
        "es": "Imagen insertada a su tamaño original: {w:.1f} x {h:.1f} mm ({dpi:.0f} DPI).",
    },
    "image.margins_title": {
        "fr": 'Marges vides',
        "en": 'Blank margins',
        "de": 'Leere Ränder',
        "es": 'Márgenes vacíos',
    },
    "image.margins_question": {
        "fr": 'Cette image a des bords vides autour du dessin. Que faut-il importer ?\n\nLe choix reste modifiable avec « Recadrer ».',
        "en": 'This image has blank edges around the drawing. What should be imported?\n\nYou can change this later with “Crop”.',
        "de": 'Dieses Bild hat leere Ränder um die Zeichnung. Was soll importiert werden?\n\nDie Wahl lässt sich später mit „Zuschneiden“ ändern.',
        "es": 'Esta imagen tiene bordes vacíos alrededor del dibujo. ¿Qué desea importar?\n\nPuede cambiarlo después con «Recortar».',
    },
    "image.margins_trim": {
        "fr": 'Le dessin seul : {w:.1f} x {h:.1f} mm',
        "en": 'The drawing only: {w:.1f} x {h:.1f} mm',
        "de": 'Nur die Zeichnung: {w:.1f} x {h:.1f} mm',
        "es": 'Solo el dibujo: {w:.1f} x {h:.1f} mm',
    },
    "image.margins_keep": {
        "fr": 'Toute la page : {w:.1f} x {h:.1f} mm',
        "en": 'The whole page: {w:.1f} x {h:.1f} mm',
        "de": 'Die ganze Seite: {w:.1f} x {h:.1f} mm',
        "es": 'Toda la página: {w:.1f} x {h:.1f} mm',
    },
    "image.margins_reduced": {
        "fr": '(réduit au plateau)',
        "en": '(reduced to the bed)',
        "de": '(auf die Arbeitsfläche verkleinert)',
        "es": '(reducido a la mesa)',
    },
    "image.natural_size_fit": {
        "fr": "Image réduite pour tenir dans la zone de travail : {w:.1f} x {h:.1f} mm (taille d'origine : {ow:.0f} x {oh:.0f} mm, {dpi:.0f} DPI).",
        "en": "Image reduced to fit the work area: {w:.1f} x {h:.1f} mm (original size: {ow:.0f} x {oh:.0f} mm, {dpi:.0f} DPI).",
        "de": "Bild verkleinert, um in den Arbeitsbereich zu passen: {w:.1f} x {h:.1f} mm (Originalgröße: {ow:.0f} x {oh:.0f} mm, {dpi:.0f} DPI).",
        "es": "Imagen reducida para caber en la zona de trabajo: {w:.1f} x {h:.1f} mm (tamaño original: {ow:.0f} x {oh:.0f} mm, {dpi:.0f} DPI).",
    },
    "img.reset": {
        "fr": "Réinitialiser les réglages de l'image", "en": "Reset image settings",
        "de": "Bildeinstellungen zurücksetzen", "es": "Restablecer ajustes de imagen",
    },
    "img.brightness": {"fr": "Luminosité :", "en": "Brightness:", "de": "Helligkeit:", "es": "Brillo:"},
    "img.contrast": {"fr": "Contraste :", "en": "Contrast:", "de": "Kontrast:", "es": "Contraste:"},
    "img.gamma": {"fr": "Gamma :", "en": "Gamma:", "de": "Gamma:", "es": "Gamma:"},
    "img.algorithm": {"fr": "Algorithme :", "en": "Algorithm:", "de": "Algorithmus:", "es": "Algoritmo:"},
    # Displayed names of the ditherings (image.dithering.algorithm_label): the original French name remains the value
    # saved in projects, preferences and materials; change only the shown text here.
    "img.algo.sierra_lite": {
        "fr": "Sierra Lite (rapide)", "en": "Sierra Lite (fast)",
        "de": "Sierra Lite (schnell)", "es": "Sierra Lite (rápido)",
    },
    "img.algo.bayer2": {
        "fr": "Bayer 2x2 (ordonné)", "en": "Bayer 2x2 (ordered)",
        "de": "Bayer 2x2 (geordnet)", "es": "Bayer 2x2 (ordenado)",
    },
    "img.algo.bayer4": {
        "fr": "Bayer 4x4 (ordonné)", "en": "Bayer 4x4 (ordered)",
        "de": "Bayer 4x4 (geordnet)", "es": "Bayer 4x4 (ordenado)",
    },
    "img.algo.bayer8": {
        "fr": "Bayer 8x8 (ordonné)", "en": "Bayer 8x8 (ordered)",
        "de": "Bayer 8x8 (geordnet)", "es": "Bayer 8x8 (ordenado)",
    },
    "img.algo.threshold": {
        "fr": "Seuil simple (binaire)", "en": "Simple threshold (binary)",
        "de": "Einfacher Schwellenwert (binär)", "es": "Umbral simple (binario)",
    },
    "img.algo.grayscale": {
        "fr": "Niveaux de gris", "en": "Grayscale", "de": "Graustufen", "es": "Escala de grises",
    },
    "img.resolution": {"fr": "Résolution :", "en": "Resolution:", "de": "Auflösung:", "es": "Resolución:"},
    "img.mode_lmm": {
        "fr": "Lignes / mm", "en": "Lines / mm", "de": "Linien / mm", "es": "Líneas / mm",
    },
    "img.mode_focal": {
        "fr": "Focale laser (spot)", "en": "Laser Focal (spot)",
        "de": "Laserfokus (Spot)", "es": "Focal láser (spot)",
    },
    "img.configure_focal": {
        "fr": "Configurer la focale du laser >", "en": "Configure laser focal >",
        "de": "Laserfokus konfigurieren >", "es": "Configurar focal del láser >",
    },
    "img.compare_algos": {
        "fr": "Algorithme de tramage",
        "en": "Dithering Algorithm",
        "de": "Rasteralgorithmus",
        "es": "Algoritmo de tramado",
    },
    "img.show_original": {
        "fr": "Afficher l'originale", "en": "Show Original",
        "de": "Original anzeigen", "es": "Mostrar el original",
    },
    "img.as_is": {
        "fr": "Image déjà tramée (graver telle quelle)",
        "en": "Already dithered image (engrave as is)",
        "de": "Bereits gerastertes Bild (unverändert gravieren)",
        "es": "Imagen ya tramada (grabar tal cual)",
    },
    "img.as_is_tip": {
        "fr": "Pour une image déjà tramée par Image-R ou un autre logiciel : pas de tons, de netteté ni de nouveau tramage ; l'image est mise à l'échelle au plus proche voisin puis seuillée. À l'activation, la résolution est calée sur les pixels de l'image (1 pixel = 1 ligne de gravure), d'après la taille issue des DPI du fichier.",
        "en": "For an image already dithered by Image-R or other software: no tones, sharpness or new dithering; the image is scaled with nearest neighbour then thresholded. When enabled, the resolution is matched to the image pixels (1 pixel = 1 engraving line), from the size given by the file's DPI.",
        "de": "Für ein bereits mit Image-R oder anderer Software gerastertes Bild: keine Tonwerte, Schärfe oder erneute Rasterung; das Bild wird per Nearest-Neighbor skaliert und dann binarisiert. Beim Aktivieren wird die Auflösung an die Bildpixel angepasst (1 Pixel = 1 Gravurlinie), ausgehend von der Größe aus den DPI der Datei.",
        "es": "Para una imagen ya tramada con Image-R u otro programa: sin tonos, nitidez ni nuevo tramado; la imagen se escala por vecino más próximo y se umbraliza. Al activarlo, la resolución se ajusta a los píxeles de la imagen (1 píxel = 1 línea de grabado), según el tamaño dado por los DPI del archivo.",
    },
    "image.as_is_not_binary": {
        "fr": "Cette image n'est pas en noir et blanc : gravée telle quelle, elle sera seuillée (gris clair → blanc, gris foncé → noir). Décochez « Image déjà tramée » pour la tramer.",
        "en": "This image is not black and white: engraved as is, it will be thresholded (light grey → white, dark grey → black). Uncheck \"Already dithered image\" to dither it.",
        "de": "Dieses Bild ist nicht schwarzweiß: unverändert graviert wird es binarisiert (helles Grau → Weiß, dunkles Grau → Schwarz). Deaktivieren Sie \"Bereits gerastertes Bild\", um es zu rastern.",
        "es": "Esta imagen no es en blanco y negro: grabada tal cual se umbralizará (gris claro → blanco, gris oscuro → negro). Desmarque \"Imagen ya tramada\" para tramarla.",
    },
    "img.show_original_tip": {
        "fr": "Afficher la photo avec ses réglages (luminosité, contraste, gamma, netteté, filtre), sans le négatif "
              "ni le tramage.",
        "en": "Show the photo with its adjustments (brightness, contrast, gamma, sharpness, filter), without the "
              "negative or the dithering.",
        "de": "Das Foto mit seinen Einstellungen (Helligkeit, Kontrast, Gamma, Schärfe, Filter) anzeigen, ohne "
              "Negativ und Rasterung.",
        "es": "Mostrar la foto con sus ajustes (brillo, contraste, gamma, nitidez, filtro), sin el negativo ni el "
              "tramado.",
    },
    "img.compare_algos_tip": {
        "fr": "Comparer les algorithmes de tramage : une vignette de l'image chargée par algorithme, "
              "avec les réglages actuels (luminosité, contraste, gamma, netteté, négatif). "
              "Cliquer sur une vignette choisit cet algorithme.",
        "en": "Compare dithering algorithms: one thumbnail of the loaded image per algorithm, "
              "with the current settings (brightness, contrast, gamma, sharpness, negative). "
              "Click a thumbnail to select that algorithm.",
        "de": "Rasteralgorithmen vergleichen: eine Miniatur des geladenen Bildes pro Algorithmus, "
              "mit den aktuellen Einstellungen (Helligkeit, Kontrast, Gamma, Schärfe, Negativ). "
              "Ein Klick auf eine Miniatur wählt diesen Algorithmus.",
        "es": "Comparar algoritmos de tramado: una miniatura de la imagen cargada por algoritmo, "
              "con los ajustes actuales (brillo, contraste, gamma, nitidez, negativo). "
              "Hacer clic en una miniatura selecciona ese algoritmo.",
    },
    "preview.display_box": {"fr": "Affichage", "en": "Display", "de": "Anzeige", "es": "Visualización"},
    "preview.simulate_speed_tip": {
        "fr": "Durée de la simulation : {seconds} s (cliquer pour changer). Une durée longue laisse le temps de vérifier l'ordre de coupe.",
        "en": "Simulation length: {seconds} s (click to change). A longer run lets you check the cutting order.",
        "de": "Dauer der Simulation: {seconds} s (zum Ändern klicken). Eine längere Dauer erleichtert die Prüfung der Schnittreihenfolge.",
        "es": "Duración de la simulación: {seconds} s (clic para cambiar). Una duración larga permite revisar el orden de corte.",
    },
    "preview.simulate_tip": {
        "fr": "Simuler : rejoue le parcours du laser dans l'ordre du G-Code, avant de lancer la gravure",
        "en": "Simulate: replays the laser path in G-Code order, before starting the job",
        "de": "Simulieren: spielt den Laserweg in der Reihenfolge des G-Codes ab, vor dem Start",
        "es": "Simular: reproduce el recorrido del láser en el orden del G-Code, antes de lanzar el trabajo",
    },
    "preview.generation_box": {"fr": "Génération", "en": "Generation", "de": "Erzeugung", "es": "Generación"},
    "preview.material_label": {
        "fr": "Matériau :",
        "en": "Material:",
        "de": "Material:",
        "es": "Material:",
    },
    "preview.material_tip": {
        "fr": "Profil matériau, choisi dans « Préparer » ou « Configurer » : l'aperçu montre la gravure avec ses couleurs (tons seulement, pas une simulation physique).",
        "en": "Material profile, chosen in “Prepare” or “Configure”: the preview shows the engraving in its colors (tones only, not a physical simulation).",
        "de": "Materialprofil, gewählt in „Vorbereiten“ oder „Konfigurieren“: Die Vorschau zeigt die Gravur in seinen Farben (nur Töne, keine physikalische Simulation).",
        "es": "Perfil de material, elegido en «Preparar» o «Configurar»: la vista previa muestra el grabado con sus colores (solo tonos, no es una simulación física).",
    },
    "preview.flip": {
        "fr": "Inverser l'aperçu", "en": "Flip Preview",
        "de": "Vorschau spiegeln", "es": "Invertir vista previa",
    },
    "preview.flip_tip": {
        "fr": "Inverser l'aperçu de l'image (si l'image gravée apparaît retournée).",
        "en": "Flip the image preview (if the engraved image appears reversed).",
        "de": "Bildvorschau spiegeln (wenn das Bild beim Gravieren falsch herum erscheint).",
        "es": "Invertir la vista previa de la imagen (si la imagen grabada aparece invertida).",
    },
    "preview.negative": {
        "fr": "Aperçu en négatif", "en": "Negative Preview",
        "de": "Negative Vorschau", "es": "Vista previa negativa",
    },
    "preview.negative_tip": {
        "fr": "Inverse l'aperçu : les zones gravées apparaissent claires, les zones non gravées foncées. Décochée, l'aperçu montre la pièce telle qu'elle sortira (brûlure de la matière choisie).",
        "en": "Inverts the preview: engraved areas appear light, non-engraved areas dark. Unchecked, the preview shows the piece as it will come out (burn of the chosen material).",
        "de": "Kehrt die Vorschau um: gravierte Bereiche erscheinen hell, nicht gravierte dunkel. Ohne Haken zeigt die Vorschau das Werkstück so, wie es herauskommt (Brandfarbe des gewählten Materials).",
        "es": "Invierte la vista previa: las zonas grabadas aparecen claras y las no grabadas oscuras. Sin marcar, la vista previa muestra la pieza tal como saldrá (quemado del material elegido).",
    },
    "preview.hide_rapid": {
        "fr": "Masquer les déplacements rapides", "en": "Hide Rapid Moves",
        "de": "Eilgänge ausblenden", "es": "Ocultar movimientos rápidos",
    },
    "preview.hide_rapid_tip": {
        "fr": "Masquer les déplacements rapides G0 (laser éteint) dans l'aperçu.",
        "en": "Hide rapid G0 moves (laser off) in the preview.",
        "de": "Schnelle G0-Bewegungen (Laser aus) in der Vorschau ausblenden.",
        "es": "Ocultar los movimientos rápidos G0 (láser apagado) en la vista previa.",
    },
    # --- Image processing ---
    "image.focal_info": {
        "fr": "Focale : {focal:.3f} mm  →  {lmm:.2f} lignes/mm  (≈ {dpi:.0f} DPI)",
        "en": "Focal length: {focal:.3f} mm  →  {lmm:.2f} lines/mm  (≈ {dpi:.0f} DPI)",
        "de": "Fokus: {focal:.3f} mm  →  {lmm:.2f} Linien/mm  (≈ {dpi:.0f} DPI)",
        "es": "Focal: {focal:.3f} mm  →  {lmm:.2f} líneas/mm  (≈ {dpi:.0f} DPI)",
    },
    "image.quality_too_fine": {
        "fr": "trop fin (risque de surgravure)",
        "en": "too fine (risk of overburning)",
        "de": "zu fein (Risiko von Überbrennen)",
        "es": "demasiado fino (riesgo de sobregrabado)",
    },
    "image.quality_fine": {
        "fr": "fin (surgravure probable)",
        "en": "fine (overburning likely)",
        "de": "fein (Überbrennen wahrscheinlich)",
        "es": "fino (probable sobregrabado)",
    },
    "image.quality_fine_ok": {
        "fr": "fin mais correct",
        "en": "fine but acceptable",
        "de": "fein, aber akzeptabel",
        "es": "fino pero correcto",
    },
    "image.quality_recommended": {
        "fr": "zone recommandée",
        "en": "recommended range",
        "de": "empfohlener Bereich",
        "es": "zona recomendada",
    },
    "image.quality_coarse": {
        "fr": "grossier mais correct",
        "en": "coarse but acceptable",
        "de": "grob, aber akzeptabel",
        "es": "grueso pero correcto",
    },
    "image.quality_result": {
        "fr": "Écart : {spacing:.3f} mm ({ratio:.1f}× la focale) — {quality}",
        "en": "Spacing: {spacing:.3f} mm ({ratio:.1f}× focal length) — {quality}",
        "de": "Abstand: {spacing:.3f} mm ({ratio:.1f}× Fokus) — {quality}",
        "es": "Separación: {spacing:.3f} mm ({ratio:.1f}× el focal) — {quality}",
    },
    "image.open_title": {
        "fr": "Ouvrir une image",
        "en": "Open Image",
        "de": "Bild öffnen",
        "es": "Abrir imagen",
    },
    "image.file_filter": {
        "fr": "Images (*.png *.jpg *.jpeg *.bmp)",
        "en": "Images (*.png *.jpg *.jpeg *.bmp)",
        "de": "Bilder (*.png *.jpg *.jpeg *.bmp)",
        "es": "Imágenes (*.png *.jpg *.jpeg *.bmp)",
    },
    # Images the editor import can open (plugin_api.image_file_filter: {patterns} = *.png *.jpg…)
    "image.files_filter": {
        "fr": "Images ({patterns})",
        "en": "Images ({patterns})",
        "de": "Bilder ({patterns})",
        "es": "Imágenes ({patterns})",
    },
    "image.delete_title": {
        "fr": "Supprimer l'image",
        "en": "Delete Image",
        "de": "Bild löschen",
        "es": "Eliminar imagen",
    },
    "image.delete_question": {
        "fr": "Supprimer l'image chargée ? Cette action est irréversible "
              "(il faudra la recharger).",
        "en": "Delete the loaded image? This action cannot be undone "
              "(you will have to load it again).",
        "de": "Geladenes Bild löschen? Dieser Vorgang kann nicht rückgängig "
              "gemacht werden (Sie müssen es erneut laden).",
        "es": "¿Eliminar la imagen cargada? Esta acción no se puede deshacer "
              "(tendrás que cargarla de nuevo).",
    },
    "image.deleted": {
        "fr": "Image supprimée.",
        "en": "Image deleted.",
        "de": "Bild gelöscht.",
        "es": "Imagen eliminada.",
    },
    "image.loaded": {
        "fr": "Image chargée : {path}",
        "en": "Image loaded: {path}",
        "de": "Bild geladen: {path}",
        "es": "Imagen cargada: {path}",
    },
    "image.error_title": {
        "fr": "Erreur",
        "en": "Error",
        "de": "Fehler",
        "es": "Error",
    },
    "image.load_error": {
        "fr": "Impossible de charger l'image :\n{error}",
        "en": "Unable to load the image:\n{error}",
        "de": "Das Bild konnte nicht geladen werden:\n{error}",
        "es": "No se puede cargar la imagen:\n{error}",
    },
    "image.compare_dialog_title": {
        "fr": "Comparaison des algorithmes de tramage",
        "en": "Dithering Algorithm Comparison",
        "de": "Vergleich der Rasteralgorithmen",
        "es": "Comparación de algoritmos de tramado",
    },

    # --- "Vectorisation d'image" (image vectorization) tab (built-in PNG/JPEG → SVG converter) ---
    "png2svg.tab_title": {
        "fr": "Vectorisation d'image", "en": "Image Vectorization",
        "de": "Bildvektorisierung", "es": "Vectorización de imagen",
    },
    "png2svg.open_image": {
        "fr": "Ouvrir une image…", "en": "Open image…",
        "de": "Bild öffnen…", "es": "Abrir imagen…",
    },
    "png2svg.export_svg": {
        "fr": "Exporter en SVG…", "en": "Export as SVG…",
        "de": "Als SVG exportieren…", "es": "Exportar como SVG…",
    },
    "png2svg.send_to_vector": {
        "fr": "Envoyer vers l'éditeur vectoriel", "en": "Send to vector editor",
        "de": "An den Vektoreditor senden", "es": "Enviar al editor vectorial",
    },
    "png2svg.settings": {
        "fr": "Réglages", "en": "Settings", "de": "Einstellungen", "es": "Ajustes",
    },
    "png2svg.mode": {
        "fr": "Mode", "en": "Mode", "de": "Modus", "es": "Modo",
    },
    "png2svg.mode_bw": {
        "fr": "Noir & blanc", "en": "Black & white",
        "de": "Schwarz-weiß", "es": "Blanco y negro",
    },
    "png2svg.mode_color": {
        "fr": "Couleur", "en": "Color", "de": "Farbe", "es": "Color",
    },
    "png2svg.render_mode": {
        "fr": "Rendu", "en": "Render", "de": "Darstellung", "es": "Render",
    },
    "png2svg.render_fill": {
        "fr": "Remplissage (gravure)", "en": "Fill (engraving)",
        "de": "Füllung (Gravur)", "es": "Relleno (grabado)",
    },
    "png2svg.render_outline": {
        "fr": "Contour (découpe)", "en": "Outline (cutting)",
        "de": "Kontur (Schneiden)", "es": "Contorno (corte)",
    },
    "png2svg.centerline": {
        "fr": "Ligne centrale (évite le doublage des traits)",
        "en": "Centerline (avoids doubled lines)",
        "de": "Mittellinie (vermeidet doppelte Linien)",
        "es": "Línea central (evita líneas duplicadas)",
    },
    "png2svg.stroke_width": {
        "fr": "Épaisseur de trait", "en": "Stroke width",
        "de": "Strichstärke", "es": "Grosor de línea",
    },
    "png2svg.fill_threshold": {
        "fr": "Seuil remplissage plein (px)", "en": "Solid-fill threshold (px)",
        "de": "Schwelle für Vollfüllung (px)", "es": "Umbral de relleno sólido (px)",
    },
    "png2svg.threshold": {
        "fr": "Seuil", "en": "Threshold", "de": "Schwellenwert", "es": "Umbral",
    },
    "png2svg.auto_threshold": {
        "fr": "Seuil automatique", "en": "Auto threshold",
        "de": "Automatischer Schwellenwert", "es": "Umbral automático",
    },
    "png2svg.invert": {
        "fr": "Inverser", "en": "Invert", "de": "Invertieren", "es": "Invertir",
    },
    "png2svg.smoothing": {
        "fr": "Lissage", "en": "Smoothing", "de": "Glättung", "es": "Suavizado",
    },
    "png2svg.simplify": {
        "fr": "Simplification", "en": "Simplify",
        "de": "Vereinfachung", "es": "Simplificación",
    },
    "png2svg.min_area": {
        "fr": "Aire minimale", "en": "Minimum area",
        "de": "Mindestfläche", "es": "Área mínima",
    },
    "png2svg.n_colors": {
        "fr": "Nombre de couleurs", "en": "Number of colors",
        "de": "Anzahl Farben", "es": "Número de colores",
    },
    "png2svg.output_size": {
        "fr": "Dimension de sortie", "en": "Output size",
        "de": "Ausgabegröße", "es": "Tamaño de salida",
    },
    "png2svg.width": {
        "fr": "Largeur", "en": "Width", "de": "Breite", "es": "Ancho",
    },
    "png2svg.height": {
        "fr": "Hauteur", "en": "Height", "de": "Höhe", "es": "Alto",
    },
    "png2svg.unit": {
        "fr": "Unité", "en": "Unit", "de": "Einheit", "es": "Unidad",
    },
    "png2svg.keep_aspect_ratio": {
        "fr": "Conserver les proportions", "en": "Keep aspect ratio",
        "de": "Seitenverhältnis beibehalten", "es": "Mantener proporciones",
    },
    "png2svg.original": {
        "fr": "Image originale", "en": "Original image",
        "de": "Originalbild", "es": "Imagen original",
    },
    "png2svg.svg_preview": {
        "fr": "Aperçu SVG", "en": "SVG preview",
        "de": "SVG-Vorschau", "es": "Vista previa SVG",
    },
    "png2svg.paths_count": {
        "fr": "{n} chemin(s) généré(s)", "en": "{n} path(s) generated",
        "de": "{n} Pfad(e) erzeugt", "es": "{n} trayecto(s) generado(s)",
    },
    "png2svg.no_image": {
        "fr": "Aucune image chargée", "en": "No image loaded",
        "de": "Kein Bild geladen", "es": "Ninguna imagen cargada",
    },
    "png2svg.no_image_clipboard": {
        "fr": "Aucune image dans le presse-papiers",
        "en": "No image in clipboard",
        "de": "Kein Bild in der Zwischenablage",
        "es": "No hay ninguna imagen en el portapapeles",
    },
    "png2svg.export_success": {
        "fr": "SVG exporté avec succès", "en": "SVG exported successfully",
        "de": "SVG erfolgreich exportiert", "es": "SVG exportado con éxito",
    },
    "png2svg.zoom_in": {
        "fr": "Zoom +", "en": "Zoom in", "de": "Vergrößern", "es": "Acercar",
    },
    "png2svg.zoom_out": {
        "fr": "Zoom −", "en": "Zoom out", "de": "Verkleinern", "es": "Alejar",
    },
    "png2svg.zoom_fit": {
        "fr": "Ajuster", "en": "Fit", "de": "Einpassen", "es": "Ajustar",
    },
    "png2svg.fullscreen_title": {
        "fr": "Vectorisation d'image — plein écran", "en": "Image vectorization — full screen",
        "de": "Bildvektorisierung — Vollbild", "es": "Vectorización de imagen — pantalla completa",
    },
    "png2svg.close_fullscreen": {
        "fr": "✕ Fermer le plein écran (retour à la fenêtre normale)",
        "en": "✕ Exit full screen (return to normal window)",
        "de": "✕ Vollbild schließen (zum normalen Fenster zurückkehren)",
        "es": "✕ Cerrar pantalla completa (volver a la ventana normal)",
    },
# --- Color Separation ---
    "sep.tab_title": {
        "fr": "Séparation couleur / verre", "en": "Color / glass separation",
        "de": "Farbtrennung / Glas", "es": "Separación de color / vidrio",
    },
    "sep.plate_title": {
        "fr": "Plaque de verre", "en": "Glass plate",
        "de": "Glasplatte", "es": "Placa de vidrio",
    },
    "sep.width": {"fr": "Largeur (mm) :", "en": "Width (mm):", "de": "Breite (mm):", "es": "Ancho (mm):"},
    "sep.height": {"fr": "Hauteur (mm) :", "en": "Height (mm):", "de": "Höhe (mm):", "es": "Alto (mm):"},
    "sep.print_dpi": {
        "fr": "Résolution d'impression (DPI) :",
        "en": 'Print resolution (DPI):',
        "de": 'Druckauflösung (DPI):',
        "es": 'Resolución de impresión (DPI):',
    },
    "sep.framing": {"fr": "Cadrage :", "en": "Framing:", "de": "Ausschnitt:", "es": "Encuadre:"},
    "sep.crop_fit": {"fr": "Recadrer", "en": "Crop to fit", "de": "Zuschneiden", "es": "Recortar"},
    "sep.stretch": {"fr": "Étirer", "en": "Stretch", "de": "Strecken", "es": "Estirar"},
    "sep.black_layer_title": {
        "fr": "Calque noir (gravure)", "en": "Black layer (engraving)",
        "de": "Schwarze Ebene (Gravur)", "es": "Capa negra (grabado)",
    },
    "sep.color_layer_title": {
        "fr": "Calque couleur (impression)", "en": "Color layer (print)",
        "de": "Farbebene (Druck)", "es": "Capa de color (impresión)",
    },
    "sep.support_medium": {"fr": "Support :", "en": "Medium:", "de": "Medium:", "es": "Soporte:"},
    "sep.transparent_film": {"fr": "Film transparent", "en": "Transparent film", "de": "Klarsichtfolie", "es": "Película transparente"},
    "sep.tracing_paper": {"fr": "Papier calque", "en": "Tracing paper", "de": "Transparentpapier", "es": "Papel vegetal"},
    "sep.custom": {"fr": "Personnalisé", "en": "Custom", "de": "Benutzerdefiniert", "es": "Personalizado"},
    "sep.saturation": {
        "fr": 'Saturation (%) :',
        "en": 'Saturation (%):',
        "de": 'Sättigung (%):',
        "es": 'Saturación (%):',
    },
    "sep.lightness": {
        "fr": 'Clarté (%) :',
        "en": 'Lightness (%):',
        "de": 'Helligkeit (%):',
        "es": 'Claridad (%):',
    },
    "sep.mirror_print": {
        "fr": 'Imprimer en miroir',
        "en": 'Print mirrored',
        "de": 'Gespiegelt drucken',
        "es": 'Imprimir en espejo',
    },
    "sep.backlight_title": {
        "fr": 'Simulation du rétroéclairage',
        "en": 'Backlight simulation',
        "de": 'Simulation der Hintergrundbeleuchtung',
        "es": 'Simulación de la retroiluminación',
    },
    "sep.light_diffusion": {"fr": "Diffusion de la lumière (mm) :", "en": "Light diffusion (mm):", "de": "Lichtstreuung (mm):", "es": "Difusión de luz (mm):"},
    "sep.backlight_intensity": {
        "fr": 'Intensité (%) :',
        "en": 'Intensity (%):',
        "de": 'Intensität (%):',
        "es": 'Intensidad (%):',
    },
    "sep.export_btn": {
        "fr": "Exporter les fichiers d'impression…",
        "en": 'Export the print files…',
        "de": 'Druckdateien exportieren…',
        "es": 'Exportar los archivos de impresión…',
    },
    "sep.tab_original": {"fr": "Original", "en": "Original", "de": "Original", "es": "Original"},
    "sep.tab_engraving": {
        "fr": 'Gravure',
        "en": 'Engraving',
        "de": 'Gravur',
        "es": 'Grabado',
    },
    "sep.tab_print": {
        "fr": 'Impression',
        "en": 'Print',
        "de": 'Druck',
        "es": 'Impresión',
    },
    "sep.tab_simulation": {"fr": "Simulation", "en": "Simulation", "de": "Simulation", "es": "Simulación"},
    "sep.no_image_loaded": {"fr": "Ouvrez d'abord une image.", "en": "Open an image first.", "de": "Öffnen Sie zuerst ein Bild.", "es": "Abra primero una imagen."},
    "sep.export_folder": {"fr": "Dossier d'exportation", "en": "Export Folder", "de": "Exportordner", "es": "Carpeta de exportación"},
    "sep.files_created": {"fr": "Fichiers créés :", "en": "Files created:", "de": "Erstellte Dateien:", "es": "Archivos creados:"},
    "sep.pdf_too_large": {
        "fr": "Le PDF n'a pas été créé : la plaque ne tient pas sur une feuille A4.",
        "en": "The PDF was not created: the plate does not fit on an A4 sheet.",
        "de": "Das PDF wurde nicht erstellt: Die Platte passt nicht auf ein A4-Blatt.",
        "es": "No se creó el PDF: la placa no cabe en una hoja A4.",
    },
    "sep.export_complete": {
        "fr": "Exportation terminée",
        "en": "Export Complete",
        "de": "Export abgeschlossen",
        "es": "Exportación terminada",
    },
    # --- Color Separation: keys added for the PyQt version (paste before the final "}" of TRANSLATIONS) ---
    "sep.black_info": {
        "fr": "Luminosité, contraste, gamma, tramage, négatif, miroir et résolution (spot laser) se règlent sur l'image « Séparation » du canevas de « Préparer », comme pour toute photo.",
        "en": 'Brightness, contrast, gamma, dithering, negative, mirror and resolution (laser spot) are set on the “Separation” image of the “Prepare” canvas, as for any photo.',
        "de": 'Helligkeit, Kontrast, Gamma, Rasterung, Negativ, Spiegelung und Auflösung (Laser-Spot) werden wie bei jedem Foto am Bild „Trennung“ auf der Arbeitsfläche von „Vorbereiten“ eingestellt.',
        "es": 'El brillo, contraste, gamma, tramado, negativo, espejo y resolución (punto láser) se ajustan en la imagen «Separación» del lienzo de «Preparar», como en cualquier foto.',
    },
    "sep.engrave_dpi": {
        "fr": "Résolution de gravure : {dpi} DPI (celle de l'image « Séparation » du canevas)",
        "en": 'Engraving resolution: {dpi} DPI (that of the “Separation” canvas image)',
        "de": 'Gravurauflösung: {dpi} DPI (die des Bildes „Trennung“ auf der Arbeitsfläche)',
        "es": 'Resolución de grabado: {dpi} DPI (la de la imagen «Separación» del lienzo)',
    },
    "sep.gain": {
        "fr": "Engraissement du point (%) :", "en": "Dot gain (%):",
        "de": "Punktzuwachs (%):", "es": "Ganancia de punto (%):",
    },
    "sep.gain_tip": {
        "fr": "À augmenter si les tons moyens sortent trop clairs après gravure (points brûlés qui débordent). 0 = aucune correction.",
        "en": "Increase if midtones come out too light after engraving (burned dots spreading). 0 = no correction.",
        "de": "Erhöhen, wenn die Mitteltöne nach dem Gravieren zu hell werden (verbrannte Punkte laufen aus). 0 = keine Korrektur.",
        "es": "Aumentar si los tonos medios salen demasiado claros tras el grabado (los puntos quemados se expanden). 0 = sin corrección.",
    },
    "sep.mirror_print_tip": {
        "fr": "Cochez si le film est collé avec l'encre vers l'extérieur (image vue à travers le film).",
        "en": "Tick if the film is glued with the ink facing away from the glass (image seen through the film).",
        "de": "Aktivieren, wenn die Folie mit der Tintenseite vom Glas abgewandt aufgeklebt wird (Bild wird durch die Folie betrachtet).",
        "es": "Marque si la película se pega con la tinta hacia fuera del vidrio (imagen vista a través de la película).",
    },
    "sep.sync_note": {
        "fr": "Les dimensions de la plaque sont celles de l'image « Séparation » du canevas : les calques noir et couleur ont ainsi exactement la même taille.",
        "en": 'The plate size is that of the “Separation” canvas image, so the black and colour layers have exactly the same size.',
        "de": 'Die Plattengröße ist die des Bildes „Trennung“ auf der Arbeitsfläche, damit schwarze und Farbebene exakt gleich groß sind.',
        "es": 'Las dimensiones de la placa son las de la imagen «Separación» del lienzo, así las capas negra y de color tienen exactamente el mismo tamaño.',
    },
    "sep.not_ready": {
        "fr": "Le calque noir est en cours de calcul, réessayez dans un instant.",
        "en": "The black layer is still being computed, try again in a moment.",
        "de": "Die schwarze Ebene wird noch berechnet, versuchen Sie es gleich noch einmal.",
        "es": "La capa negra aún se está calculando, inténtelo de nuevo en un momento.",
    },
    "sep.tip": {
        "fr": "Astuce : imprimez le PDF à 100 % (sans mise à l'échelle) sur film transparent imprimable, puis collez-le à l'arrière du verre en alignant soigneusement avec la gravure.",
        "en": "Tip: print the PDF at 100 % (no scaling) on printable transparent film, then glue it to the back of the glass, aligning it carefully with the engraving.",
        "de": "Tipp: Drucken Sie das PDF zu 100 % (ohne Skalierung) auf bedruckbare Klarsichtfolie und kleben Sie es sorgfältig ausgerichtet auf die Rückseite des Glases.",
        "es": "Consejo: imprima el PDF al 100 % (sin escalar) en película transparente imprimible y péguelo en la parte trasera del vidrio, alineándolo con cuidado con el grabado.",
    },
    # --- Color Separation: proportions and cropping (paste before the final "}" of TRANSLATIONS) ---
    "sep.keep_ratio": {
        "fr": "Garder les proportions de l'image",
        "en": "Keep the image proportions",
        "de": "Bildproportionen beibehalten",
        "es": "Mantener las proporciones de la imagen",
    },
    "sep.crop_title": {
        "fr": 'Recadrage',
        "en": 'Crop',
        "de": 'Ausschnitt',
        "es": 'Recorte',
    },
    "sep.crop_hint": {
        "fr": "Actif quand les proportions ne sont pas gardées et que le cadrage est « Recadrer ». Le cadre rouge de l'aperçu « Original » montre la zone gravée.",
        "en": 'Active when proportions are not kept and framing is “Crop to fit”. The red frame of the “Original” preview shows the engraved area.',
        "de": 'Aktiv, wenn die Proportionen nicht beibehalten werden und der Ausschnitt „Zuschneiden“ ist. Der rote Rahmen der Vorschau „Original“ zeigt den gravierten Bereich.',
        "es": 'Activo cuando no se mantienen las proporciones y el encuadre es «Recortar». El marco rojo de la vista «Original» muestra la zona grabada.',
    },
    "sep.crop_zoom": {
        "fr": 'Zoom (%) :',
        "en": 'Zoom (%):',
        "de": 'Zoom (%):',
        "es": 'Zoom (%):',
    },
    "sep.crop_x": {
        "fr": 'Position horizontale (%) :',
        "en": 'Horizontal position (%):',
        "de": 'Horizontale Position (%):',
        "es": 'Posición horizontal (%):',
    },
    "sep.crop_y": {
        "fr": 'Position verticale (%) :',
        "en": 'Vertical position (%):',
        "de": 'Vertikale Position (%):',
        "es": 'Posición vertical (%):',
    },
    "sep.crop_reset": {
        "fr": "Réinitialiser le recadrage", "en": "Reset crop",
        "de": "Ausschnitt zurücksetzen", "es": "Restablecer recorte",
    },
    "sep.gain_test_replace": {
        "fr": "« Graver » affiche déjà un G-Code. Le remplacer par la grille de test de l'engraissement du point ?",
        "en": '“Engrave” already shows a G-Code. Replace it with the dot gain test grid?',
        "de": '„Gravieren“ zeigt bereits einen G-Code. Durch das Punktzuwachs-Testraster ersetzen?',
        "es": '«Grabar» ya muestra un G-Code. ¿Reemplazarlo por la cuadrícula de prueba de la ganancia de punto?',
    },
    "sep.image_name": {
        "fr": 'Séparation',
        "en": 'Separation',
        "de": 'Trennung',
        "es": 'Separación',
    },
    "sep.choose_image": {
        "fr": 'Choisir…',
        "en": 'Choose…',
        "de": 'Auswählen…',
        "es": 'Elegir…',
    },
    "sep.choose_image_tip": {
        "fr": "Choisir une photo couleur (ou la glisser sur l'onglet)",
        "en": 'Choose a colour photo (or drag it onto the tab)',
        "de": 'Ein Farbfoto auswählen (oder auf den Tab ziehen)',
        "es": 'Elegir una foto en color (o arrastrarla a la pestaña)',
    },
    "sep.image_size": {
        "fr": '{w} × {h} px',
        "en": '{w} × {h} px',
        "de": '{w} × {h} px',
        "es": '{w} × {h} px',
    },
    "sep.crop_fit_tip": {
        "fr": "La plaque est remplie ; ce qui dépasse de l'image est coupé (zoom et position dans « Recadrage »)",
        "en": 'The plate is filled; what sticks out of the image is cut off (zoom and position in “Crop”)',
        "de": 'Die Platte wird gefüllt; was über das Bild hinausragt, wird abgeschnitten (Zoom und Position unter „Ausschnitt“)',
        "es": 'La placa se llena; lo que sobresale de la imagen se recorta (zoom y posición en «Recorte»)',
    },
    "sep.stretch_tip": {
        "fr": "Toute l'image, déformée pour prendre la taille de la plaque",
        "en": 'The whole image, distorted to the plate size',
        "de": 'Das ganze Bild, auf die Plattengröße verzerrt',
        "es": 'Toda la imagen, deformada al tamaño de la placa',
    },
    "sep.a4_alert": {
        "fr": "La plaque ({w:.0f} × {h:.0f} mm) ne tient pas sur une feuille A4 : le PDF d'impression ne sera pas créé (les fichiers PNG, si).",
        "en": 'The plate ({w:.0f} × {h:.0f} mm) does not fit on an A4 sheet: the print PDF will not be created (the PNG files will).',
        "de": 'Die Platte ({w:.0f} × {h:.0f} mm) passt nicht auf ein A4-Blatt: Das Druck-PDF wird nicht erstellt (die PNG-Dateien schon).',
        "es": 'La placa ({w:.0f} × {h:.0f} mm) no cabe en una hoja A4: no se creará el PDF de impresión (los archivos PNG sí).',
    },
    "sep.a4_fix": {
        "fr": 'Ramener au format A4',
        "en": 'Fit to A4',
        "de": 'Auf A4 verkleinern',
        "es": 'Ajustar a A4',
    },
    "sep.preview_empty": {
        "fr": 'Choisissez une photo couleur, ou déposez-la ici.',
        "en": 'Choose a colour photo, or drop it here.',
        "de": 'Wählen Sie ein Farbfoto oder legen Sie es hier ab.',
        "es": 'Elija una foto en color o suéltela aquí.',
    },
    "sep.zoom_fit": {
        "fr": "Voir toute l'image",
        "en": 'Show the whole image',
        "de": 'Ganzes Bild anzeigen',
        "es": 'Ver toda la imagen',
    },
    "sep.reset_tip": {
        "fr": "Remet tous les réglages de l'onglet à leurs valeurs par défaut. La photo et l'image du canevas restent.",
        "en": "Puts all the tab's settings back to their default values. The photo and the canvas image stay.",
        "de": 'Setzt alle Einstellungen des Tabs auf ihre Standardwerte zurück. Das Foto und das Bild auf der Arbeitsfläche bleiben.',
        "es": 'Devuelve todos los ajustes de la pestaña a sus valores por defecto. La foto y la imagen del lienzo se mantienen.',
    },
    "sep.export_tip": {
        "fr": 'Écrit dans un dossier le fichier de gravure (PNG), le calque couleur (PNG) et son PDF à imprimer à 100 %',
        "en": 'Writes to a folder the engraving file (PNG), the colour layer (PNG) and its PDF to print at 100 %',
        "de": 'Schreibt die Gravurdatei (PNG), die Farbebene (PNG) und ihr PDF zum Drucken bei 100 % in einen Ordner',
        "es": 'Guarda en una carpeta el archivo de grabado (PNG), la capa de color (PNG) y el PDF para imprimir al 100 %',
    },
    "sep.status_empty": {
        "fr": "Pas encore d'image",
        "en": 'No image yet',
        "de": 'Noch kein Bild',
        "es": 'Todavía no hay imagen',
    },
    "sep.status_busy": {
        "fr": 'Calcul…',
        "en": 'Computing…',
        "de": 'Berechnung…',
        "es": 'Calculando…',
    },
    "sep.status_ready": {
        "fr": "Prêt : l'image « Séparation » est à jour sur le canevas",
        "en": 'Ready: the “Separation” image is up to date on the canvas',
        "de": 'Bereit: Das Bild „Trennung“ ist auf der Arbeitsfläche aktuell',
        "es": 'Listo: la imagen «Separación» está actualizada en el lienzo',
    },
    "sep.size_line": {
        "fr": '{w:.1f} × {h:.1f} mm · gravure {ew} × {eh} px ({dpi} DPI) · impression {pw} × {ph} px',
        "en": '{w:.1f} × {h:.1f} mm · engraving {ew} × {eh} px ({dpi} DPI) · print {pw} × {ph} px',
        "de": '{w:.1f} × {h:.1f} mm · Gravur {ew} × {eh} px ({dpi} DPI) · Druck {pw} × {ph} px',
        "es": '{w:.1f} × {h:.1f} mm · grabado {ew} × {eh} px ({dpi} DPI) · impresión {pw} × {ph} px',
    },
    "sep.export_overwrite_title": {
        "fr": 'Fichiers existants',
        "en": 'Existing files',
        "de": 'Vorhandene Dateien',
        "es": 'Archivos existentes',
    },
    "sep.export_overwrite": {
        "fr": "Ce dossier contient déjà des fichiers d'un export précédent :\n{files}\n\nLes remplacer ?",
        "en": 'This folder already contains files from a previous export:\n{files}\n\nReplace them?',
        "de": 'Dieser Ordner enthält bereits Dateien eines früheren Exports:\n{files}\n\nErsetzen?',
        "es": 'Esta carpeta ya contiene archivos de una exportación anterior:\n{files}\n\n¿Reemplazarlos?',
    },
    "image.raster_replace_title": {
        "fr": "Porte-clés raster",
        "en": "Raster keychain",
        "de": "Raster-Schlüsselanhänger",
        "es": "Llavero raster",
    },
}
