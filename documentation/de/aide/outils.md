# Die Werkzeuge

Laser Studio Pro vereint Werkzeuge, die Ihrer Kreativität freien Lauf lassen: Sie wählen ein paar
Einstellungen, das Werkzeug zeichnet das Teil und schickt es an den Vektoreditor, mit Schnitt und Gravur
schon auf ihre Ebenen verteilt. Danach können Sie es wie jede Zeichnung bearbeiten.

Die meisten Werkzeuge stehen im Menü **Werkzeuge**. Die Werkzeuge zum Anordnen öffnen sich aus dem
Vektoreditor.

## Ein Teil erstellen

Die Vorlagenbibliothek und die Generatoren haben jeweils ihre eigene Seite:

- [Vorlagenbibliothek](outil-bibliotheque.md): gravierfertige Vorlagen;
- [Box](outil-boite.md): Box mit Fingerzinken nach Maß;
- [Puzzle](outil-puzzle.md): zum Ausschneiden, über einem Foto;
- [Weihnachtskugel](outil-boule-de-noel.md): Kugel mit Namen und Motiven;
- [Schlüsselanhänger](outil-porte-cles.md): Name oder Bild, in Serie;
- [Untersetzer](outil-dessous-de-verre.md): rund oder eckig, Text oder Bild;
- [Girlande / Name](outil-guirlande.md): Buchstaben zum Aufhängen oder Aufstellen;
- [Stencil Studio](outil-stencil.md): ein Foto oder eine Zeichnung wird zu einer Platte zum Ausschneiden;
- [QR-Code](outil-code-qr.md): Link, Text oder WLAN zum Gravieren.

### Das Fenster der Generatoren

Sie teilen sich ein Fenster. Links die Liste der Werkzeuge in zwei Gruppen: **Vorlagen** (die Bibliothek)
und **Erstellen** (die Generatoren), jedes mit einer beschreibenden Zeile. Wenn das Fenster schmal ist
(weniger als 1400 Pixel breit, zum Beispiel auf einem Laptop-Bildschirm), behält die Liste nur die Symbole,
um den Einstellungen Platz zu lassen: Fahren Sie mit der Maus über ein Symbol, um den Namen des Werkzeugs zu
lesen.

Der kleine Pfeil **«** oben in der Liste oder **Strg+B** klappt sie ein, damit das Werkzeug die ganze Breite
erhält; der Pfeil **»** (oder Strg+B) öffnet sie wieder. Diese Wahl bleibt für die nächsten Male erhalten. Bei
eingeklappter Liste wechseln **Strg+Bild ab** und **Strg+Bild auf** von einem Werkzeug zum anderen.

Oben Name und Beschreibung des angezeigten Werkzeugs; rechts öffnet die Schaltfläche **?** (oder F1) seine
Hilfeseite im Browser, und die Vollbild-Schaltfläche (oder F11) vergrößert das Fenster. In der Mitte die
Einstellungen und die Vorschau des Werkzeugs. Unten dieselben Schaltflächen für jedes Werkzeug:

- **Zurücksetzen** links setzt die Einstellungen des angezeigten Werkzeugs auf ihre Ausgangswerte zurück
  (sein Tooltip sagt, was bleibt); bei der Bibliothek, die keine Einstellungen hat, ist es ausgegraut;
- in der Mitte der Zustand der Vorschau („Vorschau aktuell“, „Vorschau wird berechnet…“) oder, in Rot, was
  die Herstellung des Teils verhindert: **Importieren** bleibt dann ausgegraut, bis es behoben ist;
- **Abbrechen** und **Importieren** rechts. **Importieren** fügt das angezeigte Teil (oder die Vorlage) hinzu;
  manchmal sagt es, was es tun wird („10 Schlüsselanhänger platzieren“).

Das Menü **Werkzeuge** öffnet das Fenster beim gewählten Werkzeug; die Schaltfläche **Generatoren** am
Anfang der Bearbeitungsleiste des Vektoreditors beim zuletzt verwendeten. Mit der Tastatur wechseln die
Pfeiltasten das Werkzeug in der Liste, **Strg+Bild ab** und **Strg+Bild auf** gehen von überall zum nächsten
oder vorherigen Werkzeug, und Tab geht von der Liste zu den Einstellungen, dann zu den Schaltflächen unten.

