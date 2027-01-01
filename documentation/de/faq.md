# Häufige Fragen

## Das Programm

### Ist Laser Studio Pro wirklich kostenlos?

Ja: kostenlos, ohne Konto, ohne Werbung, ohne versteckte Bezahlversion. Es ist freie Software unter der
Lizenz GNU GPL Version 3 oder später: Sie dürfen sie benutzen, kopieren, untersuchen und verändern. Die
Startseite erklärt, [warum das so bleiben wird](index.md#gratuit).

### Auf welchen Systemen läuft es?

Windows 10 und 11, macOS (Apple Silicon und Intel) und Linux: Fedora, RHEL und seine Ableger, Debian, Ubuntu
und die anderen Distributionen über das AppImage. Siehe [Installation](installation.md).

### Braucht man eine Internetverbindung?

Nein. Laser Studio Pro funktioniert vollständig offline und sendet keine Daten (keine Telemetrie). Es
verbindet sich nur in zwei Fällen mit dem Internet, beide optional:

- Die KI-Motiverkennung von Stencil Studio lädt beim ersten Mal ihr Modell herunter;
- die Vorlagenbibliothek wird von GitHub aktualisiert, nur wenn Sie in
  [ihrem Aktualisierungsfenster](aide/outil-bibliotheque.md#mettre-a-jour) auf **Herunterladen** klicken. Laser
  Studio Pro sucht nie von selbst nach einer Aktualisierung.

Die Taste **F1** öffnet diese Dokumentation online; eine Version zum
Offline-Lesen lässt sich aus dem Repository erzeugen (`python tools/build_docs.py zip`).

### In welchen Sprachen gibt es die Oberfläche?

Französisch, Englisch, Deutsch und Spanisch. Beim ersten Start übernimmt die Oberfläche die Sprache des
Systems (Englisch, wenn sie nicht unter den vieren ist). Sie wird unter **Datei › Einstellungen… › Sprache
und Design** geändert; die Änderung gilt beim nächsten Start.

### Warum zeigen Windows oder macOS bei der Installation eine Warnung?

Weil die Dateien nicht digital signiert sind: Ein Signaturzertifikat ist teuer, und die Programme, die freier
Software eines anbieten, verlangen ein schon sehr bekanntes Projekt. Die Anwendung ist deshalb nicht
gefährlich, sofern Sie sie von der [Seite der Veröffentlichungen](https://github.com/Jgood3d/laser-studio-pro/releases/latest)
des Projekts herunterladen. Die Seite [Installation](installation.md) erklärt, wie Sie die Warnung unter
[Windows](installation.md#windows) und [macOS](installation.md#macos) überspringen.

### Wo werden meine Einstellungen gespeichert?

- **Ihre Projekte** (`.lsp`): dort, wo Sie sie speichern.
- **Die Einstellungen** (Maschine, Ebenen, Materialien, Sprache, Design…): im Konfigurationsordner Ihres
  Systems (`~/.config/LaserStudioPro/` unter Linux, die Registrierung unter Windows, die
  Benutzereinstellungen unter macOS).
- **Die Daten** (automatische Sicherung des Projekts, Warteschlange, Gravurverlauf, Makros, Ihre eigenen
  Maschinen): `%APPDATA%\LaserStudioPro\` unter Windows, `~/Library/Application Support/LaserStudioPro/`
  unter macOS, `~/.local/share/LaserStudioPro/` unter Linux.

Materialprofile lassen sich als `.json` exportieren und importieren (Schritt **Konfigurieren**), Makros als
`.yaml` (**Einstellungen › Makros**): praktisch, um den Computer zu wechseln oder Einstellungen zu teilen.
Siehe auch [Aktualisieren, deinstallieren](mettre-a-jour.md#donnees); dort steht auch, wie Sie bei null
anfangen.

## Der Lasergravierer

### Ist mein Lasergravierer kompatibel?

Wenn er mit **GRBL** läuft und per **USB** angeschlossen wird, sehr wahrscheinlich: Das gilt für die meisten
Diodengravierer. Siehe [Kompatible Lasergravierer](materiel/graveurs-compatibles.md), wo auch steht, wie Sie das
prüfen und was nicht unterstützt wird (CO2-Laser mit Ruida, Galvo, Faser).

### Kann man sich per WLAN mit dem Lasergravierer verbinden?

Nicht direkt: Laser Studio Pro spricht über das USB-Kabel mit dem Lasergravierer. Um aus der Ferne zu gravieren,
installieren Sie den [Compagnon](compagnon.md) auf einem Raspberry Pi (oder PC) am Lasergravierer: Laser Studio Pro
schickt ihm die Aufträge über das Netzwerk.

### Der Lasergravierer zeigt „Alarm“ oder eine Meldung `error:…`

Siehe [GRBL-Fehler und -Alarme](materiel/erreurs-grbl.md): Jeder Code wird dort erklärt, mit dem, was zu tun
ist.

### Mein Lasergravierer hat keine Endschalter (keine Referenzfahrt)

Kein Problem. Laser Studio Pro erkennt das bei der Verbindung und sendet nie mehr den Befehl für die
Referenzfahrt. Schieben Sie den Kopf von Hand in die vordere linke Ecke, bevor Sie den Lasergravierer einschalten:
Das wird der Ursprung. Siehe [Ursprung und Umriss](comprendre/origine-et-cadrage.md).

## Die Dateien

### Welche Dateien lassen sich importieren?

- Zeichnungen: **SVG** und **DXF**.
- Bilder: **PNG**, **JPEG**, **BMP**, **WebP** und **TIFF**.
- Projekte von Laser Studio Pro: **.lsp** (und die alten `.json`-Projekte).
- G-Code aus einem anderen Programm (`.gcode`, `.nc`, `.txt`): **Datei › Vorhandenen G-Code importieren**, um
  ihn anzusehen und unverändert zu senden.

### Kann man eine LightBurn-Datei (.lbrn) öffnen?

Nein, dieses Format wird nicht gelesen. Exportieren Sie Ihre Zeichnung in LightBurn als **SVG** oder **DXF**
und importieren Sie sie dann in Laser Studio Pro. In der anderen Richtung speichert **Datei ›
Vektorzeichnung exportieren** Ihre Zeichnung als SVG oder DXF.

### Was ist der Unterschied zu LightBurn oder LaserGRBL?

LaserGRBL ist freie Software, nur für Windows, auf das Senden von Bildern und G-Code ausgerichtet. LightBurn
ist kostenpflichtige, sehr umfassende Software, die auch CO2- und Galvo-Laser steuert. Laser Studio Pro ist
frei und kostenlos, läuft unter Windows, macOS und Linux und vereint in einem einzigen Programm die
Vorbereitung von Fotos, einen Vektoreditor, Werkzeuge, die Gegenstände herstellen (Boxen, Puzzles,
Schlüsselanhänger…), und die Steuerung des Lasergravierers. Es steuert nur GRBL-Lasergravierer.

## Das Gravieren

### Welche Leistung und Geschwindigkeit soll ich wählen?

Wählen Sie zuerst Ihr Material in der Liste **Material**: Es liefert Ausgangswerte. Gravieren Sie dann eine
**Testmatrix** auf ein Reststück desselben Materials, um Ihre eigenen zu finden: siehe
[Die Einstellungen finden](guide/trouver-les-reglages.md) und
[Geschwindigkeit, Leistung und Durchgänge](comprendre/vitesse-puissance-passes.md).

### Die Gravur ist unscharf, oder der Schnitt geht nicht durch

Eine unscharfe oder breite Gravur kommt fast immer vom Fokus: siehe
[Fokus und Spotgröße](comprendre/focale.md). Beim Schneiden fügen Sie einen Durchgang hinzu oder senken die
Geschwindigkeit. Weitere Fälle stehen unter [Es funktioniert nicht – was tun?](guide/depannage.md).

### Das ausgeschnittene Teil hat nicht die richtigen Maße

Der Laser entfernt einen dünnen Materialstreifen: die **Schnittfuge**. Siehe
[Die Schnittfuge](comprendre/kerf.md), um sie zu messen und auszugleichen.

## Das Projekt

### Wie melde ich ein Problem oder schlage eine Idee vor?

Siehe [Hilfe erhalten](obtenir-de-l-aide.md): E-Mail an den Support, WhatsApp-Community und die
Ticket-Seite des Projekts auf GitHub.

### Wie kann ich das Projekt unterstützen?

Indem Sie es bekannt machen, Ihre Gravuren in der Community teilen, Probleme melden… oder den Entwicklern über
die Seite [ko-fi](https://ko-fi.com/jb3dlaser) einen Kaffee spendieren (die Schaltfläche mit der Tasse oben
rechts im Fenster oder **Hilfe › Über und Unterstützung…**).

Ein Begriff ist Ihnen unklar? Siehe das [Glossar](glossaire.md).
