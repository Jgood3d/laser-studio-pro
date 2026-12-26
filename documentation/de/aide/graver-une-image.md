# Wie Sie ein Bild gravieren

Ein Foto, eine Zeichnung oder ein Logo wird im Reiter **Vorbereiten**, dem Editor, graviert: Sie
importieren das Bild auf die Arbeitsfläche, passen es an, und Laser Studio Pro verwandelt es Zeile für
Zeile in gravierte Punkte. Es kann auf demselben Werkstück neben Text, Formen und einem Schnitt liegen
(siehe [Wie Sie mit einem Vektorbild gravieren oder schneiden](graver-decouper-vectoriel.md)).

## Kurz gesagt

1. Klicken Sie im Reiter *Vorbereiten* auf **Importieren** oder ziehen Sie die Datei auf das Fenster (PNG,
   JPEG, BMP, WebP oder TIFF). Das Bild wird zu einem Objekt der Arbeitsfläche; ausgewählt zeigt es seine
   **Einstellungen** im Eigenschaftenbereich und seine **Schaltflächen** oben über der Arbeitsfläche.
2. Geben Sie ihm die gewünschte **Größe**, wie jedem Objekt (Griffe oder Breite und Höhe in den
   Eigenschaften).
3. Wählen Sie die **Bildvoreinstellung** (heller oder schwarzer Hintergrund) und die **Ebene** des Bildes.
4. Stellen Sie **Helligkeit, Kontrast, Gamma und Schärfe** ein und beobachten Sie dabei die Vorschau.
5. Wählen Sie den **Rasteralgorithmus**.
6. **Erzeugen Sie den G-Code** und prüfen Sie ihn in *Gravieren*.

## Größe und Position

Das Bild wird auf der Arbeitsfläche verschoben, gedreht und in der Größe geändert wie jedes Objekt des
Editors; Größe und Position stehen im Eigenschaftenbereich.

Die **Position des Auftrags auf der Arbeitsfläche** (Ankerpunkt des Ursprungs, X-Versatz und Y-Versatz)
wird im Reiter *Gravieren* eingestellt, wo Sie den Auftrag gestrichelt auf der Arbeitsfläche sehen. Das
Kästchen **Weg optimieren** liegt daneben im Rahmen **Erzeugung**: Es ändert die Reihenfolge der Pfade im
erzeugten G-Code, nicht die Anzeige.

Beim Import wird das Bild in seiner Originalgröße eingefügt oder verkleinert, wenn es über die
Arbeitsfläche hinausragt. Die Bearbeitungsleiste oben über der Arbeitsfläche erlaubt außerdem, es um 90° zu
**drehen**, es zu **spiegeln** (horizontal oder vertikal) und es zu **löschen**.

**Bild zuschneiden** (dieselbe Leiste) öffnet das ganze Bild: Zeichnen Sie den zu behaltenden Rahmen,
verschieben Sie ihn durch Ziehen im Inneren, ändern Sie seine Größe an den Ecken und Kanten (nach Wunsch
mit **Seitenverhältnis beibehalten**). Das Bild behält seinen Platz und Maßstab: Nur was außerhalb des
Rahmens liegt, verschwindet. Der Rahmen lässt sich weiter ändern: Öffnen Sie das Zuschneiden erneut, um ihn
zu vergrößern, oder klicken Sie auf **Ganzes Bild**, um zum vollständigen Bild zurückzukehren.

## Die Bildvoreinstellung

Der Laser graviert nicht auf jeder Oberfläche gleich. Die Liste **Bildvoreinstellung** im Bildbereich
stellt Hintergrund, Negativ, Töne, Schärfe und Rasterung auf einmal ein; **+** speichert Ihre Einstellungen
als eigene Voreinstellung, **−** löscht eine. Ein Bild, das Sie nie bearbeitet haben, erhält die vom
**Material** des Projekts vorgeschlagene Voreinstellung (Liste **Material** von *Vorbereiten*); ein von
Ihnen angepasstes Bild behält seine Einstellungen.

- **Heller Hintergrund** (Holz, Karton, Leder): Der Laser **dunkelt ab**, was er verbrennt. Die dunklen
  Bereiche des Bildes werden graviert.
- **Schwarzer Hintergrund** (eloxiertes Aluminium, lackiertes Glas, Schiefer, schwarzes Acryl): Der Laser
  **hellt auf**, was er verbrennt. Das Bild wird automatisch invertiert, damit das Ergebnis dem Foto
  ähnelt.

Die Wahl der Voreinstellung hakt das Kästchen **Farben invertieren (Negativ)** für Sie an oder ab; Sie
können es auch von Hand setzen.

## Die Gravurebene

Das Bild wird mit der **Leistung** und **Geschwindigkeit** einer Ebene im Modus *Gefüllte Gravur*
graviert: der Ebene des Bildes, die wie bei jedem Objekt im Eigenschaftenbereich gewählt wird. Wenn sich
mehrere Bilder überlappen, wird der gemeinsame Bereich zweimal graviert. Die Einstellungen der Ebene werden
im Reiter *Konfigurieren* geändert. Siehe [Ebenen und Materialien verstehen](calques-et-materiaux.md).

## Die Bildeinstellungen

