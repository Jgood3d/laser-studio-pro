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
- [Stencil Studio](outil-stencil.md): ein Foto oder eine Zeichnung wird zu einer Platte zum Ausschneiden.

### Das Fenster der Generatoren

Sie teilen sich ein Fenster. Links die Liste der Werkzeuge in zwei Gruppen: **Vorlagen** (die Bibliothek)
und **Erstellen** (die Generatoren), jedes mit einer beschreibenden Zeile. Wenn das Fenster schmal ist
(weniger als 1400 Pixel breit, zum Beispiel auf einem Laptop-Bildschirm), behält die Liste nur die Symbole,
um den Einstellungen Platz zu lassen: Fahren Sie mit der Maus über ein Symbol, um den Namen des Werkzeugs zu
lesen.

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

Vervielfältigt die Auswahl in mehreren Exemplaren, in einem Raster angeordnet oder automatisch
verschachtelt. Jedes Exemplar kann seinen eigenen Text erhalten: Geben Sie eine Liste von Namen ein, einen
pro Zeile, und Sie erhalten einen Schlüsselanhänger pro Name. Ohne Liste wird ein Text, der `{n}` enthält,
nummeriert: „Nr. {n}“ ergibt „Nr. 1“, „Nr. 2“… (`{n:03}`: 001, 002…).

Das Kästchen **Teil für Teil gravieren und schneiden** lässt jedes Exemplar gravieren und dann schneiden,
bevor es zum nächsten geht (siehe *Die Schneidreihenfolge* in
[Wie Sie mit einem Vektorbild gravieren oder schneiden](graver-decouper-vectoriel.md)).

### Auto-Anordnung

**Auto-Anordnung** (Menü **Anordnen** der Bearbeitungsleiste oben über der Arbeitsfläche des Vektoreditors)
platziert die Teile so dicht wie möglich auf der Platte, um Material zu sparen. Sie berücksichtigt die echte
Form der Teile: Ein kleines Teil kann in die Höhlung eines großen passen. Stellen Sie die Größe der Platte,
den Abstand zwischen den Teilen und die erlaubten Drehungen ein.

### Platzierungsschablone

Schneidet eine Platte mit einer Aussparung pro Objekt, in seiner Form und Größe, mit etwas Spiel. Legen Sie
Ihre Schlüsselanhänger, Stifte oder Flaschenöffner hinein: Sie werden immer an derselben Stelle graviert.
Die Aussparungen sind wie die Exemplare von *In Serie duplizieren* angeordnet, damit jede Gravur genau auf
ihre Aussparung trifft.

### Text entlang eines Objekts

Wählen Sie einen Text und eine Form, dann lässt **Mehr › Text entlang der Kurve biegen** (oder F3) den Text
dem Umriss der Form folgen, zum Beispiel einem Kreis.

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

### Testmatrix

**Werkzeuge › Testmatrix** graviert ein Raster aus Quadraten, jedes mit einer anderen Leistung und
Geschwindigkeit. Auf einem Reststück Ihres Materials zeigt es auf einen Blick die richtige Einstellung, die
Sie dann in Ihr Materialprofil übertragen. Der Test lässt sich auch aus einem Bild machen: eine gewählte
Datei oder das auf der Arbeitsfläche ausgewählte Bild (oder das einzige auf der Arbeitsfläche), mit seinen
Einstellungen.

### Kamera

**Datei › Einstellungen › Kamera**: Eine Kamera über der Arbeitsfläche zeigt die Platte im Vektoreditor, um
die Zeichnung genau auf dem Werkstück zu platzieren. Zwei Assistenten führen durch die Einstellungen:
Kalibrierung des Objektivs (mit einem gedruckten Schachbrett), dann Ausrichtung auf die Arbeitsfläche (mit
gravierten Markern).

Die Kamera kann auch an einem **Laser Studio Compagnon** angeschlossen sein: Seine Kameras erscheinen in der
Liste („Compagnon Werkstatt / Webcam“) und werden wie eine Webcam des Computers verwendet, Assistenten
inbegriffen. Jedes Bild ist ein Foto, das der Compagnon im Moment der Anfrage aufnimmt.

