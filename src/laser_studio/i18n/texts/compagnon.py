"""Textes de l'interface : Laser Studio Compagnon (appairage, Compagnons connus). Clé -> {langue: texte} ; voir
i18n/translations.py."""

TEXTS = {
    "menu.tools.compagnon": {
        "fr": "Laser Studio Compagnon…", "en": "Laser Studio Compagnon…",
        "de": "Laser Studio Compagnon…", "es": "Laser Studio Compagnon…",
    },
    "compagnon.title": {
        "fr": "Laser Studio Compagnon", "en": "Laser Studio Compagnon",
        "de": "Laser Studio Compagnon", "es": "Laser Studio Compagnon",
    },
    "compagnon.intro": {
        "fr": "Le Compagnon est un petit ordinateur (Raspberry Pi…) branché au graveur : il reçoit les gravures "
              "et les fait lui-même, même quand ce poste est éteint. Appaire-le une fois pour l'utiliser.",
        "en": "The Compagnon is a small computer (Raspberry Pi…) plugged into the engraver: it receives the jobs "
              "and engraves them itself, even when this computer is off. Pair it once to use it.",
        "de": "Der Compagnon ist ein kleiner Rechner (Raspberry Pi…) am Gravierer: Er empfängt die Aufträge und "
              "graviert sie selbst, auch wenn dieser Rechner aus ist. Einmal koppeln, dann nutzen.",
        "es": "El Compagnon es un pequeño ordenador (Raspberry Pi…) conectado al grabador: recibe los trabajos y "
              "los graba él mismo, incluso con este ordenador apagado. Emparéjalo una vez para usarlo.",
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
        "fr": "Aucun Compagnon trouvé : saisis son adresse ci-dessous.",
        "en": "No Compagnon found: type its address below.",
        "de": "Kein Compagnon gefunden: Adresse unten eingeben.",
        "es": "Ningún Compagnon encontrado: escribe su dirección abajo.",
    },
    "compagnon.no_discovery": {
        "fr": "Recherche automatique indisponible (module zeroconf absent) : saisis l'adresse du Compagnon.",
        "en": "Automatic search unavailable (zeroconf module missing): type the Compagnon's address.",
        "de": "Automatische Suche nicht verfügbar (Modul zeroconf fehlt): Adresse des Compagnon eingeben.",
        "es": "Búsqueda automática no disponible (falta el módulo zeroconf): escribe la dirección del Compagnon.",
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
        "fr": "Sur le Compagnon, lance « sudo laser-compagnon pair » : vérifie que l'empreinte affichée est la même, "
              "puis saisis le code à 6 chiffres. Si elle diffère, n'appaire pas : un autre appareil répond peut-être "
              "à sa place.",
        "en": "On the Compagnon, run “sudo laser-compagnon pair”: check that the displayed fingerprint is the same, "
              "then type the 6-digit code. If it differs, do not pair: another device may be answering instead.",
        "de": "Auf dem Compagnon „sudo laser-compagnon pair“ ausführen: Prüfen, ob der angezeigte Fingerabdruck "
              "gleich ist, dann den 6-stelligen Code eingeben. Weicht er ab, nicht koppeln: Vielleicht antwortet "
              "ein anderes Gerät.",
        "es": "En el Compagnon, ejecuta «sudo laser-compagnon pair»: comprueba que la huella mostrada es la misma "
              "y escribe el código de 6 cifras. Si es distinta, no emparejes: quizá responde otro aparato.",
    },
    "compagnon.code": {
        "fr": "Code d'appairage :", "en": "Pairing code:", "de": "Kopplungscode:", "es": "Código de emparejamiento:",
    },
    "compagnon.pair": {"fr": "Appairer", "en": "Pair", "de": "Koppeln", "es": "Emparejar"},
    "compagnon.close": {"fr": "Fermer", "en": "Close", "de": "Schließen", "es": "Cerrar"},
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
        "fr": "Compagnon injoignable : vérifie l'adresse, qu'il est allumé et sur le même réseau.",
        "en": "Compagnon unreachable: check the address, that it is on and on the same network.",
        "de": "Compagnon nicht erreichbar: Adresse prüfen, ob er eingeschaltet und im selben Netzwerk ist.",
        "es": "Compagnon inaccesible: comprueba la dirección, que esté encendido y en la misma red.",
    },
    "compagnon.err.pairing_refused": {
        "fr": "Code refusé : faux, expiré (5 minutes) ou annulé après 5 essais. Relance « sudo laser-compagnon pair ».",
        "en": "Code refused: wrong, expired (5 minutes) or cancelled after 5 tries. Run “sudo laser-compagnon pair” "
              "again.",
        "de": "Code abgelehnt: falsch, abgelaufen (5 Minuten) oder nach 5 Versuchen ungültig. "
              "„sudo laser-compagnon pair“ erneut ausführen.",
        "es": "Código rechazado: erróneo, caducado (5 minutos) o anulado tras 5 intentos. Vuelve a ejecutar "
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
    "compagnon.err.other": {
        "fr": "Le Compagnon a refusé : {message}", "en": "The Compagnon refused: {message}",
        "de": "Der Compagnon hat abgelehnt: {message}", "es": "El Compagnon ha rechazado: {message}",
    },
    # --- Machine d'un Compagnon utilisée comme graveur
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
    "remote.refused": {
        "fr": "Le Compagnon a refusé : {message}", "en": "The Compagnon refused: {message}",
        "de": "Der Compagnon hat abgelehnt: {message}", "es": "El Compagnon ha rechazado: {message}",
    },
    "remote.admin_only": {
        "fr": "Réservé à l'administrateur du Compagnon : appaire Laser Studio avec « sudo laser-compagnon pair "
              "--admin » pour la console, les macros et les réglages GRBL.",
        "en": "Reserved to the Compagnon administrator: pair Laser Studio with “sudo laser-compagnon pair --admin” "
              "for the console, macros and GRBL settings.",
        "de": "Dem Administrator des Compagnon vorbehalten: Laser Studio mit „sudo laser-compagnon pair --admin“ "
              "koppeln, für Konsole, Makros und GRBL-Einstellungen.",
        "es": "Reservado al administrador del Compagnon: empareja Laser Studio con «sudo laser-compagnon pair "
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
    # --- Onglet « Compagnon » (panneau du bas)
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
        "fr": "Graver « {file} » sur « {machine} » ?\n\nVérifie que la pièce est en place, que personne n'est près "
              "du laser et que la machine est surveillée.",
        "en": "Engrave “{file}” on “{machine}”?\n\nCheck that the workpiece is in place, that nobody is near the "
              "laser and that the machine is supervised.",
        "de": "„{file}“ auf „{machine}“ gravieren?\n\nPrüfen, dass das Werkstück liegt, niemand in der Nähe des "
              "Lasers ist und die Maschine beaufsichtigt wird.",
        "es": "¿Grabar «{file}» en «{machine}»?\n\nComprueba que la pieza está colocada, que nadie está cerca del "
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
        "fr": "La position a été perdue (arrêt d'urgence, coupure) : fais d'abord une prise d'origine.",
        "en": "The position was lost (emergency stop, power cut): home the machine first.",
        "de": "Die Position ging verloren (Not-Halt, Stromausfall): zuerst eine Referenzfahrt machen.",
        "es": "Se perdió la posición (parada de emergencia, corte): haz primero una búsqueda de origen.",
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
        "fr": "Aucun G-Code à envoyer : génère d'abord la gravure.", "en": "No G-code to send: generate the job first.",
        "de": "Kein G-Code zum Senden: zuerst den Auftrag erzeugen.",
        "es": "No hay G-code que enviar: genera primero el trabajo.",
    },
    "compagnon.tab.uploaded": {
        "fr": "« {file} » envoyé au Compagnon.", "en": "“{file}” sent to the Compagnon.",
        "de": "„{file}“ an den Compagnon gesendet.", "es": "«{file}» enviado al Compagnon.",
    },
    "compagnon.tab.rename": {"fr": "Renommer…", "en": "Rename…", "de": "Umbenennen…", "es": "Cambiar nombre…"},
    "compagnon.tab.rename_title": {
        "fr": "Renommer le fichier", "en": "Rename the file", "de": "Datei umbenennen", "es": "Cambiar el nombre del archivo",
    },
}
