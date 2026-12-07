"""Textes de l'interface : gravure en relief (onglet « Gravure en relief », mode « Relief » de la matrice de test). Clé -> {langue: texte} ; voir i18n/translations.py."""

TEXTS = {

    # --- Onglet « Gravure en relief » ---
    "relief.tab_title": {
        "fr": "Gravure en relief", "en": "Relief engraving", "de": "Reliefgravur", "es": "Grabado en relieve",
    },
    "relief.source_box": {
        "fr": "Image source", "en": "Source image", "de": "Quellbild", "es": "Imagen de origen",
    },
    "relief.preview_box": {
        "fr": "Relief calculé (clair = surface, sombre = profond ; glisser pour déplacer, molette pour zoomer)",
        "en": "Computed relief (light = surface, dark = deep; drag to pan, wheel to zoom)",
        "de": "Berechnetes Relief (hell = Oberfläche, dunkel = tief; ziehen zum Verschieben, Mausrad zum Zoomen)",
        "es": "Relieve calculado (claro = superficie, oscuro = profundo; arrastrar para mover, rueda para ampliar)",
    },
    "relief.size_box": {
        "fr": "Taille", "en": "Size", "de": "Größe", "es": "Tamaño",
    },
    "relief.depth_box": {
        "fr": "Profondeur", "en": "Depth", "de": "Tiefe", "es": "Profundidad",
    },
    "relief.laser_box": {
        "fr": "Laser", "en": "Laser", "de": "Laser", "es": "Láser",
    },
    "relief.levels": {
        "fr": "Couches :", "en": "Layers:", "de": "Schichten:", "es": "Capas:",
    },
    "relief.levels_tip": {
        "fr": "Nombre de couches de profondeur. La passe n grave tous les points au moins aussi profonds que la couche n : un point de la couche 5 est gravé 5 fois. Plus de couches donnent un relief plus fin et un travail plus long.",
        "en": "Number of depth layers. Pass n engraves every point at least as deep as layer n: a point on layer 5 is engraved 5 times. More layers give a finer relief and a longer job.",
        "de": "Anzahl der Tiefenschichten. Durchgang n graviert alle Punkte, die mindestens so tief wie Schicht n sind: Ein Punkt der Schicht 5 wird 5-mal graviert. Mehr Schichten ergeben ein feineres Relief und einen längeren Auftrag.",
        "es": "Número de capas de profundidad. La pasada n graba todos los puntos al menos tan profundos como la capa n: un punto de la capa 5 se graba 5 veces. Más capas dan un relieve más fino y un trabajo más largo.",
    },
    "relief.passes_per_level": {
        "fr": "Passes par couche :", "en": "Passes per layer:", "de": "Durchgänge pro Schicht:",
        "es": "Pasadas por capa:",
    },
    "relief.passes_per_level_tip": {
        "fr": "Chaque couche est gravée ce nombre de fois de suite : on creuse plus profond sans ajouter de couches. Au-delà de quelques passes, la matière noircit et le laser creuse de moins en moins.",
        "en": "Each layer is engraved this many times in a row: you dig deeper without adding layers. Beyond a few passes the material chars and the laser digs less and less.",
        "de": "Jede Schicht wird so oft hintereinander graviert: Man gräbt tiefer, ohne Schichten hinzuzufügen. Nach einigen Durchgängen verkohlt das Material und der Laser trägt immer weniger ab.",
        "es": "Cada capa se graba este número de veces seguidas: se profundiza sin añadir capas. Tras unas pocas pasadas el material se carboniza y el láser excava cada vez menos.",
    },
    "relief.pass_depth": {
        "fr": "Profondeur par passe (mm) :", "en": "Depth per pass (mm):", "de": "Tiefe pro Durchgang (mm):",
        "es": "Profundidad por pasada (mm):",
    },
    "relief.pass_depth_tip": {
        "fr": "Épaisseur retirée par un passage à cette vitesse et cette puissance, mesurée sur la matrice de test en relief (mode « Relief » du menu Outils › Matrice de test). Elle sert seulement à estimer la profondeur maximale ; 0 : inconnue.",
        "en": "Thickness removed by one pass at this speed and power, measured on the relief test matrix (\"Relief\" mode of Tools › Test matrix). It is only used to estimate the maximum depth; 0: unknown.",
        "de": "Abgetragene Dicke eines Durchgangs bei dieser Geschwindigkeit und Leistung, an der Relief-Testmatrix gemessen (Modus „Relief“ unter Werkzeuge › Testmatrix). Sie dient nur zur Schätzung der maximalen Tiefe; 0: unbekannt.",
        "es": "Espesor que retira una pasada a esta velocidad y potencia, medido en la matriz de prueba en relieve (modo «Relieve» de Herramientas › Matriz de prueba). Solo sirve para estimar la profundidad máxima; 0: desconocida.",
    },
    "relief.depth_info": {
        "fr": "Profondeur maximale estimée : {depth:.2f} mm ({passes} passes au plus)",
        "en": "Estimated maximum depth: {depth:.2f} mm (at most {passes} passes)",
        "de": "Geschätzte maximale Tiefe: {depth:.2f} mm (höchstens {passes} Durchgänge)",
        "es": "Profundidad máxima estimada: {depth:.2f} mm (como máximo {passes} pasadas)",
    },
    "relief.depth_unknown": {
        "fr": "Profondeur maximale inconnue : indique la profondeur par passe mesurée sur la matrice de test en relief ({passes} passes au plus).",
        "en": "Maximum depth unknown: enter the depth per pass measured on the relief test matrix (at most {passes} passes).",
        "de": "Maximale Tiefe unbekannt: Gib die an der Relief-Testmatrix gemessene Tiefe pro Durchgang an (höchstens {passes} Durchgänge).",
        "es": "Profundidad máxima desconocida: indica la profundidad por pasada medida en la matriz de prueba en relieve (como máximo {passes} pasadas).",
    },
    "relief.speed": {
        "fr": "Vitesse (mm/min) :", "en": "Speed (mm/min):", "de": "Geschwindigkeit (mm/min):",
        "es": "Velocidad (mm/min):",
    },
    "relief.power": {
        "fr": "Puissance (%) :", "en": "Power (%):", "de": "Leistung (%):", "es": "Potencia (%):",
    },
    "relief.laser_tip": {
        "fr": "Vitesse et puissance restent les mêmes à chaque passe. Cherche-les avec la matrice de test en relief : la profondeur d'une passe dépend de la matière.",
        "en": "Speed and power stay the same on every pass. Find them with the relief test matrix: the depth of one pass depends on the material.",
        "de": "Geschwindigkeit und Leistung bleiben bei jedem Durchgang gleich. Ermittle sie mit der Relief-Testmatrix: Die Tiefe eines Durchgangs hängt vom Material ab.",
        "es": "La velocidad y la potencia son las mismas en cada pasada. Búscalas con la matriz de prueba en relieve: la profundidad de una pasada depende del material.",
    },
    "relief.gamma": {
        "fr": "Courbe de profondeur :", "en": "Depth curve:", "de": "Tiefenkurve:", "es": "Curva de profundidad:",
    },
    "relief.gamma_tip": {
        "fr": "1 = la profondeur suit le gris de l'image. Au-dessus de 1, seuls les tons les plus sombres creusent ; en dessous de 1, les tons moyens creusent déjà beaucoup.",
        "en": "1 = depth follows the image gray. Above 1 only the darkest tones dig; below 1 the mid tones already dig a lot.",
        "de": "1 = die Tiefe folgt dem Grauwert des Bildes. Über 1 graben nur die dunkelsten Töne; unter 1 graben schon die mittleren Töne stark.",
        "es": "1 = la profundidad sigue el gris de la imagen. Por encima de 1 solo excavan los tonos más oscuros; por debajo de 1 los tonos medios ya excavan mucho.",
    },
    "relief.smoothing": {
        "fr": "Lissage (mm) :", "en": "Smoothing (mm):", "de": "Glättung (mm):", "es": "Suavizado (mm):",
    },
    "relief.smoothing_tip": {
        "fr": "Flou qui adoucit les marches entre deux couches. 0 : aucun.",
        "en": "Blur that softens the steps between two layers. 0: none.",
        "de": "Weichzeichner, der die Stufen zwischen zwei Schichten mildert. 0: keiner.",
        "es": "Desenfoque que suaviza los escalones entre dos capas. 0: ninguno.",
    },
    "relief.invert": {
        "fr": "Inverser (le clair est le plus profond)", "en": "Invert (light is deepest)",
        "de": "Invertieren (Hell ist am tiefsten)", "es": "Invertir (lo claro es lo más profundo)",
    },
    "relief.invert_tip": {
        "fr": "Par défaut le noir est le plus profond et le blanc reste à la surface. Coche pour l'inverse (carte de hauteur d'un creux, d'un moule).",
        "en": "By default black is deepest and white stays at the surface. Tick for the opposite (height map of a hollow, of a mold).",
        "de": "Standardmäßig ist Schwarz am tiefsten und Weiß bleibt an der Oberfläche. Anhaken für das Gegenteil (Höhenkarte einer Mulde, einer Form).",
        "es": "Por defecto el negro es lo más profundo y el blanco queda en la superficie. Marca para lo contrario (mapa de alturas de un hueco, de un molde).",
    },
    "relief.generate": {
        "fr": "Générer le G-Code du relief", "en": "Generate the relief G-Code",
        "de": "Relief-G-Code erzeugen", "es": "Generar el G-Code del relieve",
    },
    "relief.generate_tip": {
        "fr": "Calcule le G-Code (une passe par couche) et l'affiche dans la visualisation 2D. L'envoi au laser se fait ensuite comme pour une gravure d'image.",
        "en": "Computes the G-Code (one pass per layer) and shows it in the 2D preview. It is then sent to the laser like an image engraving.",
        "de": "Berechnet den G-Code (ein Durchgang pro Schicht) und zeigt ihn in der 2D-Vorschau an. Das Senden an den Laser erfolgt danach wie bei einer Bildgravur.",
        "es": "Calcula el G-Code (una pasada por capa) y lo muestra en la vista previa 2D. Después se envía al láser como un grabado de imagen.",
    },
    "relief.summary": {
        "fr": "{used} couche(s) utilisée(s) sur {levels} : {passes} passes.",
        "en": "{used} layer(s) used out of {levels}: {passes} passes.",
        "de": "{used} von {levels} Schicht(en) genutzt: {passes} Durchgänge.",
        "es": "{used} capa(s) utilizada(s) de {levels}: {passes} pasadas.",
    },
    "relief.hint": {
        "fr": "Un laser diode n'a pas de profondeur réglable : il retire à peu près la même épaisseur à chaque passage. Le relief est donc gravé par couches, comme en impression 3D : plus un point est sombre, plus il est gravé de fois. Règle vitesse et puissance avec la matrice de test en relief (Outils › Matrice de test › Relief).",
        "en": "A diode laser has no adjustable depth: it removes about the same thickness on every pass. The relief is therefore engraved in layers, like 3D printing: the darker a point, the more times it is engraved. Set speed and power with the relief test matrix (Tools › Test matrix › Relief).",
        "de": "Ein Diodenlaser hat keine einstellbare Tiefe: Er trägt bei jedem Durchgang etwa die gleiche Dicke ab. Das Relief wird deshalb schichtweise graviert, wie beim 3D-Druck: Je dunkler ein Punkt, desto öfter wird er graviert. Stelle Geschwindigkeit und Leistung mit der Relief-Testmatrix ein (Werkzeuge › Testmatrix › Relief).",
        "es": "Un láser de diodo no tiene profundidad regulable: retira aproximadamente el mismo espesor en cada pasada. El relieve se graba por tanto por capas, como en la impresión 3D: cuanto más oscuro es un punto, más veces se graba. Ajusta velocidad y potencia con la matriz de prueba en relieve (Herramientas › Matriz de prueba › Relieve).",
    },
    # --- Découpe autour du relief ---
    "relief.cut_box": {
        "fr": "Découpe", "en": "Cutting", "de": "Ausschneiden", "es": "Corte",
    },
    "relief.cut_enable": {
        "fr": "Découper autour du relief", "en": "Cut around the relief",
        "de": "Um das Relief ausschneiden", "es": "Cortar alrededor del relieve",
    },
    "relief.cut_enable_tip": {
        "fr": "Après la gravure de toutes les couches, découpe un contour autour du relief.",
        "en": "After all layers are engraved, cuts an outline around the relief.",
        "de": "Schneidet nach dem Gravieren aller Schichten eine Kontur um das Relief.",
        "es": "Tras grabar todas las capas, corta un contorno alrededor del relieve.",
    },
    "relief.cut_shape": {
        "fr": "Forme :", "en": "Shape:", "de": "Form:", "es": "Forma:",
    },
    "relief.cut_shape_rect": {
        "fr": "Rectangle", "en": "Rectangle", "de": "Rechteck", "es": "Rectángulo",
    },
    "relief.cut_shape_ellipse": {
        "fr": "Cercle / ellipse", "en": "Circle / ellipse", "de": "Kreis / Ellipse", "es": "Círculo / elipse",
    },
    "relief.cut_margin": {
        "fr": "Marge (mm) :", "en": "Margin (mm):", "de": "Rand (mm):", "es": "Margen (mm):",
    },
    "relief.cut_margin_tip": {
        "fr": "Distance entre le bord du relief et la découpe. Le cercle ou l'ellipse est inscrit dans la taille du relief, agrandi de cette marge.",
        "en": "Distance between the edge of the relief and the cut. The circle or ellipse is inscribed in the relief size, enlarged by this margin.",
        "de": "Abstand zwischen Reliefrand und Schnitt. Kreis oder Ellipse liegen in der Reliefgröße und werden um diesen Rand vergrößert.",
        "es": "Distancia entre el borde del relieve y el corte. El círculo o la elipse se inscribe en el tamaño del relieve, ampliado con este margen.",
    },
    "relief.cut_hint": {
        "fr": "Vitesse, puissance, passes, compensation du kerf, ponts et arcs d'entrée : ceux du calque de découpe (onglet Calques). La découpe se fait après la gravure.",
        "en": "Speed, power, passes, kerf compensation, tabs and lead-in arcs: those of the cut layer (Layers tab). The cut is made after the engraving.",
        "de": "Geschwindigkeit, Leistung, Durchgänge, Schnittfugenausgleich, Stege und Ein-/Auslaufbögen: die der Schneidebene (Reiter Ebenen). Der Schnitt erfolgt nach dem Gravieren.",
        "es": "Velocidad, potencia, pasadas, compensación del kerf, puentes y arcos de entrada: los de la capa de corte (pestaña Capas). El corte se hace después del grabado.",
    },
    "relief.cut_no_layer_title": {
        "fr": "Découpe autour du relief", "en": "Cutting around the relief",
        "de": "Ausschneiden um das Relief", "es": "Corte alrededor del relieve",
    },
    "relief.cut_no_layer_body": {
        "fr": "Aucun calque en mode Découpe : ajoute-en un dans l'onglet Calques, ou décoche « Découper autour du relief ».",
        "en": "There is no layer in Cut mode: add one in the Layers tab, or untick \"Cut around the relief\".",
        "de": "Es gibt keine Ebene im Schneidemodus: Füge im Reiter Ebenen eine hinzu oder deaktiviere „Um das Relief ausschneiden“.",
        "es": "No hay ninguna capa en modo Corte: añade una en la pestaña Capas o desmarca «Cortar alrededor del relieve».",
    },
    "relief.cut_outside_title": {
        "fr": "Découpe hors du plateau", "en": "Cut outside the bed",
        "de": "Schnitt außerhalb des Tisches", "es": "Corte fuera de la mesa",
    },
    "relief.cut_outside_body": {
        "fr": "La découpe irait de X {x_min:.1f} à {x_max:.1f} mm et de Y {y_min:.1f} à {y_max:.1f} mm, hors du plateau ({bed_w:g} x {bed_h:g} mm). Réduis la marge, ou déplace le relief (cadre « Position du job »).",
        "en": "The cut would run from X {x_min:.1f} to {x_max:.1f} mm and Y {y_min:.1f} to {y_max:.1f} mm, outside the bed ({bed_w:g} x {bed_h:g} mm). Reduce the margin, or move the relief (\"Job position\" box).",
        "de": "Der Schnitt ginge von X {x_min:.1f} bis {x_max:.1f} mm und Y {y_min:.1f} bis {y_max:.1f} mm, außerhalb des Tisches ({bed_w:g} x {bed_h:g} mm). Verkleinere den Rand oder verschiebe das Relief (Feld „Jobposition“).",
        "es": "El corte iría de X {x_min:.1f} a {x_max:.1f} mm y de Y {y_min:.1f} a {y_max:.1f} mm, fuera de la mesa ({bed_w:g} x {bed_h:g} mm). Reduce el margen o mueve el relieve (cuadro «Posición del trabajo»).",
    },
    "relief.no_image_title": {
        "fr": "Gravure en relief", "en": "Relief engraving", "de": "Reliefgravur", "es": "Grabado en relieve",
    },
    "relief.no_image_body": {
        "fr": "Aucune image n'est chargée : charge d'abord l'image dont tu veux faire un relief.",
        "en": "No image is loaded: load the image you want to turn into a relief first.",
        "de": "Es ist kein Bild geladen: Lade zuerst das Bild, aus dem ein Relief werden soll.",
        "es": "No hay ninguna imagen cargada: carga primero la imagen que quieres convertir en relieve.",
    },
    "relief.nothing_body": {
        "fr": "Rien à graver : à ces réglages, aucun point de l'image n'atteint la première couche. Vérifie le négatif (le noir est le plus profond), la courbe de profondeur et l'image.",
        "en": "Nothing to engrave: with these settings no point of the image reaches the first layer. Check the negative (black is deepest), the depth curve and the image.",
        "de": "Nichts zu gravieren: Bei diesen Einstellungen erreicht kein Punkt des Bildes die erste Schicht. Prüfe das Negativ (Schwarz ist am tiefsten), die Tiefenkurve und das Bild.",
        "es": "Nada que grabar: con estos ajustes ningún punto de la imagen alcanza la primera capa. Comprueba el negativo (el negro es lo más profundo), la curva de profundidad y la imagen.",
    },
    "relief.error_body": {
        "fr": "Le relief ne peut pas être calculé : {error}",
        "en": "The relief cannot be computed: {error}",
        "de": "Das Relief kann nicht berechnet werden: {error}",
        "es": "No se puede calcular el relieve: {error}",
    },
    "relief.started": {
        "fr": "Relief : {passes} passes pour {used} couche(s), {width:.1f} x {height:.1f} mm.",
        "en": "Relief: {passes} passes for {used} layer(s), {width:.1f} x {height:.1f} mm.",
        "de": "Relief: {passes} Durchgänge für {used} Schicht(en), {width:.1f} x {height:.1f} mm.",
        "es": "Relieve: {passes} pasadas para {used} capa(s), {width:.1f} x {height:.1f} mm.",
    },
    "relief.cell_applied": {
        "fr": "Case de la matrice appliquée au relief : {speed} mm/min, {power} %.",
        "en": "Matrix cell applied to the relief: {speed} mm/min, {power}%.",
        "de": "Matrixfeld auf das Relief angewendet: {speed} mm/min, {power} %.",
        "es": "Celda de la matriz aplicada al relieve: {speed} mm/min, {power} %.",
    },

    # --- Matrice de test : mode « Relief » ---
    "relief.matrix_mode": {
        "fr": "Relief", "en": "Relief", "de": "Relief", "es": "Relieve",
    },
    "relief.matrix_steps": {
        "fr": "Paliers de l'escalier :", "en": "Staircase steps:", "de": "Treppenstufen:",
        "es": "Escalones de la escalera:",
    },
    "relief.matrix_steps_tip": {
        "fr": "Chaque case est un escalier de profondeur : sa première bande est gravée une fois, la deuxième deux fois, etc. jusqu'à ce nombre de passes. Mesure l'épaisseur retirée à chaque marche pour trouver la profondeur par passe.",
        "en": "Each cell is a depth staircase: its first band is engraved once, the second twice, and so on up to this number of passes. Measure the thickness removed at each step to find the depth per pass.",
        "de": "Jedes Feld ist eine Tiefentreppe: Das erste Band wird einmal graviert, das zweite zweimal usw. bis zu dieser Anzahl Durchgänge. Miss die an jeder Stufe abgetragene Dicke, um die Tiefe pro Durchgang zu finden.",
        "es": "Cada celda es una escalera de profundidad: su primera banda se graba una vez, la segunda dos veces, etc., hasta este número de pasadas. Mide el espesor retirado en cada escalón para hallar la profundidad por pasada.",
    },
    "relief.matrix_note": {
        "fr": "Relief : chaque case est un escalier. Le clic sur une case dans la visualisation 2D en reprend la vitesse et la puissance dans l'onglet « Gravure en relief ».",
        "en": "Relief: each cell is a staircase. Clicking a cell in the 2D preview copies its speed and power to the \"Relief engraving\" tab.",
        "de": "Relief: Jedes Feld ist eine Treppe. Ein Klick auf ein Feld in der 2D-Vorschau übernimmt Geschwindigkeit und Leistung in den Reiter „Reliefgravur“.",
        "es": "Relieve: cada celda es una escalera. Al hacer clic en una celda de la vista previa 2D se copian su velocidad y potencia a la pestaña «Grabado en relieve».",
    },

    # --- Visualisation 2D ---
    "gen.legend_relief": {
        "fr": "Gravure en relief (passes superposées)", "en": "Relief engraving (stacked passes)",
        "de": "Reliefgravur (übereinanderliegende Durchgänge)", "es": "Grabado en relieve (pasadas superpuestas)",
    },
}
