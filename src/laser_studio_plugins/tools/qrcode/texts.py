"""Translations of the QR code tool: key -> {language: text}, added to those of the application by plugin_loader.

Labels shared with the QR code of Stencil Studio keep its wording.
"""

TEXTS = {
    "qrcode.title": {
        "fr": "Code QR", "en": "QR code", "de": "QR-Code", "es": "Código QR",
    },
    "menu.tools.qrcode": {
        "fr": "Code QR…", "en": "QR code…", "de": "QR-Code…", "es": "Código QR…",
    },
    "qrcode.description": {
        "fr": "Lien, texte ou Wi-Fi à graver",
        "en": "Link, text or Wi-Fi to engrave",
        "de": "Link, Text oder WLAN zum Gravieren",
        "es": "Enlace, texto o Wi-Fi para grabar",
    },
    "qrcode.section.content": {
        "fr": "Contenu", "en": "Content", "de": "Inhalt", "es": "Contenido",
    },
    "qrcode.section.code": {
        "fr": "Code", "en": "Code", "de": "Code", "es": "Código",
    },
    "qrcode.section.layer": {
        "fr": "Calque", "en": "Layer", "de": "Ebene", "es": "Capa",
    },
    "qrcode.kind": {
        "fr": "Contenu :", "en": "Content:", "de": "Inhalt:", "es": "Contenido:",
    },
    "qrcode.kind_text": {
        "fr": "Lien ou texte", "en": "Link or text", "de": "Link oder Text", "es": "Enlace o texto",
    },
    "qrcode.kind_wifi": {
        "fr": "Réseau Wi-Fi", "en": "Wi-Fi network", "de": "WLAN-Netzwerk", "es": "Red Wi-Fi",
    },
    "qrcode.text": {
        "fr": "Lien ou texte :", "en": "Link or text:", "de": "Link oder Text:", "es": "Enlace o texto:",
    },
    "qrcode.text_tip": {
        "fr": "Le lien ou le texte enregistré dans le code. Un lien court donne un code plus petit, aux modules "
              "plus gros et plus faciles à graver.",
        "en": "The link or text stored in the code. A short link makes a smaller code with bigger modules, easier "
              "to engrave.",
        "de": "Der im Code gespeicherte Link oder Text. Ein kurzer Link ergibt einen kleineren Code mit größeren, "
              "leichter zu gravierenden Modulen.",
        "es": "El enlace o texto guardado en el código. Un enlace corto da un código más pequeño, con módulos más "
              "grandes y más fáciles de grabar.",
    },
    "qrcode.ssid": {
        "fr": "Nom du Wi-Fi :", "en": "Wi-Fi name:", "de": "WLAN-Name:", "es": "Nombre del Wi-Fi:",
    },
    "qrcode.ssid_tip": {
        "fr": "Nom exact du réseau Wi-Fi (majuscules comprises).",
        "en": "Exact name of the Wi-Fi network (case matters).",
        "de": "Genauer Name des WLAN-Netzwerks (Groß- und Kleinschreibung beachten).",
        "es": "Nombre exacto de la red Wi-Fi (se distinguen mayúsculas).",
    },
    "qrcode.password": {
        "fr": "Mot de passe Wi-Fi :", "en": "Wi-Fi password:", "de": "WLAN-Passwort:",
        "es": "Contraseña del Wi-Fi:",
    },
    "qrcode.password_tip": {
        "fr": "Il est enregistré en clair dans le code : toute personne qui le lit le voit.",
        "en": "It is stored in clear in the code: anyone who reads it sees it.",
        "de": "Es wird im Klartext im Code gespeichert: Wer ihn liest, sieht es.",
        "es": "Se guarda en claro en el código: cualquiera que lo lea lo ve.",
    },
    "qrcode.security": {
        "fr": "Sécurité Wi-Fi :", "en": "Wi-Fi security:", "de": "WLAN-Sicherheit:", "es": "Seguridad del Wi-Fi:",
    },
    "qrcode.security_none": {
        "fr": "Aucune", "en": "None", "de": "Keine", "es": "Ninguna",
    },
    "qrcode.size": {
        "fr": "Taille du code (mm) :", "en": "Code size (mm):", "de": "Codegröße (mm):",
        "es": "Tamaño del código (mm):",
    },
    "qrcode.size_tip": {
        "fr": "Côté du code, zone de silence comprise.",
        "en": "Side of the code, quiet zone included.",
        "de": "Seitenlänge des Codes, Ruhezone inbegriffen.",
        "es": "Lado del código, zona de silencio incluida.",
    },
    "qrcode.ec": {
        "fr": "Correction d'erreur :", "en": "Error correction:", "de": "Fehlerkorrektur:",
        "es": "Corrección de errores:",
    },
    "qrcode.ec_tip": {
        "fr": "Une correction plus forte se lit même si des modules sont abîmés, mais donne un code plus grand. "
              "L : 7 %, M : 15 %, Q : 25 %, H : 30 %.",
        "en": "Higher correction reads even if some modules are damaged, but makes a bigger code. L: 7%, "
              "M: 15%, Q: 25%, H: 30%.",
        "de": "Eine höhere Korrektur liest auch beschädigte Module, ergibt aber einen größeren Code. L: 7 %, "
              "M: 15 %, Q: 25 %, H: 30 %.",
        "es": "Una corrección mayor se lee aunque haya módulos dañados, pero da un código más grande. L: 7 %, "
              "M: 15 %, Q: 25 %, H: 30 %.",
    },
    "qrcode.quiet": {
        "fr": "Zone de silence (modules) :", "en": "Quiet zone (modules):", "de": "Ruhezone (Module):",
        "es": "Zona de silencio (módulos):",
    },
    "qrcode.quiet_tip": {
        "fr": "Marge autour du code, en modules : 4 selon la norme. En dessous, la matière autour du code doit "
              "garder la teinte de son fond.",
        "en": "Margin around the code, in modules: 4 by the standard. Below, the material around the code must "
              "keep the shade of its background.",
        "de": "Rand um den Code, in Modulen: 4 laut Norm. Darunter muss das Material um den Code den Farbton "
              "seines Hintergrunds behalten.",
        "es": "Margen alrededor del código, en módulos: 4 según la norma. Por debajo, el material alrededor del "
              "código debe conservar el tono de su fondo.",
    },
    "qrcode.invert": {
        "fr": "Inverser (graver le fond, pas les modules)",
        "en": "Invert (engrave the background, not the modules)",
        "de": "Invertieren (Hintergrund gravieren, nicht die Module)",
        "es": "Invertir (grabar el fondo, no los módulos)",
    },
    "qrcode.invert_tip": {
        "fr": "À cocher quand la gravure éclaircit la matière (ardoise, métal anodisé, bois foncé) : graver les "
              "modules donnerait un code en négatif. Le fond et la zone de silence sont gravés, les modules restent "
              "sombres et le code se lit à l'endroit.",
        "en": "Tick it when engraving lightens the material (slate, anodised metal, dark wood): engraving the "
              "modules would give a negative code. The background and the quiet zone are engraved, the modules "
              "stay dark and the code reads the right way round.",
        "de": "Ankreuzen, wenn das Gravieren das Material aufhellt (Schiefer, eloxiertes Metall, dunkles Holz): "
              "gravierte Module ergäben einen negativen Code. Hintergrund und Ruhezone werden graviert, die Module "
              "bleiben dunkel und der Code wird richtig herum gelesen.",
        "es": "Márquelo cuando el grabado aclara el material (pizarra, metal anodizado, madera oscura): grabar los "
              "módulos daría un código en negativo. Se graban el fondo y la zona de silencio, los módulos quedan "
              "oscuros y el código se lee al derecho.",
    },
    "qrcode.layer": {
        "fr": "Calque de gravure :", "en": "Engraving layer:", "de": "Gravurebene:", "es": "Capa de grabado:",
    },
    "qrcode.legend.engraved": {
        "fr": "Gravé", "en": "Engraved", "de": "Graviert", "es": "Grabado",
    },
    "qrcode.zoom_fit": {
        "fr": "Voir tout le code", "en": "Show the whole code", "de": "Ganzen Code anzeigen",
        "es": "Ver todo el código",
    },
    "qrcode.preview_size": {
        "fr": "{n} × {n} modules de {module} mm · {size} × {size} mm",
        "en": "{n} × {n} modules of {module} mm · {size} × {size} mm",
        "de": "{n} × {n} Module zu {module} mm · {size} × {size} mm",
        "es": "{n} × {n} módulos de {module} mm · {size} × {size} mm",
    },
    "qrcode.status_ok": {
        "fr": "Aperçu à jour", "en": "Preview up to date", "de": "Vorschau aktuell", "es": "Vista previa al día",
    },
    "qrcode.computing": {
        "fr": "Calcul de l'aperçu…", "en": "Computing the preview…", "de": "Vorschau wird berechnet…",
        "es": "Calculando la vista previa…",
    },
    "qrcode.reset_tip": {
        "fr": "Remet la taille, la correction, la zone de silence et l'inversion par défaut. Le contenu et le "
              "calque restent.",
        "en": "Resets the size, correction, quiet zone and inversion. The content and the layer stay.",
        "de": "Setzt Größe, Korrektur, Ruhezone und Invertierung zurück. Inhalt und Ebene bleiben.",
        "es": "Restablece el tamaño, la corrección, la zona de silencio y la inversión. El contenido y la capa se "
              "quedan.",
    },
    "qrcode.empty": {
        "fr": "Saisissez le contenu du code.", "en": "Enter the content of the code.",
        "de": "Geben Sie den Inhalt des Codes ein.", "es": "Escriba el contenido del código.",
    },
    "qrcode.too_long": {
        "fr": "Contenu trop long pour un code QR : raccourcissez-le ou baissez la correction d'erreur.",
        "en": "Content too long for a QR code: shorten it or lower the error correction.",
        "de": "Inhalt zu lang für einen QR-Code: kürzen Sie ihn oder senken Sie die Fehlerkorrektur.",
        "es": "Contenido demasiado largo para un código QR: acórtelo o baje la corrección de errores.",
    },
    "qrcode.small_modules": {
        "fr": "Modules de {module} mm : en dessous de {minimum} mm, le code gravé risque d'être illisible. "
              "Agrandissez le code ou raccourcissez le contenu.",
        "en": "Modules of {module} mm: below {minimum} mm, the engraved code may not read. Enlarge the code or "
              "shorten the content.",
        "de": "Module zu {module} mm: unter {minimum} mm ist der gravierte Code womöglich nicht lesbar. "
              "Vergrößern Sie den Code oder kürzen Sie den Inhalt.",
        "es": "Módulos de {module} mm: por debajo de {minimum} mm, el código grabado puede no leerse. Agrande el "
              "código o acorte el contenido.",
    },
    "qrcode.scan_fail": {
        "fr": "Le code QR généré n'a pas pu être relu. Agrandissez-le, augmentez la correction d'erreur ou "
              "raccourcissez le texte.",
        "en": "The generated QR code could not be read back. Enlarge it, raise the error correction or shorten "
              "the text.",
        "de": "Der erzeugte QR-Code konnte nicht zurückgelesen werden. Vergrößern, Fehlerkorrektur erhöhen oder "
              "Text kürzen.",
        "es": "No se pudo releer el código QR generado. Agrándelo, suba la corrección de errores o acorte el "
              "texto.",
    },
    "qrcode.scan_inverted": {
        "fr": "Le code QR ne se relit qu'en négatif (clair sur sombre) : la plupart des téléphones le lisent quand "
              "même.",
        "en": "The QR code only reads back in negative (light on dark): most phones read it anyway.",
        "de": "Der QR-Code lässt sich nur negativ zurücklesen (hell auf dunkel): die meisten Handys lesen ihn "
              "trotzdem.",
        "es": "El código QR solo se relee en negativo (claro sobre oscuro): la mayoría de móviles lo leen "
              "igualmente.",
    },
    "qrcode.small_quiet": {
        "fr": "Zone de silence de moins de {minimum} modules : le code ne se lit que si la matière tout autour a la "
              "même teinte que son fond.",
        "en": "Quiet zone under {minimum} modules: the code only reads if the material all around has the same "
              "shade as its background.",
        "de": "Ruhezone unter {minimum} Modulen: Der Code ist nur lesbar, wenn das Material rundherum denselben "
              "Farbton wie sein Hintergrund hat.",
        "es": "Zona de silencio de menos de {minimum} módulos: el código solo se lee si el material de alrededor "
              "tiene el mismo tono que su fondo.",
    },
    "qrcode.error": {
        "fr": "Le code QR n'a pas pu être créé : {error}",
        "en": "The QR code could not be created: {error}",
        "de": "Der QR-Code konnte nicht erstellt werden: {error}",
        "es": "No se pudo crear el código QR: {error}",
    },
    "qrcode.done": {
        "fr": "Code QR ajouté : {size} × {size} mm.", "en": "QR code added: {size} × {size} mm.",
        "de": "QR-Code hinzugefügt: {size} × {size} mm.", "es": "Código QR añadido: {size} × {size} mm.",
    },
}