**Werkzeuge › Live-Kameraansicht…** öffnet das Bild der unter **Datei › Einstellungen › Kamera** gewählten
Kamera in einem eigenen Fenster: Sie können es während der Gravur geöffnet lassen, auf einen zweiten
Bildschirm legen und vergrößern. **Verzerrung korrigieren** wendet die Kalibrierung des Objektivs an
(ausgegraut, solange das Objektiv nicht kalibriert ist). Unten die Bildgröße und die Anzahl der Bilder pro
Sekunde (nur wenige mit einer Compagnon-Kamera). Die Kamera ist nur eingeschaltet, solange das Fenster offen
ist.

Die **Ausrichtung** nutzt 4 Marker (AprilTags von 40 mm) in den Ecken der Arbeitsfläche, auf ein Blatt
gedruckt oder graviert. Ihre Ausrichtung spielt keine Rolle. Das Portal kann manche verdecken: Machen Sie 2
oder 3 Aufnahmen und verschieben Sie es dazwischen, und der Assistent behält alle Marker, die er gesehen hat.
Er nennt die Größe einer Zelle in Pixeln (6 px oder mehr für eine zuverlässige Erkennung). Geben Sie auch
die **Höhe der Marker** an: 0, wenn sie auf ein flach auf der Arbeitsfläche liegendes Blatt gedruckt sind,
die Materialstärke, wenn sie darauf graviert sind. Gedruckte Marker bleiben an ihrem Platz: Sie wiederholen
die Ausrichtung nicht für jedes Werkstück.

**Kamera-Hintergrund**: im Vektoreditor das Menü **Ansicht** oben rechts über der Arbeitsfläche:
„Kamera-Hintergrund“ zeigt das Kamerabild unter dem Raster, und „Kamerabild aktualisieren“ nimmt es neu auf
(nach dem Hinlegen oder Verschieben des Materials). Jedes Mal fragt das Programm nach der **Materialstärke**,
von der Arbeitsfläche aus gemessen: Die Oberseite eines dicken Werkstücks wird höher als die Marker gesehen
und erscheint zu den Bildrändern hin verschoben, und diese Korrektur bringt sie an ihren echten Platz zurück.
Geben Sie 0 ein, wenn das Werkstück flach auf der Arbeitsfläche liegt.

Diese beiden Höhen lassen sich auch unter **Datei › Einstellungen › Kamera** einstellen: „Höhe der Tags“
(mit dem Ausrichtungsassistenten geteilt) und „Materialstärke“ (gespeichert und beim Aktualisieren des
Kamerabilds verwendet).

### Gravurverlauf

**Datei › Gravurverlauf…** listet jeden an den Lasergravierer gesendeten Auftrag auf, vom neuesten zum ältesten:
Datum, Ergebnis (beendet, gestoppt, GRBL-Fehler), **echte Dauer**, **geschätzte Dauer** und die **Differenz**
zwischen beiden, gravierte Strecke, Anzahl der Zeilen und Maschine. Unten im Fenster steht die gesamte
Gravierzeit.

**Exportieren (CSV)…** öffnet den Verlauf in einer Tabellenkalkulation, zusätzlich mit maximaler
Geschwindigkeit und Leistung, Gesamtgröße und Maschineneinstellungen. Der Verlauf bleibt auf dem Computer
(Datei `historique-gravures.jsonl` im Datenordner); **Verlauf leeren** löscht ihn.

### Makros

Ein Makro sendet mit einem Klick ein paar Zeilen G-Code: den Kopf um 20 mm verschieben, zum Ursprung der
Maschine zurückkehren, einen Pointer mit geringer Leistung einschalten… Seine Schaltflächen erscheinen unter
den Job-Aktionen (Umriss, Ursprung, Wiederholen), neben den manuellen Bewegungen.