Nichts, was Sie einstellen, geht verloren: Die Einstellungen jedes Werkzeugs bleiben erhalten, auch wenn Sie
das Fenster mit **Abbrechen**, Esc oder dem Kreuz schließen, und von einem Start von Laser Studio Pro zum
nächsten. Das Fenster öffnet sich wieder beim zuletzt angezeigten Werkzeug, in der Größe und an der Stelle,
wo Sie es gelassen haben (auf einem angeschlossenen Bildschirm, wenn seiner nicht mehr angeschlossen ist).
Die in einem Werkzeug gewählte Schnitt- und Gravurebene wird von den anderen übernommen; sonst schlägt jedes
Werkzeug die erste Ebene des passenden Modus vor.

## Anordnen

Diese Werkzeuge wirken auf die Objekte des Vektoreditors: Bearbeitungsleiste oben über der Arbeitsfläche (und
ihr Menü **Mehr**) oder die Suche **F3**.

### In Serie duplizieren

Vervielfältigt die Auswahl in mehreren Exemplaren, im Raster oder automatisch angeordnet, jedes mit
eigenem Text (Namensliste, CSV-Datei, Nummer): siehe [Eine Serie gravieren](serie-et-csv.md).

### Auto-Anordnung

**Auto-Anordnung** (Menü **Anordnen** der Bearbeitungsleiste oben über der Arbeitsfläche des Vektoreditors)
platziert die Teile so dicht wie möglich auf der Platte, um Material zu sparen. Sie berücksichtigt die echte
Form der Teile: Ein kleines Teil kann in die Höhlung eines großen passen. Die Umrisse innerhalb eines Teils
(Löcher, gravierte Details) bleiben bei ihm und drehen sich mit. Die Teile werden vom größten zum kleinsten
platziert, zuerst unten links; **Strg+Z** macht den Vorgang rückgängig.

Die Einstellungen des Fensters:

- **Zu platzierende Teile**: **Die Auswahl** oder **Alle Objekte** (der aktiven Ebenen);
- **Blattbreite**, **Blatthöhe** und seine **untere linke Ecke** (X, Y): das zu füllende Blatt, das auch
  nur ein Teil der Arbeitsfläche sein kann;
- **Abstand zwischen den Teilen** (anfangs 2 mm) und **Rand am Blattrand** (3 mm);
- **Erlaubte Drehungen**: keine, 0° und 90°, Vierteldrehungen oder alle 45° (bessere Chancen, die Teile
  unterzubringen, aber langsamer);
- **Rasterfeinheit**: schnell (2 mm), normal (1 mm) oder genau (0,5 mm, langsamer); feiner packt sie die
  Teile dichter;
- **Kleine Teile in den Hohlräumen der Buchstaben unterbringen (O, D, A…)**: Der Hohlraum eines
  geschnittenen Teils nimmt die kleineren Teile auf, die hineinpassen, vor dem Blatt. Nur Schnittumrisse
  zählen; **Minimaler Hohlraum** lässt einen zu engen Hohlraum frei (das Aufhängeloch eines
  Schlüsselanhängers);
- **Aneinanderliegende Teile: Kante an Kante anordnen (gemeinsame Kanten)**: Nach dem Anordnen wird jedes
  Teil gegen seine Nachbarn geschoben; zwei Teile mit geraden Kanten teilen sich dann eine Kante, die nur
  einmal geschnitten wird, wenn **Gemeinsame Kanten nur einmal schneiden** angekreuzt ist (*Datei ›
  Einstellungen › GRBL-Konfiguration*). **Abstand aneinanderliegender Teile**: 0 mm ohne
  Kerf-Kompensation, sonst die Kerf-Breite, damit jedes Teil seine Maße behält.

### Platzierungsschablone

Schneidet eine Platte mit einer Tasche pro Objekt, um fertige Objekte immer an derselben Stelle zu
gravieren: siehe [Platzierungsschablone](gabarit.md).

### Text entlang eines Objekts

Wählen Sie einen Text und eine Form, dann **Pfade und Text › Text entlang der Kurve biegen** (oder F3):
Der Text folgt dem Umriss der Form. Text auf einem Kreis und Medaillentext: siehe
[Text entlang einer Kontur](texte-sur-un-contour.md).

