"""Interface texts: window, menus, tabs, help, project, startup, Stencil Studio. Key -> {language: text}; see
i18n/translations.py.
"""

TEXTS = {
    # --- File menu ---
    # Menu bar titles: "&" before the letter of Alt + letter (underlined by Qt), never the same letter
    # twice in one language (tests/test_settings_windows.py). Elsewhere, remove the "&" (search_entries.clean).
    "menu.file": {"fr": "&Fichier", "en": "&File", "de": "&Datei", "es": "&Archivo"},
    "menu.file.save_project": {
        "fr": "Enregistrer le projet", "en": "Save Project",
        "de": "Projekt speichern", "es": "Guardar proyecto",
    },
    "menu.file.new_project": {
        "fr": "Nouveau projet", "en": "New Project", "de": "Neues Projekt", "es": "Nuevo proyecto",
    },
    "menu.file.save_project_as": {
        "fr": "Enregistrer le projet sous…", "en": "Save Project As…",
        "de": "Projekt speichern unter…", "es": "Guardar proyecto como…",
    },
    "menu.file.open_project": {
        "fr": "Ouvrir un projet", "en": "Open Project",
        "de": "Projekt öffnen", "es": "Abrir proyecto",
    },
    "menu.file.recent_projects": {
        "fr": "Projets récents", "en": "Recent Projects",
        "de": "Zuletzt verwendete Projekte", "es": "Proyectos recientes",
    },
    "menu.file.open_file": {
        "fr": 'Ouvrir un fichier (SVG, DXF, image)…',
        "en": 'Open a file (SVG, DXF, image)…',
        "de": 'Datei öffnen (SVG, DXF, Bild)…',
        "es": 'Abrir un archivo (SVG, DXF, imagen)…',
    },
    "menu.file.add_file": {
        "fr": 'Ajouter un fichier…',
        "en": 'Add a file…',
        "de": 'Datei hinzufügen…',
        "es": 'Añadir un archivo…',
    },
    "menu.file.reload_file": {
        "fr": 'Recharger le dernier fichier',
        "en": 'Reload the last file',
        "de": 'Letzte Datei neu laden',
        "es": 'Recargar el último archivo',
    },
    "menu.file.recent_files": {
        "fr": 'Fichiers importés récemment',
        "en": 'Recently imported files',
        "de": 'Zuletzt importierte Dateien',
        "es": 'Archivos importados recientemente',
    },
    "menu.file.quit": {"fr": "Quitter", "en": "Quit", "de": "Beenden", "es": "Salir"},
    "menu.file.save_gcode": {
        "fr": "Enregistrer le G-Code", "en": "Save G-Code",
        "de": "G-Code speichern", "es": "Guardar G-Code",
    },
    "menu.file.export_vector": {
        "fr": "Exporter le dessin vectoriel", "en": "Export the vector drawing",
        "de": "Vektorzeichnung exportieren", "es": "Exportar el dibujo vectorial",
    },

    # --- View menu ---
    "menu.view": {"fr": "Affichage", "en": "View", "de": "Ansicht", "es": "Vista"},
    "menu.view.bottom_panel": {"fr": "Panneau du bas", "en": "Bottom panel", "de": "Unteres Feld",
                               "es": "Panel inferior"},
    "menu.view.job_queue": {
        "fr": "File d'attente",
        "en": "Job queue",
        "de": "Warteschlange",
        "es": "Cola de trabajos",
    },
    "panel.machine": {"fr": "Graveur", "en": "Engraver", "de": "Lasergravierer", "es": "Grabadora"},
    "panel.toggle_tip": {
        "fr": "Replier / déplier le panneau (Ctrl+J)",
        "en": "Collapse / expand the panel (Ctrl+J)",
        "de": "Feld ein-/ausklappen (Strg+J)",
        "es": "Plegar / desplegar el panel (Ctrl+J)",
    },

    # --- Settings and Tools menus ---
    "menu.settings": {"fr": "Paramètres", "en": "Settings", "de": "Einstellungen", "es": "Ajustes"},
    "menu.tools": {"fr": "&Outils", "en": "&Tools", "de": "&Werkzeuge", "es": "&Herramientas"},
    # --- Import of Stencil Studio exports (controllers/stencil_import.py) ---
    "stencil.imported": {
        "fr": "Stencil Studio : « {name} » importé.", "en": "Stencil Studio: “{name}” imported.",
        "de": "Stencil Studio: „{name}“ importiert.", "es": "Stencil Studio: «{name}» importado.",
    },
    "stencil.imported_detail": {
        "fr": "Stencil Studio : {detail} importés depuis « {name} ».",
        "en": "Stencil Studio: {detail} imported from “{name}”.",
        "de": "Stencil Studio: {detail} aus „{name}“ importiert.",
        "es": "Stencil Studio: {detail} importados desde «{name}».",
    },
    "stencil.count_cut": {"fr": "découpe {n}", "en": "cut {n}", "de": "Schnitt {n}", "es": "corte {n}"},
    "stencil.count_mark": {"fr": "cadrage {n}", "en": "frame {n}", "de": "Rahmen {n}", "es": "marco {n}"},
    "stencil.count_engrave": {"fr": "gravure {n}", "en": "engraving {n}", "de": "Gravur {n}", "es": "grabado {n}"},
    "stencil.count_multi": {"fr": "plaques {n}", "en": "plates {n}", "de": "Platten {n}", "es": "placas {n}"},
    "stencil.objects": {"fr": "objets", "en": "objects", "de": "Objekte", "es": "objetos"},
    "stencil.missing_layers": {
        "fr": " — Attention : aucun calque {modes} (objets sur le calque par défaut).",
        "en": " — Warning: no {modes} layer (objects put on the default layer).",
        "de": " — Achtung: keine Ebene {modes} (Objekte auf der Standardebene).",
        "es": " — Atención: ninguna capa {modes} (objetos en la capa predeterminada).",
    },
    "stencil.created_layers": {
        "fr": " Calques créés : {names}.", "en": " Layers created: {names}.",
        "de": " Erstellte Ebenen: {names}.", "es": " Capas creadas: {names}.",
    },
    "menu.tools.focus_laser": {
        "fr": "Allumer le laser pour la mise au point",
        "en": "Turn on laser for focusing",
        "de": "Laser zum Fokussieren einschalten",
        "es": "Encender el láser para enfocar",
    },
    "menu.tools.focus_laser_off": {
        "fr": "Éteindre le laser de mise au point",
        "en": "Turn off the focusing laser",
        "de": "Fokussierlaser ausschalten",
        "es": "Apagar el láser de enfoque",
    },
    "menu.tools.import_vector": {
        "fr": "Importer SVG / DXF / image…",
        "en": "Import SVG / DXF / image…",
        "de": "SVG / DXF / Bild importieren…",
        "es": "Importar SVG / DXF / imagen…",
    },

    "menu.theme": {
        "fr": "Thème de l'interface",
        "en": "Interface theme",
        "de": "Oberflächenthema",
        "es": "Tema de la interfaz",
    },
    "theme.new_dusk": {
        "fr": "Sombre",
        "en": "Dark",
        "de": "Dunkel",
        "es": "Oscuro",
    },
    "theme.new_dusk_petrol": {
        "fr": "Sombre bleu pétrole",
        "en": "Dark petrol blue",
        "de": "Dunkel Petrolblau",
        "es": "Oscuro azul petróleo",
    },
    "theme.new_dawn": {
        "fr": "Clair",
        "en": "Light",
        "de": "Hell",
        "es": "Claro",
    },
    "theme.cortex": {
        "fr": "Cortex (HUD cyan)",
        "en": "Cortex (cyan HUD)",
        "de": "Cortex (Cyan-HUD)",
        "es": "Cortex (HUD cian)",
    },


    "toolbar.main": {"fr": "Barre d'outils", "en": "Toolbar", "de": "Werkzeugleiste", "es": "Barra de herramientas"},
    "toolbar.more": {"fr": "Autres icônes de la barre", "en": "More toolbar icons",
                     "de": "Weitere Symbole der Leiste", "es": "Más iconos de la barra"},
    "toolbar.customize": {
        "fr": "Personnaliser la barre d'outils…",
        "en": "Customize toolbar…",
        "de": "Werkzeugleiste anpassen…",
        "es": "Personalizar la barra de herramientas…",
    },
    "toolbar.remove_action": {
        "fr": "Retirer de la barre d'outils",
        "en": "Remove from toolbar",
        "de": "Aus der Werkzeugleiste entfernen",
        "es": "Quitar de la barra de herramientas",
    },
    "toolbar.available": {
        "fr": "Commandes disponibles",
        "en": "Available commands",
        "de": "Verfügbare Befehle",
        "es": "Comandos disponibles",
    },
    "toolbar.current": {
        "fr": "Barre d'outils",
        "en": "Toolbar",
        "de": "Werkzeugleiste",
        "es": "Barra de herramientas",
    },
    "toolbar.search": {
        "fr": "Rechercher une commande…",
        "en": "Search commands…",
        "de": "Befehl suchen…",
        "es": "Buscar comandos…",
    },
    "toolbar.add": {"fr": "Ajouter →", "en": "Add →", "de": "Hinzufügen →", "es": "Añadir →"},
    "toolbar.remove": {"fr": "← Retirer", "en": "← Remove", "de": "← Entfernen", "es": "← Quitar"},
    "toolbar.move_up": {"fr": "Monter", "en": "Move up", "de": "Nach oben", "es": "Subir"},
    "toolbar.move_down": {"fr": "Descendre", "en": "Move down", "de": "Nach unten", "es": "Bajar"},
    "toolbar.add_separator": {
        "fr": "Ajouter un séparateur",
        "en": "Add separator",
        "de": "Trennlinie hinzufügen",
        "es": "Añadir separador",
    },
    "toolbar.reset": {
        "fr": "Rétablir par défaut",
        "en": "Reset to default",
        "de": "Standard wiederherstellen",
        "es": "Restablecer predeterminado",
    },
    "toolbar.separator": {
        "fr": "Séparateur",
        "en": "Separator",
        "de": "Trennlinie",
        "es": "Separador",
    },
    "toolbar.hint": {
        "fr": "Glisser-déposer ou utiliser les boutons. Le bouton « Générer le G-Code » et le bouton de soutien "
              "restent toujours présents ; l'arrêt d'urgence est dans l'en-tête de la fenêtre.",
        "en": "Drag and drop or use the buttons. The “Generate G-Code” button and the support button always stay "
              "on the toolbar; the emergency stop is in the window header.",
        "de": "Per Drag & Drop oder mit den Schaltflächen. Die Schaltflächen „G-Code erzeugen“ und Unterstützung "
              "bleiben immer sichtbar; der Not-Halt ist in der Kopfzeile des Fensters.",
        "es": "Arrastre o use los botones. El botón «Generar G-Code» y el botón de apoyo permanecen siempre; la "
              "parada de emergencia está en el encabezado de la ventana.",
    },
    "settings.toolbar": {
        "fr": "Barre d'outils",
        "en": "Toolbar",
        "de": "Werkzeugleiste",
        "es": "Barra de herramientas",
    },

    # --- Language menu ---
    "settings.appearance": {"fr": "Langue et thème", "en": "Language and theme", "de": "Sprache und Design",
                            "es": "Idioma y tema"},
    "settings.language_hint": {
        "fr": "Appliquée au prochain démarrage de l'application.",
        "en": "Applied the next time the application starts.",
        "de": "Wird beim nächsten Start der Anwendung übernommen.",
        "es": "Se aplica la próxima vez que se inicie la aplicación.",
    },
    # --- Power (sleep) ---
    "settings.updates": {
        "fr": "Nouvelles versions",
        "en": "New versions",
        "de": "Neue Versionen",
        "es": "Nuevas versiones",
    },
    "settings.updates.check": {
        "fr": "Prévenir quand une nouvelle version est disponible",
        "en": "Tell me when a new version is available",
        "de": "Hinweisen, wenn eine neue Version verfügbar ist",
        "es": "Avisar cuando haya una nueva versión disponible",
    },
    "settings.updates.hint": {
        "fr": "Laser Studio Pro demande à GitHub, une fois par jour au plus, s'il existe une nouvelle version du logiciel ou de nouveaux modèles. Rien n'est envoyé sur vous ni sur vos projets, et rien ne s'installe tout seul.",
        "en": "At most once a day, Laser Studio Pro asks GitHub whether there is a new version of the software or new designs. Nothing about you or your projects is sent, and nothing installs by itself.",
        "de": "Laser Studio Pro fragt höchstens einmal am Tag bei GitHub nach, ob es eine neue Programmversion oder neue Vorlagen gibt. Es wird nichts über Sie oder Ihre Projekte gesendet, und nichts installiert sich von selbst.",
        "es": "Como máximo una vez al día, Laser Studio Pro pregunta a GitHub si hay una nueva versión del programa o nuevos modelos. No se envía nada sobre usted ni sobre sus proyectos, y nada se instala solo.",
    },
    "app_update.available": {
        "fr": "Laser Studio Pro {version} est disponible (vous avez la {current}).",
        "en": "Laser Studio Pro {version} is available (you have {current}).",
        "de": "Laser Studio Pro {version} ist verfügbar (Sie haben {current}).",
        "es": "Laser Studio Pro {version} está disponible (tiene la {current}).",
    },
    "app_update.open": {
        "fr": "Voir la nouvelle version",
        "en": "See the new version",
        "de": "Neue Version ansehen",
        "es": "Ver la nueva versión",
    },
    "app_update.close_tip": {
        "fr": "Ne plus afficher ce message pour cette version",
        "en": "Do not show this message again for this version",
        "de": "Diesen Hinweis für diese Version nicht mehr anzeigen",
        "es": "No volver a mostrar este mensaje para esta versión",
    },
    "settings.power": {
        "fr": "Alimentation",
        "en": "Power",
        "de": "Energie",
        "es": "Energía",
    },
    "settings.power.inhibit": {
        "fr": "Empêcher la mise en veille",
        "en": "Prevent sleep",
        "de": "Ruhezustand verhindern",
        "es": "Impedir la suspensión",
    },
    "settings.power.during_job": {
        "fr": "Pendant une gravure",
        "en": "During a job",
        "de": "Während einer Gravur",
        "es": "Durante un grabado",
    },
    "settings.power.while_connected": {
        "fr": "Tant que le graveur est connecté",
        "en": "While the engraver is connected",
        "de": "Solange der Lasergravierer verbunden ist",
        "es": "Mientras el grabador esté conectado",
    },
    "settings.power.never": {
        "fr": "Jamais",
        "en": "Never",
        "de": "Nie",
        "es": "Nunca",
    },
    "settings.power.mode_tip": {
        "fr": "Empêche l'ordinateur de se mettre en veille pour ne pas couper la liaison USB pendant une longue gravure.",
        "en": "Prevents the computer from sleeping so the USB link is not cut during a long job.",
        "de": "Verhindert, dass der Computer in den Ruhezustand wechselt, damit die USB-Verbindung bei langen Aufträgen nicht unterbrochen wird.",
        "es": "Impide que el ordenador se suspenda para no cortar el enlace USB durante un grabado largo.",
    },
    "settings.power.mode_hint": {
        "fr": "Par défaut : uniquement pendant l'envoi du G-Code (file d'attente comprise).",
        "en": "Default: only while G-code is being sent (including the job queue).",
        "de": "Standard: nur während des G-Code-Sendens (inkl. Auftragswarteschlange).",
        "es": "Por defecto: solo mientras se envía el G-Code (incluida la cola de trabajos).",
    },
    "settings.power.keep_display": {
        "fr": "Garder aussi l'écran allumé",
        "en": "Also keep the display on",
        "de": "Bildschirm ebenfalls eingeschaltet lassen",
        "es": "Mantener también la pantalla encendida",
    },
    "settings.power.keep_display_tip": {
        "fr": "Sinon l'écran peut s'éteindre ou se verrouiller ; seul compte que l'ordinateur ne se mette pas en veille.",
        "en": "Otherwise the screen may turn off or lock; what matters is that the computer does not sleep.",
        "de": "Sonst kann sich der Bildschirm ausschalten oder sperren; entscheidend ist, dass der Computer nicht in den Ruhezustand wechselt.",
        "es": "De lo contrario la pantalla puede apagarse o bloquearse; lo importante es que el ordenador no se suspenda.",
    },
    "power.inhibit_reason": {
        "fr": "Gravure en cours",
        "en": "Engraving in progress",
        "de": "Gravur läuft",
        "es": "Grabado en curso",
    },
    "power.inhibit_active": {
        "fr": "Mise en veille bloquée (gravure / connexion).",
        "en": "Sleep inhibited (job / connection).",
        "de": "Ruhezustand blockiert (Auftrag / Verbindung).",
        "es": "Suspensión bloqueada (grabado / conexión).",
    },
    "power.inhibit_unavailable": {
        "fr": "Impossible de bloquer la mise en veille sur ce système (moyen indisponible). La gravure continue.",
        "en": "Could not inhibit sleep on this system (no method available). The job continues.",
        "de": "Ruhezustand auf diesem System nicht blockierbar (keine Methode verfügbar). Der Auftrag läuft weiter.",
        "es": "No se pudo impedir la suspensión en este sistema (método no disponible). El grabado continúa.",
    },
    "power.inhibit_failed": {
        "fr": "Échec du blocage de mise en veille : {error}. La gravure continue.",
        "en": "Failed to inhibit sleep: {error}. The job continues.",
        "de": "Blockieren des Ruhezustands fehlgeschlagen: {error}. Der Auftrag läuft weiter.",
        "es": "Error al impedir la suspensión: {error}. El grabado continúa.",
    },
    "power.release_failed": {
        "fr": "Échec de la levée du blocage de mise en veille : {error}.",
        "en": "Failed to release sleep inhibition: {error}.",
        "de": "Aufheben der Ruhezustand-Sperre fehlgeschlagen: {error}.",
        "es": "Error al liberar el bloqueo de suspensión: {error}.",
    },
    "menu.file.settings": {"fr": "Paramètres…", "en": "Settings…", "de": "Einstellungen…", "es": "Ajustes…"},
    "menu.language": {"fr": "Langue", "en": "Language", "de": "Sprache", "es": "Idioma"},
    "menu.language.restart_title": {
        "fr": "Redémarrage nécessaire", "en": "Restart required",
        "de": "Neustart erforderlich", "es": "Reinicio necesario",
    },
    "menu.language.restart_body": {
        "fr": "La langue a été changée. Redémarrez l'application pour que ce "
              "changement soit appliqué à l'ensemble de l'interface.",
        "en": "The language has been changed. Restart the application for "
              "this change to apply to the whole interface.",
        "de": "Die Sprache wurde geändert. Starten Sie die Anwendung neu, damit "
              "diese Änderung auf die gesamte Oberfläche angewendet wird.",
        "es": "Se ha cambiado el idioma. Reinicie la aplicación para que "
              "este cambio se aplique a toda la interfaz.",
    },

    # --- Help menu ---
    "menu.job": {"fr": "&Job", "en": "&Job", "de": "&Job", "es": "&Trabajo"},
    "menu.job.generate": {"fr": "Générer le G-Code", "en": "Generate G-Code", "de": "G-Code erzeugen",
                          "es": "Generar el G-Code"},
    "menu.job.frame": {"fr": "Cadrer", "en": "Frame", "de": "Umriss abfahren", "es": "Encuadrar"},
    "menu.job.frame_contour": {"fr": "Cadrer au plus près", "en": "Frame the outline",
                               "de": "Kontur abfahren", "es": "Encuadrar el contorno"},
    "menu.job.send": {"fr": "Envoyer au laser", "en": "Send to laser", "de": "An den Laser senden",
                      "es": "Enviar al láser"},
    "menu.job.pause": {"fr": "Pause", "en": "Pause", "de": "Pause", "es": "Pausa"},
    "menu.job.resume": {"fr": "Reprendre (après une pause ou un arrêt)", "en": "Resume (after a pause or a stop)",
                        "de": "Fortsetzen (nach Pause oder Halt)", "es": "Reanudar (tras una pausa o una parada)"},
    "menu.job.emergency_stop": {"fr": "Arrêt d'urgence", "en": "Emergency stop", "de": "Not-Halt",
                                "es": "Parada de emergencia"},
    "menu.job.emergency_stop_button": {"fr": "⛔ ARRÊT D'URGENCE", "en": "⛔ EMERGENCY STOP", "de": "⛔ NOT-HALT",
                                       "es": "⛔ PARADA DE EMERGENCIA"},
    "menu.job.emergency_stop_tip": {
        "fr": "Arrête tout de suite le graveur (F9) : le laser s'éteint et le travail est abandonné.",
        "en": "Stops the engraver immediately (F9): the laser turns off and the job is abandoned.",
        "de": "Hält den Lasergravierer sofort an (F9): Der Laser schaltet ab und der Auftrag wird abgebrochen.",
        "es": "Detiene el grabador de inmediato (F9): el láser se apaga y el trabajo se abandona.",
    },
    "status.gcode_stale": {"fr": "G-Code à régénérer", "en": "G-Code out of date", "de": "G-Code veraltet",
                           "es": "G-Code desactualizado"},
    "status.gcode_stale_tip": {
        "fr": "Des réglages ont changé depuis la génération : cliquez (ou F5) pour régénérer le G-Code.",
        "en": "Settings have changed since generation: click (or F5) to generate the G-Code again.",
        "de": "Seit der Erzeugung haben sich Einstellungen geändert: klicken (oder F5), um den G-Code neu zu erzeugen.",
        "es": "Los ajustes han cambiado desde la generación: haga clic (o F5) para volver a generar el G-Code.",
    },
    "menu.help": {"fr": "&Aide", "en": "&Help", "de": "&Hilfe", "es": "A&yuda"},
    "menu.help.version": {"fr": "Version", "en": "Version", "de": "Version", "es": "Versión"},
    "menu.help.documentation": {"fr": "Documentation", "en": "Documentation",
                                 "de": "Dokumentation", "es": "Documentación"},
    "menu.help.videos": {"fr": "Vidéos (YouTube)", "en": "Videos (YouTube)",
                         "de": "Videos (YouTube)", "es": "Vídeos (YouTube)"},
    "help.videos_open_failed": {
        "fr": "Le navigateur ne s'est pas ouvert. Les vidéos sont à l'adresse :<br>{url}",
        "en": "The web browser did not open. The videos are at:<br>{url}",
        "de": "Der Browser wurde nicht geöffnet. Die Videos finden Sie unter:<br>{url}",
        "es": "El navegador no se ha abierto. Los vídeos están en:<br>{url}",
    },
    "help.open_failed": {
        "fr": "Le navigateur ne s'est pas ouvert. La documentation est à l'adresse :<br>{url}",
        "en": "The web browser did not open. The documentation is at:<br>{url}",
        "de": "Der Browser wurde nicht geöffnet. Die Dokumentation finden Sie unter:<br>{url}",
        "es": "El navegador no se ha abierto. La documentación está en:<br>{url}",
    },
    "menu.help.about": {"fr": "À propos et soutien…", "en": "About and support…",
                        "de": "Über und Unterstützung…", "es": "Acerca de y apoyo…"},

    # --- Tabs of the settings panel ---
    "tab.machine_params": {
        "fr": "Paramètres du graveur", "en": "Engraver Settings",
        "de": "Lasergravierer-Einstellungen", "es": "Ajustes del grabador",
    },
    "tab.test_matrix": {
        "fr": "Matrice de test", "en": "Test matrix",
        "de": "Testmatrix", "es": "Matriz de prueba",
    },
    "tab.grbl_config": {
        "fr": "Configuration GRBL", "en": "GRBL Configuration",
        "de": "GRBL-Konfiguration", "es": "Configuración GRBL",
    },
    "tab.layers": {
        "fr": "Configurer", "en": "Configure",
        "de": "Konfigurieren", "es": "Configurar",
    },
    "project.autosave_failed": {
        "fr": "Sauvegarde automatique impossible : {error}", "en": "Automatic save failed: {error}",
        "de": "Automatische Sicherung nicht möglich: {error}", "es": "No se pudo realizar el guardado automático: {error}",
    },
    "ui.bidir_test_btn": {
        "fr": "Générer le test aller/retour",
        "en": "Generate forward/return test",
        "de": "Hin-/Rücklauf-Test erzeugen",
        "es": "Generar prueba de ida y vuelta",
    },

        # --- Main interface ---
    "dialog.about.license": {
        "fr": "Logiciel libre, sous licence GNU GPL v3.",
        "en": "Free software, under the GNU GPL v3 license.",
        "de": "Freie Software unter der Lizenz GNU GPL v3.",
        "es": "Software libre, bajo licencia GNU GPL v3.",
    },
    "dialog.about.reach_us": {
        "fr": "Nous joindre et soutenir le projet",
        "en": "Contact us and support the project",
        "de": "Kontakt und Unterstützung des Projekts",
        "es": "Contáctenos y apoye el proyecto",
    },
    "dialog.about.support_title": {
        "fr": "Écrire au support",
        "en": "Contact support",
        "de": "Support kontaktieren",
        "es": "Escribir al soporte",
    },
    "dialog.about.support_text": {
        "fr": "Suggestion, problème rencontré… on vous répond par e-mail.",
        "en": "A suggestion, a problem… we answer by e-mail.",
        "de": "Vorschlag, Problem… wir antworten per E-Mail.",
        "es": "Sugerencia, problema… le respondemos por correo.",
    },
    "dialog.about.copy": {
        "fr": "Copier",
        "en": "Copy",
        "de": "Kopieren",
        "es": "Copiar",
    },
    "dialog.about.copy_tip": {
        "fr": "Copier l'adresse",
        "en": "Copy the address",
        "de": "Adresse kopieren",
        "es": "Copiar la dirección",
    },
    "dialog.about.copied": {
        "fr": "Adresse copiée",
        "en": "Address copied",
        "de": "Adresse kopiert",
        "es": "Dirección copiada",
    },
    "dialog.about.write": {
        "fr": "Écrire un e-mail",
        "en": "Write an e-mail",
        "de": "E-Mail schreiben",
        "es": "Escribir un correo",
    },
    "dialog.about.community_title": {
        "fr": "Rejoindre la communauté",
        "en": "Join the community",
        "de": "Der Community beitreten",
        "es": "Unirse a la comunidad",
    },
    "dialog.about.community_text": {
        "fr": "Échangez avec les autres utilisateurs sur WhatsApp : scannez le code ou ouvrez le lien.",
        "en": "Talk with other users on WhatsApp: scan the code or open the link.",
        "de": "Tauschen Sie sich mit anderen Nutzern auf WhatsApp aus: scannen Sie den Code oder öffnen Sie den Link.",
        "es": "Hable con otros usuarios en WhatsApp: escanee el código o abra el enlace.",
    },
    "dialog.about.open_link": {
        "fr": "Ouvrir le lien",
        "en": "Open the link",
        "de": "Link öffnen",
        "es": "Abrir el enlace",
    },
    "dialog.about.coffee_title": {
        "fr": "Soutenir le projet",
        "en": "Support the project",
        "de": "Das Projekt unterstützen",
        "es": "Apoyar el proyecto",
    },
    "dialog.about.coffee_text": {
        "fr": "Si le logiciel vous est utile et que vous voulez soutenir son développement, vous pouvez offrir un café. Merci !",
        "en": "If this software is useful to you and you want to support its development, you can buy me a coffee. Thank you!",
        "de": "Wenn Ihnen die Software nützt und Sie ihre Entwicklung unterstützen möchten, können Sie mir einen Kaffee spendieren. Danke!",
        "es": "Si el programa le resulta útil y quiere apoyar su desarrollo, puede invitarme a un café. ¡Gracias!",
    },
    "dialog.about.coffee_button": {
        "fr": "Offrir un café",
        "en": "Buy me a coffee",
        "de": "Kaffee spendieren",
        "es": "Invitar a un café",
    },
    "dialog.about.close": {
        "fr": "Fermer",
        "en": "Close",
        "de": "Schließen",
        "es": "Cerrar",
    },
    "dialog.about.doc_hint": {
        "fr": "Avant d'écrire, la {documentation} (F1) répond à beaucoup de questions.",
        "en": "Before writing, the {documentation} (F1) answers many questions.",
        "de": "Bevor Sie schreiben: die {documentation} (F1) beantwortet viele Fragen.",
        "es": "Antes de escribir, la {documentation} (F1) responde a muchas preguntas.",
    },
    "dialog.about.description": {
        "fr": "Logiciel de pilotage GRBL pour graveur/découpeuse laser<br>"
              "Gravure image, découpe/gravure vectorielle, calques multi-usages.",
        "en": "GRBL control software for laser engravers/cutters<br>"
              "Image engraving, vector cutting/engraving, multi-purpose layers.",
        "de": "GRBL-Steuerungssoftware für Lasergravierer und -schneider<br>"
              "Bildgravur, Vektorschneiden/-gravieren, vielseitige Ebenen.",
        "es": "Software de control GRBL para grabadoras/cortadoras láser<br>"
              "Grabado de imágenes, corte/grabado vectorial y capas multiuso.",
    },
    # --- Projects ---
    "project.save_title": {
        "fr": "Enregistrer le projet laser",
        "en": "Save laser project",
        "de": "Laserprojekt speichern",
        "es": "Guardar proyecto láser",
    },
    "header.untitled": {
        "fr": "Sans titre", "en": "Untitled", "de": "Ohne Titel", "es": "Sin título",
    },
    "header.rename_tip": {
        "fr": "Nom du projet : cliquez pour le changer, puis Entrée pour enregistrer le projet sous ce nom",
        "en": "Project name: click to change it, then press Enter to save the project under this name",
        "de": "Projektname: zum Ändern klicken, dann mit der Eingabetaste das Projekt unter diesem Namen speichern",
        "es": "Nombre del proyecto: haga clic para cambiarlo y pulse Intro para guardar el proyecto con este nombre",
    },
    "header.pause_tip": {
        "fr": "Met en pause toutes les gravures en cours, ou les reprend toutes, depuis n'importe quelle page",
        "en": "Pause every running job, or resume them all, from any page",
        "de": "Alle laufenden Gravuren anhalten oder alle fortsetzen, von jeder Seite aus",
        "es": "Pausa todos los grabados en curso, o los reanuda todos, desde cualquier página",
    },
    "header.not_saved": {
        "fr": "Pas encore enregistré", "en": "Not saved yet", "de": "Noch nicht gespeichert",
        "es": "Aún no guardado",
    },
    "header.bed": {
        "fr": "plateau {w:g} × {h:g} mm", "en": "bed {w:g} × {h:g} mm", "de": "Arbeitsfläche {w:g} × {h:g} mm",
        "es": "área {w:g} × {h:g} mm",
    },
    "header.sheet": {
        "fr": "feuille {name}", "en": "sheet {name}", "de": "Platte {name}", "es": "hoja {name}",
    },
    "header.engravings": {
        "fr": "Gravures ({count})", "en": "Engravings ({count})", "de": "Gravuren ({count})",
        "es": "Grabados ({count})",
    },
    "header.engravings_tip": {
        "fr": "Les gravures en cours, chacune avec son avancement : choisissez-en une pour ouvrir son onglet",
        "en": "Engravings in progress, each with its progress: choose one to open its tab",
        "de": "Laufende Gravuren mit ihrem Fortschritt: Wählen Sie eine, um ihren Reiter zu öffnen",
        "es": "Grabados en curso, cada uno con su avance: elija uno para abrir su pestaña",
    },
    "header.tools": {
        "fr": "Outils ({count})", "en": "Tools ({count})", "de": "Werkzeuge ({count})",
        "es": "Herramientas ({count})",
    },
    "header.tools_tip": {
        "fr": "Les outils ouverts depuis le menu Outils : choisissez-en un pour ouvrir son onglet",
        "en": "Tools opened from the Tools menu: choose one to open its tab",
        "de": "Aus dem Menü Werkzeuge geöffnete Werkzeuge: Wählen Sie eines, um seinen Reiter zu öffnen",
        "es": "Herramientas abiertas desde el menú Herramientas: elija una para abrir su pestaña",
    },
    "header.menu": {"fr": "Menus", "en": "Menus", "de": "Menüs", "es": "Menús"},
    "header.menu_tip": {
        "fr": "Menus Fichier, Job, Outils et Aide",
        "en": "File, Job, Tools and Help menus",
        "de": "Menüs Datei, Job, Werkzeuge und Hilfe",
        "es": "Menús Archivo, Trabajo, Herramientas y Ayuda",
    },
    "drawer.fold_tip": {
        "fr": "Replier la colonne de droite", "en": "Fold the right column",
        "de": "Rechte Spalte einklappen", "es": "Plegar la columna derecha",
    },
    "drawer.unfold_tip": {
        "fr": "Déplier la colonne de droite", "en": "Unfold the right column",
        "de": "Rechte Spalte ausklappen", "es": "Desplegar la columna derecha",
    },
    "drawer.fold_left_tip": {
        "fr": "Replier la colonne de gauche", "en": "Fold the left column",
        "de": "Linke Spalte einklappen", "es": "Plegar la columna izquierda",
    },
    "drawer.unfold_left_tip": {
        "fr": "Déplier la colonne de gauche", "en": "Unfold the left column",
        "de": "Linke Spalte ausklappen", "es": "Desplegar la columna izquierda",
    },
    "header.close_step": {
        "fr": "Fermer", "en": "Close", "de": "Schließen", "es": "Cerrar",
    },
    "project.file_filter": {
        "fr": "Projets Laser Studio Pro (*.lsp *.json);;Tous les fichiers (*)",
        "en": "Laser Studio Pro projects (*.lsp *.json);;All files (*)",
        "de": "Laser-Studio-Pro-Projekte (*.lsp *.json);;Alle Dateien (*)",
        "es": "Proyectos Laser Studio Pro (*.lsp *.json);;Todos los archivos (*)",
    },
    "project.overwrite": {
        "fr": "Le projet « {name} » existe déjà. Le remplacer ?",
        "en": "The project “{name}” already exists. Replace it?",
        "de": "Das Projekt „{name}“ existiert bereits. Ersetzen?",
        "es": "El proyecto «{name}» ya existe. ¿Reemplazarlo?",
    },
    "project.save_filter": {
        "fr": "Projet Laser Studio Pro (*.lsp)",
        "en": "Laser Studio Pro project (*.lsp)",
        "de": "Laser-Studio-Pro-Projekt (*.lsp)",
        "es": "Proyecto Laser Studio Pro (*.lsp)",
    },
    "project.save_success_title": {
        "fr": "Sauvegarde",
        "en": "Save",
        "de": "Speichern",
        "es": "Guardado",
    },
    "project.save_success": {
        "fr": "Projet sauvegardé avec succès.",
        "en": "Project saved successfully.",
        "de": "Projekt erfolgreich gespeichert.",
        "es": "Proyecto guardado correctamente.",
    },
    "project.save_error": {
        "fr": "Impossible de sauvegarder le projet :\n{error}",
        "en": "Unable to save the project:\n{error}",
        "de": "Das Projekt konnte nicht gespeichert werden:\n{error}",
        "es": "No se puede guardar el proyecto:\n{error}",
    },
    "project.open_title": {
        "fr": "Ouvrir un projet laser",
        "en": "Open a laser project",
        "de": "Laserprojekt öffnen",
        "es": "Abrir proyecto láser",
    },
    "project.load_success_title": {
        "fr": "Succès",
        "en": "Success",
        "de": "Erfolg",
        "es": "Éxito",
    },
    "project.load_success": {
        "fr": "Projet chargé avec succès.",
        "en": "Project loaded successfully.",
        "de": "Projekt erfolgreich geladen.",
        "es": "Proyecto cargado correctamente.",
    },
    "project.image_too_large": {
        "fr": "image du projet trop grande ({width} x {height} pixels)",
        "en": "project image too large ({width} x {height} pixels)",
        "de": "Bild des Projekts zu groß ({width} x {height} Pixel)",
        "es": "imagen del proyecto demasiado grande ({width} x {height} píxeles)",
    },
    "project.load_error": {
        "fr": "Échec du chargement du projet :\n{error}",
        "en": "Failed to load the project:\n{error}",
        "de": "Das Projekt konnte nicht geladen werden:\n{error}",
        "es": "Error al cargar el proyecto:\n{error}",
    },
    "project.no_recent": {
        "fr": "(aucun)",
        "en": "(none)",
        "de": "(keine)",
        "es": "(ninguno)",
    },
    "project.autosave_recovery_title": {
        "fr": "Récupération de session",
        "en": "Session Recovery",
        "de": "Sitzungswiederherstellung",
        "es": "Recuperación de sesión",
    },
    "project.autosave_recovery_body": {
        "fr": "Une sauvegarde automatique d'une session précédente a été trouvée "
              "(probablement suite à une fermeture inattendue).\n\n"
              "Voulez-vous la récupérer ?",
        "en": "An automatic save from a previous session was found "
              "(probably after an unexpected shutdown).\n\n"
              "Would you like to recover it?",
        "de": "Eine automatische Sicherung einer vorherigen Sitzung wurde gefunden "
              "(wahrscheinlich nach einem unerwarteten Beenden).\n\n"
              "Möchten Sie sie wiederherstellen?",
        "es": "Se encontró un guardado automático de una sesión anterior "
              "(probablemente después de un cierre inesperado).\n\n"
              "¿Quiere recuperarlo?",
    },
    "ui.window_title": {
        "fr": "Laser Studio Pro — contrôleur GRBL", "en": "Laser Studio Pro — GRBL controller",
        "de": "Laser Studio Pro — GRBL-Steuerung", "es": "Laser Studio Pro — controlador GRBL",
    },
    "project.unsaved_title": {
        "fr": "Projet modifié", "en": "Project modified", "de": "Projekt geändert", "es": "Proyecto modificado",
    },
    "project.unsaved_body": {
        "fr": "Le projet a des modifications non enregistrées. Voulez-vous l'enregistrer ?",
        "en": "The project has unsaved changes. Do you want to save it?",
        "de": "Das Projekt enthält nicht gespeicherte Änderungen. Möchten Sie es speichern?",
        "es": "El proyecto tiene cambios sin guardar. ¿Desea guardarlo?",
    },
    "ui.about_title": {
        "fr": "À propos et soutien",
        "en": "About and support",
        "de": "Über und Unterstützung",
        "es": "Acerca de y apoyo",
    },
    "ui.community_qr_name": {
        "fr": "QR code de la communauté WhatsApp",
        "en": "WhatsApp community QR code",
        "de": "QR-Code der WhatsApp-Community",
        "es": "Código QR de la comunidad de WhatsApp",
    },
    "ui.banner_unreadable": {
        "fr": "(Image trouvée mais illisible : {path})",
        "en": "(Image found but unreadable: {path})",
        "de": "(Bild gefunden, aber nicht lesbar: {path})",
        "es": "(Se encontró la imagen pero no se pudo leer: {path})",
    },
    "ui.banner_missing": {
        "fr": "(Bannière introuvable, cherchée ici :\n{paths})",
        "en": "(Banner not found, searched here:\n{paths})",
        "de": "(Banner nicht gefunden, gesucht in:\n{paths})",
        "es": "(No se encontró el banner, buscado aquí:\n{paths})",
    },
    "ui.tab_vector_editor": {
        "fr": "Préparer",
        "en": "Prepare",
        "de": "Vorbereiten",
        "es": "Preparar",
    },
    "ui.tab_2d_preview": {
        "fr": "Graver",
        "en": "Engrave",
        "de": "Gravieren",
        "es": "Grabar",
    },
    "ui.selection_props_box": {
        "fr": "Propriétés de l'objet sélectionné",
        "en": "Selected Object Properties",
        "de": "Eigenschaften des ausgewählten Objekts",
        "es": "Propiedades del objeto seleccionado",
    },
    "ui.no_selection_label": {
        "fr": "Aucune sélection",
        "en": "No selection",
        "de": "Keine Auswahl",
        "es": "Ninguna selección",
    },
    "common.save": {"fr": "Enregistrer", "en": "Save", "de": "Speichern", "es": "Guardar"},
    "macros.discard": {
        "fr": "Annuler les modifications",
        "en": "Discard changes",
        "de": "Änderungen verwerfen",
        "es": "Descartar los cambios",
    },
    "common.cancel": {
        "fr": "Annuler",
        "en": "Cancel",
        "de": "Abbrechen",
        "es": "Cancelar",
    },
    "ui.unlock_alarm": {
        "fr": "🔓 Déverrouiller ($X)", "en": "🔓 Unlock ($X)",
        "de": "🔓 Entsperren ($X)", "es": "🔓 Desbloquear ($X)",
    },
    "ui.zero_work": {
        "fr": "Placer l'origine ici : la tête devient le point 0:0 du travail (G92 X0 Y0)",
        "en": "Set origin here: the head becomes the job's 0:0 point (G92 X0 Y0)",
        "de": "Ursprung hier setzen: der Kopf wird zum Punkt 0:0 des Auftrags (G92 X0 Y0)",
        "es": "Fijar el origen aquí: el cabezal pasa a ser el punto 0:0 del trabajo (G92 X0 Y0)",
    },
    "ui.go_zero": {
        "fr": "Aller à l'origine (G0 X0 Y0)",
        "en": "Go to origin (G0 X0 Y0)",
        "de": "Zum Ursprung fahren (G0 X0 Y0)",
        "es": "Ir al origen (G0 X0 Y0)",
    },
    "ui.pause": {
        "fr": "Pause (F7)",
        "en": "Pause (F7)",
        "de": "Pause (F7)",
        "es": "Pausa (F7)",
    },
    "ui.resume": {
        "fr": "Reprendre : après une pause (~), ou le job interrompu là où il s'est arrêté (F8)",
        "en": "Resume: after a pause (~), or the interrupted job where it stopped (F8)",
        "de": "Fortsetzen: nach einer Pause (~) oder den unterbrochenen Job dort, wo er angehalten hat (F8)",
        "es": "Reanudar: tras una pausa (~), o el trabajo interrumpido donde se detuvo (F8)",
    },
    "ui.reset": {
        "fr": "Reset GRBL",
        "en": "Reset GRBL",
        "de": "GRBL-Reset",
        "es": "Reset GRBL",
    },
    "ui.kill": {
        "fr": "Arrêt d'urgence (F9)",
        "en": "Emergency stop (F9)",
        "de": "Not-Halt (F9)",
        "es": "Parada de emergencia (F9)",
    },
    "ui.frame": {
        "fr": "Cadrer : rectangle autour du job, laser à 0,5 % pour voir le parcours (F6)",
        "en": "Frame: rectangle around the job, laser at 0.5% to see the path (F6)",
        "de": "Umriss: Rechteck um den Job, Laser auf 0,5 %, um den Weg zu sehen (F6)",
        "es": "Encuadrar: rectángulo alrededor del trabajo, láser al 0,5 % para ver el recorrido (F6)",
    },
    "ui.send_to_laser": {
        "fr": "Envoyer au laser (Ctrl+Entrée)",
        "en": "Send to laser (Ctrl+Enter)",
        "de": "An den Laser senden (Strg+Eingabe)",
        "es": "Enviar al láser (Ctrl+Intro)",
    },
    "ui.repeat_last_job": {
        "fr": "Répéter le dernier job", "en": "Repeat last job",
        "de": "Letzten Job wiederholen", "es": "Repetir el último trabajo",
    },
    "ui.frame_contour": {
        "fr": "Cadrer au plus près : le tour réel de la gravure et de la découpe, laser à 0,5 % (Maj+F6)",
        "en": "Frame the outline: the real outline of the engraving and cut, laser at 0.5% (Shift+F6)",
        "de": "Kontur abfahren: der echte Umriss von Gravur und Schnitt, Laser auf 0,5 % (Umschalt+F6)",
        "es": "Encuadrar el contorno: el contorno real del grabado y del corte, láser al 0,5 % (Mayús+F6)",
    },
    "ui.point_center": {
        "fr": "Centre de la gravure : laser à 0,5 % pendant 30 s au plus, immobile au centre de la gravure et de la "
              "découpe, en X et en Y (recliquer pour l'éteindre)",
        "en": "Centre of the job: laser at 0.5% for up to 30 s, still at the centre of the engraving and cut, in X "
              "and Y (click again to switch it off)",
        "de": "Mitte des Jobs: Laser auf 0,5 % für höchstens 30 s, ruhend in der Mitte von Gravur und Schnitt, in X "
              "und Y (erneut klicken zum Ausschalten)",
        "es": "Centro del trabajo: láser al 0,5 % durante 30 s como máximo, quieto en el centro del grabado y del "
              "corte, en X y en Y (volver a pulsar para apagarlo)",
    },
    "frame.title": {"fr": "Cadrage", "en": "Framing", "de": "Umriss", "es": "Encuadre"},
    "frame.need_gcode": {
        "fr": "Générez d'abord le G-Code : le cadrage au plus près fait le tour de ce qui sera vraiment gravé.",
        "en": "Generate the G-Code first: framing the outline goes round what will really be engraved.",
        "de": "Zuerst den G-Code erzeugen: Die Kontur folgt dem, was wirklich graviert wird.",
        "es": "Genere primero el G-Code: el encuadre del contorno recorre lo que realmente se grabará.",
    },
    "ui.resume_job": {
        "fr": "⏩ Reprendre le job interrompu là où il s'est arrêté",
        "en": "⏩ Resume the interrupted job where it stopped",
        "de": "⏩ Unterbrochenen Job dort fortsetzen, wo er angehalten hat",
        "es": "⏩ Reanudar el trabajo interrumpido donde se detuvo",
    },
    "ui.burn_progress": {
        "fr": "Gravure : {pct}%",
        "en": "Engraving: {pct}%",
        "de": "Gravur: {pct}%",
        "es": "Grabado: {pct}%",
    },
    "ui.generated_console_label": {
        "fr": "Console / G-Code généré :",
        "en": "Console / generated G-Code:",
        "de": "Konsole / generierter G-Code:",
        "es": "Consola / G-Code generado:",
    },
    "ui.tab_console_gcode": {
        "fr": "Console / G-Code",
        "en": "Console / G-Code",
        "de": "Konsole / G-Code",
        "es": "Consola / G-Code",
    },
    "ui.tab_job_queue": {
        "fr": "File d'attente",
        "en": "Job Queue",
        "de": "Warteschlange",
        "es": "Cola de trabajos",
    },
    "ui.gen_test_matrix": {
        "fr": "GÉNÉRER MATRICE DE TEST",
        "en": "GENERATE TEST MATRIX",
        "de": "TESTMATRIX GENERIEREN",
        "es": "GENERAR MATRIZ DE PRUEBA",
    },
    "matrix.online": {
        "fr": "Autres tests en ligne (MGL)…",
        "en": "More tests online (MGL)…",
        "de": "Weitere Tests online (MGL)…",
        "es": "Más pruebas en línea (MGL)…",
    },
    "matrix.online_tip": {
        "fr": "Ouvre dans le navigateur le multi-générateur de Kpc29Laser : puissance et vitesse, coupe, kerf, "
              "profondeur, grille de placement. Site indépendant de Laser Studio Pro.",
        "en": "Opens the Kpc29Laser multi-generator in the browser: power and speed, cutting, kerf, depth, placement "
              "grid. Website independent of Laser Studio Pro.",
        "de": "Öffnet den Multi-Generator von Kpc29Laser im Browser: Leistung und Geschwindigkeit, Schnitt, Kerf, "
              "Tiefe, Platzierungsraster. Von Laser Studio Pro unabhängige Website.",
        "es": "Abre en el navegador el multigenerador de Kpc29Laser: potencia y velocidad, corte, kerf, profundidad, "
              "cuadrícula de colocación. Sitio independiente de Laser Studio Pro.",
    },
    "matrix.online_beta": {
        "fr": "Autres tests en ligne (MGL) – version bêta…",
        "en": "More tests online (MGL) – beta version…",
        "de": "Weitere Tests online (MGL) – Beta-Version…",
        "es": "Más pruebas en línea (MGL) – versión beta…",
    },
    "matrix.online_beta_tip": {
        "fr": "Ouvre dans le navigateur la prochaine version du multi-générateur de Kpc29Laser, qui propose "
              "Laser Studio Pro. Version bêta : encore en essai, des erreurs sont possibles.",
        "en": "Opens the next version of the Kpc29Laser multi-generator in the browser, which offers Laser Studio "
              "Pro. Beta version: still being tested, errors are possible.",
        "de": "Öffnet im Browser die nächste Version des Multi-Generators von Kpc29Laser, die Laser Studio Pro "
              "anbietet. Beta-Version: noch in Erprobung, Fehler sind möglich.",
        "es": "Abre en el navegador la próxima versión del multigenerador de Kpc29Laser, que ofrece Laser Studio "
              "Pro. Versión beta: aún en pruebas, puede haber errores.",
    },
    "matrix.online_note": {
        "fr": "Sur le site, choisissez LaserGRBL (ou Laser Studio Pro dans la bêta) et téléchargez le fichier .nc, puis Fichier › Importer un G-Code "
              "existant. Ses puissances vont de 0 à 1000 : le S-Max de la machine doit être 1000.",
        "en": "On the website, choose LaserGRBL (or Laser Studio Pro in the beta) and download the .nc file, then File › Import Existing G-Code. Its "
              "powers go from 0 to 1000: the S-Max of the machine must be 1000.",
        "de": "Auf der Website LaserGRBL (oder in der Beta Laser Studio Pro) wählen und die .nc-Datei herunterladen, dann Datei › Vorhandenen G-Code "
              "importieren. Die Leistungen reichen von 0 bis 1000: Der S-Max der Maschine muss 1000 sein.",
        "es": "En el sitio, elija LaserGRBL (o Laser Studio Pro en la beta) y descargue el archivo .nc; después, Archivo › Importar G-Code existente. "
              "Sus potencias van de 0 a 1000: el S-Max de la máquina debe ser 1000.",
    },
    "matrix.online_open_failed": {
        "fr": "Le navigateur ne s'est pas ouvert. Le générateur de tests est à l'adresse :<br>{url}",
        "en": "The web browser did not open. The test generator is at:<br>{url}",
        "de": "Der Browser wurde nicht geöffnet. Den Testgenerator finden Sie unter:<br>{url}",
        "es": "El navegador no se ha abierto. El generador de pruebas está en:<br>{url}",
    },
    "ui.test_mode": {
        "fr": "Mode de test :",
        "en": "Test mode:",
        "de": "Testmodus:",
        "es": "Modo de prueba:",
    },
    "ui.support_button_tooltip": {
        "fr": "Soutenir le développement ☕",
        "en": "Support development ☕",
        "de": "Entwicklung unterstützen ☕",
        "es": "Apoyar el desarrollo ☕",
    },
    "splash.initializing": {
        "fr": "Initialisation de Laser Studio Pro…",
        "en": "Initializing Laser Studio Pro…",
        "de": "Laser Studio Pro wird initialisiert…",
        "es": "Inicializando Laser Studio Pro…",
    },
    "splash.ready": {
        "fr": "Prêt !",
        "en": "Ready!",
        "de": "Bereit!",
        "es": "¡Listo!",
    },

    "startup.safety.title": {
        "fr": "Avertissement de sécurité",
        "en": "Safety warning",
        "de": "Sicherheitshinweis",
        "es": "Advertencia de seguridad",
    },
    "startup.safety.body": {
        "fr": "Un graveur laser est une machine dangereuse qui ne doit jamais fonctionner sans surveillance.",
        "en": "A laser engraver is a dangerous machine and must never run unattended.",
        "de": "Ein Lasergravierer ist eine gefährliche Maschine und darf niemals unbeaufsichtigt laufen.",
        "es": "Un grabador láser es una máquina peligrosa y nunca debe funcionar sin supervisión.",
    },
    "startup.safety.detail": {
        "fr": "L'utilisateur reste seul responsable des fichiers envoyés à sa machine.",
        "en": "You remain solely responsible for the files sent to your machine.",
        "de": "Sie bleiben allein verantwortlich für die Dateien, die an Ihre Maschine gesendet werden.",
        "es": "El usuario es el único responsable de los archivos enviados a su máquina.",
    },
    "startup.safety.dont_show": {
        "fr": "Ne plus afficher à chaque démarrage (rappel tous les {n} démarrages)",
        "en": "Don't show at every startup (reminder every {n} startups)",
        "de": "Nicht bei jedem Start anzeigen (Erinnerung alle {n} Starts)",
        "es": "No mostrar en cada inicio (recordatorio cada {n} inicios)",
    },
    "startup.safety.ok": {
        "fr": "OK",
        "en": "OK",
        "de": "OK",
        "es": "Aceptar",
    },
    "startup.safety.cancel": {
        "fr": "Annuler",
        "en": "Cancel",
        "de": "Abbrechen",
        "es": "Cancelar",
    },

    # --- Camera (bed alignment) ---
    "menu.tools.camera_live": {
        "fr": "Vue caméra en direct…",
        "en": "Live camera view…",
        "de": "Live-Kameraansicht…",
        "es": "Vista de cámara en directo…",
    },
    "menu.tools.camera": {
        "fr": "Caméra…",
        "en": "Camera…",
        "de": "Kamera…",
        "es": "Cámara…",
    },
    "ui.zoom_in_tip": {"fr": "Zoom avant (Ctrl++)", "en": "Zoom in (Ctrl++)", "de": "Vergrößern (Strg++)",
                       "es": "Acercar (Ctrl++)"},
    "ui.zoom_out_tip": {"fr": "Zoom arrière (Ctrl+-)", "en": "Zoom out (Ctrl+-)", "de": "Verkleinern (Strg+-)",
                        "es": "Alejar (Ctrl+-)"},
    # --- Durations (i18n/durations.py) ---
    "time.seconds": {"fr": "{s} s", "en": "{s} s", "de": "{s} s", "es": "{s} s"},
    "time.minutes": {"fr": "{m} min {s:02d} s", "en": "{m} min {s:02d} s", "de": "{m} min {s:02d} s",
                     "es": "{m} min {s:02d} s"},
    "time.hours": {"fr": "{h} h {m:02d} min", "en": "{h} h {m:02d} min", "de": "{h} Std. {m:02d} min",
                   "es": "{h} h {m:02d} min"},
    "view.move": {
        "fr": "Déplacer",
        "en": "Move",
        "de": "Verschieben",
        "es": "Mover",
    },
    "view.reset": {
        "fr": "Réinitialiser la vue",
        "en": "Reset view",
        "de": "Ansicht zurücksetzen",
        "es": "Restablecer la vista",
    },
    "png2svg.no_svg_widget": {
        "fr": "Aperçu SVG indisponible (module PyQt6.QtSvgWidgets absent)",
        "en": "SVG preview unavailable (PyQt6.QtSvgWidgets module missing)",
        "de": "SVG-Vorschau nicht verfügbar (Modul PyQt6.QtSvgWidgets fehlt)",
        "es": "Vista previa SVG no disponible (falta el módulo PyQt6.QtSvgWidgets)",
    },
    "menu.help.search": {
        "fr": "Rechercher une action…", "en": "Find an action…", "de": "Aktion suchen…", "es": "Buscar una acción…",
    },
    # --- Action search (F3) ---
    "search.placeholder": {
        "fr": "Nom d'une action ou d'un réglage", "en": "Name of an action or a setting",
        "de": "Name einer Aktion oder Einstellung", "es": "Nombre de una acción o de un ajuste",
    },
    "search.results": {"fr": "Résultats", "en": "Results", "de": "Ergebnisse", "es": "Resultados"},
    "search.actions": {"fr": "Actions", "en": "Actions", "de": "Aktionen", "es": "Acciones"},
    "search.settings": {"fr": "Réglages", "en": "Settings", "de": "Einstellungen", "es": "Ajustes"},
    "search.nothing": {
        "fr": "Rien de ce nom. Essayez un autre mot.", "en": "Nothing by that name. Try another word.",
        "de": "Nichts unter diesem Namen. Versuchen Sie ein anderes Wort.",
        "es": "Nada con ese nombre. Pruebe con otra palabra.",
    },
    "search.keys": {
        "fr": "Flèches : choisir · Échap : fermer · Ouvrir : F3 ou Ctrl+Maj+P",
        "en": "Arrows: choose · Esc: close · Open: F3 or Ctrl+Shift+P",
        "de": "Pfeile: auswählen · Esc: schließen · Öffnen: F3 oder Strg+Umschalt+P",
        "es": "Flechas: elegir · Esc: cerrar · Abrir: F3 o Ctrl+Mayús+P",
    },
    "search.hint_run": {"fr": "Entrée : lancer", "en": "Enter: run", "de": "Enter: ausführen", "es": "Intro: ejecutar"},
    "search.hint_show": {
        "fr": "Entrée : montrer où c'est, sans l'actionner", "en": "Enter: show where it is, without running it",
        "de": "Enter: zeigen, wo es ist, ohne es auszulösen", "es": "Intro: mostrar dónde está, sin activarlo",
    },
    "search.hint_impossible": {
        "fr": "Impossible pour l'instant", "en": "Not possible right now",
        "de": "Im Moment nicht möglich", "es": "No es posible por ahora",
    },
    "search.refused": {
        "fr": "« {name} » : {reason}", "en": "“{name}”: {reason}", "de": "„{name}“: {reason}", "es": "«{name}»: {reason}",
    },
    # Words of close meaning: groups separated by "|". A typed word also finds the actions named with the others.
    "search.synonyms": {
        "fr": "lancer démarrer graver envoyer laser | couper découper trancher ciseaux diviser | supprimer effacer "
              "enlever retirer | annuler défaire | refaire rétablir | générer calculer créer | connecter brancher port "
              "usb | origine homing zéro | réglages paramètres options préférences configuration | grouper regrouper "
              "assembler | pivoter tourner rotation | miroir retourner symétrie | dupliquer copier répéter | "
              "agrandir redimensionner taille échelle | déplacer bouger mouvements | arrêt stop arrêter | union "
              "souder fusionner réunir | image photo | imbrication ranger disposer nesting | durée temps estimer | "
              "noeuds points | trait ligne | police texte | aide documentation guide | sombre clair thème couleurs",
        "en": "launch start engrave send laser | cut split scissors divide | delete remove erase clear | undo revert | "
              "redo restore | generate compute create | connect plug port usb | origin homing zero | settings "
              "preferences options configuration | group combine | rotate turn rotation | mirror flip | duplicate copy "
              "repeat | resize scale size | move jog | stop emergency | union weld merge | image photo picture | "
              "nesting arrange | duration time estimate | nodes points | line stroke | font text | help documentation "
              "guide | dark light theme colours",
        "de": "starten gravieren senden laser | schneiden trennen schere teilen | löschen entfernen | rückgängig "
              "widerrufen | wiederholen wiederherstellen | erzeugen berechnen erstellen generieren | verbinden port "
              "usb | ursprung homing nullpunkt referenzfahrt | einstellungen optionen konfiguration | gruppieren "
              "kombinieren | drehen rotation | spiegeln spiegelung | duplizieren kopieren | größe skalieren | "
              "bewegen verschieben bewegungen | stopp not-aus anhalten | vereinigung verschmelzen verschweißen | bild "
              "foto | verschachtelung anordnen nesting | dauer zeit schätzen | knoten punkte | linie strich | schrift "
              "text | hilfe dokumentation | dunkel hell thema design farben",
        "es": "lanzar iniciar grabar enviar láser | cortar dividir tijeras | eliminar borrar quitar suprimir | "
              "deshacer anular | rehacer restablecer | generar calcular crear | conectar puerto usb | origen homing "
              "cero | ajustes parámetros opciones configuración preferencias | agrupar combinar | girar rotar "
              "rotación | espejo voltear simetría | duplicar copiar repetir | redimensionar tamaño escala | mover "
              "desplazar movimientos | parada parar emergencia | unión soldar fusionar | imagen foto | anidado "
              "ordenar nesting | duración tiempo estimar | nodos puntos | línea trazo | fuente texto | ayuda "
              "documentación guía | oscuro claro tema colores",
    },
    "search.place.steps": {"fr": "Étapes", "en": "Steps", "de": "Schritte", "es": "Etapas"},
    "search.place.image_tabs": {
        "fr": "Relief, Séparation, Vectorisation", "en": "Relief, Separation, Vectorization",
        "de": "Relief, Trennung, Vektorisierung", "es": "Relieve, Separación, Vectorización",
    },
    "search.place.context": {"fr": "clic droit", "en": "right click", "de": "Rechtsklick", "es": "clic derecho"},
    "search.place.keyboard": {"fr": "clavier", "en": "keyboard", "de": "Tastatur", "es": "teclado"},
    "search.place.tools": {
        "fr": "outils de dessin", "en": "drawing tools", "de": "Zeichenwerkzeuge", "es": "herramientas de dibujo",
    },
    "search.place.edit_bar": {
        "fr": "barre d'édition", "en": "edit bar", "de": "Bearbeitungsleiste", "es": "barra de edición",
    },
    "search.place.shift_click": {
        "fr": "Maj + clic (groupe modifiable)", "en": "Shift + click (editable group)",
        "de": "Umschalt + Klick (bearbeitbare Gruppe)", "es": "Mayús + clic (grupo editable)",
    },
    "search.place.node_bar": {
        "fr": "barre des nœuds", "en": "node bar", "de": "Knotenleiste", "es": "barra de nodos",
    },
    "search.place.top_row": {
        "fr": "en haut du dessin", "en": "above the drawing", "de": "über der Zeichnung", "es": "encima del dibujo",
    },
    "search.cmd.copy": {"fr": "Copier", "en": "Copy", "de": "Kopieren", "es": "Copiar"},
    "search.cmd.cut": {
        "fr": "Couper (vers le presse-papiers)", "en": "Cut (to the clipboard)",
        "de": "Ausschneiden (in die Zwischenablage)", "es": "Cortar (al portapapeles)",
    },
    "search.cmd.paste": {"fr": "Coller", "en": "Paste", "de": "Einfügen", "es": "Pegar"},
    "search.cmd.paste_in_place": {
        "fr": "Coller sur place", "en": "Paste in place", "de": "An Ort und Stelle einfügen", "es": "Pegar en el sitio",
    },
    "search.cmd.select_next": {
        "fr": "Choisir l'objet suivant", "en": "Select the next object", "de": "Nächstes Objekt auswählen",
        "es": "Seleccionar el objeto siguiente",
    },
    "search.cmd.select_previous": {
        "fr": "Choisir l'objet précédent", "en": "Select the previous object", "de": "Vorheriges Objekt auswählen",
        "es": "Seleccionar el objeto anterior",
    },
    "search.cmd.zoom_plate": {
        "fr": "Voir tout le plateau", "en": "Show the whole bed", "de": "Ganzes Bett anzeigen",
        "es": "Ver toda la cama",
    },
    "search.cmd.align_center": {
        "fr": "Centrer en largeur et en hauteur", "en": "Centre horizontally and vertically",
        "de": "Waagerecht und senkrecht zentrieren", "es": "Centrar en horizontal y vertical",
    },
    "search.cmd.rotate_step_ccw": {
        "fr": "Pivoter de 15° vers la gauche", "en": "Rotate 15° to the left", "de": "Um 15° nach links drehen",
        "es": "Girar 15° a la izquierda",
    },
    "search.cmd.rotate_step_cw": {
        "fr": "Pivoter de 15° vers la droite", "en": "Rotate 15° to the right", "de": "Um 15° nach rechts drehen",
        "es": "Girar 15° a la derecha",
    },
    "search.why.unavailable": {
        "fr": "impossible pour l'instant", "en": "not possible right now", "de": "im Moment nicht möglich",
        "es": "no es posible por ahora",
    },
    "search.why.no_gcode": {
        "fr": "aucun G-Code calculé", "en": "no G-Code generated yet", "de": "noch kein G-Code berechnet",
        "es": "ningún G-Code generado",
    },
    "search.why.no_tab_image": {
        "fr": "aucune image dans l'onglet affiché", "en": "no image in the current tab",
        "de": "kein Bild im angezeigten Tab", "es": "ninguna imagen en la pestaña actual",
    },
    "search.why.no_image": {
        "fr": "aucune image choisie", "en": "no image selected", "de": "kein Bild ausgewählt",
        "es": "ninguna imagen seleccionada",
    },
    "search.why.no_selection": {
        "fr": "aucun objet choisi", "en": "nothing selected", "de": "kein Objekt ausgewählt",
        "es": "ningún objeto seleccionado",
    },
    "search.why.two": {
        "fr": "choisissez au moins deux objets", "en": "select at least two objects",
        "de": "wählen Sie mindestens zwei Objekte aus", "es": "seleccione al menos dos objetos",
    },
    "search.why.three": {
        "fr": "choisissez au moins trois objets", "en": "select at least three objects",
        "de": "wählen Sie mindestens drei Objekte aus", "es": "seleccione al menos tres objetos",
    },
    "search.why.not_for_selection": {
        "fr": "ne s'applique pas aux objets choisis", "en": "does not apply to the selected objects",
        "de": "gilt nicht für die ausgewählten Objekte", "es": "no se aplica a los objetos seleccionados",
    },
    "search.why.empty": {
        "fr": "le dessin est vide", "en": "the drawing is empty", "de": "die Zeichnung ist leer",
        "es": "el dibujo está vacío",
    },
    "search.why.editing": {
        "fr": "terminez d'abord la modification en cours", "en": "finish the current edit first",
        "de": "beenden Sie zuerst die laufende Bearbeitung", "es": "termine primero la modificación en curso",
    },
    "search.why.no_undo": {
        "fr": "rien à annuler", "en": "nothing to undo", "de": "nichts rückgängig zu machen", "es": "nada que deshacer",
    },
    "search.why.no_redo": {
        "fr": "rien à refaire", "en": "nothing to redo", "de": "nichts zu wiederholen", "es": "nada que rehacer",
    },
    "search.why.no_clipboard": {
        "fr": "rien à coller", "en": "nothing to paste", "de": "nichts zum Einfügen", "es": "nada que pegar",
    },
    "search.why.no_locked": {
        "fr": "aucun objet verrouillé", "en": "no locked object", "de": "kein gesperrtes Objekt",
        "es": "ningún objeto bloqueado",
    },
    "search.why.nodes": {
        "fr": "pendant l'édition des nœuds seulement", "en": "only while editing nodes",
        "de": "nur beim Bearbeiten der Knoten", "es": "solo durante la edición de nodos",
    },
    "search.why.pick_node": {
        "fr": "choisissez d'abord les nœuds ou le segment qui conviennent", "en": "select suitable nodes or a segment first",
        "de": "wählen Sie zuerst passende Knoten oder ein Segment aus",
        "es": "seleccione primero los nodos o el segmento adecuados",
    },
    "search.why.sketch": {
        "fr": "dans un croquis ouvert seulement", "en": "only in an open sketch", "de": "nur in einer offenen Skizze",
        "es": "solo en un croquis abierto",
    },
    "search.why.measure": {
        "fr": "mesurez d'abord une longueur", "en": "measure a length first", "de": "messen Sie zuerst eine Länge",
        "es": "mida primero una longitud",
    },
    "search.why.disconnected": {
        "fr": "graveur non connecté", "en": "engraver not connected", "de": "Lasergravierer nicht verbunden",
        "es": "grabador no conectado",
    },
    "search.why.alarm": {
        "fr": "graveur en alarme", "en": "engraver in alarm", "de": "Lasergravierer im Alarmzustand",
        "es": "grabador en alarma",
    },
    "search.why.unresponsive": {
        "fr": "le graveur ne répond pas", "en": "the engraver does not respond", "de": "der Lasergravierer reagiert nicht",
        "es": "el grabador no responde",
    },
    "search.why.busy": {
        "fr": "graveur occupé", "en": "engraver busy", "de": "Lasergravierer beschäftigt", "es": "grabador ocupado",
    },
    "menu.help.first_steps": {
        "fr": "Premiers pas…",
        "en": "First steps…",
        "de": "Erste Schritte…",
        "es": "Primeros pasos…",
    },
    "menu.help.diagnostic": {
        "fr": "Journal de diagnostic…",
        "en": "Diagnostic log…",
        "de": "Diagnoseprotokoll…",
        "es": "Registro de diagnóstico…",
    },
    "diagnostic.title": {
        "fr": "Journal de diagnostic",
        "en": "Diagnostic log",
        "de": "Diagnoseprotokoll",
        "es": "Registro de diagnóstico",
    },
    "diagnostic.intro": {
        "fr": "Ce journal décrit votre installation, le lancement du logiciel et les essais de connexion au "
              "graveur. En cas de problème, cliquez sur « Copier » et collez le texte dans votre message au "
              "support. Il ne contient ni vos dessins ni vos fichiers.",
        "en": "This log describes your installation, how the software started and the attempts to connect to "
              "the engraver. If something goes wrong, click “Copy” and paste the text into your message to "
              "support. It contains neither your drawings nor your files.",
        "de": "Dieses Protokoll beschreibt Ihre Installation, den Programmstart und die Verbindungsversuche "
              "zum Lasergravierer. Klicken Sie bei einem Problem auf „Kopieren“ und fügen Sie den Text in Ihre "
              "Nachricht an den Support ein. Es enthält weder Ihre Zeichnungen noch Ihre Dateien.",
        "es": "Este registro describe su instalación, el arranque del programa y los intentos de conexión con "
              "el grabador. Si hay un problema, haga clic en «Copiar» y pegue el texto en su mensaje al "
              "soporte. No contiene sus dibujos ni sus archivos.",
    },
    "diagnostic.refresh": {
        "fr": "Actualiser",
        "en": "Refresh",
        "de": "Aktualisieren",
        "es": "Actualizar",
    },
    "diagnostic.copy": {
        "fr": "Copier",
        "en": "Copy",
        "de": "Kopieren",
        "es": "Copiar",
    },
    "diagnostic.copied": {
        "fr": "Journal copié : collez-le dans votre message.",
        "en": "Log copied: paste it into your message.",
        "de": "Protokoll kopiert: Fügen Sie es in Ihre Nachricht ein.",
        "es": "Registro copiado: péguelo en su mensaje.",
    },
    "diagnostic.close": {
        "fr": "Fermer",
        "en": "Close",
        "de": "Schließen",
        "es": "Cerrar",
    },
    "diagnostic.system": {
        "fr": "Système : {value}", "en": "System: {value}",
        "de": "System: {value}", "es": "Sistema: {value}",
    },
    "diagnostic.package": {
        "fr": "Paquet : {value}", "en": "Package: {value}",
        "de": "Paket: {value}", "es": "Paquete: {value}",
    },
    "diagnostic.package_frozen": {
        "fr": "exécutable autonome", "en": "standalone executable",
        "de": "eigenständige Programmdatei", "es": "ejecutable autónomo",
    },
    "diagnostic.package_sources": {
        "fr": "sources ou paquet Python", "en": "sources or Python package",
        "de": "Quellcode oder Python-Paket", "es": "código fuente o paquete Python",
    },
    "diagnostic.program": {
        "fr": "Programme : {value}", "en": "Program: {value}",
        "de": "Programm: {value}", "es": "Programa: {value}",
    },
    "diagnostic.data": {
        "fr": "Données : {value}", "en": "Data: {value}",
        "de": "Daten: {value}", "es": "Datos: {value}",
    },
    "diagnostic.system_language": {
        "fr": "Langue du système : {value}", "en": "System language: {value}",
        "de": "Systemsprache: {value}", "es": "Idioma del sistema: {value}",
    },
    "diagnostic.options": {
        "fr": "Options : {value}", "en": "Options: {value}",
        "de": "Optionen: {value}", "es": "Opciones: {value}",
    },
    "diagnostic.no_option": {
        "fr": "aucune", "en": "none",
        "de": "keine", "es": "ninguna",
    },
    "error_report.title": {
        "fr": "Erreur inattendue",
        "en": "Unexpected error",
        "de": "Unerwarteter Fehler",
        "es": "Error inesperado",
    },
    "error_report.text": {
        "fr": "Une erreur inattendue est survenue. Laser Studio Pro continue de fonctionner, mais enregistrez "
              "votre travail par précaution. « Copier le rapport » copie la description de l'erreur : collez-la "
              "dans votre message au support.",
        "en": "An unexpected error occurred. Laser Studio Pro keeps running, but save your work to be safe. "
              "“Copy report” copies the description of the error: paste it into your message to support.",
        "de": "Ein unerwarteter Fehler ist aufgetreten. Laser Studio Pro läuft weiter, speichern Sie Ihre Arbeit "
              "aber vorsichtshalber. „Bericht kopieren“ kopiert die Fehlerbeschreibung: Fügen Sie sie in Ihre "
              "Nachricht an den Support ein.",
        "es": "Se ha producido un error inesperado. Laser Studio Pro sigue funcionando, pero guarde su trabajo "
              "por precaución. «Copiar el informe» copia la descripción del error: péguela en su mensaje al "
              "soporte.",
    },
    "error_report.previous_crash": {
        "fr": "Laser Studio Pro s'est fermé brutalement lors de la dernière utilisation. « Copier le rapport » "
              "copie ce qui a été enregistré : collez-le dans votre message au support.",
        "en": "Laser Studio Pro closed abruptly the last time it was used. “Copy report” copies what was "
              "recorded: paste it into your message to support.",
        "de": "Laser Studio Pro wurde bei der letzten Verwendung abrupt beendet. „Bericht kopieren“ kopiert die "
              "aufgezeichneten Informationen: Fügen Sie sie in Ihre Nachricht an den Support ein.",
        "es": "Laser Studio Pro se cerró de forma abrupta la última vez que se usó. «Copiar el informe» copia lo "
              "que se registró: péguelo en su mensaje al soporte.",
    },
    "error_report.copy": {
        "fr": "Copier le rapport",
        "en": "Copy report",
        "de": "Bericht kopieren",
        "es": "Copiar el informe",
    },
    "first_steps.title": {
        "fr": "Premiers pas",
        "en": "First steps",
        "de": "Erste Schritte",
        "es": "Primeros pasos",
    },
    "first_steps.intro": {
        "fr": "Quatre étapes pour que votre premier travail soit gravé au bon endroit. Vous pouvez les faire dans l'ordre maintenant, ou plus tard depuis Aide › Premiers pas.",
        "en": "Four steps so that your first job is engraved in the right place. Do them in order now, or later from Help › First steps.",
        "de": "Vier Schritte, damit Ihr erster Auftrag an der richtigen Stelle graviert wird. Jetzt der Reihe nach, oder später über Hilfe › Erste Schritte.",
        "es": "Cuatro pasos para que su primer trabajo se grabe en el lugar correcto. Hágalos en orden ahora, o más tarde desde Ayuda › Primeros pasos.",
    },
    "first_steps.machine": {
        "fr": "Choisir sa machine",
        "en": "Choose your machine",
        "de": "Maschine wählen",
        "es": "Elegir su máquina",
    },
    "first_steps.machine_help": {
        "fr": "Le catalogue remplit la taille du plateau, la puissance et la vitesse de votre graveur.",
        "en": "The catalog fills in the bed size, power and speed of your engraver.",
        "de": "Der Katalog übernimmt Arbeitsfläche, Leistung und Geschwindigkeit Ihres Lasergravierers.",
        "es": "El catálogo rellena el tamaño de la mesa, la potencia y la velocidad de su grabador.",
    },
    "first_steps.machine_button": {
        "fr": "Ouvrir le catalogue",
        "en": "Open the catalog",
        "de": "Katalog öffnen",
        "es": "Abrir el catálogo",
    },
    "first_steps.connect": {
        "fr": "Se connecter",
        "en": "Connect",
        "de": "Verbinden",
        "es": "Conectarse",
    },
    "first_steps.connect_help": {
        "fr": "Branchez le graveur en USB et allumez-le : Laser Studio Pro choisit le port.",
        "en": "Plug the engraver in over USB and switch it on: Laser Studio Pro picks the port.",
        "de": "Lasergravierer per USB anschließen und einschalten: Laser Studio Pro wählt den Port.",
        "es": "Conecte el grabador por USB y enciéndalo: Laser Studio Pro elige el puerto.",
    },
    "first_steps.connect_button": {
        "fr": "Connecter",
        "en": "Connect",
        "de": "Verbinden",
        "es": "Conectar",
    },
    "first_steps.home": {
        "fr": "Faire un homing",
        "en": "Home the machine",
        "de": "Referenzfahrt",
        "es": "Hacer un homing",
    },
    "first_steps.home_help": {
        "fr": "La tête va à ses butées pour connaître sa position exacte. Sans fins de course, passez cette étape.",
        "en": "The head moves to its limit switches to find its exact position. Without limit switches, skip this step.",
        "de": "Der Kopf fährt an seine Endschalter, um seine genaue Position zu kennen. Ohne Endschalter diesen Schritt überspringen.",
        "es": "El cabezal va a sus finales de carrera para conocer su posición exacta. Sin finales de carrera, omita este paso.",
    },
    "first_steps.home_button": {
        "fr": "Homing",
        "en": "Home",
        "de": "Referenzfahrt",
        "es": "Homing",
    },
    "first_steps.frame": {
        "fr": "Essayer un cadrage",
        "en": "Try framing",
        "de": "Rahmen testen",
        "es": "Probar un encuadre",
    },
    "first_steps.frame_help": {
        "fr": "La tête fait le tour du travail, laser presque éteint : vérifiez qu'il tombe bien sur la pièce.",
        "en": "The head traces around the job with the laser almost off: check that it lands on the workpiece.",
        "de": "Der Kopf fährt den Auftrag mit fast ausgeschaltetem Laser ab: prüfen, ob er auf dem Werkstück liegt.",
        "es": "El cabezal recorre el contorno del trabajo con el láser casi apagado: compruebe que cae sobre la pieza.",
    },
    "first_steps.frame_button": {
        "fr": "Cadrer (F6)",
        "en": "Frame (F6)",
        "de": "Rahmen (F6)",
        "es": "Encuadrar (F6)",
    },
    "first_steps.show_at_launch": {
        "fr": "Afficher au démarrage",
        "en": "Show at startup",
        "de": "Beim Start anzeigen",
        "es": "Mostrar al iniciar",
    },
    "first_steps.done": {
        "fr": "✓ Fait",
        "en": "✓ Done",
        "de": "✓ Erledigt",
        "es": "✓ Hecho",
    },
    "first_steps.todo": {
        "fr": "À faire",
        "en": "To do",
        "de": "Offen",
        "es": "Pendiente",
    },
}