**Datei › Einstellungen…**, Seite *Makros*, oder die Schaltfläche rechts neben den Job-Aktionen öffnet den
Editor (**Speichern** übernimmt die Liste, **Änderungen verwerfen** kehrt zur gespeicherten Liste zurück):

- **Hinzufügen**, **Duplizieren**, **Löschen**, **Nach oben**, **Nach unten**: die Liste der Makros, in der
  Reihenfolge der Schaltflächen;
- **Name** (der Text der Schaltfläche) und **Tooltip**;
- **Vor dem Senden bestätigen lassen**;
- **Maschinenprofile**: die Maschinen, bei denen das Makro erscheint. Kein Kästchen angehakt: alle
  Maschinen;
- **G-Code**: ein Befehl pro Zeile. Kommentare nach „;“ werden entfernt.

Ein Makro wird nur gesendet, wenn der Lasergravierer verbunden ist, und nie, während ein Auftrag gesendet wird.
Wenn es **den Laser einschaltet** (M3 oder M4 mit einer Leistung S über 0), ist es mit einem ⚠ markiert und
es wird immer eine Bestätigung verlangt, mit **Nein** als Standard.

Makros werden in der Datei `macros.yaml` im Datenordner von Laser Studio Pro gespeichert. **Exportieren…**
und **Importieren…** erlauben, sie zu teilen. Die Datei lässt sich auch von Hand lesen und bearbeiten:

```yaml
macros:
  - name: Verschieben +20 X +10 Y
    tooltip: Verschiebt den Kopf, Laser aus
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Pointer 1 %
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

> **Achtung**: Denken Sie in G91 (relative Bewegungen) daran, am Ende des Makros zu G90 zurückzukehren,
> sonst würde der nächste Auftrag an der falschen Stelle beginnen.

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

Bei einem Compagnon-Lasergravierer öffnet **An den Laser senden** einen Verfolgungsreiter für diese Gravur, nach
dem Lasergravierer benannt: 2D-Vorschau seines G-Codes mit dem Kopf und den schon gravierten Linien, Fortschritt
und seine Schaltflächen **Pause** / **Fortsetzen**, **Stoppen** und **Not-Halt**. Der Bereich
**Lasergravierer** wird sofort frei: Bereiten Sie den nächsten Auftrag vor, wählen Sie einen anderen Lasergravierer
(desselben oder eines anderen Compagnon) und starten Sie ihn; jede Gravur hat ihren Reiter.

Ein Lasergravierer, dessen Reiter offen ist, ist in der Portliste ausgegraut: Schließen Sie seinen Reiter (das
Kreuz), um ihn wieder zu wählen. Das Schließen des Reiters einer unbeendeten Gravur verlangt eine Bestätigung
und stoppt sie nicht: Sie läuft auf dem Compagnon weiter. Der **Not-Halt** der Kopfzeile (F9) stoppt alle
laufenden Gravuren; der eines Reiters nur seine eigene. Ebenso gilt **Pause** / **Fortsetzen** der Kopfzeile
für alle, die eines Reiters nur für seine eigene. Ein mit seinem Reiter beschäftigter Lasergravierer lässt sich
nicht wieder mit dem Bereich verbinden.

**Warteschlange starten (nacheinander)** (Reiter *Warteschlange* des unteren Bereichs) schickt die ganze
Warteschlange in **einen einzigen** Gravurreiter, auf den Lasergravierer des Bereichs (USB oder Compagnon): Er
zeigt den aktuellen Auftrag und seinen Platz in der Warteschlange („Job 2/5“), seinen Zustand und seinen
Fortschritt. Jeder gut beendete Auftrag startet den nächsten; der erste, der scheitert (Stopp, Alarm,
Stromausfall), stoppt die Warteschlange, und der Reiter zeigt, wo. Der Lasergravierer bleibt bis zum Ende der
Warteschlange beschäftigt und in der Portliste ausgegraut. Ist sie beendet, leert sich die Warteschlange; bei
einem Stopp bleibt sie im Reiter *Warteschlange*.

Eine vor dem Ende gestoppte USB-Gravur (Stopp, Alarm, Stromausfall) wird aus ihrem Reiter fortgesetzt:
**Von Gravieren aus fortsetzen** schließt den Reiter, gibt den Lasergravierer mit seinem Haltepunkt an den unteren
Bereich zurück und öffnet **Gravieren**, wo der Block *Start* zu **Entsperren**, **Referenzfahrt** und dann
**Auftrag fortsetzen** (F8) führt. Das Fortsetzen startet dann in einem neuen Gravurreiter: Seine Vorschau
zeigt den ganzen Auftrag mit den schon gravierten Linien, und der Gravurverlauf vermerkt „fortgesetzt ab
Zeile N“. Ein Fortsetzen lässt sich nur einmal starten. Der untere Bereich muss frei sein (trennen Sie
zuerst einen anderen Lasergravierer), und nach einem Stromausfall müssen Sie warten, bis der Port wieder geöffnet
ist.

Eine **unterbrochene** Compagnon-Gravur (Not-Halt, Stromausfall, Fehler des Lasergravierers) wird genauso
fortgesetzt: **Von Gravieren aus fortsetzen** schließt den Reiter, verbindet den unteren Bereich mit dieser
Maschine und öffnet **Gravieren**. Eine abgebrochene Gravur lässt sich nicht fortsetzen. Allgemeiner bietet
die Verbindung des Bereichs mit einer Compagnon-Maschine, deren letzte Gravur unterbrochen wurde, an, sie
fortzusetzen: derselbe Block *Start*, dieselbe Bestätigung, dasselbe F8. Der Compagnon setzt die Gravur fort,
und er verweigert:

- ein Fortsetzen ohne neue Referenzfahrt, wenn die Position verloren war: Führen Sie **Referenzfahrt** aus und
  setzen Sie dann fort. Nur eine Maschine, deren Einstellungen sagen, dass sie keine Referenzfahrt hat
  ($22=0), setzt ohne sie fort, mit der üblichen Warnung; im Zweifel (unlesbare Einstellungen) ist die
  Referenzfahrt Pflicht;
- ein zweites Fortsetzen derselben Gravur, selbst wenn zwei Computer gleichzeitig klicken.

Nur die letzte Gravur der Maschine wird angeboten: Ist eine weitere gefolgt, hat sich das Werkstück
wahrscheinlich geändert; ältere bleiben im Verlauf des Reiters **Compagnon**. Ein Compagnon, der zu alt für
diese Prüfungen ist, wird gekennzeichnet: Laser Studio verlangt dann selbst die Referenzfahrt und fordert Sie
auf, das Compagnon-Paket zu aktualisieren.

Gravuren, die beim Start von Laser Studio schon auf den Compagnons laufen (vor dem Schließen oder von einem
anderen Computer gestartet), öffnen jeweils wieder ihren Reiter, mit ihrem vom Compagnon heruntergeladenen
G-Code und dem schon Gravierten. Ebenso öffnet die Verbindung des Bereichs **Lasergravierer** mit einem
gravierenden Lasergravierer den Reiter seiner Gravur und gibt den Bereich frei.

Auch ein USB-Lasergravierer hat seinen Verfolgungsreiter: Der Bereich **Lasergravierer** übergibt ihm die schon
offene serielle Verbindung (ohne sie neu zu öffnen, so bleibt die Referenzfahrt erhalten) und wird für einen
anderen Lasergravierer frei. Dieser Computer sendet die Zeilen selbst: Der Reiter schließt sich nicht, bis die
Gravur beendet oder gestoppt ist, und das Beenden von Laser Studio stoppt sie. Wenn Sie den Reiter schließen,
kommt der Lasergravierer verbunden zum Bereich zurück; nach einem Stopp setzt **Fortsetzen** des Bereichs dort
fort, wo die Gravur angehalten hat.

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

---

*Die vorherige Version von Stencil Studio (Menü **Werkzeuge › Stencil Studio**), die Werkstatt für Schablonen und Lichteffekte, hat eine eigene, separate Dokumentation.*