## Bilder vorbereiten

### Bildvektorisierung

Der Reiter **Bildvektorisierung** verwandelt ein Bild (Logo, Strichzeichnung) in eine Vektorzeichnung, in
Schwarz-Weiß oder in Farbe, und schickt sie dann an den Editor. Siehe [Vektorbilder](images-vectorielles.md) und
[Die Bildvektorisierung](../reference/vectorisation.md).

### Rasteralgorithmen vergleichen

In der Leiste eines Bildes der Arbeitsfläche zeigt diese Schaltfläche eine Miniatur Ihres Bildes für jeden
Rasteralgorithmus, mit Ihren aktuellen Einstellungen. Klicken Sie auf die Miniatur, die Ihnen gefällt, um
diesen Algorithmus zu wählen.

### Farbtrennung / Glas

Der Reiter **Farbtrennung / Glas** bereitet ein Farbbild auf Glas vor: Der dunkle Teil wird auf das Glas
graviert, die Farbe auf eine transparente Folie gedruckt, die auf die Rückseite geklebt wird. Der zu
gravierende Teil kommt als Bild auf die Arbeitsfläche von *Vorbereiten*, mit den Glaseinstellungen (schwarzer
Hintergrund, Negativ, Spiegelung), die sich wie die jedes Bildes ändern lassen. Eine Simulation zeigt das
hinterleuchtete Ergebnis, und ein Testraster hilft, den Punktzuwachs einzustellen. Siehe
[Farbtrennung / Glas](outil-separation.md).

## Die Maschine einrichten

### Fokussierlaser

**Werkzeuge › Laser zum Fokussieren einschalten** schaltet den Laser mit geringer Leistung (standardmäßig 3 %)
dort ein, wo der Laserkopf steht, um seine Höhe einzustellen, bis der Punkt so fein wie möglich ist. Ein zweiter
Klick schaltet ihn aus. Er geht auch von selbst aus: nach 30 Sekunden, vor jeder in der Anwendung verlangten
Bewegung und beim Trennen oder Schließen der Anwendung.

Die Leistung wird unter **Datei › Einstellungen… › GRBL-Konfiguration**, **Leistung beim Fokussieren**,
eingestellt und kann 5 % nicht überschreiten.

!!! danger "Ein Laser bleibt auch bei wenigen % gefährlich"
    Er kann die Augen dauerhaft schädigen, direkt oder durch Reflexion, und ein ruhender Punkt kann das Material
    verbrennen oder entzünden. Tragen Sie eine für Ihren Laser geeignete Schutzbrille, bleiben Sie bei der
    Maschine und wählen Sie die niedrigste ausreichende Leistung. Wenn der Computer hängt oder das Kabel
    abgezogen wird, kann die Anwendung den Laser nicht mehr ausschalten: Trennen Sie den Lasergravierer vom Strom.

### Testmatrix

**Werkzeuge › Testmatrix** graviert ein Raster aus Quadraten, jedes mit einer anderen Leistung und
Geschwindigkeit. Auf einem Reststück Ihres Materials zeigt es auf einen Blick die richtige Einstellung, die
Sie dann in Ihr Materialprofil übertragen. Der Test lässt sich auch aus einem Bild machen: eine gewählte
Datei oder das auf der Arbeitsfläche ausgewählte Bild (oder das einzige auf der Arbeitsfläche), mit seinen
Einstellungen.

