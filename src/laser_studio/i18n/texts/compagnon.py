"""Interface texts: Laser Studio Compagnon (pairing, known Compagnons). Key -> {language: text}; see
i18n/translations.py.
"""

TEXTS = {
    "compagnon.title": {
        "fr": "Laser Studio Compagnon", "en": "Laser Studio Compagnon",
        "de": "Laser Studio Compagnon", "es": "Laser Studio Compagnon",
    },
    "compagnon.intro": {
        "fr": "Le Compagnon est un petit ordinateur (Raspberry Pi…) branché au graveur : il reçoit les gravures "
              "et les fait lui-même, même quand ce poste est éteint. Appairez-le une fois pour l'utiliser.",
        "en": "The Compagnon is a small computer (Raspberry Pi…) plugged into the engraver: it receives the jobs "
              "and engraves them itself, even when this computer is off. Pair it once to use it.",
        "de": "Der Compagnon ist ein kleiner Rechner (Raspberry Pi…) am Lasergravierer: Er empfängt die Aufträge und "
              "graviert sie selbst, auch wenn dieser Rechner aus ist. Einmal koppeln, dann nutzen.",
        "es": "El Compagnon es un pequeño ordenador (Raspberry Pi…) conectado al grabador: recibe los trabajos y "
              "los graba él mismo, incluso con este ordenador apagado. Emparéjelo una vez para usarlo.",
    },
    "compagnon.known_box": {
        "fr": "Compagnons appairés", "en": "Paired Compagnons",
        "de": "Gekoppelte Compagnons", "es": "Compagnons emparejados",
    },
    "compagnon.none": {
        "fr": "Aucun Compagnon appairé.", "en": "No paired Compagnon.",
        "de": "Kein gekoppelter Compagnon.", "es": "Ningún Compagnon emparejado.",
    },
    "compagnon.forget": {"fr": "Oublier", "en": "Forget", "de": "Vergessen", "es": "Olvidar"},
    "compagnon.reboot": {"fr": "Redémarrer…", "en": "Restart…", "de": "Neu starten…", "es": "Reiniciar…"},
    "compagnon.poweroff": {"fr": "Éteindre…", "en": "Shut down…", "de": "Herunterfahren…", "es": "Apagar…"},
    "compagnon.reboot_question": {
        "fr": "Redémarrer l'ordinateur du Compagnon « {name} » ? Il sera injoignable pendant une à deux minutes.",
        "en": "Restart the computer of the Compagnon “{name}”? It will be unreachable for one or two minutes.",
        "de": "Den Rechner des Compagnons „{name}“ neu starten? Er ist ein bis zwei Minuten nicht erreichbar.",
        "es": "¿Reiniciar el ordenador del Compagnon «{name}»? Estará inaccesible uno o dos minutos.",
    },
    "compagnon.poweroff_question": {
        "fr": "Éteindre l'ordinateur du Compagnon « {name} » ? Il faudra le rallumer sur place.",
        "en": "Shut down the computer of the Compagnon “{name}”? It will have to be switched on again on site.",
        "de": "Den Rechner des Compagnons „{name}“ herunterfahren? Er muss vor Ort wieder eingeschaltet werden.",
        "es": "¿Apagar el ordenador del Compagnon «{name}»? Habrá que volver a encenderlo allí mismo.",
    },
    "compagnon.reboot_sent": {
        "fr": "Le Compagnon « {name} » redémarre.", "en": "The Compagnon “{name}” is restarting.",
        "de": "Der Compagnon „{name}“ startet neu.", "es": "El Compagnon «{name}» se está reiniciando.",
    },
    "compagnon.poweroff_sent": {
        "fr": "Le Compagnon « {name} » s'éteint.", "en": "The Compagnon “{name}” is shutting down.",
        "de": "Der Compagnon „{name}“ fährt herunter.", "es": "El Compagnon «{name}» se está apagando.",
    },
    "compagnon.forget_question": {
        "fr": "Oublier le Compagnon « {name} » ? Il faudra l'appairer de nouveau pour l'utiliser.",
        "en": "Forget the Compagnon “{name}”? It will have to be paired again to be used.",
        "de": "Compagnon „{name}“ vergessen? Er muss vor der Nutzung neu gekoppelt werden.",
        "es": "¿Olvidar el Compagnon «{name}»? Habrá que emparejarlo de nuevo para usarlo.",
    },
    "compagnon.add_box": {
        "fr": "Appairer un Compagnon", "en": "Pair a Compagnon",
        "de": "Compagnon koppeln", "es": "Emparejar un Compagnon",
    },
    "compagnon.discovered": {
        "fr": "Trouvés sur le réseau :", "en": "Found on the network:",
        "de": "Im Netzwerk gefunden:", "es": "Encontrados en la red:",
    },
    "compagnon.searching": {
        "fr": "Recherche sur le réseau…", "en": "Searching the network…",
        "de": "Suche im Netzwerk…", "es": "Buscando en la red…",
    },
    "compagnon.nothing_found": {
        "fr": "Aucun Compagnon trouvé : saisissez son adresse ci-dessous.",
        "en": "No Compagnon found: type its address below.",
        "de": "Kein Compagnon gefunden: Adresse unten eingeben.",
        "es": "Ningún Compagnon encontrado: escriba su dirección abajo.",
    },
    "compagnon.no_discovery": {
        "fr": "Recherche automatique indisponible (module zeroconf absent) : saisissez l'adresse du Compagnon.",
        "en": "Automatic search unavailable (zeroconf module missing): type the Compagnon's address.",
        "de": "Automatische Suche nicht verfügbar (Modul zeroconf fehlt): Adresse des Compagnons eingeben.",
        "es": "Búsqueda automática no disponible (falta el módulo zeroconf): escriba la dirección del Compagnon.",
    },
    "compagnon.refresh": {"fr": "Rechercher", "en": "Search", "de": "Suchen", "es": "Buscar"},
    "compagnon.address": {"fr": "Adresse :", "en": "Address:", "de": "Adresse:", "es": "Dirección:"},
    "compagnon.address_hint": {
        "fr": "ex. 192.168.1.20 ou atelier.local:8443", "en": "e.g. 192.168.1.20 or atelier.local:8443",
        "de": "z. B. 192.168.1.20 oder atelier.local:8443", "es": "p. ej. 192.168.1.20 o atelier.local:8443",
    },
    "compagnon.check": {
        "fr": "Vérifier le certificat", "en": "Check the certificate",
        "de": "Zertifikat prüfen", "es": "Comprobar el certificado",
    },
    "compagnon.fingerprint": {
        "fr": "Empreinte du certificat :", "en": "Certificate fingerprint:",
        "de": "Fingerabdruck des Zertifikats:", "es": "Huella del certificado:",
    },
    "compagnon.fingerprint_help": {
        "fr": "Sur le Compagnon, lancez « sudo laser-compagnon pair » : vérifiez que l'empreinte affichée est la "
              "même, puis saisissez le code à 6 chiffres. Si elle diffère, n'appairez pas : un autre appareil répond "
              "peut-être à sa place.",
        "en": "On the Compagnon, run “sudo laser-compagnon pair”: check that the displayed fingerprint is the same, "
              "then type the 6-digit code. If it differs, do not pair: another device may be answering instead.",
        "de": "Führen Sie auf dem Compagnon „sudo laser-compagnon pair“ aus: Prüfen Sie, ob der angezeigte "
              "Fingerabdruck gleich ist, und geben Sie dann den 6-stelligen Code ein. Weicht er ab, koppeln Sie "
              "nicht: Vielleicht antwortet ein anderes Gerät.",
        "es": "En el Compagnon, ejecute «sudo laser-compagnon pair»: compruebe que la huella mostrada es la misma "
              "y escriba el código de 6 cifras. Si es distinta, no empareje: quizá responde otro aparato.",
    },
    "compagnon.code": {
        "fr": "Code d'appairage :", "en": "Pairing code:", "de": "Kopplungscode:", "es": "Código de emparejamiento:",
    },
    "compagnon.pair": {"fr": "Appairer", "en": "Pair", "de": "Koppeln", "es": "Emparejar"},
    "compagnon.working": {
        "fr": "Connexion au Compagnon…", "en": "Connecting to the Compagnon…",
        "de": "Verbindung zum Compagnon…", "es": "Conectando con el Compagnon…",
    },
    "compagnon.paired": {
        "fr": "Compagnon « {name} » appairé.", "en": "Compagnon “{name}” paired.",
        "de": "Compagnon „{name}“ gekoppelt.", "es": "Compagnon «{name}» emparejado.",
    },
    "compagnon.bad_address": {
        "fr": "Adresse invalide : un nom ou une adresse IP, suivi au besoin de « :port ».",
        "en": "Invalid address: a name or an IP address, followed by “:port” if needed.",
        "de": "Ungültige Adresse: ein Name oder eine IP-Adresse, bei Bedarf gefolgt von „:Port“.",
        "es": "Dirección no válida: un nombre o una dirección IP, seguido de «:puerto» si hace falta.",
    },
    "compagnon.err.network": {
        "fr": "Compagnon injoignable : vérifiez l'adresse, qu'il est allumé et sur le même réseau.",
        "en": "Compagnon unreachable: check the address, that it is on and on the same network.",
        "de": "Compagnon nicht erreichbar: Prüfen Sie die Adresse und ob er eingeschaltet und im selben Netzwerk ist.",
        "es": "Compagnon inaccesible: compruebe la dirección, que esté encendido y en la misma red.",
    },
    "compagnon.err.pairing_refused": {
        "fr": "Code refusé : faux, expiré (5 minutes) ou annulé après 5 essais. Relancez « sudo laser-compagnon pair ».",
        "en": "Code refused: wrong, expired (5 minutes) or cancelled after 5 tries. Run “sudo laser-compagnon pair” "
              "again.",
        "de": "Code abgelehnt: falsch, abgelaufen (5 Minuten) oder nach 5 Versuchen ungültig. "
              "Führen Sie „sudo laser-compagnon pair“ erneut aus.",
        "es": "Código rechazado: erróneo, caducado (5 minutos) o anulado tras 5 intentos. Vuelva a ejecutar "
              "«sudo laser-compagnon pair».",
    },
    "compagnon.err.certificate_mismatch": {
        "fr": "Le Compagnon présente un autre certificat que lors de la vérification : appairage annulé par "
              "sécurité.",
        "en": "The Compagnon presents a different certificate than at the check: pairing cancelled for safety.",
        "de": "Der Compagnon zeigt ein anderes Zertifikat als bei der Prüfung: Kopplung aus Sicherheitsgründen "
              "abgebrochen.",
        "es": "El Compagnon presenta otro certificado que en la comprobación: emparejamiento cancelado por "
              "seguridad.",
    },
    "compagnon.err.admin_only": {
        "fr": "Réservé à l'administrateur du Compagnon : appairez ce poste avec un code de "
              "« sudo laser-compagnon pair --admin ».",
        "en": "Reserved for the Compagnon administrator: pair this computer with a code from "
              "“sudo laser-compagnon pair --admin”.",
        "de": "Nur für den Administrator des Compagnons: Koppeln Sie diesen Rechner mit einem Code von "
              "„sudo laser-compagnon pair --admin“.",
        "es": "Reservado al administrador del Compagnon: empareje este ordenador con un código de "
              "«sudo laser-compagnon pair --admin».",
    },
    "compagnon.err.job_running": {
        "fr": "Une gravure est en cours sur le Compagnon : attendez la fin ou annulez-la d'abord.",
        "en": "A job is running on the Compagnon: wait for the end or cancel it first.",
        "de": "Auf dem Compagnon läuft ein Auftrag: Warten Sie das Ende ab oder brechen Sie ihn zuerst ab.",
        "es": "Hay un grabado en curso en el Compagnon: espere a que termine o cancélelo antes.",
    },
    "compagnon.err.power_refused": {
        "fr": "Le système du Compagnon a refusé ({message}). Le paquet du Compagnon est-il à jour (règle polkit) ?",
        "en": "The Compagnon's system refused ({message}). Is the Compagnon package up to date (polkit rule)?",
        "de": "Das System des Compagnons hat abgelehnt ({message}). Ist das Compagnon-Paket aktuell "
              "(polkit-Regel)?",
        "es": "El sistema del Compagnon lo ha rechazado ({message}). ¿Está actualizado el paquete del Compagnon "
              "(regla polkit)?",
    },
    "compagnon.err.power_unsupported": {
        "fr": "Le Compagnon ne sait pas éteindre ni redémarrer ce système.",
        "en": "The Compagnon cannot shut down or restart this system.",
        "de": "Der Compagnon kann dieses System nicht herunterfahren oder neu starten.",
        "es": "El Compagnon no sabe apagar ni reiniciar este sistema.",
    },
    "compagnon.err.other": {
        "fr": "Le Compagnon a refusé : {message}", "en": "The Compagnon refused: {message}",
        "de": "Der Compagnon hat abgelehnt: {message}", "es": "El Compagnon ha rechazado: {message}",
    },
    # --- A Compagnon's machine used as engraver
    "remote.port_label": {
        "fr": "Compagnon {compagnon} / {machine}", "en": "Compagnon {compagnon} / {machine}",
        "de": "Compagnon {compagnon} / {machine}", "es": "Compagnon {compagnon} / {machine}",
    },
    "remote.camera_label": {
        "fr": "Compagnon {compagnon} / {camera}", "en": "Compagnon {compagnon} / {camera}",
        "de": "Compagnon {compagnon} / {camera}", "es": "Compagnon {compagnon} / {camera}",
    },
    "remote.connect_failed": {
        "fr": "Connexion au Compagnon impossible : {message}", "en": "Cannot connect to the Compagnon: {message}",
        "de": "Verbindung zum Compagnon nicht möglich: {message}", "es": "No se puede conectar al Compagnon: {message}",
    },
    "remote.power_low": {
        "fr": "⚠ Le Raspberry du Compagnon manque d'alimentation (sous-tension ou bridage) : sa liaison avec le "
              "graveur peut se couper en pleine gravure. Changez son chargeur (5 V, 3 A minimum) ou son câble.",
        "en": "⚠ The Compagnon's Raspberry has a weak power supply (under-voltage or throttling): its link to the "
              "engraver may drop in the middle of an engraving. Replace its charger (5 V, 3 A minimum) or cable.",
        "de": "⚠ Der Raspberry des Compagnons ist unterversorgt (Unterspannung oder Drosselung): Die Verbindung zum "
              "Lasergravierer kann mitten in der Gravur abreißen. Netzteil (5 V, mind. 3 A) oder Kabel ersetzen.",
        "es": "⚠ La Raspberry del Compagnon tiene poca alimentación (subtensión o limitación): su enlace con el "
              "grabador puede cortarse en plena grabación. Cambie el cargador (5 V, 3 A mínimo) o el cable.",
    },
    "remote.refused": {
        "fr": "Le Compagnon a refusé : {message}", "en": "The Compagnon refused: {message}",
        "de": "Der Compagnon hat abgelehnt: {message}", "es": "El Compagnon ha rechazado: {message}",
    },
    "remote.homing_required": {
        "fr": "Reprise refusée par le Compagnon : la position a été perdue. Faites d'abord une prise d'origine "
              "(« Origine »), puis reprenez la gravure ; sans elle, la fin serait gravée décalée.",
        "en": "Resume refused by the Compagnon: the position was lost. Home the machine first (“Home”), then "
              "resume the engraving; without it, the rest would be engraved out of place.",
        "de": "Fortsetzen vom Compagnon abgelehnt: Die Position ging verloren. Führen Sie zuerst eine "
              "Referenzfahrt durch („Referenzfahrt“) und setzen Sie dann die Gravur fort; sonst wird der Rest "
              "versetzt graviert.",
        "es": "Reanudación rechazada por el Compagnon: se perdió la posición. Haga primero una búsqueda de "
              "origen («Origen») y luego reanude el grabado; sin ella, el resto se grabaría desplazado.",
    },
    "remote.already_resumed": {
        "fr": "Reprise refusée : cette gravure a déjà été reprise (depuis un autre poste ou la page du Compagnon).",
        "en": "Resume refused: this engraving has already been resumed (from another computer or the Compagnon "
              "page).",
        "de": "Fortsetzen abgelehnt: Diese Gravur wurde bereits fortgesetzt (von einem anderen Rechner oder der "
              "Seite des Compagnons).",
        "es": "Reanudación rechazada: este grabado ya se ha reanudado (desde otro equipo o la página del "
              "Compagnon).",
    },
    "remote.outdated_home": {
        "fr": "Ce Compagnon est trop ancien pour vérifier lui-même la reprise : Laser Studio exige donc la prise "
              "d'origine. Faites-la (« Origine »), puis reprenez la gravure.\n\nMettez le Compagnon à jour "
              "(paquet laser-compagnon) pour qu'il protège aussi les reprises lancées depuis sa page ou un autre "
              "poste.",
        "en": "This Compagnon is too old to check the resume itself, so Laser Studio requires homing. Home the "
              "machine (“Home”), then resume the engraving.\n\nUpdate the Compagnon (laser-compagnon package) "
              "so that it also protects resumes started from its page or another computer.",
        "de": "Dieser Compagnon ist zu alt, um das Fortsetzen selbst zu prüfen: Laser Studio verlangt daher die "
              "Referenzfahrt. Führen Sie sie durch („Referenzfahrt“) und setzen Sie dann die Gravur fort.\n\n"
              "Aktualisieren Sie den Compagnon (Paket laser-compagnon), damit er auch Fortsetzungen von seiner "
              "Seite oder einem anderen Rechner schützt.",
        "es": "Este Compagnon es demasiado antiguo para comprobar la reanudación por sí mismo: Laser Studio exige "
              "la búsqueda de origen. Hágala («Origen») y luego reanude el grabado.\n\nActualice el Compagnon "
              "(paquete laser-compagnon) para que también proteja las reanudaciones lanzadas desde su página u "
              "otro equipo.",
    },
    "remote.resume_question": {
        "fr": "La gravure « {file} » s'est arrêtée avant la fin sur cette machine du Compagnon. Elle reprend là où "
              "elle s'était arrêtée : le laser y revient éteint, puis continue.\n\nVérifiez que la pièce n'a pas "
              "bougé.\n\nReprendre maintenant ?",
        "en": "The engraving “{file}” stopped before the end on this Compagnon machine. It resumes where it "
              "stopped: the laser goes back there, off, then continues.\n\nCheck that the piece has not moved."
              "\n\nResume now?",
        "de": "Die Gravur „{file}“ wurde auf dieser Compagnon-Maschine vor dem Ende angehalten. Sie wird dort "
              "fortgesetzt, wo sie stoppte: Der Laser fährt ausgeschaltet dorthin zurück und macht weiter.\n\n"
              "Prüfen Sie, dass sich das Werkstück nicht bewegt hat.\n\nJetzt fortsetzen?",
        "es": "El grabado «{file}» se detuvo antes del final en esta máquina del Compagnon. Se reanuda donde se "
              "detuvo: el láser vuelve allí apagado y continúa.\n\nCompruebe que la pieza no se ha movido."
              "\n\n¿Reanudar ahora?",
    },
    "remote.admin_only": {
        "fr": "Réservé à l'administrateur du Compagnon : appairez Laser Studio avec « sudo laser-compagnon pair "
              "--admin » pour la console, les macros et les réglages GRBL.",
        "en": "Reserved to the Compagnon administrator: pair Laser Studio with “sudo laser-compagnon pair --admin” "
              "for the console, macros and GRBL settings.",
        "de": "Dem Administrator des Compagnons vorbehalten: Koppeln Sie Laser Studio mit „sudo laser-compagnon pair "
              "--admin“ für Konsole, Makros und GRBL-Einstellungen.",
        "es": "Reservado al administrador del Compagnon: empareje Laser Studio con «sudo laser-compagnon pair "
              "--admin» para la consola, las macros y los ajustes GRBL.",
    },
    "remote.sending": {
        "fr": "Envoi de {lines} lignes au {port} : il grave lui-même, ce poste peut être fermé.",
        "en": "Sending {lines} lines to {port}: it engraves by itself, this computer can be closed.",
        "de": "{lines} Zeilen an {port} gesendet: Er graviert selbst, dieser Rechner kann geschlossen werden.",
        "es": "Enviando {lines} líneas a {port}: graba por sí mismo, este ordenador puede cerrarse.",
    },
    "remote.following": {
        "fr": "Gravure « {name} » en cours sur {port} : suivie depuis ce poste.",
        "en": "Job “{name}” running on {port}: followed from this computer.",
        "de": "Gravur „{name}“ läuft auf {port}: wird von diesem Rechner verfolgt.",
        "es": "Grabado «{name}» en curso en {port}: seguido desde este ordenador.",
    },
    # --- Follow-up tabs of parallel engravings (controllers/job_follow.py)
    "follow.started_log": {
        "fr": 'Gravure lancée sur {machine} : elle se suit dans son onglet.',
        "en": 'Job started on {machine}: follow it in its tab.',
        "de": 'Gravur auf {machine} gestartet: Sie wird in ihrem Tab verfolgt.',
        "es": 'Grabado iniciado en {machine}: se sigue en su pestaña.',
    },
    "follow.close_title": {
        "fr": 'Fermer le suivi',
        "en": 'Close the job tab',
        "de": 'Verfolgung schließen',
        "es": 'Cerrar el seguimiento',
    },
    "follow.close_running": {
        "fr": "La gravure sur {machine} n'est pas finie. Fermer son onglet ne l'arrête pas : elle continue sur le Compagnon, mais n'est plus suivie ici.\n\nFermer l'onglet ?",
        "en": 'The job on {machine} is not finished. Closing its tab does not stop it: it goes on on the Compagnon, but is no longer followed here.\n\nClose the tab?',
        "de": 'Die Gravur auf {machine} ist nicht beendet. Das Schließen des Tabs stoppt sie nicht: Sie läuft auf dem Compagnon weiter, wird hier aber nicht mehr verfolgt.\n\nTab schließen?',
        "es": 'El grabado en {machine} no ha terminado. Cerrar su pestaña no lo detiene: continúa en el Compagnon, pero ya no se sigue aquí.\n\n¿Cerrar la pestaña?',
    },
    "follow.close_local_running": {
        "fr": "Cette gravure passe par le câble USB de ce poste : fermer son onglet la couperait. Arrêtez-la d'abord (Arrêter ou Arrêt d'urgence), ou attendez la fin.",
        "en": "This job runs through this computer's USB cable: closing its tab would cut it. Stop it first (Stop or Emergency stop), or wait until it ends.",
        "de": "Diese Gravur läuft über das USB-Kabel dieses Rechners: Das Schließen des Tabs würde sie abbrechen. Stoppen Sie sie zuerst (Stoppen oder Not-Halt) oder warten Sie das Ende ab.",
        "es": "Este grabado pasa por el cable USB de este ordenador: cerrar su pestaña lo cortaría. Deténgalo primero (Detener o Parada de emergencia) o espere a que termine.",
    },
    "follow.port_busy": {
        "fr": 'Graveuse occupée : fermez son onglet de suivi pour la choisir à nouveau.',
        "en": 'Engraver busy: close its job tab to choose it again.',
        "de": 'Lasergravierer belegt: Schließen Sie seinen Verfolgungs-Tab, um ihn wieder zu wählen.',
        "es": 'Grabadora ocupada: cierre su pestaña de seguimiento para volver a elegirla.',
    },
    "follow.state_starting": {
        "fr": 'Envoi…',
        "en": 'Sending…',
        "de": 'Wird gesendet…',
        "es": 'Enviando…',
    },
    "follow.state_running": {
        "fr": 'Gravure en cours',
        "en": 'Engraving',
        "de": 'Gravur läuft',
        "es": 'Grabando',
    },
    "follow.state_paused": {
        "fr": 'En pause',
        "en": 'Paused',
        "de": 'Pausiert',
        "es": 'En pausa',
    },
    "follow.state_finished": {
        "fr": 'Terminée',
        "en": 'Finished',
        "de": 'Beendet',
        "es": 'Terminado',
    },
    "follow.done_title": {
        "fr": 'Gravure terminée',
        "en": 'Engraving finished',
        "de": 'Gravur beendet',
        "es": 'Grabado terminado',
    },
    "follow.done_text": {
        "fr": "La gravure s'est terminée avec succès.",
        "en": 'The engraving finished successfully.',
        "de": 'Die Gravur wurde erfolgreich beendet.',
        "es": 'El grabado ha terminado correctamente.',
    },
    "follow.state_cancelled": {
        "fr": 'Arrêtée',
        "en": 'Stopped',
        "de": 'Gestoppt',
        "es": 'Detenido',
    },
    "follow.state_interrupted": {
        "fr": 'Interrompue',
        "en": 'Interrupted',
        "de": 'Unterbrochen',
        "es": 'Interrumpido',
    },
    "follow.state_refused": {
        "fr": 'Refusée par le Compagnon',
        "en": 'Refused by the Compagnon',
        "de": 'Vom Compagnon abgelehnt',
        "es": 'Rechazado por el Compagnon',
    },
    "follow.resume": {
        "fr": 'Reprendre',
        "en": 'Resume',
        "de": 'Fortsetzen',
        "es": 'Reanudar',
    },
    "follow.resume_in_panel": {
        "fr": "Reprendre depuis Graver", "en": "Resume from Engrave", "de": "Von Gravieren aus fortsetzen",
        "es": "Reanudar desde Grabar",
    },
    "follow.resume_in_panel_tip": {
        "fr": "Ferme cet onglet et rend le graveur au panneau du bas, puis ouvre « Graver » : le bloc Lancement mène "
              "à Déverrouiller, Origine, puis « Reprendre le job » (F8), au point d'arrêt.",
        "en": "Closes this tab and gives the engraver back to the bottom panel, then opens \"Engrave\": the Launch "
              "block leads to Unlock, Homing, then \"Resume the job\" (F8), at the stopping point.",
        "de": "Schließt diesen Tab, gibt den Lasergravierer an den unteren Bereich zurück und öffnet „Gravieren“: "
              "Der Block Start führt zu Entsperren, Referenzfahrt und dann „Auftrag fortsetzen“ (F8) am Haltepunkt.",
        "es": "Cierra esta pestaña, devuelve el grabador al panel inferior y abre «Grabar»: el recuadro Lanzamiento "
              "lleva a Desbloquear, Origen y luego «Reanudar el trabajo» (F8), en el punto de parada.",
    },
    "follow.resume_title": {
        "fr": "Reprendre le job", "en": "Resume the job", "de": "Auftrag fortsetzen", "es": "Reanudar el trabajo",
    },
    "follow.resume_panel_busy": {
        "fr": "Le panneau du bas est connecté à un autre graveur : déconnectez-le d'abord, pour qu'il reprenne "
              "celui-ci et son job interrompu.",
        "en": "The bottom panel is connected to another engraver: disconnect it first, so that it can take this "
              "one back with its interrupted job.",
        "de": "Der untere Bereich ist mit einem anderen Lasergravierer verbunden: Trennen Sie ihn zuerst, damit er "
              "diesen mit seinem unterbrochenen Auftrag übernehmen kann.",
        "es": "El panel inferior está conectado a otro grabador: desconéctelo primero para que recupere este y su "
              "trabajo interrumpido.",
    },
    "follow.resume_port_closed": {
        "fr": "Le port de ce graveur n'est pas ouvert (coupure en cours de reconnexion, ou perdue) : attendez la "
              "fin de la reconnexion. Fermer l'onglet maintenant perdrait le point de reprise.",
        "en": "This engraver's port is not open (cut being reconnected, or lost): wait for the reconnection to "
              "finish. Closing the tab now would lose the resume point.",
        "de": "Der Port dieses Lasergravierers ist nicht offen (Unterbrechung wird neu verbunden oder verloren): "
              "Warten Sie das Ende der Neuverbindung ab. Den Tab jetzt zu schließen, würde den Fortsetzungspunkt "
              "verlieren.",
        "es": "El puerto de este grabador no está abierto (corte en reconexión, o perdido): espere a que termine "
              "la reconexión. Cerrar la pestaña ahora perdería el punto de reanudación.",
    },
    "follow.stop": {
        "fr": 'Arrêter',
        "en": 'Stop',
        "de": 'Stoppen',
        "es": 'Detener',
    },
    # --- "Compagnon" tab (bottom panel)
    "compagnon.tab": {"fr": "Compagnon", "en": "Compagnon", "de": "Compagnon", "es": "Compagnon"},
    "compagnon.tab.compagnon": {"fr": "Compagnon :", "en": "Compagnon:", "de": "Compagnon:", "es": "Compagnon:"},
    "compagnon.tab.refresh": {"fr": "Actualiser", "en": "Refresh", "de": "Aktualisieren", "es": "Actualizar"},
    "compagnon.tab.none": {
        "fr": "Aucun Compagnon appairé : Outils › Laser Studio Compagnon…",
        "en": "No paired Compagnon: Tools › Laser Studio Compagnon…",
        "de": "Kein gekoppelter Compagnon: Werkzeuge › Laser Studio Compagnon…",
        "es": "Ningún Compagnon emparejado: Herramientas › Laser Studio Compagnon…",
    },
    "compagnon.tab.files": {
        "fr": "Fichiers sur le Compagnon", "en": "Files on the Compagnon",
        "de": "Dateien auf dem Compagnon", "es": "Archivos en el Compagnon",
    },
    "compagnon.tab.history": {
        "fr": "Historique des gravures", "en": "Engraving history", "de": "Gravurverlauf", "es": "Historial de grabados",
    },
    "compagnon.tab.col_preview": {"fr": "Aperçu", "en": "Preview", "de": "Vorschau", "es": "Vista previa"},
    "compagnon.tab.col_name": {"fr": "Nom", "en": "Name", "de": "Name", "es": "Nombre"},
    "compagnon.tab.col_date": {"fr": "Date", "en": "Date", "de": "Datum", "es": "Fecha"},
    "compagnon.tab.col_size": {"fr": "Dimensions", "en": "Size", "de": "Abmessungen", "es": "Dimensiones"},
    "compagnon.tab.col_lines": {"fr": "Lignes", "en": "Lines", "de": "Zeilen", "es": "Líneas"},
    "compagnon.tab.col_duration": {"fr": "Durée", "en": "Duration", "de": "Dauer", "es": "Duración"},
    "compagnon.tab.col_machine": {"fr": "Machine", "en": "Machine", "de": "Maschine", "es": "Máquina"},
    "compagnon.tab.col_status": {"fr": "Issue", "en": "Result", "de": "Ergebnis", "es": "Resultado"},
    "compagnon.tab.status_running": {"fr": "En cours", "en": "Running", "de": "Läuft", "es": "En curso"},
    "compagnon.tab.status_finished": {"fr": "Terminée", "en": "Finished", "de": "Fertig", "es": "Terminado"},
    "compagnon.tab.status_cancelled": {"fr": "Annulée", "en": "Cancelled", "de": "Abgebrochen", "es": "Cancelado"},
    "compagnon.tab.status_interrupted": {
        "fr": "Interrompue", "en": "Interrupted", "de": "Unterbrochen", "es": "Interrumpido",
    },
    "compagnon.tab.on_machine": {"fr": "Machine :", "en": "Machine:", "de": "Maschine:", "es": "Máquina:"},
    "compagnon.tab.start": {"fr": "Graver", "en": "Engrave", "de": "Gravieren", "es": "Grabar"},
    "compagnon.tab.delete": {"fr": "Supprimer", "en": "Delete", "de": "Löschen", "es": "Eliminar"},
    "compagnon.tab.resume": {
        "fr": "Reprendre la gravure", "en": "Resume the engraving", "de": "Gravur fortsetzen", "es": "Reanudar el grabado",
    },
    "compagnon.tab.start_title": {"fr": "Graver", "en": "Engrave", "de": "Gravieren", "es": "Grabar"},
    "compagnon.tab.start_question": {
        "fr": "Graver « {file} » sur « {machine} » ?\n\nVérifiez que la pièce est en place, que personne n'est près "
              "du laser et que la machine est surveillée.",
        "en": "Engrave “{file}” on “{machine}”?\n\nCheck that the workpiece is in place, that nobody is near the "
              "laser and that the machine is supervised.",
        "de": "„{file}“ auf „{machine}“ gravieren?\n\nPrüfen Sie, dass das Werkstück liegt, niemand in der Nähe des "
              "Lasers ist und die Maschine beaufsichtigt wird.",
        "es": "¿Grabar «{file}» en «{machine}»?\n\nCompruebe que la pieza está colocada, que nadie está cerca del "
              "láser y que la máquina está vigilada.",
    },
    "compagnon.tab.started": {
        "fr": "Gravure de « {file} » lancée sur « {machine} ».", "en": "Engraving of “{file}” started on “{machine}”.",
        "de": "Gravur von „{file}“ auf „{machine}“ gestartet.", "es": "Grabado de «{file}» iniciado en «{machine}».",
    },
    "compagnon.tab.resume_title": {
        "fr": "Reprendre la gravure", "en": "Resume the engraving", "de": "Gravur fortsetzen", "es": "Reanudar el grabado",
    },
    "compagnon.tab.resume_question": {
        "fr": "Reprendre « {file} » sur « {machine} » là où la gravure s'était arrêtée ?\n\nLa pièce ne doit pas "
              "avoir bougé ; personne près du laser.",
        "en": "Resume “{file}” on “{machine}” where the engraving stopped?\n\nThe workpiece must not have moved; "
              "nobody near the laser.",
        "de": "„{file}“ auf „{machine}“ dort fortsetzen, wo die Gravur stoppte?\n\nDas Werkstück darf sich nicht "
              "bewegt haben; niemand in der Nähe des Lasers.",
        "es": "¿Reanudar «{file}» en «{machine}» donde se detuvo el grabado?\n\nLa pieza no debe haberse movido; "
              "nadie cerca del láser.",
    },
    "compagnon.tab.resume_home": {
        "fr": "La position a été perdue (arrêt d'urgence, coupure) : faites d'abord une prise d'origine.",
        "en": "The position was lost (emergency stop, power cut): home the machine first.",
        "de": "Die Position ging verloren (Not-Halt, Stromausfall): Führen Sie zuerst eine Referenzfahrt durch.",
        "es": "Se perdió la posición (parada de emergencia, corte): haga primero una búsqueda de origen.",
    },
    "compagnon.tab.delete_title": {"fr": "Supprimer", "en": "Delete", "de": "Löschen", "es": "Eliminar"},
    "compagnon.tab.delete_question": {
        "fr": "Supprimer « {file} » du Compagnon ?", "en": "Delete “{file}” from the Compagnon?",
        "de": "„{file}“ vom Compagnon löschen?", "es": "¿Eliminar «{file}» del Compagnon?",
    },
    "compagnon.tab.upload": {
        "fr": "Envoyer le G-Code actuel", "en": "Send the current G-code",
        "de": "Aktuellen G-Code senden", "es": "Enviar el G-code actual",
    },
    "compagnon.tab.upload_tip": {
        "fr": "Envoie le G-Code de la console au Compagnon sans le graver : il rejoint ses fichiers, à graver plus "
              "tard.",
        "en": "Sends the console G-code to the Compagnon without engraving it: it joins its files, to be engraved "
              "later.",
        "de": "Sendet den G-Code der Konsole an den Compagnon, ohne zu gravieren: Er kommt zu seinen Dateien und "
              "wird später graviert.",
        "es": "Envía el G-code de la consola al Compagnon sin grabarlo: se une a sus archivos, para grabarlo más "
              "tarde.",
    },
    "compagnon.tab.upload_title": {
        "fr": "Envoyer au Compagnon", "en": "Send to the Compagnon",
        "de": "An den Compagnon senden", "es": "Enviar al Compagnon",
    },
    "compagnon.tab.upload_name": {
        "fr": "Nom du fichier sur le Compagnon :", "en": "File name on the Compagnon:",
        "de": "Dateiname auf dem Compagnon:", "es": "Nombre del archivo en el Compagnon:",
    },
    "compagnon.tab.no_gcode": {
        "fr": "Aucun G-Code à envoyer : générez d'abord la gravure.", "en": "No G-code to send: generate the job first.",
        "de": "Kein G-Code zum Senden: Erzeugen Sie zuerst den Auftrag.",
        "es": "No hay G-code que enviar: genere primero el trabajo.",
    },
    "compagnon.tab.uploaded": {
        "fr": "« {file} » envoyé au Compagnon.", "en": "“{file}” sent to the Compagnon.",
        "de": "„{file}“ an den Compagnon gesendet.", "es": "«{file}» enviado al Compagnon.",
    },
    "compagnon.tab.rename": {"fr": "Renommer…", "en": "Rename…", "de": "Umbenennen…", "es": "Cambiar nombre…"},
    "compagnon.tab.rename_title": {
        "fr": "Renommer le fichier", "en": "Rename the file", "de": "Datei umbenennen", "es": "Cambiar el nombre del archivo",
    },
    "follow.state_waiting": {
        "fr": "Changez la matière",
        "en": "Change the material",
        "de": "Material wechseln",
        "es": "Cambie el material",
    },
    "follow.material_title": {
        "fr": "Changer la matière",
        "en": "Change the material",
        "de": "Material wechseln",
        "es": "Cambiar el material",
    },
    "follow.material_text": {
        "fr": "La gravure précédente est terminée.\n\nRetirez les pièces, placez une nouvelle plaque au même endroit, puis vérifiez la mise au point et la protection.\n\nÀ suivre : {name}",
        "en": "The previous engraving is finished.\n\nRemove the parts, place a new sheet at the same spot, then check the focus and the protection.\n\nNext: {name}",
        "de": "Die vorige Gravur ist beendet.\n\nEntnehmen Sie die Teile, legen Sie neues Material an dieselbe Stelle und prüfen Sie Fokus und Schutz.\n\nAls Nächstes: {name}",
        "es": "El grabado anterior ha terminado.\n\nRetire las piezas, coloque una nueva plancha en el mismo lugar y compruebe el enfoque y la protección.\n\nA continuación: {name}",
    },
    "follow.material_ready": {
        "fr": "Matière en place : continuer",
        "en": "Material in place: continue",
        "de": "Material eingelegt: fortsetzen",
        "es": "Material colocado: continuar",
    },
    "follow.material_later": {
        "fr": "Plus tard",
        "en": "Later",
        "de": "Später",
        "es": "Más tarde",
    },
}