| Einstellung | Wirkung |
|------------|--------|
| Helligkeit | Hellt das ganze Bild auf oder dunkelt es ab |
| Kontrast   | Treibt Hell und Dunkel auseinander: Das Bild wird klarer |
| Gamma      | Hellt die Mitteltöne auf oder dunkelt sie ab, ohne Schwarz und Weiß anzurühren |
| Schärfe    | Betont die Konturen: Gesichter, kleine Details und Text treten besser hervor. Über 60 können Lichthöfe entstehen |
| Filter anwenden | **Comic-Effekt**: dunkelt die Ränder der Linien ab, für einen Comic-Look. Ein Fenster öffnet sich mit zwei Schiebereglern, und die Vorschau folgt ihnen live: **Maskenradius** (in mm auf dem Werkstück: kleiner Radius, feine Linien; großer Radius, dicke Linien und schwarze Flächen) und **Schwarzanteil** (höher bedeutet mehr Schwarz um die Linien). **OK** behält den Effekt, **Abbrechen** stellt das vorherige Bild wieder her. Erneutes Wählen von „Comic-Effekt“ erlaubt, ihn anzupassen, „Keiner“ entfernt ihn |

Jede Einstellung lässt sich mit **Strg+Z** rückgängig machen und mit **Strg+Y** wiederholen.
**Zurücksetzen** (Leiste der Arbeitsfläche) setzt die Einstellungen auf null und behält Zuschnitt und
Auflösung. Die Schaltfläche **Original anzeigen** zeigt die Bilder der Arbeitsfläche ohne Einstellungen
oder Rasterung; ein zweiter Klick kehrt zur gerasterten Darstellung zurück. Das ist nur eine Ansicht: Die
Gravur hängt nicht davon ab.

## Ein bereits gerastertes Bild gravieren (Image-R, GIMP…)

Wenn Ihr Bild schon von einem anderen Programm gerastert wurde (in Schwarz-Weiß), öffnen Sie es und haken
Sie dann **Bereits gerastertes Bild (unverändert gravieren)** unter der Liste der Algorithmen an. Jeder
Punkt wird dann genau wie in Ihrer Datei graviert: keine Tonanpassung, keine Schärfe, keine neue Rasterung
(diese Felder sind ausgegraut).

- **Auflösung**: Eingeschaltet entspricht sie den Pixeln des Bildes (1 Pixel = 1 Gravurlinie). Ein PNG, das
  seine DPI enthält (254 DPI ergeben 10 Linien/mm), kommt in der richtigen Größe an. Ausgeschaltet kehrt der
  vorherige Auflösungsmodus zurück.
- **Größenänderung**: ohne Glättung (nächster Nachbar), damit die Punkte nicht verschwimmen; die Größe in mm
  lässt sich weiter ändern.
- **Negativ und Spiegelungen**: immer verfügbar.
- Ist das Bild nicht schwarz-weiß (zum Beispiel ein graues Foto), warnt die Statusleiste: Es würde einfach
  mit einem Schwellwert umgewandelt, ohne Rasterung.

## Die Rasterung

Ein Laser kann kein Grau: An jedem Punkt graviert er oder nicht. Die **Rasterung** ahmt Graustufen nach,
indem sie die Dichte der gravierten Punkte verändert, wie in einer gedruckten Zeitung.

| Algorithmus | Ergebnis |
|------------|-------|
| Floyd-Steinberg | Am gebräuchlichsten, gut für Fotos |
| Jarvis, Judice & Ninke, Stucki | Feineres, weicheres Korn, sehr gut für Porträts |
| Atkinson | Starker Kontrast, klare Lichter und Schatten |
| Sierra, Sierra Lite, Burkes | Varianten nahe an Floyd-Steinberg; Sierra Lite ist am schnellsten |
| Bayer 2x2, 4x4, 8x8 | Regelmäßiges Muster, grafischer oder Retro-Effekt |
| Seuil Simple (Binaire) | Schwarz oder weiß, ohne Graustufen: ideal für ein Logo oder Text |
| Niveaux de Gris | Keine Punkte: Die Laserleistung ändert sich mit dem Grau (siehe [die Graviermodi](modes-de-gravure.md)) |

Die Namen der Algorithmen stehen hier so, wie sie im Programm erscheinen, wo manche ihren französischen
Namen behalten.

Unsicher? Die Schaltfläche **Rasteralgorithmus** (Leiste oben über der Arbeitsfläche) zeigt eine Miniatur
Ihres Bildes für jeden Algorithmus, mit Ihren aktuellen Einstellungen. Klicken Sie auf den, der Ihnen
gefällt.

## Die Auflösung

Die Auflösung ist die Anzahl der gravierten **Linien pro Millimeter**. Zwei Arten, sie einzustellen:

- **Linien / mm**: Sie geben den Wert ein.
- **Laserfokus (Spot)**: Der Wert wird aus der Größe des Laserpunkts berechnet (Schaltfläche
  **Laserfokus konfigurieren >**).

Eine Anzeige sagt, ob der Abstand zwischen den Linien stimmt: *zu fein* (die Linien überlappen und das
Material verbrennt), *empfohlener Bereich* oder *grob* (man sieht Streifen). Im Allgemeinen passen 5 bis
10 Linien/mm für einen Diodenlaser.

> **Tipp**: Machen Sie vor einer wichtigen Gravur einen Test auf einem Reststück desselben Materials mit
> **Werkzeuge › Testmatrix**, die einen Bereich Ihres Bildes mit mehreren Leistungen und
> Geschwindigkeiten gravieren kann.
