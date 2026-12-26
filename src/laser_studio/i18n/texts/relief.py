"""Interface texts: relief engraving ("Gravure en relief" (relief engraving) tab, "Relief" mode of the test matrix).
Key -> {language: text}; see i18n/translations.py.
"""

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
        "fr": "Profondeur maximale inconnue : indiquez la profondeur par passe mesurée sur la matrice de test en relief ({passes} passes au plus).",
        "en": "Maximum depth unknown: enter the depth per pass measured on the relief test matrix (at most {passes} passes).",
        "de": "Maximale Tiefe unbekannt: Geben Sie die an der Relief-Testmatrix gemessene Tiefe pro Durchgang an (höchstens {passes} Durchgänge).",
        "es": "Profundidad máxima desconocida: indique la profundidad por pasada medida en la matriz de prueba en relieve (como máximo {passes} pasadas).",
    },
    "relief.speed": {
        "fr": "Vitesse (mm/min) :", "en": "Speed (mm/min):", "de": "Geschwindigkeit (mm/min):",
        "es": "Velocidad (mm/min):",
    },
    "relief.power": {
        "fr": "Puissance (%) :", "en": "Power (%):", "de": "Leistung (%):", "es": "Potencia (%):",
    },
    "relief.laser_tip": {
        "fr": "Vitesse et puissance restent les mêmes à chaque passe. Cherchez-les avec la matrice de test en relief : la profondeur d'une passe dépend de la matière.",
        "en": "Speed and power stay the same on every pass. Find them with the relief test matrix: the depth of one pass depends on the material.",
        "de": "Geschwindigkeit und Leistung bleiben bei jedem Durchgang gleich. Ermitteln Sie sie mit der Relief-Testmatrix: Die Tiefe eines Durchgangs hängt vom Material ab.",
        "es": "La velocidad y la potencia son las mismas en cada pasada. Búsquelas con la matriz de prueba en relieve: la profundidad de una pasada depende del material.",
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
        "fr": "Par défaut le noir est le plus profond et le blanc reste à la surface. Cochez pour l'inverse (carte de hauteur d'un creux, d'un moule).",
        "en": "By default black is deepest and white stays at the surface. Tick for the opposite (height map of a hollow, of a mold).",
        "de": "Standardmäßig ist Schwarz am tiefsten und Weiß bleibt an der Oberfläche. Anhaken für das Gegenteil (Höhenkarte einer Mulde, einer Form).",
        "es": "Por defecto el negro es lo más profundo y el blanco queda en la superficie. Marque para lo contrario (mapa de alturas de un hueco, de un molde).",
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
        "fr": "Un laser diode n'a pas de profondeur réglable : il retire à peu près la même épaisseur à chaque passage. Le relief est donc gravé par couches, comme en impression 3D : plus un point est sombre, plus il est gravé de fois. Réglez vitesse et puissance avec la matrice de test en relief (Outils › Matrice de test › Relief).",
        "en": "A diode laser has no adjustable depth: it removes about the same thickness on every pass. The relief is therefore engraved in layers, like 3D printing: the darker a point, the more times it is engraved. Set speed and power with the relief test matrix (Tools › Test matrix › Relief).",
        "de": "Ein Diodenlaser hat keine einstellbare Tiefe: Er trägt bei jedem Durchgang etwa die gleiche Dicke ab. Das Relief wird deshalb schichtweise graviert, wie beim 3D-Druck: Je dunkler ein Punkt, desto öfter wird er graviert. Stellen Sie Geschwindigkeit und Leistung mit der Relief-Testmatrix ein (Werkzeuge › Testmatrix › Relief).",
        "es": "Un láser de diodo no tiene profundidad regulable: retira aproximadamente el mismo espesor en cada pasada. El relieve se graba por tanto por capas, como en la impresión 3D: cuanto más oscuro es un punto, más veces se graba. Ajuste velocidad y potencia con la matriz de prueba en relieve (Herramientas › Matriz de prueba › Relieve).",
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
        "fr": "Vitesse, puissance, passes, compensation du kerf, ponts et arcs d'entrée : ceux du calque de découpe (onglet Configurer). La découpe se fait après la gravure.",
        "en": "Speed, power, passes, kerf compensation, tabs and lead-in arcs: those of the cut layer (Configure tab). The cut is made after the engraving.",
        "de": "Geschwindigkeit, Leistung, Durchgänge, Schnittfugenausgleich, Stege und Ein-/Auslaufbögen: die der Schneidebene (Reiter Konfigurieren). Der Schnitt erfolgt nach dem Gravieren.",
        "es": "Velocidad, potencia, pasadas, compensación del kerf, puentes y arcos de entrada: los de la capa de corte (pestaña Configurar). El corte se hace después del grabado.",
    },
    "relief.cut_no_layer_title": {
        "fr": "Découpe autour du relief", "en": "Cutting around the relief",
        "de": "Ausschneiden um das Relief", "es": "Corte alrededor del relieve",
    },
    "relief.cut_no_layer_body": {
        "fr": "Aucun calque en mode Découpe : ajoutez-en un dans l'onglet Configurer, ou décochez « Découper autour du relief ».",
        "en": "There is no layer in Cut mode: add one in the Configure tab, or untick \"Cut around the relief\".",
        "de": "Es gibt keine Ebene im Schneidemodus: Fügen Sie im Reiter Konfigurieren eine hinzu oder deaktivieren Sie „Um das Relief ausschneiden“.",
        "es": "No hay ninguna capa en modo Corte: añada una en la pestaña Configurar o desmarque «Cortar alrededor del relieve».",
    },
    "relief.cut_outside_title": {
        "fr": "Découpe hors du plateau", "en": "Cut outside the bed",
        "de": "Schnitt außerhalb des Tisches", "es": "Corte fuera de la mesa",
    },
    "relief.cut_outside_body": {
        "fr": "La découpe irait de X {x_min:.1f} à {x_max:.1f} mm et de Y {y_min:.1f} à {y_max:.1f} mm, hors du plateau ({bed_w:g} x {bed_h:g} mm). Réduisez la marge, ou déplacez le relief (cadre « Position du job »).",
        "en": "The cut would run from X {x_min:.1f} to {x_max:.1f} mm and Y {y_min:.1f} to {y_max:.1f} mm, outside the bed ({bed_w:g} x {bed_h:g} mm). Reduce the margin, or move the relief (\"Job position\" box).",
        "de": "Der Schnitt ginge von X {x_min:.1f} bis {x_max:.1f} mm und Y {y_min:.1f} bis {y_max:.1f} mm, außerhalb des Tisches ({bed_w:g} x {bed_h:g} mm). Verkleinern Sie den Rand oder verschieben Sie das Relief (Feld „Jobposition“).",
        "es": "El corte iría de X {x_min:.1f} a {x_max:.1f} mm y de Y {y_min:.1f} a {y_max:.1f} mm, fuera de la mesa ({bed_w:g} x {bed_h:g} mm). Reduzca el margen o mueva el relieve (cuadro «Posición del trabajo»).",
    },
    "relief.cut_shape_silhouette": {
        "fr": "Silhouette de l'image",
        "en": "Image silhouette",
        "de": "Silhouette des Bildes",
        "es": "Silueta de la imagen",
    },
    "relief.cut_no_silhouette_body": {
        "fr": "Aucune silhouette trouvée : l'image est unie, il n'y a rien à entourer. Choisissez rectangle ou cercle / ellipse, ou décochez la découpe.",
        "en": "No silhouette found: the image is uniform, there is nothing to outline. Choose rectangle or circle / ellipse, or untick the cut.",
        "de": "Keine Silhouette gefunden: Das Bild ist einfarbig, es gibt nichts zu umranden. Wählen Sie Rechteck oder Kreis / Ellipse oder deaktivieren Sie den Schnitt.",
        "es": "No se encontró ninguna silueta: la imagen es uniforme, no hay nada que rodear. Elija rectángulo o círculo / elipse, o desmarque el corte.",
    },
    "relief.hatch": {
        "fr": "Sens des lignes :",
        "en": "Line direction:",
        "de": "Linienrichtung:",
        "es": "Dirección de las líneas:",
    },
    "relief.hatch_reverse": {
        "fr": "Sens inversé à chaque passe",
        "en": "Direction reversed on each pass",
        "de": "Richtung bei jedem Durchgang umgekehrt",
        "es": "Sentido invertido en cada pasada",
    },
    "relief.hatch_same": {
        "fr": "Toujours dans le même sens",
        "en": "Always the same direction",
        "de": "Immer in dieselbe Richtung",
        "es": "Siempre en el mismo sentido",
    },
    "relief.hatch_cross": {
        "fr": "Alterné 0° / 90° (hachures croisées)",
        "en": "Alternating 0° / 90° (cross-hatch)",
        "de": "Abwechselnd 0° / 90° (Kreuzschraffur)",
        "es": "Alterna 0° / 90° (rayado cruzado)",
    },
    "relief.hatch_rotate": {
        "fr": "Tournant 0° / 45° / 90° / 135°",
        "en": "Rotating 0° / 45° / 90° / 135°",
        "de": "Rotierend 0° / 45° / 90° / 135°",
        "es": "Giratorio 0° / 45° / 90° / 135°",
    },
    "relief.hatch_tip": {
        "fr": "Sens de gravure des lignes d'une passe à l'autre. Inverser le sens à chaque passe (par défaut) répartit la chaleur et évite que les mêmes lignes soient toujours brûlées dans le même sens, ce qui laisse des traces. Les hachures croisées et les sens inclinés sont plus longs à graver.",
        "en": "Engraving direction of the lines from one pass to the next. Reversing the direction on every pass (default) spreads the heat and keeps the same lines from always being burned the same way, which leaves marks. Cross-hatching and angled directions take longer to engrave.",
        "de": "Gravurrichtung der Linien von Durchgang zu Durchgang. Die Richtung bei jedem Durchgang umzukehren (Standard) verteilt die Wärme und verhindert, dass dieselben Linien immer gleich gebrannt werden, was Spuren hinterlässt. Kreuzschraffur und schräge Richtungen dauern länger.",
        "es": "Sentido de grabado de las líneas de una pasada a otra. Invertir el sentido en cada pasada (por defecto) reparte el calor y evita que las mismas líneas se quemen siempre igual, lo que deja marcas. El rayado cruzado y los sentidos inclinados tardan más.",
    },
    "relief.measured": {
        "fr": "Profondeurs mesurées (mm) :",
        "en": "Measured depths (mm):",
        "de": "Gemessene Tiefen (mm):",
        "es": "Profundidades medidas (mm):",
    },
    "relief.measured_placeholder": {
        "fr": "ex. 0,05 0,11 0,16 0,20 …",
        "en": "e.g. 0.05 0.11 0.16 0.20 …",
        "de": "z. B. 0,05 0,11 0,16 0,20 …",
        "es": "p. ej. 0,05 0,11 0,16 0,20 …",
    },
    "relief.measured_tip": {
        "fr": "Profondeur mesurée sur la matrice de test en relief, bande de 1 passe, puis 2, 3… séparées par des espaces. Avec ces mesures, le relief est linéaire en millimètres : une couche par mesure, une passe par couche.",
        "en": "Depth measured on the relief test matrix, for the 1-pass band, then 2, 3… separated by spaces. With these measurements the relief is linear in millimetres: one layer per measurement, one pass per layer.",
        "de": "Auf der Relief-Testmatrix gemessene Tiefe für das 1-Durchgang-Band, dann 2, 3… durch Leerzeichen getrennt. Mit diesen Messwerten ist das Relief in Millimetern linear: eine Schicht pro Messwert, ein Durchgang pro Schicht.",
        "es": "Profundidad medida en la matriz de prueba de relieve, para la banda de 1 pasada, luego 2, 3… separadas por espacios. Con estas medidas el relieve es lineal en milímetros: una capa por medida, una pasada por capa.",
    },
    "relief.measured_none": {
        "fr": "Courbe mesurée : aucune (courbe de profondeur et couches réglées à la main).",
        "en": "Measured curve: none (depth curve and layers set by hand).",
        "de": "Gemessene Kurve: keine (Tiefenkurve und Schichten von Hand eingestellt).",
        "es": "Curva medida: ninguna (curva de profundidad y capas ajustadas a mano).",
    },
    "relief.measured_ok": {
        "fr": "Courbe mesurée : {count} mesures, profondeur maximale {depth:.3f} mm. Couches, passes par couche et courbe sont déduites des mesures.",
        "en": "Measured curve: {count} measurements, maximum depth {depth:.3f} mm. Layers, passes per layer and curve are derived from the measurements.",
        "de": "Gemessene Kurve: {count} Messwerte, maximale Tiefe {depth:.3f} mm. Schichten, Durchgänge pro Schicht und Kurve ergeben sich aus den Messwerten.",
        "es": "Curva medida: {count} medidas, profundidad máxima {depth:.3f} mm. Las capas, las pasadas por capa y la curva se deducen de las medidas.",
    },
    "relief.measured_invalid": {
        "fr": "Mesures illisibles ou décroissantes : indiquez au moins 2 nombres croissants (profondeur pour 1, 2, 3… passes), séparés par des espaces.",
        "en": "Unreadable or decreasing measurements: enter at least 2 increasing numbers (depth for 1, 2, 3… passes) separated by spaces.",
        "de": "Messwerte unlesbar oder fallend: Geben Sie mindestens 2 steigende Zahlen (Tiefe für 1, 2, 3… Durchgänge) durch Leerzeichen getrennt ein.",
        "es": "Medidas ilegibles o decrecientes: indique al menos 2 números crecientes (profundidad para 1, 2, 3… pasadas) separados por espacios.",
    },
    "relief.estimate": {
        "fr": "Temps estimé : ≈ {duration} (sans les accélérations ni la découpe).",
        "en": "Estimated time: ≈ {duration} (without accelerations or the cut).",
        "de": "Geschätzte Zeit: ≈ {duration} (ohne Beschleunigungen und Schnitt).",
        "es": "Tiempo estimado: ≈ {duration} (sin aceleraciones ni corte).",
    },
    "relief.fine": {
        "fr": "Relief affiné (autour d'un réglage)",
        "en": "Fine relief (around a setting)",
        "de": "Feines Relief (um eine Einstellung)",
        "es": "Relieve afinado (alrededor de un ajuste)",
    },
    "relief.fine_tip": {
        "fr": "Deuxième temps : une grille resserrée autour du réglage trouvé avec la première matrice, avec de grandes cases où chaque bande de passes est assez large pour être mesurée.",
        "en": "Second step: a tighter grid around the setting found with the first matrix, with large cells where each pass band is wide enough to be measured.",
        "de": "Zweiter Schritt: ein engeres Raster um die mit der ersten Matrix gefundene Einstellung, mit großen Feldern, in denen jedes Durchgangsband zum Messen breit genug ist.",
        "es": "Segundo paso: una cuadrícula más cerrada alrededor del ajuste encontrado con la primera matriz, con celdas grandes donde cada banda de pasadas es lo bastante ancha para medirla.",
    },
    "relief.fine_speed": {
        "fr": "Vitesse de départ (mm/min) :",
        "en": "Starting speed (mm/min):",
        "de": "Startgeschwindigkeit (mm/min):",
        "es": "Velocidad de partida (mm/min):",
    },
    "relief.fine_power": {
        "fr": "Puissance de départ (%) :",
        "en": "Starting power (%):",
        "de": "Startleistung (%):",
        "es": "Potencia de partida (%):",
    },
    "relief.fine_speed_span": {
        "fr": "Écart de vitesse (± %) :",
        "en": "Speed range (± %):",
        "de": "Geschwindigkeitsbereich (± %):",
        "es": "Margen de velocidad (± %):",
    },
    "relief.fine_power_span": {
        "fr": "Écart de puissance (± %) :",
        "en": "Power range (± %):",
        "de": "Leistungsbereich (± %):",
        "es": "Margen de potencia (± %):",
    },
    "relief.fine_band": {
        "fr": "Largeur d'une bande (mm) :",
        "en": "Width of one band (mm):",
        "de": "Breite eines Bandes (mm):",
        "es": "Ancho de una banda (mm):",
    },
    "relief.fine_band_tip": {
        "fr": "Largeur de chaque bande de passes : la case fait paliers x cette largeur. Plus c'est large, plus la mesure à la jauge est facile.",
        "en": "Width of each pass band: the cell is steps x this width. The wider, the easier it is to measure with a gauge.",
        "de": "Breite jedes Durchgangsbands: das Feld ist Stufen x diese Breite. Je breiter, desto leichter lässt es sich mit der Lehre messen.",
        "es": "Ancho de cada banda de pasadas: la celda mide escalones x este ancho. Cuanto más ancha, más fácil es medir con el calibre.",
    },
    "relief.image_box": {
        "fr": "Image",
        "en": "Image",
        "de": "Bild",
        "es": "Imagen",
    },
    "relief.auto_levels": {
        "fr": "Étirer le contraste automatiquement",
        "en": "Stretch contrast automatically",
        "de": "Kontrast automatisch dehnen",
        "es": "Estirar el contraste automáticamente",
    },
    "relief.auto_levels_tip": {
        "fr": "Les 1 % de points les plus sombres deviennent le plus profond, les 1 % les plus clairs la surface, le reste est étalé entre les deux. Utile pour une carte de profondeur dont aucun point n'est vraiment blanc : sans cela, la première couche grave toute la surface.",
        "en": "The darkest 1% of points become the deepest, the lightest 1% the surface, and the rest is spread in between. Useful for a depth map with no truly white point: without it, the first layer engraves the whole surface.",
        "de": "Die dunkelsten 1 % der Punkte werden zum tiefsten Punkt, die hellsten 1 % zur Oberfläche, der Rest wird dazwischen verteilt. Nützlich für eine Tiefenkarte ohne wirklich weißen Punkt: Ohne dies graviert die erste Schicht die ganze Oberfläche.",
        "es": "El 1 % de puntos más oscuros pasa a ser lo más profundo, el 1 % más claro la superficie, y el resto se reparte entre ambos. Útil para un mapa de profundidad sin ningún punto realmente blanco: sin esto, la primera capa graba toda la superficie.",
    },
    "relief.black_point": {
        "fr": "Point noir :",
        "en": "Black point:",
        "de": "Schwarzpunkt:",
        "es": "Punto negro:",
    },
    "relief.white_point": {
        "fr": "Point blanc :",
        "en": "White point:",
        "de": "Weißpunkt:",
        "es": "Punto blanco:",
    },
    "relief.points_tip": {
        "fr": "Niveaux de gris de l'image (0 à 255) : jusqu'au point noir, c'est le plus profond ; à partir du point blanc, c'est la surface, non gravée.",
        "en": "Image gray levels (0 to 255): up to the black point is the deepest; from the white point up is the surface, not engraved.",
        "de": "Graustufen des Bildes (0 bis 255): bis zum Schwarzpunkt ist es am tiefsten; ab dem Weißpunkt ist es die Oberfläche, nicht graviert.",
        "es": "Niveles de gris de la imagen (0 a 255): hasta el punto negro es lo más profundo; desde el punto blanco es la superficie, sin grabar.",
    },
    "relief.ignore_bg": {
        "fr": "Ignorer le fond (le laisser intact)",
        "en": "Ignore the background (leave it untouched)",
        "de": "Hintergrund ignorieren (unberührt lassen)",
        "es": "Ignorar el fondo (dejarlo intacto)",
    },
    "relief.ignore_bg_tip": {
        "fr": "Seul le sujet de l'image est gravé ; ce qui l'entoure reste à la surface, même s'il est sombre sur la carte de profondeur. Le sujet est repéré par son détail, ce qui marche même si le fond n'est pas uni.",
        "en": "Only the subject of the image is engraved; what surrounds it stays at the surface, even if it is dark on the depth map. The subject is found by its detail, which works even if the background is not uniform.",
        "de": "Nur das Motiv des Bildes wird graviert; die Umgebung bleibt an der Oberfläche, auch wenn sie auf der Tiefenkarte dunkel ist. Das Motiv wird an seinen Details erkannt, auch bei nicht einfarbigem Hintergrund.",
        "es": "Solo se graba el sujeto de la imagen; lo que lo rodea queda en la superficie, aunque sea oscuro en el mapa de profundidad. El sujeto se localiza por su detalle, incluso si el fondo no es uniforme.",
    },
    "relief.bg_margin": {
        "fr": "Marge autour du sujet (mm) :",
        "en": "Margin around the subject (mm):",
        "de": "Rand um das Motiv (mm):",
        "es": "Margen alrededor del sujeto (mm):",
    },
    "relief.bg_margin_tip": {
        "fr": "Distance gravée au-delà du bord du sujet. Une valeur négative rogne le bord (utile si un halo sombre entoure le sujet).",
        "en": "Distance engraved beyond the edge of the subject. A negative value trims the edge (useful if a dark halo surrounds the subject).",
        "de": "Über den Rand des Motivs hinaus gravierte Strecke. Ein negativer Wert beschneidet den Rand (nützlich bei dunklem Hof um das Motiv).",
        "es": "Distancia grabada más allá del borde del sujeto. Un valor negativo recorta el borde (útil si un halo oscuro rodea el sujeto).",
    },
    "relief.no_image_title": {
        "fr": "Gravure en relief", "en": "Relief engraving", "de": "Reliefgravur", "es": "Grabado en relieve",
    },
    "relief.no_image_body": {
        "fr": "Aucune image n'est chargée : chargez d'abord l'image dont vous voulez faire un relief.",
        "en": "No image is loaded: load the image you want to turn into a relief first.",
        "de": "Es ist kein Bild geladen: Laden Sie zuerst das Bild, aus dem ein Relief werden soll.",
        "es": "No hay ninguna imagen cargada: cargue primero la imagen que quiere convertir en relieve.",
    },
    "relief.nothing_body": {
        "fr": "Rien à graver : à ces réglages, aucun point de l'image n'atteint la première couche. Vérifiez le négatif (le noir est le plus profond), la courbe de profondeur et l'image.",
        "en": "Nothing to engrave: with these settings no point of the image reaches the first layer. Check the negative (black is deepest), the depth curve and the image.",
        "de": "Nichts zu gravieren: Bei diesen Einstellungen erreicht kein Punkt des Bildes die erste Schicht. Prüfen Sie das Negativ (Schwarz ist am tiefsten), die Tiefenkurve und das Bild.",
        "es": "Nada que grabar: con estos ajustes ningún punto de la imagen alcanza la primera capa. Compruebe el negativo (el negro es lo más profundo), la curva de profundidad y la imagen.",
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
        "fr": "Chaque case est un escalier de profondeur : sa première bande est gravée une fois, la deuxième deux fois, etc. jusqu'à ce nombre de passes. Mesurez l'épaisseur retirée à chaque marche pour trouver la profondeur par passe.",
        "en": "Each cell is a depth staircase: its first band is engraved once, the second twice, and so on up to this number of passes. Measure the thickness removed at each step to find the depth per pass.",
        "de": "Jedes Feld ist eine Tiefentreppe: Das erste Band wird einmal graviert, das zweite zweimal usw. bis zu dieser Anzahl Durchgänge. Messen Sie die an jeder Stufe abgetragene Dicke, um die Tiefe pro Durchgang zu finden.",
        "es": "Cada celda es una escalera de profundidad: su primera banda se graba una vez, la segunda dos veces, etc., hasta este número de pasadas. Mida el espesor retirado en cada escalón para hallar la profundidad por pasada.",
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
