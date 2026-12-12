"""Textes de l'interface : éditeur vectoriel (outils, propriétés, texte, formes, médaille, placement des imports). Clé -> {langue: texte} ; voir i18n/translations.py."""

TEXTS = {
    # --- Boîtes de dialogue de l'éditeur vectoriel / erreurs de sauvegarde ---
    "vector.dlg.resize_title": {
        "fr": "Redimensionner la sélection (groupe)", "en": "Resize selection (group)",
        "de": "Auswahl skalieren (Gruppe)", "es": "Redimensionar la selección (grupo)",
    },
    "vector.dlg.group_size": {
        "fr": "Taille actuelle du groupe : {w:.2f} x {h:.2f} mm", "en": "Current group size: {w:.2f} x {h:.2f} mm",
        "de": "Aktuelle Gruppengröße: {w:.2f} x {h:.2f} mm", "es": "Tamaño actual del grupo: {w:.2f} x {h:.2f} mm",
    },
    "vector.dlg.keep_ratio": {
        "fr": "Conserver le ratio largeur/hauteur", "en": "Keep width/height ratio",
        "de": "Seitenverhältnis beibehalten", "es": "Mantener la proporción ancho/alto",
    },
    "vector.dlg.new_width": {
        "fr": "Nouvelle largeur :", "en": "New width:",
        "de": "Neue Breite:", "es": "Nuevo ancho:",
    },
    "vector.dlg.new_height": {
        "fr": "Nouvelle hauteur :", "en": "New height:",
        "de": "Neue Höhe:", "es": "Nuevo alto:",
    },
    "vector.dlg.text_title_new": {
        "fr": "Texte", "en": "Text",
        "de": "Text", "es": "Texto",
    },
    "vector.dlg.text_title_edit": {
        "fr": "Modifier le texte", "en": "Edit text",
        "de": "Text bearbeiten", "es": "Editar texto",
    },
    "vector.dlg.text_default": {
        "fr": "TEXTE", "en": "TEXT",
        "de": "TEXT", "es": "TEXTO",
    },
    "vector.dlg.text_label": {
        "fr": "Texte :", "en": "Text:",
        "de": "Text:", "es": "Texto:",
    },
    "vector.dlg.font": {
        "fr": "Police :", "en": "Font:",
        "de": "Schriftart:", "es": "Fuente:",
    },
    "vector.dlg.bold": {
        "fr": "Gras", "en": "Bold",
        "de": "Fett", "es": "Negrita",
    },
    "vector.dlg.italic": {
        "fr": "Italique", "en": "Italic",
        "de": "Kursiv", "es": "Cursiva",
    },
    "vector.dlg.style": {
        "fr": "Style :", "en": "Style:",
        "de": "Stil:", "es": "Estilo:",
    },
    "vector.dlg.size_height": {
        "fr": "Taille (hauteur) :", "en": "Size (height):",
        "de": "Größe (Höhe):", "es": "Tamaño (altura):",
    },
    "vector.dlg.letter_spacing": {
        "fr": "Espacement des lettres :", "en": "Letter spacing:",
        "de": "Buchstabenabstand:", "es": "Espaciado entre letras:",
    },
    "vector.dlg.arc_radius": {
        "fr": "Texte sur un cercle, rayon :", "en": "Text on a circle, radius:",
        "de": "Text auf einem Kreis, Radius:", "es": "Texto sobre un círculo, radio:",
    },
    "vector.dlg.arc_off": {
        "fr": "Texte droit", "en": "Straight text",
        "de": "Gerader Text", "es": "Texto recto",
    },
    "vector.dlg.arc_side": {
        "fr": "Côté du cercle :", "en": "Side of the circle:",
        "de": "Seite des Kreises:", "es": "Lado del círculo:",
    },
    "vector.dlg.arc_outside": {
        "fr": "Extérieur (lettres vers l'extérieur)", "en": "Outside (letters pointing out)",
        "de": "Außen (Buchstaben nach außen)", "es": "Exterior (letras hacia fuera)",
    },
    "vector.dlg.arc_inside": {
        "fr": "Intérieur (lettres vers le centre)", "en": "Inside (letters pointing in)",
        "de": "Innen (Buchstaben zur Mitte)", "es": "Interior (letras hacia el centro)",
    },
    "vector.dlg.arc_angle": {
        "fr": "Position sur le cercle (90° = haut, 270° = bas) :",
        "en": "Position on the circle (90° = top, 270° = bottom):",
        "de": "Position auf dem Kreis (90° = oben, 270° = unten):",
        "es": "Posición en el círculo (90° = arriba, 270° = abajo):",
    },
    "vector.dlg.horizontal": {
        "fr": "Horizontal", "en": "Horizontal",
        "de": "Horizontal", "es": "Horizontal",
    },
    "vector.dlg.vertical": {
        "fr": "Vertical", "en": "Vertical",
        "de": "Vertikal", "es": "Vertical",
    },
    "vector.dlg.orientation": {
        "fr": "Orientation :", "en": "Orientation:",
        "de": "Ausrichtung:", "es": "Orientación:",
    },
    "vector.dlg.mirror": {
        "fr": "Miroir :", "en": "Mirror:",
        "de": "Spiegeln:", "es": "Espejo:",
    },
    "vector.dlg.corner_pos": {
        "fr": "Coin bas-gauche de l'objet à (mm) :", "en": "Object's bottom-left corner at (mm):",
        "de": "Untere linke Ecke des Objekts bei (mm):", "es": "Esquina inferior izquierda del objeto en (mm):",
    },
    "vector.dlg.width": {
        "fr": "Largeur :", "en": "Width:",
        "de": "Breite:", "es": "Ancho:",
    },
    "vector.dlg.height": {
        "fr": "Hauteur :", "en": "Height:",
        "de": "Höhe:", "es": "Alto:",
    },
    "vector.dlg.sides": {
        "fr": "Côtés (polygone) :", "en": "Sides (polygon):",
        "de": "Seiten (Polygon):", "es": "Lados (polígono):",
    },
    "vector.import_filter": {
        "fr": "Fichiers pris en charge (*.svg *.dxf *.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;SVG / DXF (*.svg *.dxf);;Images (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)",
        "en": "Supported files (*.svg *.dxf *.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;SVG / DXF (*.svg *.dxf);;Images (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)",
        "de": "Unterstützte Dateien (*.svg *.dxf *.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;SVG / DXF (*.svg *.dxf);;Bilder (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)",
        "es": "Archivos compatibles (*.svg *.dxf *.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;SVG / DXF (*.svg *.dxf);;Imágenes (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)",
    },
    "vector.dxf_title": {
        "fr": "Import DXF",
        "en": "DXF import",
        "de": "DXF-Import",
        "es": "Importación DXF",
    },
    "vector.dxf_err.binary": {
        "fr": "Ce DXF est au format binaire, non pris en charge. Dans ton logiciel de CAO, enregistre-le au format DXF ASCII (texte).",
        "en": "This DXF is in binary format, which is not supported. In your CAD software, save it as ASCII (text) DXF.",
        "de": "Diese DXF-Datei hat das Binärformat, das nicht unterstützt wird. Speichere sie in deiner CAD-Software als ASCII-DXF (Text).",
        "es": "Este DXF está en formato binario, que no es compatible. En tu programa de CAD, guárdalo como DXF ASCII (texto).",
    },
    "vector.dxf_err.not_dxf": {
        "fr": "Ce fichier ne ressemble pas à un DXF texte (problème à la ligne {line}).",
        "en": "This file does not look like a text DXF (problem at line {line}).",
        "de": "Diese Datei sieht nicht wie eine Text-DXF aus (Problem in Zeile {line}).",
        "es": "Este archivo no parece un DXF de texto (problema en la línea {line}).",
    },
    "vector.dxf_err.no_entities": {
        "fr": "Ce DXF ne contient aucune section d'entités (ENTITIES).",
        "en": "This DXF contains no entities section (ENTITIES).",
        "de": "Diese DXF enthält keinen Entitätenabschnitt (ENTITIES).",
        "es": "Este DXF no contiene ninguna sección de entidades (ENTITIES).",
    },
    "vector.dxf_error": {
        "fr": "Impossible de lire le DXF : {error}",
        "en": "Could not read the DXF: {error}",
        "de": "Die DXF-Datei konnte nicht gelesen werden: {error}",
        "es": "No se pudo leer el DXF: {error}",
    },
    "vector.dxf_empty": {
        "fr": "Aucune ligne, courbe ou polyligne exploitable n'a été trouvée dans ce DXF.",
        "en": "No usable line, curve or polyline was found in this DXF.",
        "de": "In dieser DXF wurde keine verwendbare Linie, Kurve oder Polylinie gefunden.",
        "es": "No se encontró ninguna línea, curva o polilínea utilizable en este DXF.",
    },
    "vector.dxf_skipped": {
        "fr": "Éléments non gérés et ignorés : {skipped}.\nAstuce : convertis les textes en courbes dans ton logiciel de CAO avant l'export.",
        "en": "Unsupported elements that were ignored: {skipped}.\nTip: convert text to curves in your CAD software before exporting.",
        "de": "Nicht unterstützte, ignorierte Elemente: {skipped}.\nTipp: Wandle Texte in deiner CAD-Software vor dem Export in Kurven um.",
        "es": "Elementos no compatibles que se ignoraron: {skipped}.\nConsejo: convierte los textos en curvas en tu programa de CAD antes de exportar.",
    },
    "vector.dxf_success": {
        "fr": "{count} objet(s) importé(s) (groupés par calque DXF) dans l'éditeur vectoriel (unité : {unit}), assigné(s) au calque « {layer} ».\nPour séparer les tracés : clic droit → Dégrouper.",
        "en": "{count} object(s) imported (grouped by DXF layer) into the vector editor (unit: {unit}), assigned to layer \"{layer}\".\nTo split paths: right-click → Ungroup.",
        "de": "{count} Objekt(e) importiert (nach DXF-Ebene gruppiert) in den Vektoreditor (Einheit: {unit}), Ebene „{layer}“.\nZum Trennen: Rechtsklick → Gruppierung aufheben.",
        "es": "{count} objeto(s) importado(s) (agrupados por capa DXF) en el editor vectorial (unidad: {unit}), asignado(s) a la capa «{layer}».\nPara separar: clic derecho → Desagrupar.",
    },
    "vector.empty_title": {
        "fr": "Le canevas est vide : par quoi commencer ?",
        "en": "The canvas is empty: where to start?",
        "de": "Die Arbeitsfläche ist leer: womit beginnen?",
        "es": "El lienzo está vacío: ¿por dónde empezar?",
    },
    "vector.empty_import": {
        "fr": "Importer un fichier",
        "en": "Import a file",
        "de": "Datei importieren",
        "es": "Importar un archivo",
    },
    "vector.empty_blank": {
        "fr": "Canevas vide",
        "en": "Blank canvas",
        "de": "Leere Zeichenfläche",
        "es": "Lienzo vacío",
    },
    "vector.empty_shape": {
        "fr": "Dessiner une forme",
        "en": "Draw a shape",
        "de": "Form zeichnen",
        "es": "Dibujar una forma",
    },
    "vector.empty_vectorize": {
        "fr": "Vectoriser une image",
        "en": "Vectorize an image",
        "de": "Bild vektorisieren",
        "es": "Vectorizar una imagen",
    },
    "vector.empty_generators": {
        "fr": "ou créer une pièce toute faite :",
        "en": "or create a ready-made piece:",
        "de": "oder ein fertiges Teil erstellen:",
        "es": "o crear una pieza lista:",
    },
    "ui.vector_import_drop": {
        "fr": "Importer SVG / DXF / image\n(ou glisser-déposer)",
        "en": "Import SVG / DXF / image\n(or drag & drop)",
        "de": "SVG / DXF / Bild importieren\n(oder per Drag & Drop)",
        "es": "Importar SVG / DXF / imagen\n(o arrastrar y soltar)",
    },
    "ui.vector_vectorize": {
        "fr": "Vectoriser une image\n(PNG, JPEG → SVG)",
        "en": "Vectorize an image\n(PNG, JPEG → SVG)",
        "de": "Bild vektorisieren\n(PNG, JPEG → SVG)",
        "es": "Vectorizar una imagen\n(PNG, JPEG → SVG)",
    },
    "ui.vector_vectorize_tip": {
        "fr": "Ouvre l'onglet « Vectorisation d'image » : une photo ou un dessin devient un tracé vectoriel.",
        "en": "Opens the \"Image vectorization\" tab: a photo or drawing becomes a vector path.",
        "de": "Öffnet den Tab „Bildvektorisierung“: Ein Foto oder eine Zeichnung wird zum Vektorpfad.",
        "es": "Abre la pestaña «Vectorización de imagen»: una foto o un dibujo se convierte en trazado vectorial.",
    },
    "ui.vector_generators": {
        "fr": "Générateurs",
        "en": "Generators",
        "de": "Generatoren",
        "es": "Generadores",
    },
    "ui.vector_generators_tip": {
        "fr": "Créer une pièce toute faite : boîte, puzzle, boule de Noël, porte-clés.",
        "en": "Create a ready-made piece: box, puzzle, Christmas ornament, keychain.",
        "de": "Ein fertiges Teil erstellen: Box, Puzzle, Weihnachtskugel, Schlüsselanhänger.",
        "es": "Crear una pieza lista: caja, puzle, bola de Navidad, llavero.",
    },
    "ui.vector_camera_toggle": {
        "fr": "Fond caméra",
        "en": "Camera background",
        "de": "Kamera-Hintergrund",
        "es": "Fondo de cámara",
    },
    "ui.vector_camera_toggle_tip": {
        "fr": "Affiche l'image de la caméra sous la grille (capture à l'activation) pour placer le travail sur la vraie matière. Demande la calibration optique et l'alignement (Outils > Caméra).",
        "en": "Shows the camera image under the grid (captured when turned on) to place the work on the real material. Needs the lens calibration and the alignment (Tools > Camera).",
        "de": "Zeigt das Kamerabild unter dem Raster (Aufnahme beim Einschalten), um die Arbeit auf dem echten Material zu platzieren. Erfordert Objektivkalibrierung und Ausrichtung (Werkzeuge > Kamera).",
        "es": "Muestra la imagen de la cámara bajo la cuadrícula (captura al activarlo) para colocar el trabajo sobre el material real. Requiere la calibración óptica y la alineación (Herramientas > Cámara).",
    },
    "ui.vector_camera_refresh": {
        "fr": "Actualiser l'image caméra",
        "en": "Refresh camera image",
        "de": "Kamerabild aktualisieren",
        "es": "Actualizar la imagen de la cámara",
    },
    "ui.vector_camera_refresh_tip": {
        "fr": "Recapture la caméra et met à jour le fond (après avoir posé ou déplacé la matière).",
        "en": "Captures the camera again and updates the background (after placing or moving the material).",
        "de": "Nimmt die Kamera erneut auf und aktualisiert den Hintergrund (nach dem Auflegen oder Verschieben des Materials).",
        "es": "Vuelve a capturar la cámara y actualiza el fondo (tras colocar o mover el material).",
    },

    # --- Imbrication automatique ---
    "ui.vector_nesting": {
        "fr": "🧩 Imbrication auto",
        "en": "🧩 Auto-nesting",
        "de": "🧩 Auto-Anordnung",
        "es": "🧩 Anidado automático",
    },
    "ui.vector_nesting_tip": {
        "fr": "Range automatiquement les pièces sur la feuille pour gaspiller le moins de matière possible.",
        "en": "Automatically arranges the parts on the sheet to waste as little material as possible.",
        "de": "Ordnet die Teile automatisch auf dem Blatt an, damit möglichst wenig Material verschwendet wird.",
        "es": "Coloca automáticamente las piezas en la hoja para desperdiciar el mínimo de material.",
    },
    "ui.vector_serial_duplicate": {
        "fr": "Dupliquer en série…",
        "en": "Duplicate in series…",
        "de": "In Serie duplizieren…",
        "es": "Duplicar en serie…",
    },
    "ui.vector_jig": {
        "fr": "Gabarit de placement…",
        "en": "Placement jig…",
        "de": "Platzierungsschablone…",
        "es": "Plantilla de colocación…",
    },

    "dim.keep_ratio": {
        "fr": "Conserver le ratio",
        "en": "Keep aspect ratio",
        "de": "Seitenverhältnis beibehalten",
        "es": "Mantener la proporción",
    },
    "dim.width": {
        "fr": "Largeur (mm) :",
        "en": "Width (mm):",
        "de": "Breite (mm):",
        "es": "Ancho (mm):",
    },
    "dim.height": {
        "fr": "Hauteur (mm) :",
        "en": "Height (mm):",
        "de": "Höhe (mm):",
        "es": "Alto (mm):",
    },
    "dim.origin": {
        "fr": "Point d'ancrage :",
        "en": "Anchor point:",
        "de": "Ankerpunkt:",
        "es": "Punto de anclaje:",
    },
    "dim.offset_x": {
        "fr": "Décalage X (mm) :",
        "en": "X Offset (mm):",
        "de": "X-Versatz (mm):",
        "es": "Desplazamiento X (mm):",
    },
    "dim.offset_y": {
        "fr": "Décalage Y (mm) :",
        "en": "Y Offset (mm):",
        "de": "Y-Versatz (mm):",
        "es": "Desplazamiento Y (mm):",
    },
    # --- Éditeur vectoriel ---
    "vector.no_layer_title": {
        "fr": "Aucun calque",
        "en": "No Layer",
        "de": "Keine Ebene",
        "es": "Ninguna capa",
    },
    "vector.no_layer_body": {
        "fr": "Crée d'abord un calque dans l'onglet 'Calques'.",
        "en": "Create a layer first in the 'Layers' tab.",
        "de": "Erstelle zuerst eine Ebene im Reiter „Ebenen“.",
        "es": "Crea primero una capa en la pestaña «Capas».",
    },
    "vector.selection_title": {
        "fr": "Sélection",
        "en": "Selection",
        "de": "Auswahl",
        "es": "Selección",
    },
    "vector.no_selection": {
        "fr": "Sélectionne d'abord un objet dans le canevas.",
        "en": "Select an object in the canvas first.",
        "de": "Wähle zuerst ein Objekt auf der Zeichenfläche aus.",
        "es": "Selecciona primero un objeto en el lienzo.",
    },
    "vector.nodes_pick": {
        "fr": "Édition des nœuds : clique sur un tracé pour faire apparaître ses points.",
        "en": "Node editing: click a path to show its points.",
        "de": "Knotenbearbeitung: Auf einen Pfad klicken, um seine Punkte anzuzeigen.",
        "es": "Edición de nodos: haz clic en un trazado para mostrar sus puntos.",
    },
    "vector.nodes_hint": {
        "fr": "Édition des nœuds : clique sur un point pour voir ses poignées de courbe (Maj+clic ou un cadre pour "
              "en choisir plusieurs, Ctrl+A pour tous), glisse les points ou une poignée, double-clique sur un trait "
              "pour ajouter un point, Suppr pour retirer les points choisis ; Entrée ou Échap pour terminer.",
        "en": "Node editing: click a point to show its curve handles (Shift+click or a frame to pick several, "
              "Ctrl+A for all), drag the points or a handle, double-click a line to add a point, Delete to remove "
              "the chosen points; Enter or Esc to finish.",
        "de": "Knotenbearbeitung: Auf einen Punkt klicken, um seine Kurvenanfasser zu zeigen (Umschalt+Klick oder "
              "ein Rahmen für mehrere, Strg+A für alle), Punkte oder Anfasser ziehen, Doppelklick auf eine Linie "
              "fügt einen Punkt hinzu, Entf entfernt die gewählten Punkte; Eingabe oder Esc zum Beenden.",
        "es": "Edición de nodos: haz clic en un punto para ver sus tiradores de curva (Mayús+clic o un marco para "
              "elegir varios, Ctrl+A para todos), arrastra los puntos o un tirador, doble clic en una línea para "
              "añadir un punto, Supr para quitar los puntos elegidos; Intro o Esc para terminar.",
    },
    "vector.nodes_pick_node": {
        "fr": "Clique d'abord sur un point du tracé.",
        "en": "Click a point of the path first.",
        "de": "Zuerst auf einen Punkt des Pfads klicken.",
        "es": "Haz clic primero en un punto del trazado.",
    },
    "vector.svg_properties": {
        "fr": "Propriétés de l'élément SVG (calque, taille)",
        "en": "SVG Element Properties (layer, size)",
        "de": "Eigenschaften des SVG-Elements (Ebene, Größe)",
        "es": "Propiedades del elemento SVG (capa, tamaño)",
    },
    "vector.fullscreen_title": {
        "fr": "Graver une image vectorielle — plein écran",
        "en": "Engrave a vector image — full screen",
        "de": "Vektorbild gravieren — Vollbild",
        "es": "Grabar una imagen vectorial — pantalla completa",
    },
    "vector.close_fullscreen": {
        "fr": "✕ Fermer le plein écran (retour à la fenêtre normale)",
        "en": "✕ Exit full screen (return to normal window)",
        "de": "✕ Vollbild schließen (zum normalen Fenster zurückkehren)",
        "es": "✕ Cerrar pantalla completa (volver a la ventana normal)",
    },
    "vector.import_title": {
        "fr": "Importer un SVG, un DXF ou une image",
        "en": "Import an SVG, DXF or image",
        "de": "SVG, DXF oder Bild importieren",
        "es": "Importar un SVG, un DXF o una imagen",
    },
    "vector.svg_error_title": {
        "fr": "Erreur d'import SVG",
        "en": "SVG Import Error",
        "de": "SVG-Importfehler",
        "es": "Error de importación SVG",
    },
    "vector.svg_error": {
        "fr": "Impossible d'importer ce fichier :\n{error}",
        "en": "Unable to import this file:\n{error}",
        "de": "Diese Datei konnte nicht importiert werden:\n{error}",
        "es": "No se puede importar este archivo:\n{error}",
    },
    "vector.svg_empty_title": {
        "fr": "Import SVG",
        "en": "SVG Import",
        "de": "SVG-Import",
        "es": "Importación SVG",
    },
    "vector.svg_empty": {
        "fr": "Aucun élément exploitable n'a été trouvé dans ce fichier.",
        "en": "No usable element was found in this file.",
        "de": "In dieser Datei wurde kein verwendbares Element gefunden.",
        "es": "No se encontró ningún elemento utilizable en este archivo.",
    },
    "vector.svg_success_title": {
        "fr": "Import SVG réussi",
        "en": "SVG Import Successful",
        "de": "SVG-Import erfolgreich",
        "es": "Importación SVG correcta",
    },
    "vector.svg_success": {
        "fr": "{count} objet(s) importé(s) dans l'éditeur vectoriel (groupé), "
              "assigné(s) au calque « {layer} ».\n\n"
              "Pour séparer les tracés : clic droit → Dégrouper, puis assigne "
              "chaque partie au calque souhaité.",
        "en": "{count} object(s) imported into the vector editor (grouped), "
              "assigned to layer “{layer}”.\n\n"
              "To split the paths: right-click → Ungroup, then assign each "
              "part to the desired layer.",
        "de": "{count} Objekt(e) in den Vektor-Editor importiert (gruppiert) und "
              "der Ebene „{layer}“ zugewiesen.\n\n"
              "Zum Trennen der Pfade: Rechtsklick → Gruppierung aufheben, dann "
              "jede Teilform einer Ebene zuweisen.",
        "es": "{count} objeto(s) importado(s) en el editor vectorial (agrupado) y "
              "asignado(s) a la capa «{layer}».\n\n"
              "Para separar los trazos: clic derecho → Desagrupar, luego asigna "
              "cada parte a la capa deseada.",
    },
    "vector.no_engrave_layer": {
        "fr": "Aucun calque en mode Gravure : l'image utilisera les réglages du calque sélectionné.",
        "en": "No layer in Engrave mode: the image will use the settings of the selected layer.",
        "de": "Keine Ebene im Gravurmodus: Das Bild verwendet die Einstellungen der ausgewählten Ebene.",
        "es": "Ninguna capa en modo Grabado: la imagen usará los ajustes de la capa seleccionada.",
    },
    "ui.vector_add_text": {
        "fr": "+ Texte",
        "en": "+ Text",
        "de": "+ Text",
        "es": "+ Texto",
    },
    "ui.vector_tool_select": {
        "fr": "Sélection",
        "en": "Select",
        "de": "Auswahl",
        "es": "Selección",
    },
    "ui.vector_tool_select_tip": {
        "fr": "Outil sélection (déplacer, sélection multiple)",
        "en": "Selection tool (move, multi-select)",
        "de": "Auswahlwerkzeug (verschieben, Mehrfachauswahl)",
        "es": "Herramienta de selección (mover, selección múltiple)",
    },
    "ui.vector_node_cusp": {"fr": "Nœud dur", "en": "Cusp node", "de": "Spitzer Knoten", "es": "Nodo agudo"},
    "ui.vector_node_cusp_tip": {
        "fr": "Nœud dur : ses deux poignées bougent séparément, pour faire un angle",
        "en": "Cusp node: its two handles move independently, to make a corner",
        "de": "Spitzer Knoten: Beide Anfasser bewegen sich unabhängig, für eine Ecke",
        "es": "Nodo agudo: sus dos tiradores se mueven por separado, para hacer un ángulo",
    },
    "ui.vector_node_smooth": {"fr": "Nœud doux", "en": "Smooth node", "de": "Glatter Knoten", "es": "Nodo suave"},
    "ui.vector_node_smooth_tip": {
        "fr": "Nœud doux : ses deux poignées restent alignées, la courbe passe sans angle",
        "en": "Smooth node: its two handles stay aligned, the curve has no corner",
        "de": "Glatter Knoten: Beide Anfasser bleiben in einer Linie, die Kurve hat keine Ecke",
        "es": "Nodo suave: sus dos tiradores quedan alineados, la curva pasa sin ángulo",
    },
    "ui.vector_node_symmetric": {
        "fr": "Nœud symétrique", "en": "Symmetric node", "de": "Symmetrischer Knoten", "es": "Nodo simétrico",
    },
    "ui.vector_node_symmetric_tip": {
        "fr": "Nœud symétrique : ses deux poignées restent alignées et de même longueur",
        "en": "Symmetric node: its two handles stay aligned and of the same length",
        "de": "Symmetrischer Knoten: Beide Anfasser bleiben in einer Linie und gleich lang",
        "es": "Nodo simétrico: sus dos tiradores quedan alineados y de la misma longitud",
    },
    "ui.vector_node_auto": {
        "fr": "Lissage automatique", "en": "Auto-smooth", "de": "Automatisch glätten", "es": "Suavizado automático",
    },
    "ui.vector_node_auto_tip": {
        "fr": "Lissage automatique : poignées alignées, recalculées d'après les nœuds voisins quand ils bougent",
        "en": "Auto-smooth: aligned handles, recomputed from the neighbouring nodes when they move",
        "de": "Automatisch glätten: Ausgerichtete Anfasser, neu berechnet aus den Nachbarknoten, wenn sie sich bewegen",
        "es": "Suavizado automático: tiradores alineados, recalculados a partir de los nodos vecinos cuando se mueven",
    },
    "ui.vector_segment_line": {
        "fr": "Segments en droites", "en": "Segments to lines", "de": "Segmente zu Linien",
        "es": "Segmentos a rectas",
    },
    "ui.vector_segment_line_tip": {
        "fr": "Les segments qui touchent le point choisi deviennent des droites",
        "en": "The segments touching the chosen point become straight lines",
        "de": "Die Segmente am gewählten Punkt werden zu geraden Linien",
        "es": "Los segmentos que tocan el punto elegido se vuelven rectas",
    },
    "ui.vector_segment_curve": {
        "fr": "Segments en courbes", "en": "Segments to curves", "de": "Segmente zu Kurven",
        "es": "Segmentos a curvas",
    },
    "ui.vector_segment_curve_tip": {
        "fr": "Les segments qui touchent le point choisi deviennent des courbes, avec des poignées à glisser",
        "en": "The segments touching the chosen point become curves, with handles to drag",
        "de": "Die Segmente am gewählten Punkt werden zu Kurven, mit Anfassern zum Ziehen",
        "es": "Los segmentos que tocan el punto elegido se vuelven curvas, con tiradores para arrastrar",
    },
    "ui.vector_tool_nodes": {
        "fr": "Nœuds",
        "en": "Nodes",
        "de": "Knoten",
        "es": "Nodos",
    },
    "ui.vector_tool_nodes_tip": {
        "fr": "Édition des nœuds d'un tracé (Entrée ou Échap pour revenir à la sélection)",
        "en": "Edit the nodes of a path (Enter or Esc to go back to selection)",
        "de": "Knoten eines Pfads bearbeiten (Eingabe oder Esc für die Auswahl)",
        "es": "Editar los nodos de un trazado (Intro o Esc para volver a la selección)",
    },
    "ui.vector_tool_polyline": {
        "fr": "Trait",
        "en": "Polyline",
        "de": "Linienzug",
        "es": "Polilínea",
    },
    "ui.vector_tool_polyline_tip": {
        "fr": "Tracer des segments droits : un clic par point, Entrée pour terminer (Échap pour annuler)",
        "en": "Draw straight segments: one click per point, Enter to finish (Esc to cancel)",
        "de": "Gerade Segmente zeichnen: ein Klick pro Punkt, Eingabe zum Beenden (Esc zum Abbrechen)",
        "es": "Dibujar segmentos rectos: un clic por punto, Intro para terminar (Esc para cancelar)",
    },
    "ui.vector_tool_bezier": {
        "fr": "Courbe de Bézier",
        "en": "Bézier curve",
        "de": "Bézierkurve",
        "es": "Curva de Bézier",
    },
    "ui.vector_tool_bezier_tip": {
        "fr": "Tracer une courbe : un clic par point, Entrée pour terminer (Échap pour annuler)",
        "en": "Draw a curve: one click per point, Enter to finish (Esc to cancel)",
        "de": "Kurve zeichnen: ein Klick pro Punkt, Eingabe zum Beenden (Esc zum Abbrechen)",
        "es": "Dibujar una curva: un clic por punto, Intro para terminar (Esc para cancelar)",
    },
    "ui.vector_tool_rect": {
        "fr": "Rectangle",
        "en": "Rectangle",
        "de": "Rechteck",
        "es": "Rectángulo",
    },
    "ui.vector_tool_rect_tip": {
        "fr": "Tracer un rectangle en 3 points : 2 clics pour un côté, puis tirer pour l'autre dimension (Échap pour annuler)",
        "en": "Draw a rectangle in 3 points: 2 clicks for one side, then drag for the other dimension (Esc to cancel)",
        "de": "Rechteck in 3 Punkten zeichnen: 2 Klicks für eine Seite, dann ziehen für die andere Abmessung (Esc zum Abbrechen)",
        "es": "Dibujar un rectángulo en 3 puntos: 2 clics para un lado, luego arrastrar para la otra dimensión (Esc para cancelar)",
    },
    "ui.vector_tool_ellipse": {
        "fr": "Ellipse",
        "en": "Ellipse",
        "de": "Ellipse",
        "es": "Elipse",
    },
    "ui.vector_tool_ellipse_tip": {
        "fr": "Tracer une ellipse d'un seul geste : clic-glisser d'un coin du cadre à l'autre ; Maj : un cercle ; Alt : depuis le centre (Échap pour annuler)",
        "en": 'Draw an ellipse in one go: click-drag from one corner of its frame to the opposite one; Shift: a circle; Alt: from the centre (Esc to cancel)',
        "de": 'Ellipse in einem Zug zeichnen: von einer Ecke des Rahmens zur gegenüberliegenden ziehen; Umschalt: ein Kreis; Alt: von der Mitte aus (Esc zum Abbrechen)',
        "es": 'Dibujar una elipse de un solo gesto: clic y arrastrar de una esquina del marco a la opuesta; Mayús: un círculo; Alt: desde el centro (Esc para cancelar)',
    },
    "ui.vector_tool_polygon": {
        "fr": "Polygone",
        "en": "Polygon",
        "de": "Polygon",
        "es": "Polígono",
    },
    "ui.vector_tool_polygon_tip": {
        "fr": "Tracer un polygone régulier d'un seul geste : clic-glisser du centre vers un sommet ; le nombre de "
              "côtés se change dans les propriétés (Échap pour annuler)",
        "en": "Draw a regular polygon in one go: click-drag from the centre to a corner; change the number of sides "
              "in the properties (Esc to cancel)",
        "de": "Regelmäßiges Polygon in einem Zug zeichnen: vom Mittelpunkt zu einer Ecke ziehen; die Anzahl der "
              "Seiten wird in den Eigenschaften geändert (Esc zum Abbrechen)",
        "es": "Dibujar un polígono regular de un solo gesto: clic y arrastrar del centro a un vértice; el número de "
              "lados se cambia en las propiedades (Esc para cancelar)",
    },
    "objects.shape_edit_hint": {
        "fr": "Une forme se règle dans les propriétés, sous la liste des objets : taille, position, côtés d'un "
              "polygone.",
        "en": "A shape is adjusted in the properties, below the object list: size, position, sides of a polygon.",
        "de": "Eine Form wird in den Eigenschaften unter der Objektliste eingestellt: Größe, Position, Seiten eines "
              "Polygons.",
        "es": "Una forma se ajusta en las propiedades, bajo la lista de objetos: tamaño, posición, lados de un "
              "polígono.",
    },
    "ui.vector_tool_circle": {
        "fr": "Cercle",
        "en": "Circle",
        "de": "Kreis",
        "es": "Círculo",
    },
    "ui.vector_tool_circle_tip": {
        "fr": "Tracer un cercle d'un seul geste : clic-glisser du centre vers le bord (Échap pour annuler)",
        "en": "Draw a circle in one go: click-drag from the centre to the edge (Esc to cancel)",
        "de": "Kreis in einem Zug zeichnen: vom Mittelpunkt zum Rand ziehen (Esc zum Abbrechen)",
        "es": "Dibujar un círculo de un solo gesto: clic y arrastrar del centro al borde (Esc para cancelar)",
    },
    "vector.dlg.anchor": {
        "fr": "Lettres par rapport au trait :",
        "en": "Letters relative to the line:",
        "de": "Buchstaben zur Linie:",
        "es": "Letras respecto a la línea:",
    },
    "vector.dlg.anchor_above": {
        "fr": "Posées sur le trait (au-dessus)",
        "en": "Sitting on the line (above)",
        "de": "Auf der Linie (darüber)",
        "es": "Sobre la línea (encima)",
    },
    "vector.dlg.anchor_center": {
        "fr": "Centrées sur le trait",
        "en": "Centered on the line",
        "de": "Auf der Linie zentriert",
        "es": "Centradas en la línea",
    },
    "vector.dlg.anchor_below": {
        "fr": "Accrochées sous le trait (à l'intérieur, lisible)",
        "en": "Hanging under the line (inside, readable)",
        "de": "Unter der Linie hängend (innen, lesbar)",
        "es": "Colgadas bajo la línea (dentro, legible)",
    },
    "vector.dlg.spread": {
        "fr": "Étaler le texte sur :",
        "en": "Spread the text over:",
        "de": "Text verteilen auf:",
        "es": "Extender el texto sobre:",
    },
    "vector.dlg.spread_btn": {
        "fr": "Étaler",
        "en": "Spread",
        "de": "Verteilen",
        "es": "Extender",
    },
    "vector.dlg.spread_tip": {
        "fr": "Règle l'espacement des lettres pour que le texte couvre cette part du cercle ou du contour (100 % = tout le tour).",
        "en": "Sets the letter spacing so the text covers this share of the circle or outline (100 % = all the way round).",
        "de": "Stellt den Buchstabenabstand so ein, dass der Text diesen Anteil des Kreises oder der Kontur abdeckt (100 % = ganz herum).",
        "es": "Ajusta el espaciado para que el texto cubra esta parte del círculo o del contorno (100 % = toda la vuelta).",
    },
    "vector.dlg.preset": {
        "fr": "Préréglage :",
        "en": "Preset:",
        "de": "Voreinstellung:",
        "es": "Preajuste:",
    },
    "vector.dlg.preset_none": {
        "fr": "— aucun —",
        "en": "— none —",
        "de": "— keine —",
        "es": "— ninguno —",
    },
    "vector.dlg.preset_save": {
        "fr": "Enregistrer…",
        "en": "Save…",
        "de": "Speichern…",
        "es": "Guardar…",
    },
    "vector.dlg.preset_delete": {
        "fr": "Supprimer",
        "en": "Delete",
        "de": "Löschen",
        "es": "Eliminar",
    },
    "vector.dlg.preset_name_title": {
        "fr": "Préréglage de texte",
        "en": "Text preset",
        "de": "Text-Voreinstellung",
        "es": "Preajuste de texto",
    },
    "vector.dlg.preset_name_label": {
        "fr": "Nom du préréglage :",
        "en": "Preset name:",
        "de": "Name der Voreinstellung:",
        "es": "Nombre del preajuste:",
    },
    "vector.medal": {
        "fr": "Texte de médaille (haut + bas)…",
        "en": "Medal text (top + bottom)…",
        "de": "Medaillentext (oben + unten)…",
        "es": "Texto de medalla (arriba + abajo)…",
    },
    "vector.medal_title": {
        "fr": "Texte de médaille",
        "en": "Medal text",
        "de": "Medaillentext",
        "es": "Texto de medalla",
    },
    "vector.medal.top": {
        "fr": "Texte du haut :",
        "en": "Top text:",
        "de": "Text oben:",
        "es": "Texto de arriba:",
    },
    "vector.medal.bottom": {
        "fr": "Texte du bas :",
        "en": "Bottom text:",
        "de": "Text unten:",
        "es": "Texto de abajo:",
    },
    "vector.medal.margin": {
        "fr": "Distance au bord :",
        "en": "Distance from the edge:",
        "de": "Abstand zum Rand:",
        "es": "Distancia al borde:",
    },
    "vector.medal_need_guide": {
        "fr": "Sélectionnez un seul objet à contour fermé (cercle, ellipse, rectangle...).",
        "en": "Select a single object with a closed outline (circle, ellipse, rectangle...).",
        "de": "Wählen Sie ein einzelnes Objekt mit geschlossener Kontur (Kreis, Ellipse, Rechteck ...).",
        "es": "Seleccione un solo objeto con contorno cerrado (círculo, elipse, rectángulo...).",
    },
    "vector.text_resync": {
        "fr": "Resynchroniser le texte avec son objet",
        "en": "Resync the text with its object",
        "de": "Text mit seinem Objekt neu abgleichen",
        "es": "Resincronizar el texto con su objeto",
    },
    "vector.text_resynced": {
        "fr": "Texte resynchronisé avec son objet.",
        "en": "Text resynced with its object.",
        "de": "Text mit seinem Objekt abgeglichen.",
        "es": "Texto resincronizado con su objeto.",
    },
    "vector.follow_handle_tip": {
        "fr": "Glisser pour déplacer le texte le long du contour",
        "en": "Drag to move the text along the outline",
        "de": "Ziehen, um den Text entlang der Kontur zu verschieben",
        "es": "Arrastre para mover el texto a lo largo del contorno",
    },
    "vector.text_follow": {
        "fr": "Courber le texte sur le tracé",
        "en": "Bend text along the curve",
        "de": "Text entlang der Kurve biegen",
        "es": "Curvar el texto sobre el trazado",
    },
    "vector.text_follow_title": {
        "fr": "Texte le long d'un objet",
        "en": "Text along an object",
        "de": "Text entlang eines Objekts",
        "es": "Texto a lo largo de un objeto",
    },
    "vector.text_follow_need_two": {
        "fr": "Sélectionnez un texte ET l'objet dont il doit suivre le contour (cercle, ellipse, courbe, forme importée...) : cliquez sur l'un, puis Maj + clic sur l'autre.",
        "en": "Select a text AND the object whose outline it must follow (circle, ellipse, curve, imported shape...): click one, then Shift + click the other.",
        "de": "Wählen Sie einen Text UND das Objekt, dessen Kontur er folgen soll (Kreis, Ellipse, Kurve, importierte Form ...): erst eines anklicken, dann Umschalt + Klick auf das andere.",
        "es": "Seleccione un texto Y el objeto cuyo contorno debe seguir (círculo, elipse, curva, forma importada...): haga clic en uno y luego Mayús + clic en el otro.",
    },
    "vector.dlg.follow_place": {
        "fr": "Placer le texte :",
        "en": "Place the text:",
        "de": "Text platzieren:",
        "es": "Colocar el texto:",
    },
    "vector.dlg.follow_place_custom": {
        "fr": "Position libre (voir ci-dessous)",
        "en": "Free position (see below)",
        "de": "Freie Position (siehe unten)",
        "es": "Posición libre (ver abajo)",
    },
    "vector.dlg.follow_place_top": {
        "fr": "En haut", "en": "At the top", "de": "Oben", "es": "Arriba",
    },
    "vector.dlg.follow_place_bottom": {
        "fr": "En bas", "en": "At the bottom", "de": "Unten", "es": "Abajo",
    },
    "vector.dlg.follow_place_left": {
        "fr": "À gauche", "en": "On the left", "de": "Links", "es": "A la izquierda",
    },
    "vector.dlg.follow_place_right": {
        "fr": "À droite", "en": "On the right", "de": "Rechts", "es": "A la derecha",
    },
    "vector.dlg.follow_pos": {
        "fr": "Position sur le tracé :",
        "en": "Position along the outline:",
        "de": "Position auf der Kontur:",
        "es": "Posición en el contorno:",
    },
    "vector.dlg.follow_reverse": {
        "fr": "Texte à l'intérieur / de l'autre côté du trait (inverse le sens de lecture)",
        "en": "Text inside / on the other side of the line (reverses the reading direction)",
        "de": "Text innen / auf der anderen Seite der Linie (kehrt die Leserichtung um)",
        "es": "Texto por dentro / al otro lado de la línea (invierte el sentido de lectura)",
    },
    "vector.dlg.follow_gap": {
        "fr": "Distance au tracé :",
        "en": "Distance from the outline:",
        "de": "Abstand zur Kontur:",
        "es": "Distancia al contorno:",
    },
    "vector.dlg.follow_detach": {
        "fr": "Détacher du tracé (redevient un texte droit)",
        "en": "Detach from the outline (back to straight text)",
        "de": "Von der Kontur lösen (wieder gerader Text)",
        "es": "Separar del contorno (vuelve a ser texto recto)",
    },
    "ui.vector_import_svg": {
        "fr": "📥 Importer un SVG ou un DXF (multi-calques), ou une image à graver",
        "en": "📥 Import an SVG or DXF (multi-layer), or an image to engrave",
        "de": "📥 SVG oder DXF (mehrere Ebenen) oder ein Bild zum Gravieren importieren",
        "es": "📥 Importar un SVG o DXF (multicapa), o una imagen para grabar",
    },
    "ui.vector_edit_selection": {
        "fr": "Modifier la sélection",
        "en": "Edit selection",
        "de": "Auswahl bearbeiten",
        "es": "Editar selección",
    },
    "ui.vector_rotate_90": {
        "fr": "↻ Pivoter 90°",
        "en": "↻ Rotate 90°",
        "de": "↻ 90° drehen",
        "es": "↻ Girar 90°",
    },
    "ui.vector_duplicate": {
        "fr": "Dupliquer",
        "en": "Duplicate",
        "de": "Duplizieren",
        "es": "Duplicar",
    },
    "ui.vector_delete": {
        "fr": "Supprimer",
        "en": "Delete",
        "de": "Löschen",
        "es": "Eliminar",
    },
    "ui.vector_delete_all": {
        "fr": "Tout supprimer",
        "en": "Delete all",
        "de": "Alles löschen",
        "es": "Eliminar todo",
    },
    "vector.delete_all_title": {
        "fr": "Tout supprimer",
        "en": "Delete all",
        "de": "Alles löschen",
        "es": "Eliminar todo",
    },
    "vector.delete_all_question": {
        "fr": "Supprimer les {count} objets de l'éditeur vectoriel ?\n\nCtrl+Z (Annuler) les fait revenir.",
        "en": "Delete the {count} objects of the vector editor?\n\nCtrl+Z (Undo) brings them back.",
        "de": "Die {count} Objekte des Vektoreditors löschen?\n\nStrg+Z (Rückgängig) holt sie zurück.",
        "es": "¿Eliminar los {count} objetos del editor vectorial?\n\nCtrl+Z (Deshacer) los recupera.",
    },
    "vector.place_title": {
        "fr": "Ajouter le dessin",
        "en": "Add the drawing",
        "de": "Zeichnung hinzufügen",
        "es": "Añadir el dibujo",
    },
    "vector.place_question": {
        "fr": "L'éditeur vectoriel contient déjà {count} objet(s). Que faire du nouveau dessin ?\n\nCtrl+Z (Annuler) revient en arrière.",
        "en": "The vector editor already holds {count} object(s). What should be done with the new drawing?\n\nCtrl+Z (Undo) goes back.",
        "de": "Der Vektoreditor enthält bereits {count} Objekt(e). Was soll mit der neuen Zeichnung geschehen?\n\nStrg+Z (Rückgängig) macht es rückgängig.",
        "es": "El editor vectorial ya contiene {count} objeto(s). ¿Qué hacer con el nuevo dibujo?\n\nCtrl+Z (Deshacer) vuelve atrás.",
    },
    "vector.place_add": {
        "fr": "Ajouter sans toucher aux objets",
        "en": "Add, keep the objects",
        "de": "Hinzufügen, Objekte behalten",
        "es": "Añadir sin tocar los objetos",
    },
    "vector.place_replace": {
        "fr": "Supprimer les objets présents",
        "en": "Delete the existing objects",
        "de": "Vorhandene Objekte löschen",
        "es": "Eliminar los objetos presentes",
    },
    "vector.place_right": {
        "fr": "Ajouter à droite",
        "en": "Add to the right",
        "de": "Rechts hinzufügen",
        "es": "Añadir a la derecha",
    },
    "vector.place_above": {
        "fr": "Ajouter au-dessus",
        "en": "Add above",
        "de": "Oben hinzufügen",
        "es": "Añadir encima",
    },
    "ui.vector_undo": {
        "fr": "↶ Annuler (Ctrl+Z)",
        "en": "↶ Undo (Ctrl+Z)",
        "de": "↶ Rückgängig (Ctrl+Z)",
        "es": "↶ Deshacer (Ctrl+Z)",
    },
    "ui.vector_redo": {
        "fr": "↷ Refaire (Ctrl+Y)",
        "en": "↷ Redo (Ctrl+Y)",
        "de": "↷ Wiederholen (Ctrl+Y)",
        "es": "↷ Rehacer (Ctrl+Y)",
    },
    "ui.vector_zoom_in": {
        "fr": "Zoom avant (Ctrl++)",
        "en": "Zoom in (Ctrl++)",
        "de": "Vergrößern (Ctrl++)",
        "es": "Acercar (Ctrl++)",
    },
    "ui.vector_zoom_out": {
        "fr": "Zoom arrière (Ctrl+-)",
        "en": "Zoom out (Ctrl+-)",
        "de": "Verkleinern (Ctrl+-)",
        "es": "Alejar (Ctrl+-)",
    },
    "ui.vector_align_box": {
        "fr": "Alignement / distribution",
        "en": "Alignment / distribution",
        "de": "Ausrichtung / Verteilung",
        "es": "Alineación / distribución",
    },
    # Infobulles de la barre d'alignement (boutons à pictogramme seul).
    "ui.vector_align_left_tip": {
        "fr": "Aligner à gauche", "en": "Align left",
        "de": "Links ausrichten", "es": "Alinear a la izquierda",
    },
    "ui.vector_align_center_h_tip": {
        "fr": "Centrer horizontalement", "en": "Center horizontally",
        "de": "Horizontal zentrieren", "es": "Centrar horizontalmente",
    },
    "ui.vector_align_right_tip": {
        "fr": "Aligner à droite", "en": "Align right",
        "de": "Rechts ausrichten", "es": "Alinear a la derecha",
    },
    "ui.vector_align_top_tip": {
        "fr": "Aligner en haut", "en": "Align top",
        "de": "Oben ausrichten", "es": "Alinear arriba",
    },
    "ui.vector_align_middle_v_tip": {
        "fr": "Centrer verticalement", "en": "Center vertically",
        "de": "Vertikal zentrieren", "es": "Centrar verticalmente",
    },
    "ui.vector_align_bottom_tip": {
        "fr": "Aligner en bas", "en": "Align bottom",
        "de": "Unten ausrichten", "es": "Alinear abajo",
    },
    "ui.vector_distribute_h_tip": {
        "fr": "Répartir horizontalement", "en": "Distribute horizontally",
        "de": "Horizontal verteilen", "es": "Distribuir horizontalmente",
    },
    "ui.vector_distribute_v_tip": {
        "fr": "Répartir verticalement", "en": "Distribute vertically",
        "de": "Vertikal verteilen", "es": "Distribuir verticalmente",
    },
    "ui.vector_align_left": {
        "fr": "⊢ Gauche", "en": "⊢ Left", "de": "⊢ Links", "es": "⊢ Izquierda",
    },
    "ui.vector_align_center_h": {
        "fr": "⊟ Centre H", "en": "⊟ Center H", "de": "⊟ Mitte H", "es": "⊟ Centro H",
    },
    "ui.vector_align_right": {
        "fr": "⊣ Droite", "en": "⊣ Right", "de": "⊣ Rechts", "es": "⊣ Derecha",
    },
    "ui.vector_align_top": {
        "fr": "⊤ Haut", "en": "⊤ Top", "de": "⊤ Oben", "es": "⊤ Arriba",
    },
    "ui.vector_align_middle_v": {
        "fr": "⊞ Milieu V", "en": "⊞ Middle V", "de": "⊞ Mitte V", "es": "⊞ Centro V",
    },
    "ui.vector_align_bottom": {
        "fr": "⊥ Bas", "en": "⊥ Bottom", "de": "⊥ Unten", "es": "⊥ Abajo",
    },
    "ui.vector_distribute_h": {
        "fr": "⇹ Répartir H", "en": "⇹ Distribute H",
        "de": "⇹ Verteilen H", "es": "⇹ Distribuir H",
    },
    "ui.vector_distribute_v": {
        "fr": "⇳ Répartir V", "en": "⇳ Distribute V",
        "de": "⇳ Verteilen V", "es": "⇳ Distribuir V",
    },
    "ui.vector_snap_enable": {
        "fr": "🧲 Accroche à la grille", "en": "🧲 Snap to grid",
        "de": "🧲 Am Raster einrasten", "es": "🧲 Ajustar a la cuadrícula",
    },
    "ui.vector_fullscreen": {
        "fr": "Plein écran",
        "en": "Full Screen",
        "de": "Vollbild",
        "es": "Pantalla completa",
    },
    "ui.vector_x_mm": {
        "fr": "X (mm) :",
        "en": "X (mm):",
        "de": "X (mm):",
        "es": "X (mm):",
    },
    "ui.vector_y_mm": {
        "fr": "Y (mm) :",
        "en": "Y (mm):",
        "de": "Y (mm):",
        "es": "Y (mm):",
    },
    "ui.vector_rotation_deg": {
        "fr": "Rotation (°) :",
        "en": "Rotation (°):",
        "de": "Drehung (°):",
        "es": "Rotación (°):",
    },
    "ui.vector_layer": {
        "fr": "Calque :",
        "en": "Layer:",
        "de": "Ebene:",
        "es": "Capa:",
    },
    "vector.n_objects": {
        "fr": " ({n} objets)", "en": " ({n} objects)",
        "de": " ({n} Objekte)", "es": " ({n} objetos)",
    },
    "vector.assign_to_layer": {
        "fr": "Assigner au calque", "en": "Assign to layer",
        "de": "Ebene zuweisen", "es": "Asignar a la capa",
    },
    "vector.resize_ellipsis": {
        "fr": "Redimensionner…", "en": "Resize…",
        "de": "Größe ändern…", "es": "Redimensionar…",
    },
    "vector.group_objects": {
        "fr": "Regrouper en un seul objet ({n} objets)",
        "en": "Group into one object ({n} objects)",
        "de": "Zu einem Objekt gruppieren ({n} Objekte)",
        "es": "Agrupar en un solo objeto ({n} objetos)",
    },
    "vector.ungroup_objects": {
        "fr": "Dégrouper",
        "en": "Ungroup",
        "de": "Gruppierung aufheben",
        "es": "Desagrupar",
    },

    "vector.ctx_add_shape": {
        "fr": "Ajouter une forme",
        "en": "Add shape",
        "de": "Form hinzufügen",
        "es": "Añadir forma",
    },
    "vector.ctx_text": {
        "fr": "Texte",
        "en": "Text",
        "de": "Text",
        "es": "Texto",
    },
    "vector.ctx_square": {
        "fr": "Carré",
        "en": "Square",
        "de": "Quadrat",
        "es": "Cuadrado",
    },
    "vector.ctx_circle": {
        "fr": "Cercle",
        "en": "Circle",
        "de": "Kreis",
        "es": "Círculo",
    },
    "vector.mirror_h": {
        "fr": "Miroir gauche-droite",
        "en": "Flip horizontally",
        "de": "Horizontal spiegeln",
        "es": "Voltear horizontalmente",
    },
    "vector.mirror_v": {
        "fr": "Miroir haut-bas",
        "en": "Flip vertically",
        "de": "Vertikal spiegeln",
        "es": "Voltear verticalmente",
    },
    "vector.lock": {
        "fr": "Verrouiller",
        "en": "Lock",
        "de": "Sperren",
        "es": "Bloquear",
    },
    "vector.unlock_all": {
        "fr": "Tout déverrouiller",
        "en": "Unlock all",
        "de": "Alle entsperren",
        "es": "Desbloquear todo",
    },
    "snap.menu": {
        "fr": "Accroche",
        "en": "Snapping",
        "de": "Fangen",
        "es": "Ajuste",
    },
    "snap.menu_tip": {
        "fr": "Points sur lesquels le dessin s'accroche (Ctrl maintenu : aucun)",
        "en": "Points the drawing snaps to (hold Ctrl: none)",
        "de": "Punkte, an denen die Zeichnung einrastet (Strg gedrückt: keine)",
        "es": "Puntos a los que se ajusta el dibujo (Ctrl pulsado: ninguno)",
    },
    "snap.end": {
        "fr": "Extrémité",
        "en": "Endpoint",
        "de": "Endpunkt",
        "es": "Extremo",
    },
    "snap.mid": {
        "fr": "Milieu",
        "en": "Midpoint",
        "de": "Mittelpunkt",
        "es": "Punto medio",
    },
    "snap.center": {
        "fr": "Centre",
        "en": "Center",
        "de": "Zentrum",
        "es": "Centro",
    },
    "snap.quadrant": {
        "fr": "Quadrant",
        "en": "Quadrant",
        "de": "Quadrant",
        "es": "Cuadrante",
    },
    "snap.intersection": {
        "fr": "Intersection",
        "en": "Intersection",
        "de": "Schnittpunkt",
        "es": "Intersección",
    },
    "snap.align": {
        "fr": "Alignement",
        "en": "Alignment",
        "de": "Ausrichtung",
        "es": "Alineación",
    },
    "snap.guide": {
        "fr": "Guide",
        "en": "Guide",
        "de": "Hilfslinie",
        "es": "Guía",
    },
    "vector.offset_path": {
        "fr": "Décaler le contour…",
        "en": "Offset outline…",
        "de": "Kontur versetzen…",
        "es": "Desplazar contorno…",
    },
    "vector.offset_title": {
        "fr": "Décaler le contour",
        "en": "Offset outline",
        "de": "Kontur versetzen",
        "es": "Desplazar contorno",
    },
    "vector.offset_label": {
        "fr": "Distance (mm) : positive vers l'extérieur, négative vers l'intérieur",
        "en": "Distance (mm): positive outward, negative inward",
        "de": "Abstand (mm): positiv nach außen, negativ nach innen",
        "es": "Distancia (mm): positiva hacia fuera, negativa hacia dentro",
    },
    "vector.offset_nothing": {
        "fr": "Choisissez au moins un objet avec un contour fermé (forme, tracé fermé, texte).",
        "en": "Select at least one object with a closed outline (shape, closed path, text).",
        "de": "Wählen Sie mindestens ein Objekt mit geschlossener Kontur (Form, geschlossener Pfad, Text).",
        "es": "Seleccione al menos un objeto con un contorno cerrado (forma, trazado cerrado, texto).",
    },
    "vector.offset_failed": {
        "fr": "Aucun contour n'a pu être décalé : le détail est plus fin que le décalage demandé.",
        "en": "No outline could be offset: the detail is thinner than the requested offset.",
        "de": "Keine Kontur konnte versetzt werden: das Detail ist feiner als der gewünschte Versatz.",
        "es": "No se pudo desplazar ningún contorno: el detalle es más fino que el desplazamiento pedido.",
    },
    "vector.offset_partial": {
        "fr": "{count} contour(s) n'ont pas pu être décalés (détail trop fin).",
        "en": "{count} outline(s) could not be offset (detail too fine).",
        "de": "{count} Kontur(en) konnten nicht versetzt werden (Detail zu fein).",
        "es": "{count} contorno(s) no se pudieron desplazar (detalle demasiado fino).",
    },
    "vector.circular_array": {
        "fr": "Réseau circulaire…",
        "en": "Circular array…",
        "de": "Kreisförmiges Muster…",
        "es": "Matriz circular…",
    },
    "vector.circular_title": {
        "fr": "Réseau circulaire",
        "en": "Circular array",
        "de": "Kreisförmiges Muster",
        "es": "Matriz circular",
    },
    "vector.circular_note": {
        "fr": "Copie la sélection sur un cercle. L'original reste en haut ; le centre du cercle est sous la sélection, au rayon indiqué (0 : autour du centre de la sélection).",
        "en": "Copies the selection around a circle. The original stays at the top; the circle centre is below the selection, at the given radius (0: around the selection centre).",
        "de": "Kopiert die Auswahl auf einen Kreis. Das Original bleibt oben; der Kreismittelpunkt liegt unter der Auswahl im angegebenen Radius (0: um die Mitte der Auswahl).",
        "es": "Copia la selección sobre un círculo. El original queda arriba; el centro del círculo está bajo la selección, al radio indicado (0: alrededor del centro de la selección).",
    },
    "vector.circular_count": {
        "fr": "Exemplaires (original compris)",
        "en": "Copies (original included)",
        "de": "Exemplare (inkl. Original)",
        "es": "Ejemplares (original incluido)",
    },
    "vector.circular_radius": {
        "fr": "Rayon",
        "en": "Radius",
        "de": "Radius",
        "es": "Radio",
    },
    "vector.circular_sweep": {
        "fr": "Arc couvert",
        "en": "Arc covered",
        "de": "Abgedeckter Bogen",
        "es": "Arco cubierto",
    },
    "vector.circular_rotate": {
        "fr": "Faire tourner les copies avec le cercle",
        "en": "Rotate the copies with the circle",
        "de": "Kopien mit dem Kreis drehen",
        "es": "Girar las copias con el círculo",
    },
    "vector.circular_empty": {
        "fr": "La sélection n'a aucun tracé à copier.",
        "en": "The selection has nothing to copy.",
        "de": "Die Auswahl enthält nichts zum Kopieren.",
        "es": "La selección no tiene nada que copiar.",
    },
    "vector.explode_path": {
        "fr": "Exploser en segments",
        "en": "Explode into segments",
        "de": "In Segmente zerlegen",
        "es": "Explotar en segmentos",
    },
    "vector.close_path": {
        "fr": "Fermer la forme",
        "en": "Close shape",
        "de": "Form schließen",
        "es": "Cerrar la forma",
    },
    "vector.edit_nodes": {
        "fr": "Éditer les nœuds",
        "en": "Edit nodes",
        "de": "Knoten bearbeiten",
        "es": "Editar nodos",
    },
    "vector.exit_nodes": {
        "fr": "Quitter l'édition de nœuds",
        "en": "Exit node editing",
        "de": "Knotenbearbeitung beenden",
        "es": "Salir de edición de nodos",
    },
    "vector.delete_node": {
        "fr": "Supprimer le nœud",
        "en": "Delete node",
        "de": "Knoten löschen",
        "es": "Eliminar nodo",
    },
    "ui.vector_width_mm": {
        "fr": "Largeur :",
        "en": "Width:",
        "de": "Breite:",
        "es": "Ancho:",
    },
    "ui.vector_height_mm": {
        "fr": "Hauteur :",
        "en": "Height:",
        "de": "Höhe:",
        "es": "Alto:",
    },
    "ui.vector_anchor": {
        "fr": "Ancrage :",
        "en": "Anchor:",
        "de": "Anker:",
        "es": "Anclaje:",
    },
    "ui.vector_keep_ratio": {
        "fr": "Conserver le ratio",
        "en": "Keep aspect ratio",
        "de": "Seitenverhältnis beibehalten",
        "es": "Mantener la proporción",
    },
    "ui.vector_keep_ratio_tip": {
        "fr": "Conserver le ratio : la hauteur suit la largeur (et inversement).",
        "en": "Keep aspect ratio: the height follows the width (and the other way round).",
        "de": "Seitenverhältnis beibehalten: Die Höhe folgt der Breite (und umgekehrt).",
        "es": "Mantener la proporción: el alto sigue al ancho (y al revés).",
    },
    "ui.vector_text_stretch": {
        "fr": "Étirement :", "en": "Stretch:", "de": "Streckung:", "es": "Estiramiento:",
    },
    "ui.vector_keep_ratio_text_tip": {
        "fr": "Ratio toujours conservé avec un texte sur un cercle ou un tracé : il ne s'étire pas en largeur.",
        "en": "Aspect ratio always kept with text on a circle or a path: it does not stretch in width.",
        "de": "Seitenverhältnis bei Text auf Kreis oder Pfad immer beibehalten: Er lässt sich nicht in der Breite "
              "strecken.",
        "es": "Proporción siempre mantenida con un texto sobre un círculo o un trazado: no se estira a lo ancho.",
    },
    "ui.vector_anchor_lock": {
        "fr": "Verrouiller l'ancrage",
        "en": "Lock anchor",
        "de": "Anker sperren",
        "es": "Bloquear anclaje",
    },
    "ui.vector_anchor_lock_tip": {
        "fr": "Garde le point d'ancrage choisi fixe quand la taille change.",
        "en": "Keeps the chosen anchor point fixed when the size changes.",
        "de": "Hält den gewählten Ankerpunkt bei Größenänderung fest.",
        "es": "Mantiene fijo el punto de anclaje elegido al cambiar el tamaño.",
    },
    "ui.vector_anchor_tip": {
        "fr": "Point de l'objet qui reste en place lors d'un redimensionnement.",
        "en": "Point of the object that stays in place when resizing.",
        "de": "Punkt des Objekts, der beim Skalieren an Ort und Stelle bleibt.",
        "es": "Punto del objeto que permanece en su sitio al redimensionar.",
    },
    "ui.vector_anchor_origin": {
        "fr": "Origine (0,0)",
        "en": "Origin (0,0)",
        "de": "Ursprung (0,0)",
        "es": "Origen (0,0)",
    },
    "ui.vector_anchor_bl": {
        "fr": "Bas-gauche",
        "en": "Bottom-left",
        "de": "Unten links",
        "es": "Abajo a la izquierda",
    },
    "ui.vector_anchor_br": {
        "fr": "Bas-droite",
        "en": "Bottom-right",
        "de": "Unten rechts",
        "es": "Abajo a la derecha",
    },
    "ui.vector_anchor_tl": {
        "fr": "Haut-gauche",
        "en": "Top-left",
        "de": "Oben links",
        "es": "Arriba a la izquierda",
    },
    "ui.vector_anchor_tr": {
        "fr": "Haut-droite",
        "en": "Top-right",
        "de": "Oben rechts",
        "es": "Arriba a la derecha",
    },
    "ui.vector_tool_measure": {
        "fr": "Mesure",
        "en": "Measure",
        "de": "Messen",
        "es": "Medir",
    },
    "ui.vector_tool_measure_tip": {
        "fr": "Mesurer une distance : clic-glisser sur le canevas.",
        "en": "Measure a distance: click and drag on the canvas.",
        "de": "Abstand messen: auf der Zeichenfläche klicken und ziehen.",
        "es": "Medir una distancia: haga clic y arrastre en el lienzo.",
    },
    # --- Indices des outils, sous le canevas (VectorCanvasView.hint) ---
    "hint.select": {
        "fr": 'Clic : choisir · Maj ou Ctrl+clic : ajouter · Maj+glisser : sur un axe · Alt+glisser : copier · Ctrl+glisser : sans grille · poignées : taille, rond : rotation · Maj+H / Maj+V : miroir · [ ] : 15° · Entrée : nœuds du tracé · Échap : tout désélectionner · V R P C E L B M T : outils',
        "en": 'Click: select · Shift or Ctrl+click: add · Shift+drag: along one axis · Alt+drag: copy · Ctrl+drag: no grid · handles: size, circle: rotate · Shift+H / Shift+V: flip · [ ]: 15° · Enter: path nodes · Esc: deselect all · V R P C E L B M T: tools',
        "de": 'Klick: auswählen · Umschalt oder Strg+Klick: hinzufügen · Umschalt+Ziehen: auf einer Achse · Alt+Ziehen: kopieren · Strg+Ziehen: ohne Raster · Griffe: Größe, Kreis: Drehung · Umschalt+H / Umschalt+V: spiegeln · [ ]: 15° · Eingabe: Knoten des Pfads · Esc: alles abwählen · V R P C E L B M T: Werkzeuge',
        "es": 'Clic: elegir · Mayús o Ctrl+clic: añadir · Mayús+arrastrar: en un eje · Alt+arrastrar: copiar · Ctrl+arrastrar: sin cuadrícula · tiradores: tamaño, círculo: girar · Mayús+H / Mayús+V: voltear · [ ]: 15° · Intro: nodos del trazado · Esc: deseleccionar todo · V R P C E L B M T: herramientas',
    },
    "hint.rect_1": {
        "fr": 'Rectangle : cliquez le début de la base. Échap : sélection.',
        "en": 'Rectangle: click the start of the base. Esc: selection.',
        "de": 'Rechteck: Anfang der Grundlinie anklicken. Esc: Auswahl.',
        "es": 'Rectángulo: haga clic en el inicio de la base. Esc: selección.',
    },
    "hint.rect_2": {
        "fr": 'Cliquez la fin de la base (Maj : par pas de 15°). Ctrl : sans accroche. Échap : annuler.',
        "en": 'Click the end of the base (Shift: 15° steps). Ctrl: no snapping. Esc: cancel.',
        "de": 'Ende der Grundlinie anklicken (Umschalt: in 15°-Schritten). Strg: ohne Fangen. Esc: abbrechen.',
        "es": 'Haga clic en el final de la base (Mayús: pasos de 15°). Ctrl: sin ajuste. Esc: cancelar.',
    },
    "hint.rect_3": {
        "fr": 'Tirez la profondeur (Maj : un carré), ou tapez-la puis Entrée. Échap : annuler.',
        "en": 'Drag the depth (Shift: a square), or type it then Enter. Esc: cancel.',
        "de": 'Tiefe ziehen (Umschalt: ein Quadrat) oder eintippen, dann Eingabe. Esc: abbrechen.',
        "es": 'Arrastre la profundidad (Mayús: un cuadrado), o escríbala y pulse Intro. Esc: cancelar.',
    },
    "hint.circle_1": {
        "fr": 'Cercle : cliquez le centre. Échap : sélection.',
        "en": 'Circle: click the centre. Esc: selection.',
        "de": 'Kreis: Mittelpunkt anklicken. Esc: Auswahl.',
        "es": 'Círculo: haga clic en el centro. Esc: selección.',
    },
    "hint.circle_2": {
        "fr": 'Cliquez un point du bord (Alt : depuis un bord, le diamètre), ou tapez le rayon puis Entrée. Ctrl : sans accroche. Échap : annuler.',
        "en": 'Click a point on the edge (Alt: from an edge, the diameter), or type the radius then Enter. Ctrl: no snapping. Esc: cancel.',
        "de": 'Punkt auf dem Rand anklicken (Alt: von einem Rand aus, der Durchmesser) oder Radius eintippen, dann Eingabe. Strg: ohne Fangen. Esc: abbrechen.',
        "es": 'Haga clic en un punto del borde (Alt: desde un borde, el diámetro), o escriba el radio y pulse Intro. Ctrl: sin ajuste. Esc: cancelar.',
    },
    "hint.polygon_1": {
        "fr": 'Polygone : cliquez le centre. Échap : sélection.',
        "en": 'Polygon: click the centre. Esc: selection.',
        "de": 'Polygon: Mittelpunkt anklicken. Esc: Auswahl.',
        "es": 'Polígono: haga clic en el centro. Esc: selección.',
    },
    "hint.polygon_2": {
        "fr": 'Cliquez un sommet (Maj : par pas de 15° ; Alt : depuis un bord), ou tapez le rayon puis Entrée. Ctrl : sans accroche. Échap : annuler.',
        "en": 'Click a corner (Shift: 15° steps; Alt: from an edge), or type the radius then Enter. Ctrl: no snapping. Esc: cancel.',
        "de": 'Eine Ecke anklicken (Umschalt: in 15°-Schritten; Alt: von einem Rand aus) oder Radius eintippen, dann Eingabe. Strg: ohne Fangen. Esc: abbrechen.',
        "es": 'Haga clic en un vértice (Mayús: pasos de 15°; Alt: desde un borde), o escriba el radio y pulse Intro. Ctrl: sin ajuste. Esc: cancelar.',
    },
    "hint.ellipse_1": {
        "fr": 'Ellipse : cliquez un coin du cadre. Échap : sélection.',
        "en": 'Ellipse: click a corner of its frame. Esc: selection.',
        "de": 'Ellipse: eine Ecke des Rahmens anklicken. Esc: Auswahl.',
        "es": 'Elipse: haga clic en una esquina del marco. Esc: selección.',
    },
    "hint.ellipse_2": {
        "fr": 'Cliquez le coin opposé (Maj : cercle ; Alt : depuis le centre), ou tapez « 30x20 » puis Entrée. Ctrl : sans accroche. Échap : annuler.',
        "en": 'Click the opposite corner (Shift: circle; Alt: from the centre), or type “30x20” then Enter. Ctrl: no snapping. Esc: cancel.',
        "de": 'Gegenüberliegende Ecke anklicken (Umschalt: Kreis; Alt: von der Mitte aus) oder „30x20“ eintippen, dann Eingabe. Strg: ohne Fangen. Esc: abbrechen.',
        "es": 'Haga clic en la esquina opuesta (Mayús: círculo; Alt: desde el centro), o escriba «30x20» y pulse Intro. Ctrl: sin ajuste. Esc: cancelar.',
    },
    "hint.path_1": {
        "fr": 'Cliquez le premier point. Échap : sélection.',
        "en": 'Click the first point. Esc: selection.',
        "de": 'Ersten Punkt anklicken. Esc: Auswahl.',
        "es": 'Haga clic en el primer punto. Esc: selección.',
    },
    "hint.path_2": {
        "fr": 'Cliquez le point suivant (Maj : par pas de 15° ; Ctrl : sans accroche). Entrée, double-clic ou clic droit : terminer. Clic sur le premier point : fermer. Retour arrière : retirer le dernier. Échap : annuler.',
        "en": 'Click the next point (Shift: 15° steps; Ctrl: no snapping). Enter, double-click or right-click: finish. Click the first point: close. Backspace: remove the last one. Esc: cancel.',
        "de": 'Nächsten Punkt anklicken (Umschalt: in 15°-Schritten; Strg: ohne Fangen). Eingabe, Doppelklick oder Rechtsklick: beenden. Klick auf den ersten Punkt: schließen. Rücktaste: letzten entfernen. Esc: abbrechen.',
        "es": 'Haga clic en el punto siguiente (Mayús: pasos de 15°; Ctrl: sin ajuste). Intro, doble clic o clic derecho: terminar. Clic en el primer punto: cerrar. Retroceso: quitar el último. Esc: cancelar.',
    },
    "hint.measure_1": {
        "fr": 'Mesure : cliquez le premier point. Échap : sélection.',
        "en": 'Measure: click the first point. Esc: selection.',
        "de": 'Messen: ersten Punkt anklicken. Esc: Auswahl.',
        "es": 'Medir: haga clic en el primer punto. Esc: selección.',
    },
    "hint.measure_2": {
        "fr": 'Cliquez le second point. Échap : annuler.',
        "en": 'Click the second point. Esc: cancel.',
        "de": 'Zweiten Punkt anklicken. Esc: abbrechen.',
        "es": 'Haga clic en el segundo punto. Esc: cancelar.',
    },
    "hint.nodes": {
        "fr": 'Glissez un nœud ou une poignée. Maj+clic : plusieurs nœuds. Suppr : retirer. Échap : désélectionner les nœuds, puis sortir. Entrée : sortir.',
        "en": 'Drag a node or a handle. Shift+click: several nodes. Del: remove. Esc: deselect the nodes, then leave. Enter: leave.',
        "de": 'Knoten oder Anfasser ziehen. Umschalt+Klick: mehrere Knoten. Entf: entfernen. Esc: Knoten abwählen, dann verlassen. Eingabe: verlassen.',
        "es": 'Arrastre un nodo o un tirador. Mayús+clic: varios nodos. Supr: quitar. Esc: deseleccionar los nodos y luego salir. Intro: salir.',
    },
    "hint.fields": {
        "fr": 'Tapez une cote (mm, cm, in, calculs), Tab : la suivante, Entrée : appliquer.',
        "en": 'Type a dimension (mm, cm, in, sums), Tab: the next one, Enter: apply.',
        "de": 'Maß eintippen (mm, cm, in, Rechnungen), Tab: das nächste, Eingabe: anwenden.',
        "es": 'Escriba una cota (mm, cm, in, cálculos), Tab: la siguiente, Intro: aplicar.',
    },
    "cote.width": {
        "fr": 'Largeur',
        "en": 'Width',
        "de": 'Breite',
        "es": 'Anchura',
    },
    "cote.height": {
        "fr": 'Hauteur',
        "en": 'Height',
        "de": 'Höhe',
        "es": 'Altura',
    },
    "cote.radius": {
        "fr": 'Rayon',
        "en": 'Radius',
        "de": 'Radius',
        "es": 'Radio',
    },
    "cote.depth": {
        "fr": 'Profondeur',
        "en": 'Depth',
        "de": 'Tiefe',
        "es": 'Profundidad',
    },
    "cote.length": {
        "fr": 'Longueur',
        "en": 'Length',
        "de": 'Länge',
        "es": 'Longitud',
    },
    "cote.angle": {
        "fr": 'Angle',
        "en": 'Angle',
        "de": 'Winkel',
        "es": 'Ángulo',
    },
    # --- Liste des objets (ObjectsPanel) ---
    "objects.box": {
        "fr": "Objets",
        "en": "Objects",
        "de": "Objekte",
        "es": "Objetos",
    },
    "objects.col_name": {
        "fr": "Nom",
        "en": "Name",
        "de": "Name",
        "es": "Nombre",
    },
    "objects.col_layer": {
        "fr": "Calque",
        "en": "Layer",
        "de": "Ebene",
        "es": "Capa",
    },
    "objects.up_tip": {
        "fr": "Monter : passe au-dessus de l'objet suivant (dans un groupe : change l'ordre de l'opération)",
        "en": "Move up: above the next object (inside a group: changes the operation order)",
        "de": "Nach oben: über das nächste Objekt (in einer Gruppe: ändert die Reihenfolge der Operation)",
        "es": "Subir: por encima del objeto siguiente (dentro de un grupo: cambia el orden de la operación)",
    },
    "objects.down_tip": {
        "fr": "Descendre : passe sous l'objet précédent",
        "en": "Move down: below the previous object",
        "de": "Nach unten: unter das vorherige Objekt",
        "es": "Bajar: por debajo del objeto anterior",
    },
    "objects.group_tip": {
        "fr": "Grouper (Ctrl+G) : les objets se déplacent d'un bloc et gardent chacun leur calque",
        "en": "Group (Ctrl+G): the objects move together and each keeps its layer",
        "de": "Gruppieren (Strg+G): die Objekte bewegen sich gemeinsam und behalten ihre Ebene",
        "es": "Agrupar (Ctrl+G): los objetos se mueven juntos y cada uno conserva su capa",
    },
    "objects.ungroup_tip": {
        "fr": "Dégrouper : rend les objets du groupe, à leur place",
        "en": "Ungroup: gives back the group's objects, in place",
        "de": "Gruppierung aufheben: gibt die Objekte der Gruppe an ihrem Platz zurück",
        "es": "Desagrupar: devuelve los objetos del grupo, en su sitio",
    },
    "objects.boolean_tip": {
        "fr": "Combiner les objets : union, différence, intersection, exclusion",
        "en": "Combine the objects: union, difference, intersection, exclusion",
        "de": "Objekte kombinieren: Vereinigung, Differenz, Schnitt, Ausschluss",
        "es": "Combinar los objetos: unión, diferencia, intersección, exclusión",
    },
    "objects.op.group": {
        "fr": "Groupe",
        "en": "Group",
        "de": "Gruppe",
        "es": "Grupo",
    },
    "objects.op.group_tip": {
        "fr": "Groupe : chaque objet garde son calque et son remplissage",
        "en": "Group: each object keeps its layer and fill",
        "de": "Gruppe: jedes Objekt behält Ebene und Füllung",
        "es": "Grupo: cada objeto conserva su capa y su relleno",
    },
    "objects.op.union": {
        "fr": "Union",
        "en": "Union",
        "de": "Vereinigung",
        "es": "Unión",
    },
    "objects.op.union_tip": {
        "fr": "Union : la surface couverte par au moins un objet",
        "en": "Union: the area covered by at least one object",
        "de": "Vereinigung: die von mindestens einem Objekt bedeckte Fläche",
        "es": "Unión: la superficie cubierta por al menos un objeto",
    },
    "objects.op.difference": {
        "fr": "Différence",
        "en": "Difference",
        "de": "Differenz",
        "es": "Diferencia",
    },
    "objects.op.difference_tip": {
        "fr": "Différence : l'objet du dessous, moins ceux du dessus",
        "en": "Difference: the bottom object, minus those above",
        "de": "Differenz: das untere Objekt minus die darüber",
        "es": "Diferencia: el objeto de abajo, menos los de encima",
    },
    "objects.op.intersection": {
        "fr": "Intersection",
        "en": "Intersection",
        "de": "Schnittmenge",
        "es": "Intersección",
    },
    "objects.op.intersection_tip": {
        "fr": "Intersection : la surface commune à tous les objets",
        "en": "Intersection: the area shared by all objects",
        "de": "Schnittmenge: die allen Objekten gemeinsame Fläche",
        "es": "Intersección: la superficie común a todos los objetos",
    },
    "objects.op.exclusion": {
        "fr": "Exclusion",
        "en": "Exclusion",
        "de": "Ausschluss",
        "es": "Exclusión",
    },
    "objects.op.exclusion_tip": {
        "fr": "Exclusion : la surface couverte par un seul objet (les chevauchements restent vides)",
        "en": "Exclusion: the area covered by a single object (overlaps stay empty)",
        "de": "Ausschluss: die nur von einem Objekt bedeckte Fläche (Überlappungen bleiben leer)",
        "es": "Exclusión: la superficie cubierta por un solo objeto (los solapamientos quedan vacíos)",
    },
    "objects.path": {
        "fr": "Tracé",
        "en": "Path",
        "de": "Pfad",
        "es": "Trazado",
    },
    "objects.group_edit_hint": {
        "fr": "Un groupe se modifie objet par objet : dégroupez-le d'abord.",
        "en": "Edit a group object by object: ungroup it first.",
        "de": "Eine Gruppe wird Objekt für Objekt bearbeitet: zuerst die Gruppierung aufheben.",
        "es": "Un grupo se edita objeto por objeto: desagrúpelo primero.",
    },
    "objects.group_desc": {
        "fr": "{operation} de {n} objets — Calque : {layer}",
        "en": "{operation} of {n} objects — Layer: {layer}",
        "de": "{operation} aus {n} Objekten — Ebene: {layer}",
        "es": "{operation} de {n} objetos — Capa: {layer}",
    },
    "objects.boolean_menu": {
        "fr": "Combiner", "en": "Combine", "de": "Kombinieren", "es": "Combinar",
    },
    "objects.ignored_layer": {
        "fr": "Ignoré",
        "en": "Ignored",
        "de": "Ignoriert",
        "es": "Ignorado",
    },
    "objects.eye_tip": {
        "fr": "Afficher ou masquer l'objet sur le canevas (il reste gravé)",
        "en": "Show or hide the object on the canvas (it is still engraved)",
        "de": "Objekt auf der Arbeitsfläche ein- oder ausblenden (es wird weiterhin graviert)",
        "es": "Mostrar u ocultar el objeto en el lienzo (se sigue grabando)",
    },
    "objects.hide_tip": {
        "fr": "Masquer sur le canevas (l'objet reste gravé)",
        "en": "Hide on the canvas (the object is still engraved)",
        "de": "Auf der Arbeitsfläche ausblenden (das Objekt wird weiterhin graviert)",
        "es": "Ocultar en el lienzo (el objeto se sigue grabando)",
    },
    "objects.show_tip": {
        "fr": "Masqué : cliquer pour l'afficher (il est quand même gravé)",
        "en": "Hidden: click to show it (it is engraved anyway)",
        "de": "Ausgeblendet: klicken zum Einblenden (es wird trotzdem graviert)",
        "es": "Oculto: clic para mostrarlo (se graba de todos modos)",
    },
    "objects.lock_tip": {
        "fr": "Verrouiller : l'objet ne se clique ni ne se transforme plus sur le canevas",
        "en": "Lock: the object can no longer be clicked or transformed on the canvas",
        "de": "Sperren: Das Objekt lässt sich auf der Arbeitsfläche nicht mehr anklicken oder verändern",
        "es": "Bloquear: el objeto ya no se puede pulsar ni transformar en el lienzo",
    },
    "objects.unlock_tip": {
        "fr": "Déverrouiller",
        "en": "Unlock",
        "de": "Entsperren",
        "es": "Desbloquear",
    },
    "objects.ignore_tip": {
        "fr": "Gravé : cliquer pour l'ignorer (ni gravé ni découpé, plus affiché ; le calque est retenu)",
        "en": "Engraved: click to ignore it (neither engraved nor cut, no longer shown; the layer is remembered)",
        "de": "Graviert: klicken zum Ignorieren (weder graviert noch geschnitten, nicht mehr angezeigt; die Ebene wird gemerkt)",
        "es": "Grabado: clic para ignorarlo (ni grabado ni cortado, ya no se muestra; la capa se recuerda)",
    },
    "objects.ungroup": {
        "fr": "Dégrouper", "en": "Ungroup", "de": "Gruppierung aufheben", "es": "Desagrupar",
    },
    "objects.restore_tip": {
        "fr": "Ignoré : cliquer pour lui rendre son calque",
        "en": "Ignored: click to give it back its layer",
        "de": "Ignoriert: klicken, um die Ebene wiederherzustellen",
        "es": "Ignorado: clic para devolverle su capa",
    },
    "vector.svg_tree_success": {
        "fr": "{count} objets importés, avec les calques et groupes du fichier.\nCalques utilisés d'après les couleurs : {layers}.\n{hidden} objets masqués dans le fichier sont sur le calque « Ignoré » : la tête laser de la liste des objets les fait réapparaître.",
        "en": "{count} objects imported, with the file's layers and groups.\nLayers used from the colours: {layers}.\n{hidden} objects hidden in the file are on the « Ignored » layer: the laser head of the object list brings them back.",
        "de": "{count} Objekte importiert, mit den Ebenen und Gruppen der Datei.\nNach Farben verwendete Ebenen: {layers}.\n{hidden} in der Datei ausgeblendete Objekte liegen auf der Ebene „Ignoriert“: der Laserkopf in der Objektliste holt sie zurück.",
        "es": "{count} objetos importados, con las capas y grupos del archivo.\nCapas usadas según los colores: {layers}.\n{hidden} objetos ocultos en el archivo están en la capa «Ignorado»: el cabezal láser de la lista de objetos los hace reaparecer.",
    },
    "objects.group_desc_one": {
        "fr": "{operation} de {n} objet — Calque : {layer}", "en": "{operation} of {n} object — Layer: {layer}",
        "de": "{operation} aus {n} Objekt — Ebene: {layer}", "es": "{operation} de {n} objeto — Capa: {layer}",
    },
    "objects.delete_tip": {
        "fr": "Supprimer l'objet (Ctrl+Z pour annuler)",
        "en": "Delete the object (Ctrl+Z to undo)",
        "de": "Objekt löschen (Strg+Z zum Rückgängigmachen)",
        "es": "Eliminar el objeto (Ctrl+Z para deshacer)",
    },
    "objects.delete_child_tip": {
        "fr": "Retirer l'objet du groupe et le supprimer (Ctrl+Z pour annuler)",
        "en": "Remove the object from the group and delete it (Ctrl+Z to undo)",
        "de": "Objekt aus der Gruppe entfernen und löschen (Strg+Z zum Rückgängigmachen)",
        "es": "Quitar el objeto del grupo y eliminarlo (Ctrl+Z para deshacer)",
    },
    "keys.delete": {"fr": "Suppr", "en": "Del", "de": "Entf", "es": "Supr"},
    "vector.group_arrange": {
        "fr": "Disposer",
        "en": "Arrange",
        "de": "Anordnen",
        "es": "Disponer",
    },
    "vector.group_arrange_tip": {
        "fr": "Disposer : dupliquer en série, imbrication auto, gabarit de placement",
        "en": "Arrange: duplicate in series, auto nesting, placement jig",
        "de": "Anordnen: in Serie duplizieren, automatisches Verschachteln, Platzierungsschablone",
        "es": "Disponer: duplicar en serie, anidado automático, plantilla de colocación",
    },
    "vector.group_paths": {
        "fr": "Tracés et textes",
        "en": "Paths and text",
        "de": "Pfade und Text",
        "es": "Trazados y textos",
    },
    "vector.group_paths_tip": {
        "fr": "Tracés et textes : exploser en segments, éditer les nœuds, texte sur un tracé, texte de médaille",
        "en": "Paths and text: explode into segments, edit nodes, text on a path, medal text",
        "de": "Pfade und Text: in Segmente zerlegen, Knoten bearbeiten, Text auf Pfad, Medaillentext",
        "es": "Trazados y textos: descomponer en segmentos, editar nodos, texto sobre trazado, texto de medalla",
    },
    "objects.raster": {
        "fr": "Image gravée",
        "en": "Engraved image",
        "de": "Gravierte Grafik",
        "es": "Imagen grabada",
    },
    "objects.raster_desc": {
        "fr": "Image gravée ({w:.1f} × {h:.1f} mm), liée à sa pièce — Calque : {layer}",
        "en": "Engraved image ({w:.1f} × {h:.1f} mm), linked to its piece — Layer: {layer}",
        "de": "Gravierte Grafik ({w:.1f} × {h:.1f} mm), mit ihrem Teil verbunden — Ebene: {layer}",
        "es": "Imagen grabada ({w:.1f} × {h:.1f} mm), ligada a su pieza — Capa: {layer}",
    },
    "objects.raster_edit_hint": {
        "fr": "Cette image est liée à sa pièce : déplacez, pivotez ou retournez la pièce, l'image suit.",
        "en": "This image is linked to its piece: move, rotate or flip the piece and the image follows.",
        "de": "Diese Grafik ist mit ihrem Teil verbunden: Verschieben, Drehen oder Spiegeln des Teils nimmt sie mit.",
        "es": "Esta imagen está ligada a su pieza: mueva, gire o voltee la pieza y la imagen la sigue.",
    },
    "gen.raster_overscan_title": {
        "fr": "Image liée : surbalayage hors du plateau",
        "en": "Linked image: overscan outside the bed",
        "de": "Verbundene Grafik: Überlauf außerhalb des Betts",
        "es": "Imagen ligada: sobrebarrido fuera de la mesa",
    },
    "gen.raster_overscan_body": {
        "fr": "Une image liée à sa pièce est trop près du bord : le surbalayage ({overscan:.1f} mm) la ferait partir "
              "à X = {start:.1f} mm. Éloignez la pièce du bord gauche, ou réduisez le surbalayage "
              "({tab_grbl}).",
        "en": "An image linked to its piece is too close to the edge: the overscan ({overscan:.1f} mm) would "
              "start at X = {start:.1f} mm. Move the piece away from the left edge, or reduce the overscan "
              "({tab_grbl}).",
        "de": "Eine mit ihrem Teil verbundene Grafik liegt zu nah am Rand: der Überlauf ({overscan:.1f} mm) würde "
              "bei X = {start:.1f} mm beginnen. Teil vom linken Rand wegschieben oder den Überlauf verringern "
              "({tab_grbl}).",
        "es": "Una imagen ligada a su pieza está demasiado cerca del borde: el sobrebarrido ({overscan:.1f} mm) "
              "empezaría en X = {start:.1f} mm. Aleje la pieza del borde izquierdo o reduzca el sobrebarrido "
              "({tab_grbl}).",
    },
    "gen.raster_count": {
        "fr": "{n} image(s) liée(s) à leurs pièces",
        "en": "{n} image(s) linked to their pieces",
        "de": "{n} mit ihren Teilen verbundene Grafik(en)",
        "es": "{n} imagen(es) ligada(s) a sus piezas",
    },
    "vector.export_title": {
        "fr": "Exporter le dessin en {format}",
        "en": "Export the drawing as {format}",
        "de": "Zeichnung als {format} exportieren",
        "es": "Exportar el dibujo como {format}",
    },
    "vector.export_default_name": {
        "fr": "dessin", "en": "drawing", "de": "zeichnung", "es": "dibujo",
    },
    "vector.export_empty_title": {
        "fr": "Rien à exporter", "en": "Nothing to export",
        "de": "Nichts zu exportieren", "es": "Nada que exportar",
    },
    "vector.export_empty": {
        "fr": "Le dessin ne contient aucun objet sur un calque actif : il n'y a rien à exporter.",
        "en": "The drawing has no object on an active layer: there is nothing to export.",
        "de": "Die Zeichnung enthält kein Objekt auf einer aktiven Ebene: Es gibt nichts zu exportieren.",
        "es": "El dibujo no tiene ningún objeto en una capa activa: no hay nada que exportar.",
    },
    "vector.export_success": {
        "fr": "Le dessin a été exporté :\n{path}",
        "en": "The drawing was exported:\n{path}",
        "de": "Die Zeichnung wurde exportiert:\n{path}",
        "es": "El dibujo se exportó en:\n{path}",
    },
    "vector.export_rasters_skipped": {
        "fr": "{n} image(s) gravée(s) (raster) ne sont pas dans le fichier : un SVG ou un DXF ne contient que des tracés.",
        "en": "{n} engraved image(s) (raster) are not in the file: an SVG or DXF only holds paths.",
        "de": "{n} gravierte(s) Bild(er) (Raster) sind nicht in der Datei: SVG und DXF enthalten nur Pfade.",
        "es": "{n} imagen(es) grabada(s) (raster) no están en el archivo: un SVG o DXF solo contiene trazados.",
    },
    "vector.export_error_title": {
        "fr": "Export impossible", "en": "Export failed",
        "de": "Export fehlgeschlagen", "es": "No se pudo exportar",
    },
    "vector.export_error": {
        "fr": "Le fichier n'a pas pu être enregistré :\n{error}",
        "en": "The file could not be saved:\n{error}",
        "de": "Die Datei konnte nicht gespeichert werden:\n{error}",
        "es": "No se pudo guardar el archivo:\n{error}",
    },
}