**Weitere Tests online (MGL)…** öffnet den [Multi-Generator von Kpc29Laser](https://kpc29laser.fr/MGL/MGL.html) im
Browser, eine unabhängige Website: Schnitt, Kerf, Tiefe, Platzierungsraster. Wählen Sie **LaserGRBL**, laden Sie
die `.nc`-Datei herunter und öffnen Sie sie mit **Datei › Vorhandenen G-Code importieren**. Die Leistungen reichen
von 0 bis 1000: Sie stimmen nur, wenn der S-Max Ihrer Maschine (`$30`) 1000 ist. Prüfen Sie vor dem Start die
Vorschau.

**Weitere Tests online (MGL) – Beta-Version…** öffnet die [nächste Version derselben Website](https://kpc29laser.fr/beta/mgl/index.html), noch in
Erprobung: Fehler sind möglich. Wählen Sie dort **Laser Studio Pro** als Software; die `.nc`-Datei wird genauso
geöffnet, mit derselben Vorsicht beim S-Max.

### Kamera

Eine Webcam über der Arbeitsfläche zeigt die Platte unter der Zeichnung des Vektoreditors, um die Arbeit
genau auf dem Werkstück zu platzieren: siehe [Die Kamera](camera.md).

### Gravurverlauf

**Datei › Gravurverlauf…** listet jeden an den Lasergravierer gesendeten Auftrag auf, vom neuesten zum ältesten:
Datum, Ergebnis (beendet, gestoppt, GRBL-Fehler), **echte Dauer**, **geschätzte Dauer** und die **Differenz**
zwischen beiden, gravierte Strecke, Anzahl der Zeilen und Maschine. Unten im Fenster steht die gesamte
Gravierzeit.

**Exportieren (CSV)…** öffnet den Verlauf in einer Tabellenkalkulation, zusätzlich mit maximaler
Geschwindigkeit und Leistung, Gesamtgröße und Maschineneinstellungen. Der Verlauf bleibt auf dem Computer
(Datei `historique-gravures.jsonl` im Datenordner); **Verlauf leeren** löscht ihn.

### Makros

Ein Makro sendet mit einem Klick einige Zeilen G-Code, aus dem Rahmen **Aufträge** des
Bereichs **Lasergravierer**: siehe [Makros](macros.md).

## Laser Studio Compagnon { #laser-studio-compagnon }

Der Compagnon ist ein kleiner Computer (zum Beispiel ein Raspberry Pi), der per USB mit dem Lasergravierer
verbunden ist: Er empfängt Gravuren über das Netzwerk und führt sie selbst aus, auch wenn dieser Computer
ausgeschaltet ist. Er wird separat installiert (Paket `laser-studio-compagnon`).

Die Seite **Laser Studio Compagnon** unter **Datei › Einstellungen** koppelt ihn ein für alle Mal mit Laser
Studio:

1. Die im lokalen Netzwerk gefundenen Compagnons werden aufgelistet; klicken Sie auf Ihren oder geben Sie
   seine Adresse ein (zum Beispiel `192.168.1.20` oder `atelier.local:8443`), dann **Zertifikat prüfen**.
2. Führen Sie auf dem Compagnon `sudo laser-compagnon pair` aus. Er zeigt einen 6-stelligen Code und den
   **Fingerabdruck** seines Zertifikats: Prüfen Sie, dass er derselbe ist wie in Laser Studio. Weicht er ab,
   koppeln Sie nicht: Ein anderes Gerät antwortet vielleicht an seiner Stelle.
3. Geben Sie den Code ein (5 Minuten gültig), dann **Koppeln**.

Der Compagnon kommt in die Liste der gekoppelten Compagnons; **Vergessen** entfernt ihn. **Neu starten…** und
**Herunterfahren…** starten den Computer des in der Liste gewählten Compagnon nach Bestätigung neu oder fahren
ihn herunter: Dafür muss er mit einem Administratorcode gekoppelt worden sein (`sudo laser-compagnon pair
--admin`), und es darf keine Gravur laufen. Ein heruntergefahrener Compagnon wird vor Ort wieder
eingeschaltet. Laser Studio prüft sein Zertifikat bei jeder Verbindung: Ändert es sich, wird die Verbindung
verweigert. Ändert er seine Adresse im Netzwerk, wird er ohne neue Kopplung wiedergefunden.

### Mit dem Compagnon gravieren

Nach der Kopplung erscheint jeder am Compagnon angeschlossene Lasergravierer in der Portliste des Bereichs
**Lasergravierer**, als „Compagnon Werkstatt / Phecda“. Ein nach Laser Studio eingeschalteter Compagnon oder
ein gerade daran angeschlossener Lasergravierer erscheint dort innerhalb von 30 Sekunden, oder sofort mit der
Schaltfläche zum Aktualisieren neben der Liste. **Verbinden** verbindet sich mit ihm wie mit einem
USB-Lasergravierer: Live-Position, Bewegungen, Referenzfahrt, Entsperren, Arbeitsursprung, Umriss, Pause,
Fortsetzen und Not-Halt funktionieren wie gewohnt.

**An den Laser senden** schickt den G-Code an den Compagnon (mit der Miniatur der 2D-Vorschau und der
geschätzten Dauer), der ihn selbst graviert: Der Fortschritt erscheint in Laser Studio, aber Sie können das
Programm schließen oder diesen Computer ausschalten, und die Gravur geht weiter. Wenn Sie sich während einer
Gravur wieder mit dem Lasergravierer verbinden (von diesem oder einem anderen Computer), findet Laser Studio die
Gravur wieder: Ihr G-Code erscheint in der 2D-Vorschau, mit dem bereits Gravierten, und der Fortschritt läuft
weiter, als wäre sie von hier gestartet worden (Pause, Stopp, Ende der Gravur).

### Mehrere Lasergravierer parallel

Jede Gravur hat ihren eigenen Tab, und der Bereich **Lasergravierer** wird sofort frei, um die nächste auf
einem anderen Gravierer zu starten: siehe [Mehrere Lasergravierer parallel](graveuses-en-parallele.md).

### Der Reiter Compagnon

Der Reiter **Compagnon** des unteren Bereichs zeigt, was auf einem Compagnon liegt (oben gewählt;
**Aktualisieren** liest seine Liste neu):

- die **Dateien**, die er aufbewahrt, mit ihrer Vorschau (der Miniatur der 2D-Vorschau, mit der Datei
  gesendet), ihrem Datum, ihren Maßen (aus dem G-Code gelesen), ihrer Zeilenzahl und ihrer geschätzten Dauer.
  Wählen Sie eine Datei und eine Maschine, dann **Gravieren**: Nach Bestätigung (Werkstück an seinem Platz,
  niemand nahe am Laser) graviert der Compagnon sie direkt, ohne die Vorbereitung erneut zu durchlaufen.
  **Umbenennen…** (oder ein Doppelklick auf die Datei) ändert ihren Namen, **Löschen** entfernt sie vom
  Compagnon;
- **Aktuellen G-Code senden** legt den G-Code der Konsole dort ab, **ohne ihn zu gravieren**: Er kommt in die
  Liste, mit der geschätzten Dauer und einer Miniatur der 2D-Vorschau, um später graviert zu werden (aus
  diesem Reiter oder von einem anderen Computer). Laser Studio fragt nach seinem Namen und warnt Sie vorher,
  wenn der G-Code von vor einer Änderung der Einstellungen stammt;
- der **Verlauf** seiner Gravuren: Datum, Maschine und Ergebnis (beendet, abgebrochen, unterbrochen). Bei
  einer unterbrochenen Gravur (Not-Halt, Stromausfall) setzt **Gravur fortsetzen** dort fort, wo sie
  angehalten hat; war die Position verloren, führen Sie zuerst eine Referenzfahrt aus (sonst verweigert der
  Compagnon). Eine Gravur lässt sich nur einmal fortsetzen.

### Konsole, GRBL-Einstellungen und Makros

Die **Konsole** des Bereichs **Lasergravierer** und die **Makros** laufen ebenfalls über den Compagnon: Jede
Zeile wird an den Lasergravierer gesendet, und seine Antwort erscheint in der Konsole. `$H` startet die
Referenzfahrt wie die Schaltfläche. Das Lesen der Einstellungen (`$$`) zeigt die GRBL-Einstellungen des
Lasergravierers, und eine Zeile wie `$110=3000` ändert sie (sie werden sofort neu gelesen).

Konsole, Makros und das Schreiben von Einstellungen verlangen einen als **Administrator** gekoppelten
Computer (Code von `sudo laser-compagnon pair --admin`); sonst sagt es die Konsole. Bewegungen, Umriss
(Rechteck oder eng um die Teile), Referenzfahrt und Gravuren bleiben allen gekoppelten Computern erlaubt.
Während einer Gravur wird die Konsole verweigert: Gestoppt wird über **Pause** oder **Not-Halt**.

Ist der Lasergravierer bei der Verbindung **pausiert** (Zustand „Hold“), sagt es die Konsole: Klicken Sie auf
**Fortsetzen** (grüne Schaltfläche, F8). Seine Einstellungen werden danach gelesen (im Pausenzustand
verweigert GRBL ihre Herausgabe).
