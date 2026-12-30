"""Interface texts: engraver: connection, GRBL configuration, jog, job, G-Code, job queue, machine profiles. Key ->
{language: text}; see i18n/translations.py.
"""

TEXTS = {
    "ui.connection_box": {
        "fr": "Connexion",
        "en": "Connection",
        "de": "Verbindung",
        "es": "Conexión",
    },

    # --- Machine Settings tab ---
    "mach.profiles_box": {
        "fr": "Profils de machine", "en": "Machine profiles",
        "de": "Maschinenprofile", "es": "Perfiles de máquina",
    },
    "mach.new_machine": {
        "fr": "+ Nouvelle machine", "en": "+ New machine",
        "de": "+ Neue Maschine", "es": "+ Nueva máquina",
    },
    "mach.update": {"fr": "Mettre à jour", "en": "Update", "de": "Aktualisieren", "es": "Actualizar"},
    "mach.delete": {"fr": "Supprimer", "en": "Delete", "de": "Löschen", "es": "Eliminar"},
    "mach.profile_info": {
        "fr": "Choisissez une machine dans la liste pour charger ses dimensions, ou\n"
              "créez-en une nouvelle à partir des dimensions actuelles ci-dessous.",
        "en": "Choose a machine from the list to load its dimensions, or\n"
              "create a new one from the current dimensions below.",
        "de": "Wählen Sie eine Maschine aus der Liste, um ihre Abmessungen zu laden,\n"
              "oder erstellen Sie eine neue aus den aktuellen Abmessungen unten.",
        "es": "Elija una máquina de la lista para cargar sus dimensiones, o\n"
              "cree una nueva a partir de las dimensiones actuales de abajo.",
    },
    "mach.bed_box": {
        "fr": "Dimensions du graveur (zone de travail physique)",
        "en": "Engraver dimensions (physical work area)",
        "de": "Abmessungen des Lasergravierers (physischer Arbeitsbereich)",
        "es": "Dimensiones del grabador (Área de trabajo física)",
    },
    "mach.bed_w": {
        "fr": "Largeur du lit (X) :", "en": "Bed Width (X):",
        "de": "Bettbreite (X):", "es": "Ancho de la mesa (X):",
    },
    "mach.bed_h": {
        "fr": "Profondeur du lit (Y) :", "en": "Bed Depth (Y):",
        "de": "Betttiefe (Y):", "es": "Profundidad de la mesa (Y):",
    },
    "mach.bed_info": {
        "fr": "Ces dimensions décrivent la surface physique maximale de votre machine.\n"
              "Elles définissent la zone visible dans l'Éditeur Vectoriel (quadrillage)\n"
              "et servent de repère — elles sont indépendantes de la taille du dessin\n"
              "à graver, qui peut être plus petit.",
        "en": "These dimensions describe the maximum physical surface of your machine.\n"
              "They define the visible area in the Vector Editor (grid) and act as a\n"
              "reference — they are independent from the size of the design to\n"
              "engrave, which can be smaller.",
        "de": "Diese Abmessungen beschreiben die maximale physische Fläche Ihrer\n"
              "Maschine. Sie legen den sichtbaren Bereich im Vektor-Editor (Raster)\n"
              "fest und dienen als Referenz — sie sind unabhängig von der Größe der\n"
              "zu gravierenden Zeichnung, die kleiner sein kann.",
        "es": "Estas dimensiones describen la superficie física máxima de su máquina.\n"
              "Definen el área visible en el Editor Vectorial (cuadrícula) y sirven de\n"
              "referencia — son independientes del tamaño del diseño que se va a\n"
              "grabar, que puede ser más pequeño.",
    },
    "mach.laser_box": {
        "fr": "Caractéristiques du laser", "en": "Laser characteristics",
        "de": "Lasereigenschaften", "es": "Características del láser",
    },
    "mach.focal_size": {
        "fr": "Taille du spot (focale) :", "en": "Spot Size (focal):",
        "de": "Spotgröße (Fokus):", "es": "Tamaño del punto (focal):",
    },
    "mach.focal_help": {
        "fr": "Diamètre du point focal de votre laser (ex: 0.06 mm pour un module\ntype Phecda). Sert à proposer pour les images un intervalle de lignes\ncalé sur cette taille de spot.",
        "en": "Diameter of your laser's focal point (e.g. 0.06 mm for a Phecda-type\nmodule). Used to suggest a line interval for images matched to this\nspot size.",
        "de": "Durchmesser des Laser-Brennpunkts (z. B. 0,06 mm bei einem Phecda-Modul).\nDient dazu, für Bilder einen zu dieser Spotgröße passenden\nZeilenabstand vorzuschlagen.",
        "es": "Diámetro del punto focal de su láser (ej.: 0,06 mm para un módulo tipo\nPhecda). Sirve para proponer para las imágenes un intervalo de líneas\najustado a ese tamaño de punto.",
    },
    "mach.limits_box": {
        "fr": "Limites de la machine (pour information)", "en": "Machine limits (for information)",
        "de": "Maschinengrenzen (zur Information)", "es": "Límites de la máquina (a título informativo)",
    },
    "mach.max_speed": {
        "fr": "Vitesse maximale :", "en": "Maximum speed:",
        "de": "Maximale Geschwindigkeit:", "es": "Velocidad máxima:",
    },
    "mach.accel": {
        "fr": "Accélération :", "en": "Acceleration:",
        "de": "Beschleunigung:", "es": "Aceleración:",
    },
    "mach.limits_info": {
        "fr": "Ces valeurs servent à vous avertir si une vitesse configurée dépasse\n"
              "les capacités de la machine active, et à estimer la durée des\n"
              "gravures (si la config GRBL n'a pas été lue). Elles ne modifient\n"
              "pas les réglages GRBL eux-mêmes ($110/$120 etc.).",
        "en": "These values are used to warn you if a configured speed exceeds\n"
              "the active machine's capabilities, and to estimate job durations\n"
              "(if the GRBL config has not been read). They do not change the\n"
              "GRBL settings themselves ($110/$120 etc.).",
        "de": "Diese Werte dienen dazu, Sie zu warnen, wenn eine eingestellte Geschwindigkeit\n"
              "die Fähigkeiten der aktiven Maschine übersteigt, und um die Gravurdauer zu\n"
              "schätzen (wenn die GRBL-Konfiguration nicht gelesen wurde). Sie ändern nicht\n"
              "die GRBL-Einstellungen selbst ($110/$120 usw.).",
        "es": "Estos valores sirven para avisarle si una velocidad configurada\n"
              "supera las capacidades de la máquina activa, y para estimar la\n"
              "duración de los grabados (si no se ha leído la config GRBL). No\n"
              "modifican los ajustes de GRBL en sí ($110/$120, etc.).",
    },
    "queue.save_failed": {
        "fr": "Sauvegarde de la file d'attente impossible : {error}", "en": "Could not save the job queue: {error}",
        "de": "Die Warteschlange konnte nicht gespeichert werden: {error}", "es": "No se pudo guardar la cola de trabajos: {error}",
    },
    # --- New options: back-and-forth offset and dot gain test ---
    "ui.scan_offset_label": {
        "fr": "Décalage lignes retour :",
        "en": "Return-line offset:",
        "de": "Versatz der Rücklauf-Zeilen:",
        "es": "Desplazamiento de líneas de retorno:",
    },
    "ui.scan_offset_tip": {
        "fr": "Décale les lignes gravées en balayage retour (droite → gauche) par rapport à l'aller, pour corriger le jeu mécanique et le délai d'allumage du laser. Positif = vers la droite. Pour trouver la bonne valeur, gravez le motif de test et choisissez la colonne au bord le plus droit.",
        "en": "Shifts the lines engraved on the return pass (right → left) relative to the forward pass, to compensate for mechanical play and the laser's turn-on delay. Positive = to the right. To find the right value, engrave the test pattern and pick the column with the straightest edge.",
        "de": "Verschiebt die im Rücklauf (rechts → links) gravierten Zeilen gegenüber dem Hinlauf, um mechanisches Spiel und die Einschaltverzögerung des Lasers auszugleichen. Positiv = nach rechts. Um den richtigen Wert zu finden, gravieren Sie das Testmuster und wählen Sie die Spalte mit der geradesten Kante.",
        "es": "Desplaza las líneas grabadas en la pasada de retorno (derecha → izquierda) respecto a la de ida, para compensar el juego mecánico y el retardo de encendido del láser. Positivo = hacia la derecha. Para encontrar el valor correcto, grabe el patrón de prueba y elija la columna con el borde más recto.",
    },
    "gen.bidir_test_title": {
        "fr": "Test aller/retour",
        "en": "Forward/return test",
        "de": "Hin-/Rücklauf-Test",
        "es": "Prueba de ida y vuelta",
    },
    "gen.bidir_test_body": {
        "fr": "Le motif est prêt (aperçu 2D et console).\n\nGravez-le avec la vitesse et la puissance habituelles. Repérez ensuite le numéro de la colonne dont le bord vertical est le plus droit, sans dents de scie : la colonne 9 correspond à 0,00 mm, et chaque colonne décale de 0,05 mm (colonne 1 = -0,40 mm, colonne 17 = +0,40 mm).\n\nSaisissez cette valeur dans « Décalage lignes retour ».",
        "en": "The pattern is ready (2D preview and console).\n\nEngrave it with your usual speed and power. Then find the number of the column whose vertical edge is the straightest, without a saw-tooth look: column 9 is 0.00 mm, and each column shifts by 0.05 mm (column 1 = -0.40 mm, column 17 = +0.40 mm).\n\nEnter that value in “Return-line offset”.",
        "de": "Das Muster ist fertig (2D-Vorschau und Konsole).\n\nGravieren Sie es mit Ihrer üblichen Geschwindigkeit und Leistung. Suchen Sie dann die Nummer der Spalte, deren senkrechte Kante am geradesten ist, ohne Sägezahn: Spalte 9 entspricht 0,00 mm, jede Spalte verschiebt um 0,05 mm (Spalte 1 = -0,40 mm, Spalte 17 = +0,40 mm).\n\nTragen Sie diesen Wert bei „Versatz der Rücklauf-Zeilen“ ein.",
        "es": "El patrón está listo (vista previa 2D y consola).\n\nGrábelo con su velocidad y potencia habituales. Después busque el número de la columna cuyo borde vertical sea el más recto, sin efecto de sierra: la columna 9 equivale a 0,00 mm y cada columna desplaza 0,05 mm (columna 1 = -0,40 mm, columna 17 = +0,40 mm).\n\nIntroduzca ese valor en «Desplazamiento de líneas de retorno».",
    },
    # --- Safe cutting order ---
    "ui.safe_cut_order": {
        "fr": "Ordre de découpe sûr (graver avant, intérieur avant extérieur)",
        "en": "Safe cutting order (engrave first, inside before outside)",
        "de": "Sichere Schneidreihenfolge (erst gravieren, innen vor außen)",
        "es": "Orden de corte seguro (grabar primero, interior antes que exterior)",
    },
    "ui.piece_by_piece": {
        "fr": "Graver et découper pièce par pièce",
        "en": "Engrave and cut piece by piece",
        "de": "Teil für Teil gravieren und schneiden",
        "es": "Grabar y cortar pieza por pieza",
    },
    "ui.piece_by_piece_tip": {
        "fr": "Chaque pièce (un contour découpé et tout ce qu'il contient) est gravée puis découpée avant de passer "
              "à la suivante, de bas en haut. Une interruption ne fait perdre que la pièce en cours, pas toute la "
              "plaque. Enregistré dans le projet.",
        "en": "Each piece (a cut outline and everything inside it) is engraved then cut before moving on to the "
              "next, from bottom to top. An interruption only loses the current piece, not the whole sheet. Saved "
              "in the project.",
        "de": "Jedes Teil (eine Schnittkontur mit allem, was darin liegt) wird graviert und dann geschnitten, bevor "
              "das nächste folgt, von unten nach oben. Eine Unterbrechung kostet nur das aktuelle Teil, nicht die "
              "ganze Platte. Wird im Projekt gespeichert.",
        "es": "Cada pieza (un contorno cortado y todo lo que contiene) se graba y luego se corta antes de pasar a la "
              "siguiente, de abajo arriba. Una interrupción solo pierde la pieza en curso, no toda la plancha. Se "
              "guarda en el proyecto.",
    },
    "ui.safe_cut_order_tip": {
        "fr": "Les calques de gravure et de marquage passent avant les calques de découpe, et dans un calque de découpe les contours intérieurs (trous, détails) sont coupés avant ceux qui les contiennent : la pièce ne bouge ni ne bascule avant que ses détails soient faits. Décochez pour suivre strictement l'ordre de la liste des calques.",
        "en": "Engraving and marking layers run before cutting layers, and within a cutting layer inner outlines (holes, details) are cut before the outlines containing them: the part does not move or tip over before its details are done. Uncheck to follow the layer list order strictly.",
        "de": "Gravur- und Markierungsebenen laufen vor den Schneideebenen, und innerhalb einer Schneideebene werden innere Konturen (Löcher, Details) vor den umgebenden geschnitten: das Teil verrutscht oder kippt nicht, bevor seine Details fertig sind. Deaktivieren Sie es, um die Ebenenreihenfolge strikt einzuhalten.",
        "es": "Las capas de grabado y marcado se ejecutan antes que las de corte, y dentro de una capa de corte los contornos interiores (agujeros, detalles) se cortan antes que los que los contienen: la pieza no se mueve ni se vuelca antes de terminar sus detalles. Desmarque para seguir estrictamente el orden de la lista de capas.",
    },
    "ui.job_position_box": {
        "fr": "Position du job sur le plateau", "en": "Job Position on the Bed",
        "de": "Position des Jobs auf der Arbeitsfläche", "es": "Posición del trabajo en la mesa",
    },
    "queue.sent_log_title": {
        "fr": "G-Code envoyé", "en": "Sent G-Code", "de": "Gesendeter G-Code", "es": "G-Code enviado",
    },
    "queue.sent_log_placeholder": {
        "fr": "Les lignes de G-Code s'afficheront ici au fur et à mesure de leur envoi au graveur.",
        "en": "G-Code lines will appear here as they are sent to the engraver.",
        "de": "Die G-Code-Zeilen erscheinen hier, sobald sie an den Lasergravierer gesendet werden.",
        "es": "Las líneas de G-Code aparecerán aquí a medida que se envíen al grabador.",
    },
    "queue.sent_log_job": {
        "fr": "; ===== Job {index}/{total} : {name} =====",
        "en": "; ===== Job {index}/{total}: {name} =====",
        "de": "; ===== Job {index}/{total}: {name} =====",
        "es": "; ===== Trabajo {index}/{total}: {name} =====",
    },
    "queue.sent_log_direct": {
        "fr": "; ===== Envoi au laser =====", "en": "; ===== Send to laser =====",
        "de": "; ===== An den Laser senden =====", "es": "; ===== Envío al láser =====",
    },
    "queue.sent_log_done": {
        "fr": "; ----- Terminé -----", "en": "; ----- Done -----",
        "de": "; ----- Fertig -----", "es": "; ----- Terminado -----",
    },
    "queue.sent_log_stopped": {
        "fr": "; ----- Interrompu -----", "en": "; ----- Stopped -----",
        "de": "; ----- Abgebrochen -----", "es": "; ----- Interrumpido -----",
    },

    "usb.simulated_port": {
        "fr": "Graveur simulé (LASER_STUDIO_SIMULATION)",
        "en": "Simulated engraver (LASER_STUDIO_SIMULATION)",
        "de": "Simulierter Lasergravierer (LASER_STUDIO_SIMULATION)",
        "es": "Grabador simulado (LASER_STUDIO_SIMULATION)",
    },
    "usb.refresh_ports": {
        "fr": "Rafraîchir les ports",
        "en": "Refresh Ports",
        "de": "Ports aktualisieren",
        "es": "Actualizar puertos",
    },
    "usb.baudrate_tip": {
        "fr": "Vitesse de la liaison avec le graveur, en bauds : 115200 pour la plupart des graveurs GRBL. "
              "Choisissez une valeur dans la liste ou tapez-en une autre.",
        "en": "Speed of the link with the engraver, in baud: 115200 for most GRBL engravers. "
              "Pick a value from the list or type another one.",
        "de": "Geschwindigkeit der Verbindung zum Lasergravierer, in Baud: 115200 für die meisten GRBL-Geräte. "
              "Wählen Sie einen Wert aus der Liste oder geben Sie einen anderen ein.",
        "es": "Velocidad de la conexión con el grabador, en baudios: 115200 para la mayoría de los grabadores "
              "GRBL. Elija un valor de la lista o escriba otro.",
    },
    "usb.port": {
        "fr": "Port COM :",
        "en": "COM port:",
        "de": "COM-Port:",
        "es": "Puerto COM:",
    },

    "gcode.estimate": {
        "fr": "Estimer le temps de gravure (rapide, sans générer)",
        "en": "Estimate engraving time (quick, without generating)",
        "de": "Gravurzeit schätzen (schnell, ohne Generierung)",
        "es": "Estimar el tiempo de grabado (rápido, sin generar)",
    },
    "gcode.import": {
        "fr": "Importer un G-Code existant (.gcode/.nc/.txt)",
        "en": "Import Existing G-Code (.gcode/.nc/.txt)",
        "de": "Vorhandenen G-Code importieren (.gcode/.nc/.txt)",
        "es": "Importar G-Code existente (.gcode/.nc/.txt)",
    },
    "ui.optimize_path": {
        "fr": "Optimiser le chemin", "en": "Optimize Path",
        "de": "Weg optimieren", "es": "Optimizar el recorrido",
    },
    "ui.optimize_path_tip": {
        "fr": "Optimiser l'ordre du tracé pour réduire les déplacements G0. "
              "S'applique à la prochaine génération du G-Code.",
        "en": "Optimize the drawing order to reduce G0 travel. Applies to the next G-Code generation.",
        "de": "Zeichenreihenfolge optimieren, um G0-Fahrten zu reduzieren. "
              "Gilt für die nächste G-Code-Generierung.",
        "es": "Optimizar el orden del trazado para reducir los desplazamientos G0. "
              "Se aplica a la próxima generación del G-Code.",
    },
    # --- Laser / USB / GRBL control ---
    "laser.connect": {
        "fr": "Connecter GRBL",
        "en": "Connect GRBL",
        "de": "Verbinden",
        "es": "Conectar GRBL",
    },
    "laser.disconnect": {
        "fr": "Déconnecter",
        "en": "Disconnect",
        "de": "Trennen",
        "es": "Desconectar",
    },
    "laser.connected": {
        "fr": "Connecté à {port} avec succès.",
        "en": "Successfully connected to {port}.",
        "de": "Erfolgreich mit {port} verbunden.",
        "es": "Conectado correctamente a {port}.",
    },
    "laser.disconnected": {
        "fr": "Déconnecté du port COM.",
        "en": "Disconnected from the COM port.",
        "de": "Vom COM-Port getrennt.",
        "es": "Desconectado del puerto COM.",
    },
        "laser.error": {
        "fr": "Erreur",
        "en": "Error",
        "de": "Fehler",
        "es": "Error",
    },
    "laser.connection_error": {
        "fr": "Échec de connexion sur {port} : le graveur ne répond pas. Vérifiez le port, la vitesse (baud) "
              "et qu'aucun autre logiciel n'utilise ce port. Le détail est dans Aide › Journal de diagnostic.",
        "en": "Connection failed on {port}: the engraver does not respond. Check the port, the speed (baud) "
              "and that no other software is using this port. Details are in Help › Diagnostic log.",
        "de": "Verbindung zu {port} fehlgeschlagen: Der Lasergravierer reagiert nicht. Prüfen Sie den Port, die "
              "Geschwindigkeit (Baud) und dass kein anderes Programm diesen Port nutzt. Details unter Hilfe › "
              "Diagnoseprotokoll.",
        "es": "Error de conexión en {port}: el grabador no responde. Compruebe el puerto, la velocidad (baudios) "
              "y que ningún otro programa use este puerto. El detalle está en Ayuda › Registro de diagnóstico.",
    },
    "laser.usb_not_connected_title": {
        "fr": "USB non connecté",
        "en": "USB not connected",
        "de": "USB nicht verbunden",
        "es": "USB no conectado",
    },
    "laser.risky_gcode_title": {
        "fr": "G-Code à vérifier", "en": "G-Code to check",
        "de": "G-Code prüfen", "es": "G-Code a revisar",
    },
    "laser.risky_gcode_body": {
        "fr": "Ce G-Code contient des lignes qui modifient la configuration du graveur ($…=) ou demandent une puissance au-delà du S-Max ({smax}) :\n\n{lines}\n\nUn fichier venu d'un autre logiciel peut ainsi changer la taille du plateau, le homing ou effacer les réglages.\n\nEnvoyer quand même ?",
        "en": "This G-Code contains lines that change the engraver configuration ($…=) or ask for more power than S-Max ({smax}):\n\n{lines}\n\nA file from another program can change the bed size or homing, or erase the settings this way.\n\nSend anyway?",
        "de": "Dieser G-Code enthält Zeilen, die die Konfiguration des Lasergravierers ändern ($…=) oder mehr Leistung als S-Max ({smax}) verlangen:\n\n{lines}\n\nEine Datei aus einem anderen Programm kann so die Arbeitsfläche, das Homing ändern oder die Einstellungen löschen.\n\nTrotzdem senden?",
        "es": "Este G-Code contiene líneas que modifican la configuración del grabador ($…=) o piden más potencia que S-Max ({smax}):\n\n{lines}\n\nUn archivo de otro programa puede así cambiar el tamaño de la mesa, el homing o borrar los ajustes.\n\n¿Enviar de todos modos?",
    },
    "laser.resume_title": {
        "fr": "Reprendre le job", "en": "Resume the job", "de": "Job fortsetzen", "es": "Reanudar el trabajo",
    },
    "laser.resume_body": {
        "fr": "Le job s'est arrêté avant la fin. Il reprend à la ligne {line} sur {total} : le laser revient éteint là où il s'est arrêté, puis continue. Si la position d'arrêt n'a pas pu être lue (coupure), les derniers traits avant l'arrêt sont regravés.\n\nVérifiez que la pièce n'a pas bougé. Après une alarme ou une coupure, faites d'abord un homing : sans lui, la reprise peut être décalée.\n\nReprendre maintenant ?",
        "en": "The job stopped before the end. It resumes at line {line} of {total}: the laser goes back, off, to where it stopped, then continues. If the stop position could not be read (power cut), the last strokes before the stop are engraved again.\n\nCheck that the piece has not moved. After an alarm or a power cut, home first: without it, the resumed job may be offset.\n\nResume now?",
        "de": "Der Job wurde vor dem Ende angehalten. Er wird bei Zeile {line} von {total} fortgesetzt: Der Laser fährt ausgeschaltet dorthin zurück, wo er angehalten hat, und macht weiter. Konnte die Halteposition nicht gelesen werden (Stromausfall), werden die letzten Striche vor dem Halt erneut graviert.\n\nPrüfen Sie, dass sich das Werkstück nicht bewegt hat. Nach einem Alarm oder Stromausfall zuerst ein Homing durchführen: ohne es kann die Fortsetzung versetzt sein.\n\nJetzt fortsetzen?",
        "es": "El trabajo se detuvo antes del final. Se reanuda en la línea {line} de {total}: el láser vuelve apagado a donde se detuvo y continúa. Si no se pudo leer la posición de parada (corte de corriente), los últimos trazos antes de la parada se graban de nuevo.\n\nCompruebe que la pieza no se ha movido. Tras una alarma o un corte de corriente, haga primero un homing: sin él, la reanudación puede quedar desplazada.\n\n¿Reanudar ahora?",
    },
    "laser.stale_gcode_title": {
        "fr": "G-Code à régénérer", "en": "G-Code out of date", "de": "G-Code veraltet", "es": "G-Code desactualizado",
    },
    "laser.stale_gcode_body": {
        "fr": "Le dessin ou des réglages ont changé depuis le calcul de ce G-Code : il ne correspond plus à ce qui est affiché, il n'est donc pas envoyé.\n\nRecalculez-le (F5, ou ouvrez « Graver »), puis recommencez.",
        "en": "The drawing or some settings have changed since this G-Code was calculated: it no longer matches what is shown, so it is not sent.\n\nRecalculate it (F5, or open \"Engrave\"), then try again.",
        "de": "Die Zeichnung oder Einstellungen haben sich seit der Berechnung dieses G-Codes geändert: Er entspricht nicht mehr dem Angezeigten und wird daher nicht gesendet.\n\nBerechnen Sie ihn neu (F5 oder „Gravieren“ öffnen) und versuchen Sie es dann erneut.",
        "es": "El dibujo o algunos ajustes han cambiado desde el cálculo de este G-Code: ya no corresponde a lo que se muestra, por eso no se envía.\n\nVuelva a calcularlo (F5, o abra «Grabar») e inténtelo de nuevo.",
    },
    "laser.computing_title": {
        "fr": "Calcul en cours",
        "en": "Calculation in progress",
        "de": "Berechnung läuft",
        "es": "Cálculo en curso",
    },
    "laser.computing_body": {
        "fr": "Le G-Code est en cours de calcul : rien n'est envoyé avant la fin. Attendez la fin du calcul, ou annulez-le, puis recommencez.",
        "en": "The G-Code is being calculated: nothing is sent before it ends. Wait for the calculation to end, or cancel it, then try again.",
        "de": "Der G-Code wird gerade berechnet: Vorher wird nichts gesendet. Warten Sie das Ende der Berechnung ab oder brechen Sie sie ab und versuchen Sie es dann erneut.",
        "es": "El G-Code se está calculando: no se envía nada antes de que termine. Espere a que acabe el cálculo, o cancélelo, e inténtelo de nuevo.",
    },
    "laser.resume_alarm": {
        "fr": "Le graveur est en alarme après l'arrêt : sa position n'est plus sûre.\n\nFaites d'abord un homing (recommandé) ou déverrouillez-le, puis cliquez de nouveau sur « Reprendre ».",
        "en": "The engraver is in alarm after the stop: its position is no longer reliable.\n\nHome it first (recommended) or unlock it, then click \"Resume\" again.",
        "de": "Der Lasergravierer ist nach dem Halt im Alarmzustand: Seine Position ist nicht mehr sicher.\n\nZuerst ein Homing durchführen (empfohlen) oder entsperren, dann erneut auf „Fortsetzen“ klicken.",
        "es": "El grabador está en alarma tras la parada: su posición ya no es fiable.\n\nHaga primero un homing (recomendado) o desbloquéelo, y luego pulse de nuevo «Reanudar».",
    },
    "laser.interrupted_resume": {
        "fr": "Pour reprendre le travail là où il s'est arrêté : faites un homing ou déverrouillez le graveur, puis cliquez sur le bouton vert de reprise (F8) ou sur « Reprendre le job » dans le cadre Jobs du panneau du graveur.",
        "en": "To resume the job where it stopped: home or unlock the engraver, then click the green resume button (F8) or \"Resume the job\" in the Jobs box of the engraver panel.",
        "de": "Um den Auftrag dort fortzusetzen, wo er angehalten hat: Homing durchführen oder den Lasergravierer entsperren, dann auf die grüne Fortsetzen-Schaltfläche (F8) oder auf „Job fortsetzen“ im Bereich Jobs des Lasergravierer-Panels klicken.",
        "es": "Para reanudar el trabajo donde se detuvo: haga un homing o desbloquee el grabador y pulse el botón verde de reanudar (F8) o «Reanudar el trabajo» en el recuadro Jobs del panel del grabador.",
    },
    "laser.check_title": {
        "fr": "⚠ À vérifier avant de lancer :", "en": "⚠ Check before starting:",
        "de": "⚠ Vor dem Start prüfen:", "es": "⚠ Revisar antes de lanzar:",
    },
    "laser.check_not_homed": {
        "fr": "aucun homing ($H) depuis la connexion : la pièce peut être gravée décalée.",
        "en": "no homing ($H) since connecting: the piece may be engraved off position.",
        "de": "seit der Verbindung kein Homing ($H): das Werkstück kann versetzt graviert werden.",
        "es": "ningún homing ($H) desde la conexión: la pieza puede grabarse desplazada.",
    },
    "laser.check_outside_bed": {
        "fr": "la gravure dépasse du plateau ({bed_w:.0f} x {bed_h:.0f} mm) : {sides}. Le laser butera contre les fins de course.",
        "en": "the job goes beyond the bed ({bed_w:.0f} x {bed_h:.0f} mm): {sides}. The laser will hit the limits.",
        "de": "der Auftrag ragt über das Bett hinaus ({bed_w:.0f} x {bed_h:.0f} mm): {sides}. Der Laser fährt gegen die Endschalter.",
        "es": "el trabajo se sale de la cama ({bed_w:.0f} x {bed_h:.0f} mm): {sides}. El láser chocará con los finales de carrera.",
    },
    "laser.side_left": {
        "fr": "à gauche de",
        "en": "left by",
        "de": "links um",
        "es": "a la izquierda",
    },
    "laser.side_right": {
        "fr": "à droite de",
        "en": "right by",
        "de": "rechts um",
        "es": "a la derecha",
    },
    "laser.side_bottom": {
        "fr": "en bas de",
        "en": "at the bottom by",
        "de": "unten um",
        "es": "abajo",
    },
    "laser.side_top": {
        "fr": "en haut de",
        "en": "at the top by",
        "de": "oben um",
        "es": "arriba",
    },
    "laser.check_disabled_layer": {
        "fr": "le calque « {name} » est désactivé : {count} objet(s) ne seront pas gravés.",
        "en": "layer \"{name}\" is disabled: {count} object(s) will not be engraved.",
        "de": "Ebene „{name}“ ist deaktiviert: {count} Objekt(e) werden nicht graviert.",
        "es": "la capa «{name}» está desactivada: {count} objeto(s) no se grabarán.",
    },
    "laser.check_small_inner": {
        "fr": "calque « {name} » : {count} petit(s) contour(s) intérieur(s) (moins de {size:.0f} mm) découpé(s) sans pont : les chutes peuvent tomber ou bouger sous le laser.",
        "en": "layer \"{name}\": {count} small inner contour(s) (under {size:.0f} mm) cut without tabs: the offcuts may fall or shift under the laser.",
        "de": "Ebene „{name}“: {count} kleine Innenkontur(en) (unter {size:.0f} mm) ohne Haltestege geschnitten: die Reststücke können fallen oder sich unter dem Laser verschieben.",
        "es": "capa «{name}»: {count} contorno(s) interior(es) pequeño(s) (menos de {size:.0f} mm) cortado(s) sin puentes: los recortes pueden caer o moverse bajo el láser.",
    },
    "laser.check_object_order": {
        "fr": "ordre de la liste : {count} objet(s) passe(nt) après la découpe de la pièce qui les contient. La pièce peut avoir bougé : placez sa découpe plus bas dans la liste.",
        "en": "list order: {count} object(s) come after the cut of the part containing them. The part may have moved: put its cut lower in the list.",
        "de": "Listenreihenfolge: {count} Objekt(e) kommen nach dem Schnitt des Teils, in dem sie liegen. Das Teil kann sich bewegt haben: Setzen Sie seinen Schnitt weiter unten in die Liste.",
        "es": "orden de la lista: {count} objeto(s) van después del corte de la pieza que los contiene. La pieza puede haberse movido: ponga su corte más abajo en la lista.",
    },
    "laser.check_risky": {
        "fr": "des lignes modifient la configuration du graveur ou dépassent le S-Max ({smax}) :\n    {lines}",
        "en": "some lines change the engraver configuration or exceed S-Max ({smax}):\n    {lines}",
        "de": "einige Zeilen ändern die Konfiguration des Lasergravierers oder überschreiten S-Max ({smax}):\n    {lines}",
        "es": "algunas líneas modifican la configuración del grabador o superan S-Max ({smax}):\n    {lines}",
    },
    "laser.no_homing_title": {
        "fr": "Machine non référencée", "en": "Machine not homed",
        "de": "Maschine nicht referenziert", "es": "Máquina no referenciada",
    },
    "laser.no_homing_body": {
        "fr": "Aucun homing ($H) n'a été fait depuis la connexion à la machine.\n\nSans référence fiable, la position de la pièce gravée peut être décalée.\n\nContinuer quand même ?",
        "en": "No homing ($H) has been done since connecting to the machine.\n\nWithout a reliable reference, the engraved piece's position may be off.\n\nContinue anyway?",
        "de": "Seit der Verbindung mit der Maschine wurde kein Homing ($H) durchgeführt.\n\nOhne zuverlässige Referenz kann die Position des gravierten Teils verschoben sein.\n\nTrotzdem fortfahren?",
        "es": "No se ha realizado ningún homing ($H) desde la conexión con la máquina.\n\nSin una referencia fiable, la posición de la pieza grabada puede estar desplazada.\n\n¿Continuar de todos modos?",
    },
    "laser.reconnecting": {
        "fr": ">>> Connexion USB perdue — tentative de reconnexion automatique…",
        "en": ">>> USB connection lost — attempting automatic reconnection...",
        "de": ">>> USB-Verbindung verloren — automatischer Wiederverbindungsversuch...",
        "es": ">>> Conexión USB perdida — intentando reconectar automáticamente...",
    },
    "laser.reconnect_success": {
        "fr": ">>> Reconnexion USB réussie.",
        "en": ">>> USB reconnection successful.",
        "de": ">>> USB-Wiederverbindung erfolgreich.",
        "es": ">>> Reconexión USB exitosa.",
    },
    "laser.reconnect_success_title": {
        "fr": "Connexion rétablie", "en": "Connection restored",
        "de": "Verbindung wiederhergestellt", "es": "Conexión restablecida",
    },
    "laser.reconnect_success_body": {
        "fr": "La liaison USB a été rétablie automatiquement.\n\nLe job a été arrêté par sécurité : la position de la machine n'est plus fiable après une coupure. Vérifiez la position et refaites un homing ($H) avant de relancer.",
        "en": "The USB link was automatically restored.\n\nThe job was stopped for safety: the machine's position is no longer reliable after a disconnection. Check the position and re-home ($H) before restarting.",
        "de": "Die USB-Verbindung wurde automatisch wiederhergestellt.\n\nDer Job wurde aus Sicherheitsgründen gestoppt: Die Maschinenposition ist nach einer Unterbrechung nicht mehr zuverlässig. Position prüfen und vor dem Neustart erneut referenzieren ($H).",
        "es": "El enlace USB se restableció automáticamente.\n\nEl trabajo se detuvo por seguridad: la posición de la máquina ya no es fiable tras una desconexión. Verifique la posición y vuelva a hacer homing ($H) antes de reiniciar.",
    },
    "laser.reconnect_failed": {
        "fr": ">>> Échec de la reconnexion USB automatique.",
        "en": ">>> Automatic USB reconnection failed.",
        "de": ">>> Automatische USB-Wiederverbindung fehlgeschlagen.",
        "es": ">>> Falló la reconexión USB automática.",
    },
    "laser.reconnect_failed_title": {
        "fr": "Reconnexion impossible", "en": "Reconnection failed",
        "de": "Wiederverbindung nicht möglich", "es": "Reconexión imposible",
    },
    "laser.reconnect_failed_body": {
        "fr": "Impossible de rétablir la connexion USB après plusieurs tentatives.\n\nVérifiez le câble, le port, et reconnectez-vous manuellement.",
        "en": "Could not restore the USB connection after several attempts.\n\nCheck the cable, the port, and reconnect manually.",
        "de": "Die USB-Verbindung konnte nach mehreren Versuchen nicht wiederhergestellt werden.\n\nKabel und Port prüfen und manuell erneut verbinden.",
        "es": "No se pudo restablecer la conexión USB tras varios intentos.\n\nRevise el cable, el puerto, y vuelva a conectarse manualmente.",
    },
    "laser.busy_title": {
        "fr": "Graveur occupé",
        "en": "Engraver busy",
        "de": "Lasergravierer beschäftigt",
        "es": "Grabador ocupado",
    },
    "laser.busy": {
        "fr": "Un job ou une commande est en cours d'envoi. Attendez la fin (ou arrêtez-le) avant d'envoyer autre chose.",
        "en": "A job or a command is being sent. Wait until it ends (or stop it) before sending anything else.",
        "de": "Ein Auftrag oder Befehl wird gerade gesendet. Warten Sie das Ende ab (oder stoppen Sie ihn), bevor Sie etwas anderes senden.",
        "es": "Se está enviando un trabajo o un comando. Espere a que termine (o deténgalo) antes de enviar otra cosa.",
    },
    "laser.alarm_title": {
        "fr": "Graveur en alarme",
        "en": "Engraver in alarm",
        "de": "Lasergravierer im Alarm",
        "es": "Grabador en alarma",
    },
    "laser.alarm_blocked": {
        "fr": "Le graveur est en alarme (fin de course, reset pendant un mouvement…). Déverrouillez-le ou faites un homing avant de le déplacer ou d'envoyer un job.",
        "en": "The engraver is in alarm (limit switch, reset while moving…). Unlock it or home it before moving it or sending a job.",
        "de": "Der Lasergravierer ist im Alarm (Endschalter, Reset während einer Bewegung…). Entsperren Sie ihn oder führen Sie eine Referenzfahrt aus, bevor Sie ihn bewegen oder einen Auftrag senden.",
        "es": "El grabador está en alarma (final de carrera, reinicio en movimiento…). Desbloquéelo o haga un homing antes de moverlo o de enviar un trabajo.",
    },
    "laser.connect_first": {
        "fr": "Connectez d'abord le laser.",
        "en": "Connect the laser first.",
        "de": "Verbinden Sie zuerst den Laser.",
        "es": "Conecte primero el láser.",
    },
    "laser.connect_via_usb": {
        "fr": "Connectez le laser via USB.",
        "en": "Connect the laser via USB.",
        "de": "Verbinden Sie den Laser über USB.",
        "es": "Conecte el láser mediante USB.",
    },
    "laser.no_port_title": {
        "fr": "Erreur",
        "en": "Error",
        "de": "Fehler",
        "es": "Error",
    },
    "laser.no_port": {
        "fr": "Aucun port COM sélectionné.",
        "en": "No COM port selected.",
        "de": "Kein COM-Port ausgewählt.",
        "es": "No hay ningún puerto COM seleccionado.",
    },
    "laser.usb_error_title": {
        "fr": "Erreur USB",
        "en": "USB Error",
        "de": "USB-Fehler",
        "es": "Error USB",
    },
    "laser.no_gcode": {
        "fr": "Aucun G-Code à envoyer.",
        "en": "No G-Code to send.",
        "de": "Kein G-Code zum Senden vorhanden.",
        "es": "No hay G-Code para enviar.",
    },
    "laser.confirm_rotary": {
        "fr": "AXE ROTATIF ACTIF : axe {axis}, objet Ø {diameter:g} mm. Les déplacements en Y feront tourner l'objet : vérifiez qu'il est en place et que le motif ne dépasse pas un tour.",
        "en": "ROTARY AXIS ACTIVE: {axis} axis, object Ø {diameter:g} mm. Y moves will turn the object: check it is in place and that the design does not exceed one turn.",
        "de": "ROTATIONSACHSE AKTIV: Achse {axis}, Objekt Ø {diameter:g} mm. Y-Bewegungen drehen das Objekt: Prüfen Sie, ob es richtig eingespannt ist und das Motiv eine Umdrehung nicht überschreitet.",
        "es": "EJE ROTATIVO ACTIVO: eje {axis}, objeto Ø {diameter:g} mm. Los movimientos de Y harán girar el objeto: compruebe que está colocado y que el diseño no supera una vuelta.",
    },
    "laser.confirm_title": {
        "fr": "Confirmer le lancement",
        "en": "Confirm Start",
        "de": "Start bestätigen",
        "es": "Confirmar inicio",
    },
    "laser.confirm_body": {
        "fr": "Le laser va démarrer.\n\nVérifiez que :\n- la zone de travail est dégagée,\n- le capot/protection est en place,\n- vous portez une protection oculaire adaptée.\n\nLancer le job maintenant ?",
        "en": "The laser is about to start.\n\nMake sure that:\n"
              "- the work area is clear,\n"
              "- the cover/protection is in place,\n"
              "- you are wearing suitable eye protection.\n\n"
              "Start the job now?",
        "de": "Der Laser wird gestartet.\n\nStellen Sie sicher, dass:\n"
              "- der Arbeitsbereich frei ist,\n"
              "- die Abdeckung/Schutzvorrichtung angebracht ist,\n"
              "- Sie geeigneten Augenschutz tragen.\n\n"
              "Job jetzt starten?",
        "es": "El láser va a iniciarse.\n\nCompruebe que:\n"
              "- el área de trabajo está despejada,\n"
              "- la cubierta/protección está colocada,\n"
              "- lleva protección ocular adecuada.\n\n"
              "¿Iniciar el trabajo ahora?",
    },
    "laser.finished_title": {
        "fr": "Terminé",
        "en": "Finished",
        "de": "Fertig",
        "es": "Terminado",
    },
    "laser.finished": {
        "fr": "Envoi du G-Code au laser terminé avec succès.",
        "en": "G-Code successfully sent to the laser.",
        "de": "G-Code erfolgreich an den Laser gesendet.",
        "es": "G-Code enviado correctamente al láser.",
    },
    "laser.interrupted_title": {
        "fr": "Job interrompu",
        "en": "Job Interrupted",
        "de": "Job unterbrochen",
        "es": "Trabajo interrumpido",
    },
    "laser.interrupted": {
        "fr": "L'envoi du G-Code a été interrompu (erreur GRBL, alarme, perte de connexion ou arrêt manuel). Consultez la console avant de relancer.",
        "en": "G-Code transmission was interrupted (GRBL error, alarm, lost "
              "connection, or manual stop). Check the console before restarting.",
        "de": "Die G-Code-Übertragung wurde unterbrochen (GRBL-Fehler, Alarm, "
              "Verbindungsverlust oder manueller Stopp). Prüfen Sie die Konsole vor "
              "einem Neustart.",
        "es": "El envío del G-Code se interrumpió (error GRBL, alarma, pérdida "
              "de conexión o parada manual). Consulte la consola antes de reiniciar.",
    },
    "laser.grbl_dynamic_off_title": {
        "fr": "Mode laser GRBL désactivé",
        "en": "GRBL Laser Mode Disabled",
        "de": "GRBL-Lasermodus deaktiviert",
        "es": "Modo láser GRBL desactivado",
    },
    "laser.grbl_dynamic_off": {
        "fr": "Le paramètre GRBL $32 (mode laser) n'est pas activé sur cette "
              "machine (valeur actuelle : {value}).\n\n"
              "Ce logiciel suppose ce mode activé : sans lui, le laser peut "
              "rester actif pendant les déplacements rapides (G0) dans certains "
              "G-Codes générés (mode M4), ce qui peut créer des marques de "
              "brûlure indésirables.\n\n"
              "Pour l'activer, envoyez la commande $32=1 dans la console "
              "ci-dessous, puis $$ pour vérifier.",
        "en": "GRBL setting $32 (laser mode) is not enabled on this machine "
              "(current value: {value}).\n\n"
              "This software assumes that this mode is enabled. Without it, "
              "the laser may remain active during rapid moves (G0) in some "
              "generated G-Code files (M4 mode), causing unwanted burn marks.\n\n"
              "To enable it, send the $32=1 command in the console below, "
              "then send $$ to verify.",
        "de": "Die GRBL-Einstellung $32 (Lasermodus) ist auf dieser Maschine "
              "nicht aktiviert (aktueller Wert: {value}).\n\n"
              "Diese Software setzt voraus, dass dieser Modus aktiviert ist. "
              "Andernfalls kann der Laser bei schnellen Bewegungen (G0) in "
              "bestimmten G-Code-Dateien (M4-Modus) aktiv bleiben und "
              "unerwünschte Brandspuren verursachen.\n\n"
              "Senden Sie zum Aktivieren den Befehl $32=1 in der Konsole und danach "
              "$$, um die Einstellung zu prüfen.",
        "es": "El ajuste GRBL $32 (modo láser) no está activado en esta máquina "
              "(valor actual: {value}).\n\n"
              "Este software supone que este modo está activado. Sin él, el "
              "láser puede permanecer activo durante los movimientos rápidos "
              "(G0) en algunos G-Codes generados (modo M4), causando marcas de "
              "quemado no deseadas.\n\n"
              "Para activarlo, envíe el comando $32=1 en la consola y después "
              "$$ para comprobarlo.",
    },
    "laser.grbl_mode_unknown": {
        "fr": ">>> Impossible de vérifier le mode laser GRBL ($32) : "
              "réglage non trouvé dans la réponse de la machine.",
        "en": ">>> Unable to check GRBL laser mode ($32): setting not found "
              "in the machine response.",
        "de": ">>> GRBL-Lasermodus ($32) konnte nicht geprüft werden: Einstellung "
              "in der Maschinenantwort nicht gefunden.",
        "es": ">>> No se puede comprobar el modo láser GRBL ($32): ajuste no "
              "encontrado en la respuesta de la máquina.",
    },
    "laser.grbl_homing_disabled": {
        "fr": ">>> Homing désactivé sur la machine ($22=0) : « Inclure $H » a été décoché et grisé.",
        "en": ">>> Homing disabled on the machine ($22=0): \"Include $H\" has been unchecked and disabled.",
        "de": ">>> Homing an der Maschine deaktiviert ($22=0): „$H einbeziehen“ wurde abgewählt und gesperrt.",
        "es": ">>> Homing desactivado en la máquina ($22=0): «Incluir $H» se ha desmarcado y desactivado.",
    },
    "ui.homing_unavailable_tip": {
        "fr": "Le homing est désactivé sur la machine connectée ($22=0) : elle refuserait $H.",
        "en": "Homing is disabled on the connected machine ($22=0): it would reject $H.",
        "de": "Homing ist an der verbundenen Maschine deaktiviert ($22=0): sie würde $H ablehnen.",
        "es": "El homing está desactivado en la máquina conectada ($22=0): rechazaría $H.",
    },
    "ui.homing_unsupported_tip": {
        "fr": "Le graveur connecté ne renvoie pas le réglage de homing ($22) : homing non supporté.",
        "en": "The connected engraver does not report the homing setting ($22): homing not supported.",
        "de": "Der verbundene Lasergravierer meldet die Homing-Einstellung ($22) nicht: Homing nicht unterstützt.",
        "es": "El grabador conectado no devuelve el ajuste de homing ($22): homing no compatible.",
    },
    "laser.homing_unsupported_title": {
        "fr": "Homing non supporté",
        "en": "Homing not supported",
        "de": "Homing nicht unterstützt",
        "es": "Homing no compatible",
    },
    "laser.homing_unsupported": {
        "fr": "Le homing n'est pas supporté par ce graveur : il est désactivé ($22=0) "
              "ou absent de sa configuration ($$). Il refuserait la commande $H.\n\n"
              "« Inclure $H » a été désactivé par défaut, et ce choix est enregistré "
              "dans le profil de la machine.",
        "en": "Homing is not supported by this engraver: it is disabled ($22=0) "
              "or missing from its configuration ($$). It would reject the $H command.\n\n"
              "\"Include $H\" has been disabled by default, and this choice is saved "
              "in the machine profile.",
        "de": "Homing wird von diesem Lasergravierer nicht unterstützt: Es ist deaktiviert ($22=0) "
              "oder fehlt in seiner Konfiguration ($$). Er würde den Befehl $H ablehnen.\n\n"
              "„$H einbeziehen“ wurde standardmäßig deaktiviert, und diese Wahl ist "
              "im Maschinenprofil gespeichert.",
        "es": "Este grabador no admite el homing: está desactivado ($22=0) "
              "o no figura en su configuración ($$). Rechazaría el comando $H.\n\n"
              "«Incluir $H» se ha desactivado por defecto y esta elección se guarda "
              "en el perfil de la máquina.",
    },
    "laser.grbl_mode_missing_title": {
        "fr": "Mode laser inconnu",
        "en": "Unknown laser mode",
        "de": "Lasermodus unbekannt",
        "es": "Modo láser desconocido",
    },
    "laser.grbl_mode_missing": {
        "fr": "Le graveur ne renvoie pas le réglage $32 : impossible de vérifier que le "
              "mode laser est actif.\n\n"
              "Sans ce mode, en M4, le laser peut rester allumé pendant les déplacements "
              "rapides (G0) et laisser des traces de brûlure. Vérifiez la documentation "
              "de votre graveur avant de lancer un job.",
        "en": "The engraver does not report the $32 setting: unable to check that "
              "laser mode is on.\n\n"
              "Without this mode, in M4, the laser may stay on during rapid moves (G0) "
              "and leave burn marks. Check your engraver's documentation before "
              "starting a job.",
        "de": "Der Lasergravierer meldet die Einstellung $32 nicht: Es lässt sich nicht prüfen, "
              "ob der Lasermodus aktiv ist.\n\n"
              "Ohne diesen Modus kann der Laser in M4 bei Eilbewegungen (G0) eingeschaltet "
              "bleiben und Brandspuren hinterlassen. Prüfen Sie die Dokumentation Ihres "
              "Lasergravierers, bevor Sie einen Auftrag starten.",
        "es": "El grabador no devuelve el ajuste $32: no se puede comprobar que el "
              "modo láser esté activo.\n\n"
              "Sin este modo, en M4, el láser puede quedar encendido durante los "
              "desplazamientos rápidos (G0) y dejar marcas de quemado. Consulte la "
              "documentación de su grabador antes de lanzar un trabajo.",
    },
    "laser.grbl_paused": {
        "fr": "Le graveur est en pause (Hold) : cliquez sur « Reprendre » (bouton vert ▶, F8) pour l'en sortir ; ses réglages seront lus ensuite.",
        "en": "The engraver is paused (Hold): click “Resume” (green ▶ button, F8) to release it; its settings will be read afterwards.",
        "de": "Der Lasergravierer ist pausiert (Hold): Klicken Sie auf „Fortsetzen“ (grüne ▶-Taste, F8); danach werden seine Einstellungen gelesen.",
        "es": "El grabador está en pausa (Hold): haga clic en «Reanudar» (botón verde ▶, F8) para liberarlo; después se leerán sus ajustes.",
    },
    "laser.grbl_no_answer_title": {
        "fr": "Le graveur ne répond pas",
        "en": "The engraver does not answer",
        "de": "Der Lasergravierer reagiert nicht",
        "es": "El grabador no responde",
    },
    "laser.grbl_no_answer": {
        "fr": "Le port {port} est ouvert, mais aucun graveur GRBL n'y répond.\n\n"
              "Vérifiez que le graveur est allumé et branché, et que le bon port est "
              "choisi dans la liste (en général /dev/ttyUSB… ou /dev/ttyACM… sous "
              "Linux, COM… sous Windows). Rien ne sera gravé tant qu'il ne répond pas.",
        "en": "Port {port} is open, but no GRBL engraver answers on it.\n\n"
              "Check that the engraver is switched on and plugged in, and that the right "
              "port is selected in the list (usually /dev/ttyUSB… or /dev/ttyACM… on "
              "Linux, COM… on Windows). Nothing will be engraved until it answers.",
        "de": "Der Port {port} ist geöffnet, aber kein GRBL-Lasergravierer antwortet.\n\n"
              "Prüfen Sie, ob der Lasergravierer eingeschaltet und angeschlossen ist und der richtige "
              "Port in der Liste gewählt ist (meist /dev/ttyUSB… oder /dev/ttyACM… unter "
              "Linux, COM… unter Windows). Solange er nicht antwortet, wird nichts graviert.",
        "es": "El puerto {port} está abierto, pero ningún grabador GRBL responde.\n\n"
              "Compruebe que el grabador está encendido y conectado, y que el puerto "
              "elegido en la lista es el correcto (normalmente /dev/ttyUSB… o /dev/ttyACM… "
              "en Linux, COM… en Windows). No se grabará nada mientras no responda.",
    },
    "laser.grbl_mode_status": {
        "fr": ">>> Mode laser GRBL ($32) : {value}",
        "en": ">>> GRBL laser mode ($32): {value}",
        "de": ">>> GRBL-Lasermodus ($32): {value}",
        "es": ">>> Modo láser GRBL ($32): {value}",
    },
    "laser.pause_log": {
        "fr": ">>> Commande temps réel : PAUSE (!)",
        "en": ">>> Real-time command: PAUSE (!)",
        "de": ">>> Echtzeitbefehl: PAUSE (!)",
        "es": ">>> Comando en tiempo real: PAUSA (!)",
    },
    "laser.point_center_log": {
        "fr": ">>> Laser au centre de la gravure (X {x:.2f}, Y {y:.2f}) pendant {seconds} s au plus",
        "en": ">>> Laser at the centre of the job (X {x:.2f}, Y {y:.2f}) for up to {seconds} s",
        "de": ">>> Laser in der Mitte des Jobs (X {x:.2f}, Y {y:.2f}) für höchstens {seconds} s",
        "es": ">>> Láser en el centro del trabajo (X {x:.2f}, Y {y:.2f}) durante {seconds} s como máximo",
    },
    "laser.point_off_log": {
        "fr": ">>> Laser immobile éteint (M5)",
        "en": ">>> Still laser switched off (M5)",
        "de": ">>> Ruhender Laser ausgeschaltet (M5)",
        "es": ">>> Láser inmóvil apagado (M5)",
    },
    "laser.focus_title": {
        "fr": "Laser de mise au point",
        "en": "Focusing laser",
        "de": "Fokussierlaser",
        "es": "Láser de enfoque",
    },
    "laser.focus_warning": {
        "fr": "Le laser va s'allumer à {power:g} % et rester immobile, {seconds} secondes au plus.\n\nMême à cette puissance, il peut blesser les yeux de façon irréversible, directement ou par reflet, et brûler ou enflammer la matière.\n\n• Portez des lunettes adaptées à votre laser, comme toute personne présente.\n• Ne regardez jamais le faisceau et n'y mettez pas les doigts.\n• Restez près de la machine, l'arrêt d'urgence à portée de main.\n\nAllumer le laser ?",
        "en": "The laser will turn on at {power:g}% and stay still, for up to {seconds} seconds.\n\nEven at this power, it can permanently injure the eyes, directly or by reflection, and burn or ignite the material.\n\n• Wear goggles suited to your laser, and so must anyone present.\n• Never look at the beam and keep your fingers out of it.\n• Stay near the machine, with the emergency stop within reach.\n\nTurn on the laser?",
        "de": "Der Laser schaltet sich mit {power:g} % ein und bleibt höchstens {seconds} Sekunden lang ruhend an.\n\nSchon bei dieser Leistung kann er die Augen dauerhaft schädigen, direkt oder durch Reflexion, und das Material verbrennen oder entzünden.\n\n• Tragen Sie eine für Ihren Laser geeignete Schutzbrille, ebenso alle Anwesenden.\n• Schauen Sie nie in den Strahl und halten Sie die Finger fern.\n• Bleiben Sie bei der Maschine, den Not-Halt in Reichweite.\n\nLaser einschalten?",
        "es": "El láser se encenderá al {power:g} % y permanecerá inmóvil, {seconds} segundos como máximo.\n\nIncluso a esta potencia, puede dañar los ojos de forma irreversible, directamente o por reflejo, y quemar o inflamar el material.\n\n• Lleve gafas adecuadas a su láser, igual que toda persona presente.\n• No mire nunca el rayo láser ni ponga los dedos en él.\n• Quédese junto a la máquina, con la parada de emergencia al alcance de la mano.\n\n¿Encender el láser?",
    },
    "laser.focus_no_position": {
        "fr": "La position de la tête n'est pas encore connue. Réessayez dans un instant.",
        "en": "The head position is not known yet. Try again in a moment.",
        "de": "Die Position des Laserkopfs ist noch nicht bekannt. Versuchen Sie es gleich noch einmal.",
        "es": "Aún no se conoce la posición del cabezal. Vuelva a intentarlo en un momento.",
    },
    "laser.focus_log": {
        "fr": ">>> Laser de mise au point allumé à {power:g} % pendant {seconds} s au plus",
        "en": ">>> Focusing laser on at {power:g}% for up to {seconds} s",
        "de": ">>> Fokussierlaser mit {power:g} % für höchstens {seconds} s eingeschaltet",
        "es": ">>> Láser de enfoque encendido al {power:g} % durante {seconds} s como máximo",
    },
    "laser.unlock_log": {
        "fr": ">>> Déverrouillage ($X) envoyé",
        "en": ">>> Unlock ($X) sent",
        "de": ">>> Entsperren ($X) gesendet",
        "es": ">>> Desbloqueo ($X) enviado",
    },
    "laser.resume_log": {
        "fr": ">>> Commande temps réel : REPRISE (~)",
        "en": ">>> Real-time command: RESUME (~)",
        "de": ">>> Echtzeitbefehl: FORTSETZEN (~)",
        "es": ">>> Comando en tiempo real: REANUDAR (~)",
    },
    "laser.reset_log": {
        "fr": ">>> Commande temps réel : RESET (Ctrl+X)",
        "en": ">>> Real-time command: RESET (Ctrl+X)",
        "de": ">>> Echtzeitbefehl: RESET (Strg+X)",
        "es": ">>> Comando en tiempo real: RESET (Ctrl+X)",
    },
    "laser.kill_log": {
        "fr": ">>> ARRÊT D'URGENCE (KILL / RESET envoyé)",
        "en": ">>> EMERGENCY STOP (KILL / RESET sent)",
        "de": ">>> NOT-AUS (KILL / RESET gesendet)",
        "es": ">>> PARADA DE EMERGENCIA (KILL / RESET enviado)",
    },
    "laser.error_stop_log": {
        "fr": ">>> Erreur GRBL : machine arrêtée (pause puis reset) pour ne pas exécuter la suite déjà envoyée.",
        "en": ">>> GRBL error: machine stopped (hold then reset) so the lines already sent are not executed.",
        "de": ">>> GRBL-Fehler: Maschine gestoppt (Halt, dann Reset), damit die bereits gesendeten Zeilen nicht ausgeführt werden.",
        "es": ">>> Error de GRBL: máquina detenida (pausa y luego reset) para no ejecutar las líneas ya enviadas.",
    },
    "laser.position_lost_log": {
        "fr": ">>> Reset en dehors de l'arrêt complet : position machine probablement perdue, un nouveau homing sera proposé avant le prochain job.",
        "en": ">>> Reset while not fully stopped: machine position probably lost, a new homing will be offered before the next job.",
        "de": ">>> Reset ohne vollständigen Stillstand: Maschinenposition wahrscheinlich verloren, vor dem nächsten Job wird ein neues Homing angeboten.",
        "es": ">>> Reset sin parada completa: posición de la máquina probablemente perdida, se propondrá un nuevo homing antes del próximo trabajo.",
    },
    # --- Machine and material profiles ---
    "machine.new_title": {
        "fr": "Nouvelle machine",
        "en": "New machine",
        "de": "Neue Maschine",
        "es": "Nueva máquina",
    },
    "machine.new_prompt": {
        "fr": "Nom de la machine :",
        "en": "Machine name:",
        "de": "Name der Maschine:",
        "es": "Nombre de la máquina:",
    },
    "machine.updated_title": {
        "fr": "Profil mis à jour",
        "en": "Profile Updated",
        "de": "Profil aktualisiert",
        "es": "Perfil actualizado",
    },
    "machine.updated_body": {
        "fr": "Le profil « {name} » a été mis à jour avec les réglages actuels "
              "(dimensions, origine, limites, G-Code début/fin).",
        "en": "Profile “{name}” has been updated with the current settings "
              "(dimensions, origin, limits, start/end G-Code).",
        "de": "Das Profil „{name}“ wurde mit den aktuellen Einstellungen "
              "(Abmessungen, Ursprung, Grenzen, Start-/End-G-Code) aktualisiert.",
        "es": "El perfil «{name}» se ha actualizado con los ajustes actuales "
              "(dimensiones, origen, límites y G-Code inicial/final).",
    },
    "machine.cannot_delete_title": {
        "fr": "Impossible",
        "en": "Not Possible",
        "de": "Nicht möglich",
        "es": "No es posible",
    },
    "machine.cannot_delete_body": {
        "fr": "Il doit rester au moins un profil de machine.",
        "en": "At least one machine profile must remain.",
        "de": "Mindestens ein Maschinenprofil muss erhalten bleiben.",
        "es": "Debe quedar al menos un perfil de máquina.",
    },
    "machine.delete_title": {
        "fr": "Supprimer le profil",
        "en": "Delete Profile",
        "de": "Profil löschen",
        "es": "Eliminar perfil",
    },
    "machine.delete_body": {
        "fr": "Supprimer le profil « {name} » ?",
        "en": "Delete profile “{name}”?",
        "de": "Profil „{name}“ löschen?",
        "es": "¿Eliminar el perfil «{name}»?",
    },
    # --- Queue ---
    "queue.no_gcode": {
        "fr": "Aucun G-Code à ajouter (générez d'abord un job).",
        "en": "No G-Code to add (generate a job first).",
        "de": "Kein G-Code zum Hinzufügen (erst einen Job erzeugen).",
        "es": "No hay G-Code para añadir (primero genere un trabajo).",
    },
    "queue.empty_title": {
        "fr": "File d'attente",
        "en": "Job Queue",
        "de": "Auftragswarteschlange",
        "es": "Cola de trabajos",
    },
    "queue.usb_connect": {
        "fr": "Connectez le laser en USB.",
        "en": "Please connect the laser via USB.",
        "de": "Bitte verbinden Sie den Laser per USB.",
        "es": "Por favor, conecte el láser por USB.",
    },
    "queue.confirm_title": {
        "fr": "Lancer la file d'attente",
        "en": "Start Job Queue",
        "de": "Warteschlange starten",
        "es": "Iniciar cola de trabajos",
    },
    "queue.confirm_body": {
        "fr": "{count} job(s) vont être envoyés l'un après l'autre.\n\n"
              "Vérifiez que :\n"
              "- la zone de travail est dégagée entre chaque pièce,\n"
              "- le capot/protection est en place,\n"
              "- vous portez une protection oculaire adaptée.\n\n"
              "Lancer la file maintenant ?",
        "en": "{count} job(s) will be sent one after another.\n\n"
              "Make sure that:\n"
              "- the work area is clear between each piece,\n"
              "- the cover/protection is in place,\n"
              "- you are wearing suitable eye protection.\n\n"
              "Start the queue now?",
        "de": "{count} Job(s) werden nacheinander gesendet.\n\n"
              "Vergewissern Sie sich, dass:\n"
              "- der Arbeitsbereich zwischen den einzelnen Teilen frei ist,\n"
              "- die Abdeckung/Schutzvorrichtung sitzt,\n"
              "- Sie geeigneten Augenschutz tragen.\n\n"
              "Warteschlange jetzt starten?",
        "es": "Se enviarán {count} trabajo(s) uno tras otro.\n\n"
              "Compruebe que:\n"
              "- el área de trabajo está despejada entre cada pieza,\n"
              "- la cubierta/protección está colocada,\n"
              "- lleva protección ocular adecuada.\n\n"
              "¿Iniciar la cola ahora?",
    },
    "queue.done_title": {
        "fr": "File d'attente terminée",
        "en": "Queue Finished",
        "de": "Warteschlange beendet",
        "es": "Cola finalizada",
    },
    "queue.done_body": {
        "fr": "Tous les jobs de la file ont été envoyés.",
        "en": "All jobs in the queue have been sent.",
        "de": "Alle Jobs in der Warteschlange wurden gesendet.",
        "es": "Todos los trabajos de la cola han sido enviados.",
    },
    "queue.finished_log": {
        "fr": ">>> File d'attente terminée.",
        "en": ">>> Queue finished.",
        "de": ">>> Warteschlange beendet.",
        "es": ">>> Cola finalizada.",
    },
    "queue.job_log": {
        "fr": ">>> File d'attente : envoi de « {name} » ({index}/{total})",
        "en": ">>> Queue: sending “{name}” ({index}/{total})",
        "de": ">>> Warteschlange: Senden von „{name}“ ({index}/{total})",
        "es": ">>> Cola: enviando «{name}» ({index}/{total})",
    },
    "queue.status_empty": {
        "fr": "File vide.",
        "en": "Queue empty.",
        "de": "Warteschlange leer.",
        "es": "Cola vacía.",
    },
    "queue.status_count": {
        "fr": "{count} job(s) en file.",
        "en": "{count} job(s) in queue.",
        "de": "{count} Job(s) in der Warteschlange.",
        "es": "{count} trabajo(s) en cola.",
    },
    "queue.in_progress": {
        "fr": "Envoi en cours : {name} ({index}/{total})",
        "en": "Sending: {name} ({index}/{total})",
        "de": "Senden: {name} ({index}/{total})",
        "es": "Enviando: {name} ({index}/{total})",
    },
    "queue.stopped_title": {
        "fr": "File d'attente interrompue",
        "en": "Queue Interrupted",
        "de": "Warteschlange unterbrochen",
        "es": "Cola interrumpida",
    },
    "follow.queue_job": {
        "fr": "Job {index}/{count} : {name}",
        "en": "Job {index}/{count}: {name}",
        "de": "Auftrag {index}/{count}: {name}",
        "es": "Trabajo {index}/{count}: {name}",
    },
    "queue.stopped_body": {
        "fr": "Un job de la file a été interrompu (erreur GRBL, alarme, perte de "
              "connexion ou arrêt manuel). La file est arrêtée — consultez la "
              "console avant de relancer.",
        "en": "A queued job was interrupted (GRBL error, alarm, lost connection, "
              "or manual stop). The queue has stopped — check the console before "
              "restarting.",
        "de": "Ein Job in der Warteschlange wurde unterbrochen (GRBL-Fehler, Alarm, "
              "Verbindungsabbruch oder manueller Stopp). Die Warteschlange wurde "
              "gestoppt — prüfen Sie die Konsole, bevor Sie erneut starten.",
        "es": "Un trabajo de la cola fue interrumpido (error GRBL, alarma, pérdida "
              "de conexión o parada manual). La cola se ha detenido — consulte la "
              "consola antes de reiniciar.",
    },
    # --- G-Code generation and export ---
    "gcode.empty_title": {
        "fr": "G-Code vide",
        "en": "Empty G-Code",
        "de": "Leerer G-Code",
        "es": "G-Code vacío",
    },
    "gcode.empty_export": {
        "fr": "Aucun G-Code à exporter : ouvrez « Graver » pour le calculer, ou utilisez Job › Générer le G-Code (F5).",
        "en": "No G-Code to export: open “Engrave” to compute it, or use Job › Generate G-Code (F5).",
        "de": "Kein G-Code zum Exportieren: Öffnen Sie „Gravieren“, um ihn zu berechnen, oder nutzen Sie Job › G-Code erzeugen (F5).",
        "es": "No hay G-Code para exportar: abra «Grabar» para calcularlo o use Trabajo › Generar el G-Code (F5).",
    },
    "gcode.export_title": {
        "fr": "Exporter au format {extension}",
        "en": "Export as {extension}",
        "de": "Als {extension} exportieren",
        "es": "Exportar como {extension}",
    },
    "gcode.file_filter": {
        "fr": "Fichier (*{extension})",
        "en": "File (*{extension})",
        "de": "Datei (*{extension})",
        "es": "Archivo (*{extension})",
    },
    "gcode.export_success_title": {
        "fr": "Exportation réussie",
        "en": "Export Successful",
        "de": "Export erfolgreich",
        "es": "Exportación correcta",
    },
    "gcode.export_success": {
        "fr": "Le fichier a été enregistré :\n{path}",
        "en": "The file was saved:\n{path}",
        "de": "Die Datei wurde gespeichert:\n{path}",
        "es": "El archivo se guardó en:\n{path}",
    },
    "gcode.export_error_title": {
        "fr": "Erreur d'exportation",
        "en": "Export Error",
        "de": "Exportfehler",
        "es": "Error de exportación",
    },
    "gcode.export_error": {
        "fr": "Impossible de sauvegarder le fichier :\n{error}",
        "en": "Unable to save the file:\n{error}",
        "de": "Die Datei konnte nicht gespeichert werden:\n{error}",
        "es": "No se puede guardar el archivo:\n{error}",
    },
    "gcode.estimate_title": {
        "fr": "Estimation",
        "en": "Estimate",
        "de": "Schätzung",
        "es": "Estimación",
    },
    "gen.nothing_title": {
        "fr": "Rien à graver", "en": "Nothing to engrave", "de": "Nichts zu gravieren", "es": "Nada que grabar",
    },
    "gen.nothing_disabled": {
        "fr": "Rien à graver : les objets du dessin sont sur des calques désactivés ({names}). Activez leur calque "
              "dans Configurer, puis recalculez.",
        "en": "Nothing to engrave: the drawing's objects are on disabled layers ({names}). Enable their layer in "
              "Configure, then recalculate.",
        "de": "Nichts zu gravieren: Die Objekte der Zeichnung liegen auf deaktivierten Ebenen ({names}). Aktivieren "
              "Sie ihre Ebene in Konfigurieren und berechnen Sie dann neu.",
        "es": "Nada que grabar: los objetos del dibujo están en capas desactivadas ({names}). Active su capa en "
              "Configurar y vuelva a calcular.",
    },
    "gen.nothing_body": {
        "fr": "Le dessin est vide, ou ses objets sont sur des calques désactivés ou sur le calque « Ignoré ».\n"
              "Ajoutez ou importez un dessin dans Préparer, ou activez son calque dans Configurer.",
        "en": "The drawing is empty, or its objects are on disabled layers or on the \"Ignored\" layer.\n"
              "Add or import a drawing in Prepare, or enable its layer in Configure.",
        "de": "Die Zeichnung ist leer, oder ihre Objekte liegen auf deaktivierten Ebenen oder auf der Ebene "
              "„Ignoriert“.\nFügen Sie in Vorbereiten eine Zeichnung hinzu oder importieren Sie eine, oder "
              "aktivieren Sie ihre Ebene in Konfigurieren.",
        "es": "El dibujo está vacío, o sus objetos están en capas desactivadas o en la capa «Ignorado».\n"
              "Añada o importe un dibujo en Preparar, o active su capa en Configurar.",
    },
    "gcode.nothing_to_estimate": {
        "fr": "Rien à estimer : chargez une image, un SVG ou ajoutez des objets vectoriels.",
        "en": "Nothing to estimate: load an image or SVG, or add vector objects.",
        "de": "Nichts zu schätzen: Laden Sie ein Bild oder SVG oder fügen Sie Vektorobjekte hinzu.",
        "es": "Nada que estimar: cargue una imagen o SVG, o añada objetos vectoriales.",
    },
    "gcode.estimate_title_full": {
        "fr": "Estimation du temps de gravure",
        "en": "Engraving Time Estimate",
        "de": "Schätzung der Gravurzeit",
        "es": "Estimación del tiempo de grabado",
    },
    "gcode.layer_details": {
        "fr": "Calque « {name} » : {duration}",
        "en": "Layer “{name}”: {duration}",
        "de": "Ebene „{name}“: {duration}",
        "es": "Capa «{name}»: {duration}",
    },
    "gcode.estimate_details": {
        "fr": "Estimation RAPIDE (approximative, sans générer le G-Code complet) :\n\n{details}\n\n"
              "TOTAL estimé : {total}\n\n"
              "(Compte l'accélération à chaque ligne de l'image, pas les déplacements rapides G0 ni les "
              "virages : la durée affichée après « Générer » est plus précise.)",
        "en": "QUICK estimate (approximate, without generating the complete G-Code):\n\n{details}\n\n"
              "Estimated TOTAL: {total}\n\n"
              "(Counts the acceleration on each image line, not rapid G0 moves or corners: the duration "
              "shown after « Generate » is more accurate.)",
        "de": "SCHNELLE Schätzung (ungefähr, ohne vollständige G-Code-Erzeugung):\n\n{details}\n\n"
              "Geschätzte GESAMTZEIT: {total}\n\n"
              "(Berücksichtigt die Beschleunigung jeder Bildzeile, nicht G0-Eilgänge oder Kurven: die Dauer nach "
              "„Erzeugen“ ist genauer.)",
        "es": "Estimación RÁPIDA (aproximada, sin generar el G-Code completo):\n\n{details}\n\n"
              "TOTAL estimado: {total}\n\n"
              "(Cuenta la aceleración en cada línea de la imagen, no los movimientos rápidos G0 ni las curvas: "
              "la duración tras «Generar» es más precisa.)",
    },
    "gcode.import_title": {
        "fr": "Importer un G-Code",
        "en": "Import G-Code",
        "de": "G-Code importieren",
        "es": "Importar G-Code",
    },
    "gcode.import_filter": {
        "fr": "Fichiers G-Code (*.gcode *.nc *.ngc *.txt *.tap);;Tous les fichiers (*.*)",
        "en": "G-Code Files (*.gcode *.nc *.ngc *.txt *.tap);;All files (*.*)",
        "de": "G-Code-Dateien (*.gcode *.nc *.ngc *.txt *.tap);;Alle Dateien (*.*)",
        "es": "Archivos G-Code (*.gcode *.nc *.ngc *.txt *.tap);;Todos los archivos (*.*)",
    },
    "gcode.import_error": {
        "fr": "Impossible de lire le fichier :\n{error}",
        "en": "Unable to read the file:\n{error}",
        "de": "Die Datei konnte nicht gelesen werden:\n{error}",
        "es": "No se puede leer el archivo:\n{error}",
    },
    "gcode.reading": {
        "fr": "Lecture du G-Code…",
        "en": "Reading the G-Code…",
        "de": "G-Code wird gelesen…",
        "es": "Leyendo el G-Code…",
    },
    "gcode.imported_from": {
        "fr": "\n; --- Importé depuis : {path} ---",
        "en": "\n; --- Imported from: {path} ---",
        "de": "\n; --- Importiert aus: {path} ---",
        "es": "\n; --- Importado desde: {path} ---",
    },
    "ui.dro_state": {
        "fr": "État : {value}", "en": "State: {value}",
        "de": "Status: {value}", "es": "Estado: {value}",
    },
    "ui.dro_x": {
        "fr": "X : {value} mm", "en": "X: {value} mm",
        "de": "X: {value} mm", "es": "X: {value} mm",
    },
    "ui.dro_y": {
        "fr": "Y : {value} mm", "en": "Y: {value} mm",
        "de": "Y: {value} mm", "es": "Y: {value} mm",
    },
    "ui.dro_z": {
        "fr": "Z : {value} mm", "en": "Z: {value} mm",
        "de": "Z: {value} mm", "es": "Z: {value} mm",
    },
    "ui.jog_speed_range": {
        "fr": "Vitesse du jog : {min} à {max} mm/min (maximum : vitesse max du graveur)",
        "en": "Jog speed: {min} to {max} mm/min (maximum: engraver max speed)",
        "de": "Jog-Geschwindigkeit: {min} bis {max} mm/min (Maximum: Höchstgeschwindigkeit des Lasergravierers)",
        "es": "Velocidad del jog: {min} a {max} mm/min (máximo: velocidad máx. del grabador)",
    },
    "ui.job_actions_box": {
        "fr": "Jobs",
        "en": "Jobs",
        "de": "Aufträge",
        "es": "Trabajos",
    },
    "ui.jog_box": {
        "fr": "Commandes et mouvements manuels",
        "en": "Commands and Manual Moves",
        "de": "Befehle und manuelle Bewegungen",
        "es": "Comandos y movimientos manuales",
    },
    "ui.homing_cmd": {
        "fr": "Homing ($H)",
        "en": "Homing ($H)",
        "de": "Referenzfahrt ($H)",
        "es": "Homing ($H)",
    },
    "ui.manual_grbl_placeholder": {
        "fr": "Tapez une commande GRBL ($$, $I, $H, $X, G0 X10 Y10)… (↑/↓ pour l'historique)",
        "en": "Type a GRBL command ($$, $I, $H, $X, G0 X10 Y10)... (↑/↓ for history)",
        "de": "Geben Sie einen GRBL-Befehl ein ($$, $I, $H, $X, G0 X10 Y10)... (↑/↓ für Verlauf)",
        "es": "Escriba un comando GRBL ($$, $I, $H, $X, G0 X10 Y10)... (↑/↓ para historial)",
    },
    "ui.manual_send": {
        "fr": "Envoyer",
        "en": "Send",
        "de": "Senden",
        "es": "Enviar",
    },
    "ui.job_stats_box": {
        "fr": "Statistiques du job",
        "en": "Job statistics",
        "de": "Job-Statistiken",
        "es": "Estadísticas del trabajo",
    },
    "ui.job_lines": {
        "fr": "Lignes : 0",
        "en": "Lines: 0",
        "de": "Zeilen: 0",
        "es": "Líneas: 0",
    },
    "ui.job_avg_power": {
        "fr": "Puissance moyenne : 0 %",
        "en": "Average power: 0 %",
        "de": "Durchschnittliche Leistung: 0 %",
        "es": "Potencia media: 0 %",
    },
    "ui.job_estimated_time": {
        "fr": "Temps estimé : 00:00",
        "en": "Estimated time: 00:00",
        "de": "Geschätzte Zeit: 00:00",
        "es": "Tiempo estimado: 00:00",
    },
    "ui.queue_add_current": {
        "fr": "+ Ajouter le G-Code actuel",
        "en": "+ Add current G-Code",
        "de": "+ Aktuellen G-Code hinzufügen",
        "es": "+ Añadir G-Code actual",
    },
    "ui.queue_remove_selected": {
        "fr": "Retirer la sélection",
        "en": "Remove selection",
        "de": "Auswahl entfernen",
        "es": "Quitar selección",
    },
    "ui.queue_clear": {
        "fr": "Vider la file",
        "en": "Clear queue",
        "de": "Warteschlange leeren",
        "es": "Vaciar cola",
    },
    "ui.queue_run": {
        "fr": "▶ Lancer la file (l'un après l'autre)",
        "en": "▶ Run queue (one after another)",
        "de": "▶ Warteschlange starten (nacheinander)",
        "es": "▶ Ejecutar cola (una tras otra)",
    },
    "ui.queue_empty": {
        "fr": "File vide.",
        "en": "Queue empty.",
        "de": "Warteschlange leer.",
        "es": "Cola vacía.",
    },
    # Origin labels: also read back in old projects and profiles (normalize_origin); do not change them.
    "ui.origin_bottom_left": {
        "fr": "Bas-Gauche (0,0)",
        "en": "Bottom-Left (0,0)",
        "de": "Unten links (0,0)",
        "es": "Abajo-izquierda (0,0)",
    },
    "ui.origin_center": {
        "fr": "Centre",
        "en": "Center",
        "de": "Mitte",
        "es": "Centro",
    },
    "ui.grbl_homing": {
        "fr": "Inclure $H (prise d'origine au départ)",
        "en": "Include $H (homing at start)",
        "de": "$H einbeziehen (Referenzfahrt am Start)",
        "es": "Incluir $H (homing automático al inicio)",
    },
    "ui.rotary_enabled": {
        "fr": "Axe rotatif (objet cylindrique)",
        "en": "Rotary axis (cylindrical object)",
        "de": "Rotationsachse (zylindrisches Objekt)",
        "es": "Eje rotativo (objeto cilíndrico)",
    },
    "ui.rotary_tip": {
        "fr": "Le motif est dessiné à plat (X le long de l'objet, Y autour). À l'envoi, à l'enregistrement du G-Code et au cadrage, les déplacements en Y deviennent ceux de l'axe rotatif, et la vitesse est corrigée pour que la surface avance à la vitesse demandée. Le motif ne doit pas dépasser un tour. Cette case est décochée à chaque démarrage : un job à plat n'est jamais lancé avec le rotatif par erreur.",
        "en": "The design is drawn flat (X along the object, Y around it). When sending, saving the G-code and framing, Y moves become rotary-axis moves, and the feed rate is corrected so the surface moves at the requested speed. The design must not exceed one turn. This box is unchecked at every start-up: a flat job is never launched with the rotary by mistake.",
        "de": "Das Motiv wird flach gezeichnet (X entlang des Objekts, Y um es herum). Beim Senden, Speichern des G-Codes und Umrahmen werden Y-Bewegungen zu Bewegungen der Rotationsachse, und der Vorschub wird so korrigiert, dass die Oberfläche mit der gewünschten Geschwindigkeit läuft. Das Motiv darf eine Umdrehung nicht überschreiten. Dieses Kästchen ist bei jedem Start deaktiviert: Ein flacher Job wird nie versehentlich mit dem Rotationsgerät gestartet.",
        "es": "El diseño se dibuja plano (X a lo largo del objeto, Y alrededor). Al enviar, guardar el G-code y enmarcar, los movimientos de Y pasan a ser los del eje rotativo, y la velocidad se corrige para que la superficie avance a la velocidad pedida. El diseño no debe superar una vuelta. Esta casilla se desmarca en cada inicio: un trabajo plano nunca se lanza con el rotativo por error.",
    },
    "ui.rotary_axis_label": {
        "fr": "Axe du rotatif",
        "en": "Rotary axis",
        "de": "Achse des Rotationsgeräts",
        "es": "Eje del rotativo",
    },
    "ui.rotary_axis_y": {
        "fr": "Y (branché à la place de Y)",
        "en": "Y (wired in place of Y)",
        "de": "Y (anstelle von Y angeschlossen)",
        "es": "Y (conectado en lugar de Y)",
    },
    "ui.rotary_axis_a": {
        "fr": "A (axe dédié, en degrés)",
        "en": "A (dedicated axis, in degrees)",
        "de": "A (eigene Achse, in Grad)",
        "es": "A (eje propio, en grados)",
    },
    "ui.rotary_drive_label": {
        "fr": "Entraînement",
        "en": "Drive",
        "de": "Antrieb",
        "es": "Accionamiento",
    },
    "ui.rotary_drive_chuck": {
        "fr": "Mandrin (l'objet tourne avec le mandrin)",
        "en": "Chuck (the object turns with the chuck)",
        "de": "Spannfutter (das Objekt dreht mit dem Futter)",
        "es": "Mandril (el objeto gira con el mandril)",
    },
    "ui.rotary_drive_roller": {
        "fr": "Rouleaux (l'objet repose sur les rouleaux)",
        "en": "Rollers (the object rests on the rollers)",
        "de": "Rollen (das Objekt liegt auf den Rollen)",
        "es": "Rodillos (el objeto descansa sobre los rodillos)",
    },
    "ui.rotary_object_label": {
        "fr": "Diamètre de l'objet",
        "en": "Object diameter",
        "de": "Durchmesser des Objekts",
        "es": "Diámetro del objeto",
    },
    "ui.rotary_roller_label": {
        "fr": "Diamètre des rouleaux",
        "en": "Roller diameter",
        "de": "Rollendurchmesser",
        "es": "Diámetro de los rodillos",
    },
    "ui.rotary_turn_label": {
        "fr": "Course de Y pour un tour",
        "en": "Y travel per turn",
        "de": "Y-Weg pro Umdrehung",
        "es": "Recorrido de Y por vuelta",
    },
    "ui.rotary_turn_tip": {
        "fr": "Course de l'axe Y (mm) qui fait faire un tour complet au rotatif, d'après le réglage du firmware ($101). Seulement pour un rotatif branché sur Y : un axe A se commande en degrés.",
        "en": "Y-axis travel (mm) that makes the rotary do one full turn, from the firmware setting ($101). Only for a rotary wired on Y: an A axis is commanded in degrees.",
        "de": "Y-Weg (mm), der das Rotationsgerät eine volle Umdrehung machen lässt, laut Firmware-Einstellung ($101). Nur für ein an Y angeschlossenes Gerät: Eine A-Achse wird in Grad angesteuert.",
        "es": "Recorrido del eje Y (mm) que hace dar una vuelta completa al rotativo, según el ajuste del firmware ($101). Solo para un rotativo conectado a Y: un eje A se ordena en grados.",
    },
    "ui.overscan_enabled": {
        "fr": "Activer le surbalayage (overscan)",
        "en": "Enable Overscan",
        "de": "Overscan aktivieren",
        "es": "Activar sobrebarrido",
    },
    "ui.overscan_mode_fixed": {
        "fr": "Distance fixe (mm)",
        "en": "Fixed distance (mm)",
        "de": "Feste Distanz (mm)",
        "es": "Distancia fija (mm)",
    },
    "ui.overscan_mode_pct": {
        "fr": "Pourcentage de la vitesse (%)",
        "en": "Percentage of speed (%)",
        "de": "Prozent der Geschwindigkeit (%)",
        "es": "Porcentaje de la velocidad (%)",
    },
    "ui.overscan_pct_tip": {
        "fr": "Distance (mm) = vitesse (mm/min) ÷ 60 × pourcentage. À 2,5 % : 3000 mm/min donnent "
              "1,25 mm de chaque côté, 6000 mm/min donnent 2,5 mm.",
        "en": "Distance (mm) = speed (mm/min) ÷ 60 × percentage. At 2.5 %: 3000 mm/min give 1.25 mm "
              "on each side, 6000 mm/min give 2.5 mm.",
        "de": "Distanz (mm) = Geschwindigkeit (mm/min) ÷ 60 × Prozentsatz. Bei 2,5 %: 3000 mm/min "
              "ergeben auf jeder Seite 1,25 mm, 6000 mm/min ergeben 2,5 mm.",
        "es": "Distancia (mm) = velocidad (mm/min) ÷ 60 × porcentaje. Al 2,5 %: 3000 mm/min dan "
              "1,25 mm a cada lado, 6000 mm/min dan 2,5 mm.",
    },
    "ui.gcode_laser_cmd": {
        "fr": "Commande laser :",
        "en": "Laser command:",
        "de": "Laserbefehl:",
        "es": "Comando láser:",
    },
    "ui.frame_power_label": {
        "fr": "Puissance du cadrage :", "en": "Framing power:", "de": "Leistung beim Umriss:",
        "es": "Potencia del encuadre:",
    },
    "ui.frame_power_tip": {
        "fr": "Puissance du laser pendant le cadrage, en % du S-Max : assez pour voir le point sans marquer la matière. Si le point ne s'allume pas à 0,5 %, essayez 1 ou 2 %. 0 : cadrage laser éteint.",
        "en": "Laser power while framing, in % of S-Max: enough to see the dot without marking the material. If the dot does not light up at 0.5%, try 1 or 2%. 0: framing with the laser off.",
        "de": "Laserleistung beim Abfahren des Umrisses, in % von S-Max: genug, um den Punkt zu sehen, ohne das Material zu markieren. Leuchtet der Punkt bei 0,5 % nicht, 1 oder 2 % versuchen. 0: Umriss mit ausgeschaltetem Laser.",
        "es": "Potencia del láser durante el encuadre, en % de S-Max: suficiente para ver el punto sin marcar el material. Si el punto no se enciende al 0,5 %, pruebe con 1 o 2 %. 0: encuadre con el láser apagado.",
    },
    "ui.focus_power_label": {
        "fr": "Puissance de la mise au point :",
        "en": "Focusing power:",
        "de": "Leistung beim Fokussieren:",
        "es": "Potencia del enfoque:",
    },
    "ui.focus_power_tip": {
        "fr": "Puissance du laser immobile pendant la mise au point (menu Outils), en % de la puissance maximale : 3 % par défaut, 5 % au plus.",
        "en": "Power of the still laser while focusing (Tools menu), in % of the maximum power: 3% by default, 5% at most.",
        "de": "Leistung des ruhenden Lasers beim Fokussieren (Menü Werkzeuge), in % der maximalen Leistung: standardmäßig 3 %, höchstens 5 %.",
        "es": "Potencia del láser inmóvil durante el enfoque (menú Herramientas), en % de la potencia máxima: 3 % por defecto, 5 % como máximo.",
    },
    "ui.focus_power_warning": {
        "fr": "⚠ Même à quelques %, un laser peut blesser les yeux de façon irréversible, directement ou par reflet, et un point immobile peut brûler ou enflammer la matière. Portez des lunettes adaptées à votre laser et gardez la puissance la plus basse qui suffit.",
        "en": "⚠ Even at a few %, a laser can permanently injure the eyes, directly or by reflection, and a still dot can burn or ignite the material. Wear goggles suited to your laser and keep the lowest power that is enough.",
        "de": "⚠ Schon bei wenigen % kann ein Laser die Augen dauerhaft schädigen, direkt oder durch Reflexion, und ein ruhender Punkt kann das Material verbrennen oder entzünden. Tragen Sie eine für Ihren Laser geeignete Schutzbrille und wählen Sie die niedrigste ausreichende Leistung.",
        "es": "⚠ Incluso a unos pocos %, un láser puede dañar los ojos de forma irreversible, directamente o por reflejo, y un punto inmóvil puede quemar o inflamar el material. Lleve gafas adecuadas a su láser y use la potencia más baja que sea suficiente.",
    },
    "ui.gcode_smax": {
        "fr": "Valeur S maximale ($30) :",
        "en": "Maximum S value ($30):",
        "de": "Maximaler S-Wert ($30):",
        "es": "Valor S máximo ($30):",
    },
    "ui.overscan_mode_label": {
        "fr": "Mode de surbalayage :",
        "en": "Overscan mode:",
        "de": "Overscan-Modus:",
        "es": "Modo de sobrebarrido:",
    },
    "ui.overscan_value_label": {
        "fr": "Valeur du surbalayage :",
        "en": "Overscan value:",
        "de": "Overscan-Wert:",
        "es": "Valor de sobrebarrido:",
    },
    "ui.gcode_start": {
        "fr": "G-Code de début :",
        "en": "Start G-Code:",
        "de": "Start-G-Code:",
        "es": "G-Code de inicio:",
    },
    "ui.gcode_end": {
        "fr": "G-Code de fin :",
        "en": "End G-Code:",
        "de": "End-G-Code:",
        "es": "G-Code final:",
    },
    "ui.grbl_settings_box": {
        "fr": "Réglages GRBL complets ($$)", "en": "Full GRBL settings ($$)",
        "de": "Vollständige GRBL-Einstellungen ($$)", "es": "Ajustes completos de GRBL ($$)",
    },
    "ui.grbl_settings_placeholder": {
        "fr": "Cliquez sur « Lire depuis la machine » pour récupérer tous les réglages $0 à $132…",
        "en": "Click \"Read from machine\" to retrieve all $0 to $132 settings...",
        "de": "Klicken Sie auf „Von Maschine lesen“, um alle Einstellungen $0 bis $132 abzurufen...",
        "es": "Haga clic en «Leer desde la máquina» para obtener todos los ajustes $0 a $132...",
    },
    "ui.grbl_read": {
        "fr": "📥 Lire depuis la machine", "en": "📥 Read from machine",
        "de": "📥 Von Maschine lesen", "es": "📥 Leer desde la máquina",
    },
    "ui.grbl_send": {
        "fr": "⬆️ Envoyer à la machine", "en": "⬆️ Send to machine",
        "de": "⬆️ An Maschine senden", "es": "⬆️ Enviar a la máquina",
    },
    "ui.grbl_export": {
        "fr": "💾 Exporter…", "en": "💾 Export...",
        "de": "💾 Exportieren...", "es": "💾 Exportar...",
    },
    "ui.grbl_import": {
        "fr": "📂 Importer…", "en": "📂 Import...",
        "de": "📂 Importieren...", "es": "📂 Importar...",
    },
    "ui.grbl_link_profile": {
        "fr": "🔗 Lier au profil machine actif", "en": "🔗 Link to active machine profile",
        "de": "🔗 Mit aktivem Maschinenprofil verknüpfen", "es": "🔗 Vincular al perfil de máquina activo",
    },
    "ui.grbl_read_empty": {
        "fr": "Aucun réglage $ reçu de la machine.", "en": "No $ setting received from the machine.",
        "de": "Keine $-Einstellung von der Maschine erhalten.", "es": "No se recibió ningún ajuste $ de la máquina.",
    },
    "ui.grbl_read_success": {
        "fr": ">>> {count} réglage(s) GRBL lus depuis la machine.",
        "en": ">>> {count} GRBL setting(s) read from the machine.",
        "de": ">>> {count} GRBL-Einstellung(en) von der Maschine gelesen.",
        "es": ">>> {count} ajuste(s) GRBL leídos desde la máquina.",
    },
    "ui.grbl_send_empty": {
        "fr": "Aucun réglage $ à envoyer (champ vide ou format incorrect).",
        "en": "No $ setting to send (empty field or wrong format).",
        "de": "Keine $-Einstellung zu senden (Feld leer oder falsches Format).",
        "es": "No hay ningún ajuste $ que enviar (campo vacío o formato incorrecto).",
    },
    "ui.grbl_send_confirm_title": {
        "fr": "Envoyer les réglages GRBL ?", "en": "Send GRBL settings?",
        "de": "GRBL-Einstellungen senden?", "es": "¿Enviar los ajustes GRBL?",
    },
    "ui.grbl_send_confirm_body": {
        "fr": "{count} réglage(s) vont être envoyés à la machine et écrits dans sa mémoire EEPROM.\n\nCette action modifie durablement la configuration de la machine. Continuer ?",
        "en": "{count} setting(s) will be sent to the machine and written to its EEPROM memory.\n\nThis permanently changes the machine's configuration. Continue?",
        "de": "{count} Einstellung(en) werden an die Maschine gesendet und in ihren EEPROM-Speicher geschrieben.\n\nDies ändert die Maschinenkonfiguration dauerhaft. Fortfahren?",
        "es": "Se enviarán {count} ajuste(s) a la máquina y se escribirán en su memoria EEPROM.\n\nEsto modifica permanentemente la configuración de la máquina. ¿Continuar?",
    },
    "ui.grbl_send_errors": {
        "fr": ">>> Erreurs lors de l'envoi des réglages GRBL :\n{errors}",
        "en": ">>> Errors while sending GRBL settings:\n{errors}",
        "de": ">>> Fehler beim Senden der GRBL-Einstellungen:\n{errors}",
        "es": ">>> Errores al enviar los ajustes GRBL:\n{errors}",
    },
    "ui.grbl_send_partial": {
        "fr": "{count}/{total} réglage(s) envoyés avec succès, le reste a échoué (voir la console).",
        "en": "{count}/{total} setting(s) sent successfully, the rest failed (see console).",
        "de": "{count}/{total} Einstellung(en) erfolgreich gesendet, der Rest ist fehlgeschlagen (siehe Konsole).",
        "es": "{count}/{total} ajuste(s) enviados con éxito, el resto falló (ver consola).",
    },
    "ui.grbl_send_success": {
        "fr": ">>> {count} réglage(s) GRBL envoyés avec succès.",
        "en": ">>> {count} GRBL setting(s) sent successfully.",
        "de": ">>> {count} GRBL-Einstellung(en) erfolgreich gesendet.",
        "es": ">>> {count} ajuste(s) GRBL enviados con éxito.",
    },
    "ui.grbl_send_all_success": {
        "fr": "Les {count} réglage(s) ont été envoyés avec succès à la machine.",
        "en": "All {count} setting(s) were sent successfully to the machine.",
        "de": "Alle {count} Einstellung(en) wurden erfolgreich an die Maschine gesendet.",
        "es": "Los {count} ajuste(s) se enviaron con éxito a la máquina.",
    },
    "ui.plot_title": {
        "fr": "Aperçu 2D du trajet du laser",
        "en": "2D preview of the laser path",
        "de": "2D-Vorschau des Laserwegs",
        "es": "Vista previa 2D del recorrido del láser",
    },
    "ui.plot_x": {
        "fr": "Axe X (mm)",
        "en": "X Axis (mm)",
        "de": "X-Achse (mm)",
        "es": "Eje X (mm)",
    },
    "ui.plot_y": {
        "fr": "Axe Y (mm)",
        "en": "Y Axis (mm)",
        "de": "Y-Achse (mm)",
        "es": "Eje Y (mm)",
    },
    "ui.plot_empty_state": {
        "fr": "L'aperçu s'affiche ici dès que le G-Code est calculé.",
        "en": "The preview appears here as soon as the G-Code is computed.",
        "de": "Die Vorschau erscheint hier, sobald der G-Code berechnet ist.",
        "es": "La vista previa aparece aquí en cuanto se calcula el G-Code.",
    },
    "ui.jog_step_label": {
        "fr": "Pas (mm) :",
        "en": "Step (mm):",
        "de": "Schritt (mm):",
        "es": "Paso (mm):",
    },
    "ui.jog_speed_label": {
        "fr": "Vitesse :",
        "en": "Speed:",
        "de": "Geschwindigkeit:",
        "es": "Velocidad:",
    },
    "gen.start_failed": {
        "fr": "Impossible de démarrer la génération :\n\n{error}",
        "en": "Unable to start the generation:\n\n{error}",
        "de": "Die Generierung konnte nicht gestartet werden:\n\n{error}",
        "es": "No se pudo iniciar la generación:\n\n{error}",
    },
    "gen.too_big_title": {
        "fr": "Dimensions trop grandes",
        "en": "Dimensions too large",
        "de": "Abmessungen zu groß",
        "es": "Dimensiones demasiado grandes",
    },
    "gen.paths_title": {
        "fr": "Tracés à vérifier",
        "en": "Paths to check",
        "de": "Pfade prüfen",
        "es": "Trazados por revisar",
    },
    "gen.paths_body": {
        "fr": "Le dessin contient :\n    {lines}\n\nUn tracé en double est coupé ou gravé deux fois ; un tracé presque fermé laisse un trou (la découpe ne se referme pas, le remplissage l'ignore).",
        "en": "The drawing contains:\n    {lines}\n\nA duplicated path is cut or engraved twice; a nearly closed path leaves a gap (the cut does not close, the fill ignores it).",
        "de": "Die Zeichnung enthält:\n    {lines}\n\nEin doppelter Pfad wird zweimal geschnitten oder graviert; ein fast geschlossener Pfad lässt eine Lücke (der Schnitt schließt sich nicht, die Füllung ignoriert ihn).",
        "es": "El dibujo contiene:\n    {lines}\n\nUn trazado duplicado se corta o se graba dos veces; un trazado casi cerrado deja un hueco (el corte no se cierra, el relleno lo ignora).",
    },
    "gen.paths_line_duplicates": {
        "fr": "calque « {name} » : {count} tracé(s) en double",
        "en": "layer \"{name}\": {count} duplicated path(s)",
        "de": "Ebene „{name}“: {count} doppelte(r) Pfad(e)",
        "es": "capa «{name}»: {count} trazado(s) duplicado(s)",
    },
    "gen.paths_line_open": {
        "fr": "calque « {name} » : {count} tracé(s) presque fermé(s) (bouts à moins de {gap} mm)",
        "en": "layer \"{name}\": {count} nearly closed path(s) (ends less than {gap} mm apart)",
        "de": "Ebene „{name}“: {count} fast geschlossene(r) Pfad(e) (Enden weniger als {gap} mm auseinander)",
        "es": "capa «{name}»: {count} trazado(s) casi cerrado(s) (extremos a menos de {gap} mm)",
    },
    "gen.paths_remove": {
        "fr": "Retirer les doublons et générer",
        "en": "Remove duplicates and generate",
        "de": "Duplikate entfernen und erzeugen",
        "es": "Quitar duplicados y generar",
    },
    "gen.paths_keep": {
        "fr": "Générer tel quel",
        "en": "Generate as is",
        "de": "Unverändert erzeugen",
        "es": "Generar tal cual",
    },
    "gen.auto_paths": {
        "fr": "Tracés à vérifier :\n{lines}\nPour choisir quoi en faire, cliquez sur le bouton de calcul.",
        "en": "Paths to check:\n{lines}\nTo choose what to do with them, click the calculate button.",
        "de": "Zu prüfende Pfade:\n{lines}\nKlicken Sie auf die Berechnen-Schaltfläche, um zu wählen, was damit geschehen soll.",
        "es": "Trazados por revisar:\n{lines}\nPara elegir qué hacer con ellos, pulse el botón de cálculo.",
    },
    "gen.auto_speed": {
        "fr": "Vitesse au-delà de la limite du graveur ({limit:.0f} mm/min) :\n{details}\nRéduisez-la, ou cliquez sur le bouton de calcul pour la garder.",
        "en": "Speed above the engraver's limit ({limit:.0f} mm/min):\n{details}\nReduce it, or click the calculate button to keep it.",
        "de": "Geschwindigkeit über der Grenze des Lasergravierers ({limit:.0f} mm/min):\n{details}\nVerringern Sie sie oder klicken Sie auf die Berechnen-Schaltfläche, um sie beizubehalten.",
        "es": "Velocidad por encima del límite del grabador ({limit:.0f} mm/min):\n{details}\nRedúzcala, o pulse el botón de cálculo para mantenerla.",
    },
    "rotary.too_tall_title": {
        "fr": "Motif trop haut pour l'objet",
        "en": "Design too tall for the object",
        "de": "Motiv zu hoch für das Objekt",
        "es": "Diseño demasiado alto para el objeto",
    },
    "rotary.too_tall_body": {
        "fr": "Avec l'axe rotatif, la hauteur du motif ({job_h:.1f} mm) ne doit pas dépasser le tour de l'objet ({circumference:.1f} mm) : il se recouvrirait. Réduisez le motif ou corrigez le diamètre de l'objet (Configuration GRBL). Largeur du motif : {job_w:.1f} mm (plateau : {bed_w:.1f} mm).",
        "en": "With the rotary axis, the design height ({job_h:.1f} mm) must not exceed the object's circumference ({circumference:.1f} mm): it would overlap itself. Reduce the design or correct the object diameter (GRBL configuration). Design width: {job_w:.1f} mm (bed: {bed_w:.1f} mm).",
        "de": "Mit der Rotationsachse darf die Motivhöhe ({job_h:.1f} mm) den Umfang des Objekts ({circumference:.1f} mm) nicht überschreiten: Es würde sich überlappen. Verkleinern Sie das Motiv oder korrigieren Sie den Objektdurchmesser (GRBL-Konfiguration). Motivbreite: {job_w:.1f} mm (Arbeitsfläche: {bed_w:.1f} mm).",
        "es": "Con el eje rotativo, la altura del diseño ({job_h:.1f} mm) no debe superar la circunferencia del objeto ({circumference:.1f} mm): se solaparía. Reduzca el diseño o corrija el diámetro del objeto (configuración GRBL). Anchura del diseño: {job_w:.1f} mm (superficie: {bed_w:.1f} mm).",
    },
    "rotary.error_title": {
        "fr": "Axe rotatif",
        "en": "Rotary axis",
        "de": "Rotationsachse",
        "es": "Eje rotativo",
    },
    "rotary.error_body": {
        "fr": "Ce G-Code ne peut pas être converti pour l'axe rotatif ({reason}). Les arcs G2/G3 et les pouces ne sont pas pris en charge : décochez l'axe rotatif ou régénérez le G-Code.",
        "en": "This G-code cannot be converted for the rotary axis ({reason}). G2/G3 arcs and inches are not supported: uncheck the rotary axis or regenerate the G-code.",
        "de": "Dieser G-Code kann nicht für die Rotationsachse umgewandelt werden ({reason}). G2/G3-Bögen und Zoll werden nicht unterstützt: Deaktivieren Sie die Rotationsachse oder erzeugen Sie den G-Code neu.",
        "es": "Este G-code no se puede convertir para el eje rotativo ({reason}). Los arcos G2/G3 y las pulgadas no son compatibles: desmarque el eje rotativo o regenere el G-code.",
    },
    "gen.too_big_body": {
        "fr": "La zone de gravure configurée ({job_w:.1f} x {job_h:.1f} mm) dépasse la surface de travail de la machine ({bed_w:.1f} x {bed_h:.1f} mm, définie dans l'menu '{tab_machine}').\n\nCe n'est pas possible avec ces réglages : réduisez les dimensions du job (onglet '{tab_dims}') ou agrandissez la zone machine avant de continuer.",
        "en": "The configured engraving area ({job_w:.1f} x {job_h:.1f} mm) exceeds the machine's work area ({bed_w:.1f} x {bed_h:.1f} mm, set in the '{tab_machine}' menu).\n\nThis is not possible with these settings: reduce the job dimensions ('{tab_dims}' tab) or enlarge the machine area before continuing.",
        "de": "Der eingestellte Gravurbereich ({job_w:.1f} x {job_h:.1f} mm) überschreitet die Arbeitsfläche der Maschine ({bed_w:.1f} x {bed_h:.1f} mm, festgelegt im Menü '{tab_machine}').\n\nMit diesen Einstellungen ist das nicht möglich: Verkleinern Sie die Job-Abmessungen (Tab '{tab_dims}') oder vergrößern Sie den Maschinenbereich, bevor Sie fortfahren.",
        "es": "El área de grabado configurada ({job_w:.1f} x {job_h:.1f} mm) supera la superficie de trabajo de la máquina ({bed_w:.1f} x {bed_h:.1f} mm, definida en la menú '{tab_machine}').\n\nNo es posible con estos ajustes: reduzca las dimensiones del trabajo (pestaña '{tab_dims}') o amplíe el área de la máquina antes de continuar.",
    },
    "gen.speed_limit_title": {
        "fr": "Vitesse au-delà des limites machine",
        "en": "Speed exceeds machine limits",
        "de": "Geschwindigkeit über den Maschinengrenzen",
        "es": "Velocidad por encima de los límites de la máquina",
    },
    "gen.speed_limit_body": {
        "fr": "La machine active a une vitesse max de {limit:.0f} mm/min (menu '{tab_machine}'), mais ces réglages la dépassent :\n\n{details}\n\nContinuer quand même ?",
        "en": "The active machine has a maximum speed of {limit:.0f} mm/min ('{tab_machine}' menu), but these settings exceed it:\n\n{details}\n\nContinue anyway?",
        "de": "Die aktive Maschine hat eine Höchstgeschwindigkeit von {limit:.0f} mm/min (Menü '{tab_machine}'), aber diese Einstellungen überschreiten sie:\n\n{details}\n\nTrotzdem fortfahren?",
        "es": "La máquina activa tiene una velocidad máxima de {limit:.0f} mm/min (menú '{tab_machine}'), pero estos ajustes la superan:\n\n{details}\n\n¿Continuar de todos modos?",
    },
    "gen.speed_row_engrave": {
        "fr": "Vitesse de gravure",
        "en": "Engraving speed",
        "de": "Gravurgeschwindigkeit",
        "es": "Velocidad de grabado",
    },
    "gen.speed_row_layer": {
        "fr": "Calque « {name} »",
        "en": "Layer “{name}”",
        "de": "Ebene „{name}“",
        "es": "Capa «{name}»",
    },
    "gen.confirm_title": {
        "fr": "Confirmer la génération",
        "en": "Confirm generation",
        "de": "Generierung bestätigen",
        "es": "Confirmar la generación",
    },
    "gen.overscan_title": {
        "fr": "Position invalide (surbalayage)",
        "en": "Invalid position (overscan)",
        "de": "Ungültige Position (Overscan)",
        "es": "Posición no válida (sobrebarrido)",
    },
    "gen.overscan_body": {
        "fr": "Avec le surbalayage actuel ({overscan:.2f} mm) et le décalage X configuré ({offset:.2f} mm), le point de départ calculé serait à X={start:.2f} mm — une position NÉGATIVE, impossible pour la machine.\n\nAugmentez le décalage X (onglet '{tab_dims}') ou réduisez la distance de surbalayage (menu '{tab_grbl}') avant de générer.",
        "en": "With the current overscan ({overscan:.2f} mm) and the configured X offset ({offset:.2f} mm), the calculated start point would be at X={start:.2f} mm — a NEGATIVE position, impossible for the machine.\n\nIncrease the X offset ('{tab_dims}' tab) or reduce the overscan distance ('{tab_grbl}' menu) before generating.",
        "de": "Mit dem aktuellen Overscan ({overscan:.2f} mm) und dem eingestellten X-Versatz ({offset:.2f} mm) läge der berechnete Startpunkt bei X={start:.2f} mm — eine NEGATIVE Position, für die Maschine unmöglich.\n\nErhöhen Sie den X-Versatz (Tab '{tab_dims}') oder verringern Sie den Overscan-Abstand (Menü '{tab_grbl}'), bevor Sie generieren.",
        "es": "Con el sobrebarrido actual ({overscan:.2f} mm) y el desplazamiento X configurado ({offset:.2f} mm), el punto de inicio calculado estaría en X={start:.2f} mm — una posición NEGATIVA, imposible para la máquina.\n\nAumente el desplazamiento X (pestaña '{tab_dims}') o reduzca la distancia de sobrebarrido (menú '{tab_grbl}') antes de generar.",
    },
    "gen.overscan_vec_title": {
        "fr": "Position invalide (surbalayage — calque vectoriel)",
        "en": "Invalid position (overscan — vector layer)",
        "de": "Ungültige Position (Overscan — Vektorebene)",
        "es": "Posición no válida (sobrebarrido — capa vectorial)",
    },
    "gen.overscan_vec_body": {
        "fr": "Le calque « {name} » (Gravure Remplie) commence trop près du bord gauche pour le surbalayage "
              "({overscan:.2f} mm) : le départ serait à X={start:.2f} mm, une position négative impossible pour la "
              "machine. Déplacez l'objet vers la droite dans Préparer, ou réduisez le surbalayage ({tab_grbl}).",
        "en": "Layer “{name}” (Fill Engraving) starts too close to the left edge for the overscan "
              "({overscan:.2f} mm): the start would be at X={start:.2f} mm, a negative position the machine cannot "
              "reach. Move the object to the right in Prepare, or reduce the overscan ({tab_grbl}).",
        "de": "Die Ebene „{name}“ (Gefüllte Gravur) beginnt zu nah am linken Rand für den Overscan "
              "({overscan:.2f} mm): Der Start läge bei X={start:.2f} mm, einer negativen Position, die die Maschine "
              "nicht erreichen kann. Verschieben Sie das Objekt in Vorbereiten nach rechts oder verringern Sie den "
              "Overscan ({tab_grbl}).",
        "es": "La capa «{name}» (Grabado relleno) empieza demasiado cerca del borde izquierdo para el sobrebarrido "
              "({overscan:.2f} mm): el inicio estaría en X={start:.2f} mm, una posición negativa imposible para la "
              "máquina. Mueva el objeto hacia la derecha en Preparar, o reduzca el sobrebarrido ({tab_grbl}).",
    },
    "gen.failed_title": {
        "fr": "Erreur de génération",
        "en": "Generation error",
        "de": "Generierungsfehler",
        "es": "Error de generación",
    },
    "gen.failed_body": {
        "fr": "La génération du G-Code a échoué :\n\n{error}",
        "en": "G-code generation failed:\n\n{error}",
        "de": "Die G-Code-Generierung ist fehlgeschlagen:\n\n{error}",
        "es": "La generación del G-code falló:\n\n{error}",
    },
    "gen.in_progress": {
        "fr": "Génération en cours…",
        "en": "Generating…",
        "de": "Generierung läuft…",
        "es": "Generando…",
    },
    "gen.in_progress_pct": {
        "fr": "Génération en cours… {pct}%",
        "en": "Generating… {pct}%",
        "de": "Generierung läuft… {pct}%",
        "es": "Generando… {pct}%",
    },
    "gen.done": {
        "fr": "Terminé ✓",
        "en": "Done ✓",
        "de": "Fertig ✓",
        "es": "Listo ✓",
    },
    "gen.preview_error_title": {
        "fr": "Aperçu 2D",
        "en": "2D Preview",
        "de": "2D-Vorschau",
        "es": "Vista previa 2D",
    },
    "gen.preview_error_body": {
        "fr": "L'aperçu 2D n'a pas pu être généré pour ce G-Code :\n{error}",
        "en": "The 2D preview could not be generated for this G-code:\n{error}",
        "de": "Die 2D-Vorschau konnte für diesen G-Code nicht erzeugt werden:\n{error}",
        "es": "No se pudo generar la vista previa 2D para este G-code:\n{error}",
    },
    "gen.stat_lines": {
        "fr": "Lignes : {n}",
        "en": "Lines: {n}",
        "de": "Zeilen: {n}",
        "es": "Líneas: {n}",
    },
    "gen.stat_power": {
        "fr": "Puissance moyenne : {value} %",
        "en": "Average power: {value} %",
        "de": "Durchschnittliche Leistung: {value} %",
        "es": "Potencia media: {value} %",
    },
    "status.disconnected": {
        "fr": "Graveur déconnecté",
        "en": "Engraver disconnected",
        "de": "Lasergravierer getrennt",
        "es": "Grabadora desconectada",
    },
    "status.engravings_one": {
        "fr": "1 gravure en cours",
        "en": "1 engraving in progress",
        "de": "1 Gravur läuft",
        "es": "1 grabado en curso",
    },
    "status.engravings_many": {
        "fr": "{count} gravures en cours",
        "en": "{count} engravings in progress",
        "de": "{count} Gravuren laufen",
        "es": "{count} grabados en curso",
    },
    "status.machine_tip": {
        "fr": "État du graveur et position de la tête (mm) ; un clic ouvre le panneau du graveur",
        "en": "Engraver state and head position (mm); click to open the engraver panel",
        "de": "Zustand des Lasergravierers und Kopfposition (mm); Klick öffnet das Gerätefeld",
        "es": "Estado de la grabadora y posición del cabezal (mm); un clic abre el panel de la grabadora",
    },
    "gen.stat_time_corrected": {
        "fr": "Temps estimé : {value} (recalé sur {n} gravures)",
        "en": "Estimated time: {value} (adjusted on {n} jobs)",
        "de": "Geschätzte Zeit: {value} (an {n} Gravuren angepasst)",
        "es": "Tiempo estimado: {value} (ajustado con {n} grabados)",
    },
    "gen.stat_time": {
        "fr": "Temps estimé : {value}",
        "en": "Estimated time: {value}",
        "de": "Geschätzte Zeit: {value}",
        "es": "Tiempo estimado: {value}",
    },
    "gen.stat_power_imported": {
        "fr": "Puissance moyenne : — (fichier importé)",
        "en": "Average power: — (imported file)",
        "de": "Durchschnittliche Leistung: — (importierte Datei)",
        "es": "Potencia media: — (archivo importado)",
    },
    "gen.stat_time_imported": {
        "fr": "Temps estimé : — (fichier importé)",
        "en": "Estimated time: — (imported file)",
        "de": "Geschätzte Zeit: — (importierte Datei)",
        "es": "Tiempo estimado: — (archivo importado)",
    },
    "gen.legend_raster": {
        "fr": "Gravure d'image (trame)",
        "en": "Image engraving (raster)",
        "de": "Bildgravur (Raster)",
        "es": "Grabado de imagen (trama)",
    },
    "gen.legend_unknown": {
        "fr": "G-Code (import ou sans calque identifié)",
        "en": "G-code (imported or no identified layer)",
        "de": "G-Code (importiert oder keine erkannte Ebene)",
        "es": "G-code (importado o sin capa identificada)",
    },
    "gen.legend_svg_cut": {
        "fr": "Découpe SVG (import)",
        "en": "SVG Cut (import)",
        "de": "SVG-Schnitt (Import)",
        "es": "Corte SVG (importación)",
    },
    "gen.legend_test_matrix": {
        "fr": "Matrice de test",
        "en": "Test matrix",
        "de": "Testmatrix",
        "es": "Matriz de prueba",
    },
    "gen.legend_matrix_labels": {
        "fr": "Étiquettes de la matrice",
        "en": "Matrix labels",
        "de": "Matrixbeschriftungen",
        "es": "Etiquetas de la matriz",
    },
    "gen.legend_layer": {
        "fr": "Calque « {name} »",
        "en": "Layer “{name}”",
        "de": "Ebene „{name}“",
        "es": "Capa «{name}»",
    },
    "gen.legend_g0": {
        "fr": "G0 rapide ({n} segments)",
        "en": "G0 rapid ({n} segments)",
        "de": "G0 Eilgang ({n} Segmente)",
        "es": "G0 rápido ({n} segmentos)",
    },
    "gen.legend_burned": {
        "fr": "Déjà gravé (pendant l'envoi)", "en": "Already engraved (while sending)",
        "de": "Bereits graviert (während des Sendens)", "es": "Ya grabado (durante el envío)",
    },
    "gen.legend_overscan": {
        "fr": "Surbalayage ({n} segments)",
        "en": "Overscan ({n} segments)",
        "de": "Overscan ({n} Segmente)",
        "es": "Sobrebarrido ({n} segmentos)",
    },
    "gen.legend_g1_travel": {
        "fr": "Déplacement G1 sans gravure ({n} segments)",
        "en": "G1 travel without engraving ({n} segments)",
        "de": "G1-Verfahrweg ohne Gravur ({n} Segmente)",
        "es": "Desplazamiento G1 sin grabado ({n} segmentos)",
    },
    "gen.legend_layer_raster_note": {
        "fr": "{label} ({n} segments — rendu en image ci-dessous)",
        "en": "{label} ({n} segments — rendered as image below)",
        "de": "{label} ({n} Segmente — unten als Bild dargestellt)",
        "es": "{label} ({n} segmentos — mostrado como imagen abajo)",
    },
    "gen.legend_layer_segments": {
        "fr": "{label} ({n} segments)",
        "en": "{label} ({n} segments)",
        "de": "{label} ({n} Segmente)",
        "es": "{label} ({n} segmentos)",
    },
    "usb.help_title": {
        "fr": "Port introuvable ?", "en": "Port not showing up?",
        "de": "Port nicht gefunden?", "es": "¿No aparece el puerto?",
    },
    "usb.driver_hint": {
        "fr": "Port introuvable ? Installez le driver USB de votre contrôleur (le plus courant : CH340) : <a href='https://www.wch-ic.com/downloads/CH341SER_EXE.html'>CH340</a> · <a href='https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers'>CP210x</a> · <a href='https://ftdichip.com/drivers/vcp-drivers/'>FTDI</a>. Sous Linux, aucun driver à installer, mais votre utilisateur doit être dans le groupe « dialout ».",
        "en": "Port not showing up? Install your controller's USB driver (most common: CH340): <a href='https://www.wch-ic.com/downloads/CH341SER_EXE.html'>CH340</a> · <a href='https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers'>CP210x</a> · <a href='https://ftdichip.com/drivers/vcp-drivers/'>FTDI</a>. On Linux no driver is needed, but your user must be in the \"dialout\" group.",
        "de": "Port nicht gefunden? Installieren Sie den USB-Treiber Ihres Controllers (am häufigsten: CH340): <a href='https://www.wch-ic.com/downloads/CH341SER_EXE.html'>CH340</a> · <a href='https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers'>CP210x</a> · <a href='https://ftdichip.com/drivers/vcp-drivers/'>FTDI</a>. Unter Linux ist kein Treiber nötig, aber Ihr Benutzer muss in der Gruppe „dialout“ sein.",
        "es": "¿No aparece el puerto? Instale el driver USB de su controlador (el más común: CH340): <a href='https://www.wch-ic.com/downloads/CH341SER_EXE.html'>CH340</a> · <a href='https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers'>CP210x</a> · <a href='https://ftdichip.com/drivers/vcp-drivers/'>FTDI</a>. En Linux no hace falta driver, pero su usuario debe estar en el grupo «dialout».",
    },
    # --- Machine catalog ---
    "mach.from_catalog": {
        "fr": "Depuis le catalogue…",
        "en": "From the catalog…",
        "de": "Aus dem Katalog…",
        "es": "Desde el catálogo…",
    },
    "catalog.title": {
        "fr": "Catalogue des machines",
        "en": "Machine catalog",
        "de": "Maschinenkatalog",
        "es": "Catálogo de máquinas",
    },
    "catalog.intro": {
        "fr": "Graveurs GRBL courants, avec ce que leur constructeur publie. « Créer le profil » remplit un nouveau profil machine (surface, taille du point, vitesse maximale) ; rien n'est envoyé au graveur.",
        "en": "Common GRBL engravers, with what their manufacturer publishes. « Create the profile » fills a new machine profile (work area, spot size, maximum speed); nothing is sent to the engraver.",
        "de": "Gängige GRBL-Lasergravierer mit den Angaben ihres Herstellers. „Profil erstellen“ füllt ein neues Maschinenprofil (Arbeitsfläche, Punktgröße, Höchstgeschwindigkeit); nichts wird an das Gerät gesendet.",
        "es": "Grabadoras GRBL habituales, con lo que publica su fabricante. «Crear el perfil» rellena un nuevo perfil de máquina (área, tamaño del punto, velocidad máxima); no se envía nada a la grabadora.",
    },
    "catalog.search": {
        "fr": "Rechercher une marque ou un modèle",
        "en": "Search a brand or a model",
        "de": "Marke oder Modell suchen",
        "es": "Buscar una marca o un modelo",
    },
    "catalog.create": {
        "fr": "Créer le profil",
        "en": "Create the profile",
        "de": "Profil erstellen",
        "es": "Crear el perfil",
    },
    "catalog.none": {
        "fr": "Aucun modèle ne correspond.",
        "en": "No model matches.",
        "de": "Kein passendes Modell.",
        "es": "Ningún modelo coincide.",
    },
    "catalog.unpublished": {
        "fr": "non publié par le constructeur",
        "en": "not published by the manufacturer",
        "de": "vom Hersteller nicht veröffentlicht",
        "es": "no publicado por el fabricante",
    },
    "catalog.area": {
        "fr": "Surface de travail",
        "en": "Work area",
        "de": "Arbeitsfläche",
        "es": "Área de trabajo",
    },
    "catalog.spot": {
        "fr": "Taille du point",
        "en": "Spot size",
        "de": "Punktgröße",
        "es": "Tamaño del punto",
    },
    "catalog.speed": {
        "fr": "Vitesse maximale",
        "en": "Maximum speed",
        "de": "Höchstgeschwindigkeit",
        "es": "Velocidad máxima",
    },
    "catalog.laser": {
        "fr": "Laser",
        "en": "Laser",
        "de": "Laser",
        "es": "Láser",
    },
    "catalog.after": {
        "fr": "Accélération et réglages GRBL : ils ne sont pas publiés. Après connexion, « Lire la config » (Configuration GRBL) les lit sur la machine ; la durée estimée des gravures s'en sert.",
        "en": "Acceleration and GRBL settings are not published. Once connected, « Read config » (GRBL configuration) reads them from the machine; the estimated job duration uses them.",
        "de": "Beschleunigung und GRBL-Einstellungen werden nicht veröffentlicht. Nach dem Verbinden liest „Konfiguration lesen“ (GRBL-Konfiguration) sie von der Maschine; die geschätzte Gravurdauer nutzt sie.",
        "es": "La aceleración y los ajustes GRBL no se publican. Una vez conectada, «Leer la config» (Configuración GRBL) los lee de la máquina; la duración estimada los utiliza.",
    },
    "catalog.sources": {
        "fr": "Sources",
        "en": "Sources",
        "de": "Quellen",
        "es": "Fuentes",
    },
    "catalog.checked": {
        "fr": "Vérifié le {date}",
        "en": "Checked on {date}",
        "de": "Geprüft am {date}",
        "es": "Verificado el {date}",
    },
    # --- Engraving history ---
    "menu.tools.history": {
        "fr": "Historique des gravures…",
        "en": "Engraving history…",
        "de": "Gravurverlauf…",
        "es": "Historial de grabados…",
    },
    "history.title": {
        "fr": "Historique des gravures",
        "en": "Engraving history",
        "de": "Gravurverlauf",
        "es": "Historial de grabados",
    },
    "history.intro": {
        "fr": "Chaque job envoyé au graveur est noté ici : durée réelle et durée estimée, issue, distance gravée. L'historique reste sur cet ordinateur ; l'export CSV s'ouvre dans un tableur.",
        "en": "Every job sent to the engraver is recorded here: real and estimated duration, outcome, engraved distance. The history stays on this computer; the CSV export opens in a spreadsheet.",
        "de": "Jeder an den Lasergravierer gesendete Auftrag wird hier notiert: tatsächliche und geschätzte Dauer, Ergebnis, gravierte Strecke. Der Verlauf bleibt auf diesem Computer; der CSV-Export öffnet sich in einer Tabellenkalkulation.",
        "es": "Cada trabajo enviado a la grabadora se anota aquí: duración real y estimada, resultado, distancia grabada. El historial queda en este ordenador; la exportación CSV se abre en una hoja de cálculo.",
    },
    "history.col_date": {
        "fr": "Date",
        "en": "Date",
        "de": "Datum",
        "es": "Fecha",
    },
    "history.col_result": {
        "fr": "Issue",
        "en": "Outcome",
        "de": "Ergebnis",
        "es": "Resultado",
    },
    "history.col_duration": {
        "fr": "Durée réelle",
        "en": "Real duration",
        "de": "Tatsächliche Dauer",
        "es": "Duración real",
    },
    "history.col_estimate": {
        "fr": "Estimée",
        "en": "Estimated",
        "de": "Geschätzt",
        "es": "Estimada",
    },
    "history.col_gap": {
        "fr": "Écart",
        "en": "Gap",
        "de": "Abweichung",
        "es": "Desviación",
    },
    "history.col_burn": {
        "fr": "Gravé",
        "en": "Engraved",
        "de": "Graviert",
        "es": "Grabado",
    },
    "history.col_lines": {
        "fr": "Lignes",
        "en": "Lines",
        "de": "Zeilen",
        "es": "Líneas",
    },
    "history.col_profile": {
        "fr": "Machine",
        "en": "Machine",
        "de": "Maschine",
        "es": "Máquina",
    },
    "history.result.done": {
        "fr": "Terminée",
        "en": "Finished",
        "de": "Fertig",
        "es": "Terminado",
    },
    "history.result.stopped": {
        "fr": "Arrêtée",
        "en": "Stopped",
        "de": "Abgebrochen",
        "es": "Detenido",
    },
    "history.result.error": {
        "fr": "Erreur GRBL",
        "en": "GRBL error",
        "de": "GRBL-Fehler",
        "es": "Error GRBL",
    },
    "history.result.interrupted": {
        "fr": "Interrompue",
        "en": "Interrupted",
        "de": "Unterbrochen",
        "es": "Interrumpido",
    },
    "history.resumed": {
        "fr": "(reprise ligne {line})",
        "en": "(resumed at line {line})",
        "de": "(fortgesetzt ab Zeile {line})",
        "es": "(reanudado en la línea {line})",
    },
    "history.summary": {
        "fr": "{count} gravure(s), {total} de gravures terminées",
        "en": "{count} job(s), {total} of finished jobs",
        "de": "{count} Auftrag/Aufträge, {total} abgeschlossene Gravuren",
        "es": "{count} grabado(s), {total} de grabados terminados",
    },
    "history.export": {
        "fr": "Exporter (CSV)…",
        "en": "Export (CSV)…",
        "de": "Exportieren (CSV)…",
        "es": "Exportar (CSV)…",
    },
    "history.clear": {
        "fr": "Vider l'historique",
        "en": "Clear history",
        "de": "Verlauf leeren",
        "es": "Vaciar el historial",
    },
    "history.close": {
        "fr": "Fermer",
        "en": "Close",
        "de": "Schließen",
        "es": "Cerrar",
    },
    "history.clear_question": {
        "fr": "Effacer tout l'historique des gravures ? C'est définitif.",
        "en": "Delete the whole engraving history? This cannot be undone.",
        "de": "Den gesamten Gravurverlauf löschen? Das ist endgültig.",
        "es": "¿Borrar todo el historial de grabados? Es definitivo.",
    },
    "history.simulated": {
        "fr": "simulation ×{speed}", "en": "simulation ×{speed}",
        "de": "Simulation ×{speed}", "es": "simulación ×{speed}",
    },
    "history.csv_filter": {
        "fr": "Fichier CSV (*.csv)",
        "en": "CSV file (*.csv)",
        "de": "CSV-Datei (*.csv)",
        "es": "Archivo CSV (*.csv)",
    },
    # Displayed GRBL states (status bar badge, engraver panel); the GRBL name remains the key.
    "grbl_state.Idle": {"fr": "Prêt", "en": "Idle", "de": "Bereit", "es": "Listo"},
    "grbl_state.Run": {"fr": "En marche", "en": "Running", "de": "Läuft", "es": "En marcha"},
    "grbl_state.Hold": {"fr": "En pause", "en": "Paused", "de": "Pausiert", "es": "En pausa"},
    "grbl_state.Alarm": {"fr": "Alarme", "en": "Alarm", "de": "Alarm", "es": "Alarma"},
    "grbl_state.Home": {"fr": "Homing", "en": "Homing", "de": "Referenzfahrt", "es": "Homing"},
    "grbl_state.Jog": {"fr": "Déplacement", "en": "Jogging", "de": "Verfahren", "es": "Desplazamiento"},
    "grbl_state.Door": {"fr": "Porte ouverte", "en": "Door open", "de": "Tür offen", "es": "Puerta abierta"},
    "grbl_state.Check": {"fr": "Mode test", "en": "Check mode", "de": "Prüfmodus", "es": "Modo prueba"},
    "grbl_state.Sleep": {"fr": "Veille", "en": "Sleep", "de": "Ruhezustand", "es": "Reposo"},
    "grbl_state.Unresponsive": {"fr": "Ne répond pas", "en": "Not responding", "de": "Reagiert nicht",
                                 "es": "No responde"},
    "laser.port_lost": {
        "fr": ">>> Le graveur a été déconnecté (câble débranché ?). Reconnectez-le, puis refaites un homing.",
        "en": ">>> The engraver was disconnected (cable unplugged?). Reconnect it, then home again.",
        "de": ">>> Der Lasergravierer wurde getrennt (Kabel abgezogen?). Neu verbinden, dann erneut referenzieren.",
        "es": ">>> El grabador se ha desconectado (¿cable desenchufado?). Vuelva a conectarlo y haga un nuevo homing.",
    },
    "laser.unresponsive_log": {
        "fr": ">>> Le graveur ne répond plus (éteint ?). Commandes bloquées jusqu'à son retour.",
        "en": ">>> The engraver is not responding (switched off?). Commands are blocked until it is back.",
        "de": ">>> Der Lasergravierer reagiert nicht (ausgeschaltet?). Befehle sind gesperrt, bis er wieder da ist.",
        "es": ">>> El grabador no responde (¿apagado?). Comandos bloqueados hasta que vuelva.",
    },
    "laser.responding_again_log": {
        "fr": ">>> Le graveur répond de nouveau. Refaites un homing : la position n'est plus fiable.",
        "en": ">>> The engraver is responding again. Home it again: the position is no longer reliable.",
        "de": ">>> Der Lasergravierer reagiert wieder. Erneut referenzieren: Die Position ist nicht mehr zuverlässig.",
        "es": ">>> El grabador vuelve a responder. Haga un nuevo homing: la posición ya no es fiable.",
    },
    "laser.unresponsive_title": {
        "fr": "Le graveur ne répond pas",
        "en": "The engraver is not responding",
        "de": "Der Lasergravierer reagiert nicht",
        "es": "El grabador no responde",
    },
    "laser.unresponsive_blocked": {
        "fr": "Le graveur ne répond plus : vérifiez qu'il est allumé. Les commandes reviennent dès qu'il répond.",
        "en": "The engraver is not responding: check that it is switched on. Commands come back as soon as it "
              "responds.",
        "de": "Der Lasergravierer reagiert nicht: Prüfen Sie, ob er eingeschaltet ist. Die Befehle sind wieder "
              "verfügbar, sobald er antwortet.",
        "es": "El grabador no responde: compruebe que está encendido. Los comandos vuelven en cuanto responda.",
    },
    "laser.homing_skipped_log": {
        "fr": ">>> Homing non supporté par ce graveur : le $H du G-Code n'est pas envoyé.",
        "en": ">>> Homing not supported by this engraver: the $H in the G-Code is not sent.",
        "de": ">>> Referenzfahrt von diesem Lasergravierer nicht unterstützt: Das $H im G-Code wird nicht gesendet.",
        "es": ">>> Homing no compatible con este grabador: el $H del G-Code no se envía.",
    },
    "countdown.title": {
        "fr": "Avant la gravure",
        "en": "Before engraving",
        "de": "Vor dem Gravieren",
        "es": "Antes del grabado",
    },
    "countdown.glasses": {
        "fr": "Mettez vos lunettes de protection",
        "en": "Put on your safety glasses",
        "de": "Setzen Sie Ihre Schutzbrille auf",
        "es": "Póngase las gafas de protección",
    },
    "countdown.detail": {
        "fr": "La gravure démarre dans {seconds} s",
        "en": "Engraving starts in {seconds} s",
        "de": "Die Gravur beginnt in {seconds} s",
        "es": "El grabado empieza en {seconds} s",
    },
    "countdown.cancel": {
        "fr": "Annuler (Échap)",
        "en": "Cancel (Esc)",
        "de": "Abbrechen (Esc)",
        "es": "Cancelar (Esc)",
    },
    "ui.countdown_label": {
        "fr": "Compte à rebours avant la gravure :",
        "en": "Countdown before engraving:",
        "de": "Countdown vor dem Gravieren:",
        "es": "Cuenta atrás antes del grabado:",
    },
    "ui.countdown_tip": {
        "fr": "Secondes de compte à rebours, avec un bip doux, entre la confirmation et le départ du laser : le temps de mettre ses lunettes de protection. 0 : aucun compte à rebours.",
        "en": "Seconds of countdown, with a soft beep, between the confirmation and the laser start: time to put on safety glasses. 0: no countdown.",
        "de": "Sekunden Countdown mit sanftem Ton zwischen der Bestätigung und dem Laserstart: Zeit, die Schutzbrille aufzusetzen. 0: kein Countdown.",
        "es": "Segundos de cuenta atrás, con un pitido suave, entre la confirmación y el arranque del láser: tiempo para ponerse las gafas. 0: sin cuenta atrás.",
    },
    "ui.merge_edges": {
        "fr": "Couper une seule fois les arêtes communes",
        "en": "Cut shared edges only once",
        "de": "Gemeinsame Kanten nur einmal schneiden",
        "es": "Cortar una sola vez las aristas comunes",
    },
    "ui.merge_edges_tip": {
        "fr": "Une arête que deux contours de découpe ont en commun (pièces rangées bord à bord, puzzle…) n'est coupée qu'une fois : moins de temps, moins de brûlure. Appliqué après la compensation du kerf ; les contours entamés deviennent des tracés ouverts, donc sans ponts ni arcs d'entrée. Sans effet pièce par pièce. Enregistré dans le projet.",
        "en": "An edge that two cut contours share (parts placed edge to edge, puzzle…) is cut only once: less time, less scorching. Applied after kerf compensation; affected contours become open paths, so without tabs or lead-in arcs. No effect in piece-by-piece mode. Saved in the project.",
        "de": "Eine Kante, die zwei Schnittkonturen gemeinsam haben (Kante an Kante angeordnete Teile, Puzzle…), wird nur einmal geschnitten: weniger Zeit, weniger Verbrennung. Wird nach der Schnittfugenkompensation angewendet; betroffene Konturen werden zu offenen Pfaden, also ohne Haltestege und Einlaufbögen. Ohne Wirkung Teil für Teil. Wird im Projekt gespeichert.",
        "es": "Una arista que dos contornos de corte tienen en común (piezas colocadas borde con borde, puzle…) se corta una sola vez: menos tiempo, menos quemado. Se aplica tras la compensación del kerf; los contornos afectados pasan a ser trazados abiertos, sin puentes ni arcos de entrada. Sin efecto pieza por pieza. Se guarda en el proyecto.",
    },
    # Launch block of "Graver" (engrave) (ui/tabs/preview_2d/launch_box.py, models/launch_step.py)
    "badge.connected": {"fr": "Connecté", "en": "Connected", "de": "Verbunden", "es": "Conectado"},
    "badge.engraving": {"fr": "En gravure", "en": "Engraving", "de": "Graviert", "es": "Grabando"},
    "badge.engraving_percent": {"fr": "En gravure {percent} %", "en": "Engraving {percent}%",
                                "de": "Graviert {percent} %", "es": "Grabando {percent} %"},
    "badge.paused": {"fr": "En pause", "en": "Paused", "de": "Pausiert", "es": "En pausa"},
    "badge.alarm": {"fr": "Alarme", "en": "Alarm", "de": "Alarm", "es": "Alarma"},
    "badge.unresponsive": {"fr": "Ne répond pas", "en": "Not responding", "de": "Reagiert nicht",
                           "es": "No responde"},
    "badge.reconnecting": {"fr": "Reconnexion…", "en": "Reconnecting…", "de": "Neuverbindung…",
                           "es": "Reconectando…"},
    "badge.homing": {"fr": "Origine en cours", "en": "Homing", "de": "Referenzfahrt", "es": "Buscando el origen"},
    "badge.busy": {"fr": "Occupé", "en": "Busy", "de": "Beschäftigt", "es": "Ocupado"},
    "badge.accessible": {"fr": "État du graveur : {state}", "en": "Engraver status: {state}",
                         "de": "Status des Lasergravierers: {state}", "es": "Estado del grabador: {state}"},
    "badge.tip": {
        "fr": "Graveur du panneau : {machine}, port {port}.\nCliquez pour ouvrir « Graver ».",
        "en": "Panel engraver: {machine}, port {port}.\nClick to open \"Engrave\".",
        "de": "Lasergravierer des Bereichs: {machine}, Port {port}.\nKlicken Sie, um „Gravieren“ zu öffnen.",
        "es": "Grabador del panel: {machine}, puerto {port}.\nHaga clic para abrir «Grabar».",
    },
    "badge.tip_follow": {
        "fr": "Gravure suivie sur {machine}.\nCliquez pour ouvrir son onglet.",
        "en": "Followed engraving on {machine}.\nClick to open its tab.",
        "de": "Verfolgte Gravur auf {machine}.\nKlicken Sie, um ihren Tab zu öffnen.",
        "es": "Grabado seguido en {machine}.\nHaga clic para abrir su pestaña.",
    },
    "badge.tip_others": {
        "fr": "Autres gravures suivies en cours : {n} (voir leurs onglets).",
        "en": "Other followed engravings running: {n} (see their tabs).",
        "de": "Weitere verfolgte Gravuren laufen: {n} (siehe ihre Tabs).",
        "es": "Otros grabados seguidos en curso: {n} (vea sus pestañas).",
    },
    "launch.box": {
        "fr": "Lancement",
        "en": "Launch",
        "de": "Start",
        "es": "Lanzamiento",
    },
    "launch.connect": {
        "fr": "Connecter",
        "en": "Connect",
        "de": "Verbinden",
        "es": "Conectar",
    },
    "launch.hint.connect": {
        "fr": "Le graveur n'est pas connecté : choisissez son port dans le panneau du bas, puis connectez-le.",
        "en": "The engraver is not connected: choose its port in the bottom panel, then connect it.",
        "de": "Der Lasergravierer ist nicht verbunden: Wählen Sie im unteren Bereich seinen Port und verbinden Sie ihn.",
        "es": "El grabador no está conectado: elija su puerto en el panel inferior y conéctelo.",
    },
    "launch.home": {
        "fr": "Origine",
        "en": "Home",
        "de": "Referenzfahrt",
        "es": "Origen",
    },
    "launch.hint.home": {
        "fr": "Prise d'origine ($H) : la tête rejoint ses fins de course, la position devient sûre. Sans elle, le zéro est la position de la tête à la mise sous tension, ou celle posée par « Placer l'origine ici ».",
        "en": "Homing ($H): the head goes to its limit switches, so its position is known. Without it, zero is where the head was at power-on, or the point set with \"Set origin here\".",
        "de": "Referenzfahrt ($H): Der Kopf fährt zu seinen Endschaltern, die Position ist danach bekannt. Ohne sie ist der Nullpunkt die Kopfposition beim Einschalten oder der mit „Ursprung hier setzen“ gesetzte Punkt.",
        "es": "Búsqueda de origen ($H): el cabezal va a sus finales de carrera y su posición queda conocida. Sin ella, el cero es la posición del cabezal al encender, o la fijada con «Fijar el origen aquí».",
    },
    "launch.homing": {
        "fr": "Origine en cours…",
        "en": "Homing…",
        "de": "Referenzfahrt läuft…",
        "es": "Buscando el origen…",
    },
    "launch.hint.homing": {
        "fr": "La tête rejoint ses fins de course.",
        "en": "The head is going to its limit switches.",
        "de": "Der Kopf fährt zu seinen Endschaltern.",
        "es": "El cabezal va a sus finales de carrera.",
    },
    "launch.compute": {
        "fr": "Calculer le G-Code",
        "en": "Calculate the G-code",
        "de": "G-Code berechnen",
        "es": "Calcular el G-code",
    },
    "launch.hint.compute": {
        "fr": "Calcule le G-Code du dessin et remplit l'aperçu. Rien n'est envoyé au graveur.",
        "en": "Calculates the G-code of the drawing and fills in the preview. Nothing is sent to the engraver.",
        "de": "Berechnet den G-Code der Zeichnung und füllt die Vorschau. Es wird nichts an den Lasergravierer gesendet.",
        "es": "Calcula el G-code del dibujo y rellena la vista previa. No se envía nada al grabador.",
    },
    "launch.recompute": {
        "fr": "Recalculer le G-Code",
        "en": "Recalculate the G-code",
        "de": "G-Code neu berechnen",
        "es": "Recalcular el G-code",
    },
    "launch.hint.recompute": {
        "fr": "Le dessin ou les réglages ont changé depuis le dernier calcul : recalculez le G-Code avant de l'envoyer.",
        "en": "The drawing or the settings have changed since the last calculation: recalculate the G-code before "
              "sending it.",
        "de": "Die Zeichnung oder die Einstellungen haben sich seit der letzten Berechnung geändert: Berechnen Sie "
              "den G-Code neu, bevor Sie ihn senden.",
        "es": "El dibujo o los ajustes han cambiado desde el último cálculo: vuelva a calcular el G-code antes de "
              "enviarlo.",
    },
    "launch.go_to": {
        "fr": "Ouvrir « {name} »",
        "en": "Open \"{name}\"",
        "de": "„{name}“ öffnen",
        "es": "Abrir «{name}»",
    },
    "launch.computing": {
        "fr": "Calcul en cours…",
        "en": "Calculating…",
        "de": "Wird berechnet…",
        "es": "Calculando…",
    },
    "launch.hint.computing": {
        "fr": "L'aperçu se remplit à la fin du calcul.",
        "en": "The preview fills in when the calculation ends.",
        "de": "Die Vorschau erscheint am Ende der Berechnung.",
        "es": "La vista previa aparece al terminar el cálculo.",
    },
    "launch.empty": {
        "fr": "Rien à graver",
        "en": "Nothing to engrave",
        "de": "Nichts zu gravieren",
        "es": "Nada que grabar",
    },
    "launch.hint.empty": {
        "fr": "Le dessin est vide : ajoutez ou importez un dessin dans « Préparer ».",
        "en": "The drawing is empty: add or import a drawing in \"Prepare\".",
        "de": "Die Zeichnung ist leer: Fügen Sie in „Vorbereiten“ eine Zeichnung hinzu oder importieren Sie eine.",
        "es": "El dibujo está vacío: añada o importe un dibujo en «Preparar».",
    },
    # Automatic computation (models/auto_state.py)
    "launch.auto.computing": {
        "fr": "Calcul du G-Code en cours…",
        "en": "Calculating the G-code…",
        "de": "G-Code wird berechnet…",
        "es": "Calculando el G-code…",
    },
    "launch.auto.cancel": {
        "fr": "Annuler",
        "en": "Cancel",
        "de": "Abbrechen",
        "es": "Cancelar",
    },
    "launch.auto.cancelled": {
        "fr": "Calcul annulé : il repartira tout seul au prochain changement.",
        "en": "Calculation cancelled: it will start again by itself at the next change.",
        "de": "Berechnung abgebrochen: Sie startet bei der nächsten Änderung von selbst wieder.",
        "es": "Cálculo cancelado: volverá a empezar solo con el próximo cambio.",
    },
    "launch.auto.burning": {
        "fr": "Gravure en cours : le G-Code du dessin sera calculé à la fin.",
        "en": "Engraving in progress: the G-code of the drawing will be calculated when it ends.",
        "de": "Gravur läuft: Der G-Code der Zeichnung wird danach berechnet.",
        "es": "Grabado en curso: el G-code del dibujo se calculará al terminar.",
    },
    "launch.auto.empty": {
        "fr": "Rien à graver : le dessin est vide.",
        "en": "Nothing to engrave: the drawing is empty.",
        "de": "Nichts zu gravieren: Die Zeichnung ist leer.",
        "es": "Nada que grabar: el dibujo está vacío.",
    },
    "launch.frame": {
        "fr": "Cadrer",
        "en": "Frame",
        "de": "Umriss fahren",
        "es": "Encuadrar",
    },
    "launch.hint.frame": {
        "fr": "Le laser, à très faible puissance, fait le tour de la zone à graver : vérifiez la place de la pièce.",
        "en": "The laser, at very low power, traces around the area to engrave: check where the piece is.",
        "de": "Der Laser fährt mit sehr geringer Leistung um den Gravierbereich: Prüfen Sie die Lage des Werkstücks.",
        "es": "El láser, a muy baja potencia, recorre el contorno de la zona a grabar: compruebe la posición de la pieza.",
    },
    "launch.launch": {
        "fr": "Lancer",
        "en": "Start",
        "de": "Starten",
        "es": "Iniciar",
    },
    "launch.hint.launch": {
        "fr": "Démarre la gravure, après la confirmation de sécurité.",
        "en": "Starts the engraving, after the safety confirmation.",
        "de": "Startet die Gravur nach der Sicherheitsbestätigung.",
        "es": "Inicia el grabado, tras la confirmación de seguridad.",
    },
    "launch.skip": {
        "fr": "Lancer sans cadrer",
        "en": "Start without framing",
        "de": "Ohne Umriss starten",
        "es": "Iniciar sin encuadrar",
    },
    "launch.skip_tip": {
        "fr": "Pour regraver une pièce déjà en place : la confirmation de sécurité reste.",
        "en": "To engrave again a piece already in place: the safety confirmation remains.",
        "de": "Um ein bereits liegendes Werkstück erneut zu gravieren: Die Sicherheitsbestätigung bleibt.",
        "es": "Para volver a grabar una pieza ya colocada: la confirmación de seguridad se mantiene.",
    },
    "launch.skip_home": {
        "fr": "Passer l'origine",
        "en": "Skip homing",
        "de": "Referenzfahrt überspringen",
        "es": "Omitir el origen",
    },
    "launch.skip_home_tip": {
        "fr": "Sans origine, le zéro du job est la position de la tête à la mise sous tension du graveur, ou celle posée par « Placer l'origine ici » (cadre Jobs) : placez la tête, posez l'origine, puis cadrez. Rien n'est envoyé au graveur ; l'origine est redemandée après une déconnexion, une alarme ou une perte de position.",
        "en": "Without homing, the job's zero is where the head was when the engraver was switched on, or the point set with \"Set origin here\" (Jobs box): place the head, set the origin, then frame. Nothing is sent to the engraver; homing is asked again after a disconnection, an alarm or a lost position.",
        "de": "Ohne Referenzfahrt ist der Nullpunkt des Jobs die Kopfposition beim Einschalten des Lasergravierers oder der mit „Ursprung hier setzen“ (Bereich Aufträge) gesetzte Punkt: Kopf positionieren, Ursprung setzen, dann den Umriss fahren. Es wird nichts an den Lasergravierer gesendet; nach einer Trennung, einem Alarm oder einem Positionsverlust wird die Referenzfahrt erneut verlangt.",
        "es": "Sin origen, el cero del trabajo es la posición del cabezal al encender el grabador, o la fijada con «Fijar el origen aquí» (recuadro Trabajos): coloque el cabezal, fije el origen y luego encuadre. No se envía nada al grabador; el origen se vuelve a pedir tras una desconexión, una alarma o una pérdida de posición.",
    },
    "launch.resume_job": {
        "fr": "Reprendre le job", "en": "Resume the job", "de": "Auftrag fortsetzen", "es": "Reanudar el trabajo",
    },
    "launch.hint.resume_job": {
        "fr": "Le job s'est arrêté avant la fin : il reprend au point d'arrêt, après la confirmation de sécurité "
              "(F8). Vérifiez d'abord que la pièce n'a pas bougé.",
        "en": "The job stopped before the end: it resumes at the stopping point, after the safety confirmation "
              "(F8). First check that the workpiece has not moved.",
        "de": "Der Auftrag wurde vor dem Ende angehalten: Er wird nach der Sicherheitsbestätigung am Haltepunkt "
              "fortgesetzt (F8). Prüfen Sie zuerst, dass sich das Werkstück nicht bewegt hat.",
        "es": "El trabajo se detuvo antes del final: se reanuda en el punto de parada, tras la confirmación de "
              "seguridad (F8). Compruebe primero que la pieza no se ha movido.",
    },
    "launch.skip_resume": {
        "fr": "Abandonner la reprise", "en": "Give up resuming", "de": "Fortsetzen verwerfen",
        "es": "Renunciar a reanudar",
    },
    "launch.skip_resume_tip": {
        "fr": "Le bloc revient au parcours normal (Calculer, Cadrer, Lancer). Rien n'est envoyé ; la reprise reste "
              "possible par F8 (cadre Jobs) jusqu'au prochain envoi.",
        "en": "The block goes back to the normal steps (Calculate, Frame, Start). Nothing is sent; resuming stays "
              "possible with F8 (Jobs frame) until the next job is sent.",
        "de": "Der Block kehrt zum normalen Ablauf zurück (Berechnen, Umriss fahren, Starten). Es wird nichts gesendet; "
              "Fortsetzen bleibt mit F8 (Bereich Aufträge) bis zum nächsten Senden möglich.",
        "es": "El recuadro vuelve a los pasos normales (Calcular, Encuadrar, Iniciar). No se envía nada; reanudar "
              "sigue siendo posible con F8 (recuadro Trabajos) hasta el próximo envío.",
    },
    "launch.resume_outdated": {
        "fr": "Les réglages ont changé depuis l'arrêt : le bouton ci-dessus lance une nouvelle gravure depuis le "
              "début ; « Reprendre le job » repart au point d'arrêt avec les réglages d'avant.",
        "en": "The settings have changed since the stop: the button above starts a new job from the beginning; "
              "\"Resume the job\" continues from the stopping point with the previous settings.",
        "de": "Die Einstellungen haben sich seit dem Anhalten geändert: Die Schaltfläche oben startet einen neuen "
              "Auftrag von vorn; „Auftrag fortsetzen“ macht am Haltepunkt mit den vorherigen Einstellungen weiter.",
        "es": "Los ajustes han cambiado desde la parada: el botón de arriba inicia un trabajo nuevo desde el "
              "principio; «Reanudar el trabajo» continúa desde el punto de parada con los ajustes anteriores.",
    },
    "launch.resume_outdated_tip": {
        "fr": "Reprend le job arrêté au point d'arrêt, avec le G-Code tel qu'il a été envoyé (F8), après la "
              "confirmation de sécurité. Vos nouveaux réglages n'y sont pas.",
        "en": "Resumes the stopped job at the stopping point, with the G-Code as it was sent (F8), after the safety "
              "confirmation. Your new settings are not in it.",
        "de": "Setzt den angehaltenen Auftrag am Haltepunkt fort, mit dem G-Code wie gesendet (F8), nach der "
              "Sicherheitsbestätigung. Ihre neuen Einstellungen sind darin nicht enthalten.",
        "es": "Reanuda el trabajo detenido en el punto de parada, con el G-Code tal como se envió (F8), tras la "
              "confirmación de seguridad. Sus nuevos ajustes no están incluidos.",
    },
    "launch.resume_pending": {
        "fr": "Un job interrompu attend : « Reprendre le job » sera proposé après cette étape.",
        "en": "An interrupted job is waiting: \"Resume the job\" will be offered after this step.",
        "de": "Ein unterbrochener Auftrag wartet: „Auftrag fortsetzen“ wird nach diesem Schritt angeboten.",
        "es": "Un trabajo interrumpido espera: «Reanudar el trabajo» se propondrá después de este paso.",
    },
    "launch.resume_pending_home": {
        "fr": "Un job interrompu attend : l'origine est obligatoire avant de le reprendre, sinon la fin du job "
              "serait gravée décalée.",
        "en": "An interrupted job is waiting: homing is required before resuming it, otherwise the end of the job "
              "would be engraved out of place.",
        "de": "Ein unterbrochener Auftrag wartet: Vor dem Fortsetzen ist die Referenzfahrt nötig, sonst würde das "
              "Ende des Auftrags versetzt graviert.",
        "es": "Un trabajo interrumpido espera: el origen es obligatorio antes de reanudarlo; si no, el final del "
              "trabajo se grabaría desplazado.",
    },
    "launch.pause": {
        "fr": "Pause",
        "en": "Pause",
        "de": "Pause",
        "es": "Pausa",
    },
    "launch.hint.pause": {
        "fr": "Gravure en cours. L'arrêt d'urgence est en haut à droite de la fenêtre (F9).",
        "en": "Engraving in progress. The emergency stop is at the top right of the window (F9).",
        "de": "Gravur läuft. Der Not-Halt ist oben rechts im Fenster (F9).",
        "es": "Grabado en curso. La parada de emergencia está arriba a la derecha de la ventana (F9).",
    },
    "launch.resume": {
        "fr": "Reprendre",
        "en": "Resume",
        "de": "Fortsetzen",
        "es": "Reanudar",
    },
    "launch.hint.resume": {
        "fr": "Graveur en pause.",
        "en": "Engraver paused.",
        "de": "Lasergravierer pausiert.",
        "es": "Grabador en pausa.",
    },
    "launch.unlock": {
        "fr": "Déverrouiller",
        "en": "Unlock",
        "de": "Entsperren",
        "es": "Desbloquear",
    },
    "launch.hint.unlock": {
        "fr": "Graveur en alarme : vérifiez la machine avant de la déverrouiller ($X).",
        "en": "Engraver in alarm: check the machine before unlocking it ($X).",
        "de": "Lasergravierer im Alarm: Prüfen Sie die Maschine, bevor Sie sie entsperren ($X).",
        "es": "Grabador en alarma: revise la máquina antes de desbloquearla ($X).",
    },
    "launch.disconnect": {
        "fr": "Déconnecter",
        "en": "Disconnect",
        "de": "Trennen",
        "es": "Desconectar",
    },
    "launch.hint.disconnect": {
        "fr": "Le graveur ne répond plus : déconnectez-le, vérifiez qu'il est allumé, puis reconnectez-le.",
        "en": "The engraver no longer answers: disconnect it, check that it is on, then connect it again.",
        "de": "Der Lasergravierer reagiert nicht mehr: Trennen Sie ihn, prüfen Sie, ob er eingeschaltet ist, und verbinden Sie ihn erneut.",
        "es": "El grabador ya no responde: desconéctelo, compruebe que está encendido y vuelva a conectarlo.",
    },
    "launch.busy": {
        "fr": "Graveur occupé…",
        "en": "Engraver busy…",
        "de": "Lasergravierer beschäftigt…",
        "es": "Grabador ocupado…",
    },
    "launch.hint.busy": {
        "fr": "Une commande est en cours (cadrage, déplacement) : rien ne peut partir avant sa fin.",
        "en": "A command is running (framing, move): nothing can be sent until it ends.",
        "de": "Ein Befehl läuft (Umriss, Bewegung): Bis zu seinem Ende kann nichts gesendet werden.",
        "es": "Hay una orden en curso (encuadre, movimiento): no se puede enviar nada hasta que termine.",
    },
    "launch.reconnecting": {
        "fr": "Reconnexion…",
        "en": "Reconnecting…",
        "de": "Neu verbinden…",
        "es": "Reconectando…",
    },
    "launch.hint.reconnecting": {
        "fr": "Le câble a été coupé pendant la gravure : réouverture du port.",
        "en": "The cable was cut during the engraving: reopening the port.",
        "de": "Das Kabel wurde während der Gravur getrennt: Der Port wird wieder geöffnet.",
        "es": "El cable se cortó durante el grabado: reabriendo el puerto.",
    },
}
