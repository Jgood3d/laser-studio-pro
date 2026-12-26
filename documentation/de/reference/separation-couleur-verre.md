# Die Farbtrennung / Glas

Dieses Werkzeug bereitet ein Farbbild für einen **Leuchtkasten** vor: eine schwarz bemalte Glasplatte, mit
dem Laser graviert, mit einer farbig bedruckten Folie auf der Rückseite. Von hinten beleuchtet ergibt das
Ganze ein leuchtendes, farbiges Bild.

<div class="grid" markdown>

![Die schwarze Ebene, auf bemaltes Glas graviert](../images/result-black-layer.jpg)

![Die Farbebene, auf Klarsichtfolie gedruckt](../images/result-color-layer.jpg)

![Beide zusammengesetzt, von hinten beleuchtet](../images/result-backlit.jpg)

![Derselbe Leuchtkasten bei Tageslicht](../images/result-ambient.jpg)

</div>

## Das Prinzip

Das Bild wird in zwei gleich große **Ebenen** getrennt:

- die **schwarze Ebene (Gravur)** trägt die Schatten und die Details. Der Laser entfernt die schwarze Farbe
  vom Glas dort, wo das Bild hell ist: An diesen Stellen fällt das Licht durch;
- die **Farbebene (Druck)** trägt die Farben. Sie wird auf eine Klarsichtfolie (oder Transparentpapier)
  gedruckt und auf die Rückseite des Glases geklebt, genau auf die Gravur ausgerichtet.

Die schwarze Ebene ist ein gewöhnliches Bild auf der Arbeitsfläche von **Vorbereiten**: Sie wird wie jedes
Bild eingestellt und graviert. Die Farbebene wird als Datei zum Drucken exportiert.

## Wo Sie es finden

Menü **Werkzeuge › Farbtrennung / Glas**. Das Werkzeug öffnet sich als zusätzlicher Schritt in der Kopfzeile
des Fensters und schließt sich über sein Kreuz.

Der Bildschirm hat zwei Teile: links die Spalte der Einstellungen, rechts vier Vorschauen:

- **Original**: das geladene Bild, mit einem roten Rahmen, der den beibehaltenen Bereich zeigt, wenn es
  zugeschnitten wird;
- **Gravurdatei**: die schwarze Ebene, so wie der Laser sie erhält;
- **Druckdatei**: die Farbebene;
- **Simulation**: das erwartete Ergebnis, Gravur und Farbe übereinander vor einer Lichtquelle.

Zum Laden des Bildes: die Schaltfläche **Bild laden (oder per Drag & Drop)**, oder ziehen Sie die Datei auf
das Fenster.

## Das Bild „Séparation“ auf der Arbeitsfläche

Sobald ein Bild geladen ist, erscheint auf der Arbeitsfläche von **Vorbereiten** ein Bild namens
**Séparation**. Das ist die schwarze Ebene. Es erhält von vornherein die Einstellungen für Glas:

- **schwarzer Hintergrund** und **Negativ** (Kästchen **Farben invertieren (Negativ)**): Auf bemaltem Glas
  hellt der Laser auf, was er brennt;
- **horizontal gespiegelt**: Man graviert die Rückseite des Glases, das Bild muss also umgedreht werden,
  damit es von vorne richtig herum zu lesen ist.

Helligkeit, Kontrast, Gamma, Rasterung, Negativ, Spiegelung und Auflösung werden an diesem Bild eingestellt,
in **Vorbereiten**, wie bei jedem Foto (siehe [Wie Sie ein Bild gravieren](../aide/graver-une-image.md)).
Die Gravur wird dann ganz normal im Schritt **Gravieren** gestartet. Die Vorschauen der Trennung folgen
diesen Einstellungen.

## Die Einstellungen

### Glasplatte

| Einstellung | Was sie bewirkt |
|---|---|
| **Bildproportionen beibehalten** | Angehakt behält die Platte das Verhältnis von Breite zu Höhe des Bildes. |
| **Breite (mm)** und **Höhe (mm)** | Die Größe der Platte, also des gravierten und des gedruckten Bildes. |
| **Druck-DPI** | Die Feinheit der zu druckenden Farbdatei. 300 DPI passen für die meisten Drucker. |
| **Ausschnitt** | Wenn die Proportionen frei sind: **Zuschneiden** schneidet ab, was übersteht, **Strecken** verzerrt das Bild, um die Platte zu füllen. |

Darunter erinnert die Zeile **Gravurauflösung** an die des Bildes „Séparation“ auf der Arbeitsfläche. Die
Abmessungen der Platte sind die dieses Bildes: So haben beide Ebenen genau dieselbe Größe.

### Bildausschnitt

Aktiv, wenn **Bildproportionen beibehalten** nicht angehakt ist und der **Ausschnitt** auf **Zuschneiden**
steht. **Zoom des Ausschnitts**, **Horizontale Position** und **Vertikale Position** wählen den
beibehaltenen Teil des Bildes (den roten Rahmen der Vorschau **Original**). **Ausschnitt zurücksetzen**
kehrt zum ganzen Bild zurück.

### Schwarze Ebene (Gravur)

| Einstellung | Was sie bewirkt |
|---|---|
| **Punktzuwachs (%)** | Die gebrannten Punkte laufen auf dem Glas etwas aus, was die mittleren Töne aufhellt. Erhöhen Sie diesen Wert, wenn die mittleren Töne nach der Gravur zu hell herauskommen. 0: keine Korrektur. |
| **Punktzuwachs testen…** | Bereitet ein Testraster vor, das Sie auf Ihr Glas gravieren, um den richtigen Wert zu finden (siehe unten). |

### Farbebene (Druck)

| Einstellung | Was sie bewirkt |
|---|---|
| **Medium** | **Klarsichtfolie** oder **Transparentpapier** stellen Sättigung, Helligkeit und Lichtstreuung für dieses Medium auf einmal ein; **Benutzerdefiniert** behält Ihre Werte. |
| **Sättigung** | Die Leuchtkraft der gedruckten Farben. Glas und Folie dämpfen sie: Man verstärkt sie etwas. |
| **Ebenenhelligkeit** | Hellt die Farbebene auf oder dunkelt sie ab. |
| **Horizontal spiegeln (Druck)** | Haken Sie es an, wenn die Folie mit der Tinte nach außen geklebt wird (das Bild wird dann durch die Folie gesehen). |

### Hintergrundbeleuchtung simulieren

**Lichtstreuung (mm)** und **Hintergrundintensität** ändern nur die Vorschau **Simulation**: Sie ahmen das
Licht Ihres Leuchtkastens nach, damit Sie das Ergebnis vor dem Gravieren beurteilen können.

### Exportieren

**Trennung exportieren…** fragt nach einem Ordner und schreibt drei Dateien hinein, nach dem Bild benannt:

- `…_gravure.png`: die schwarze Ebene, so wie der Laser sie erhält (zur Archivierung);
- `…_couleur.png`: die Farbebene, in der Druckauflösung;
- `…_couleur.pdf`: dieselbe, im exakten Maßstab, druckfertig. Sie wird nur erstellt, wenn die Platte auf
  ein A4-Blatt passt.

## Den Punktzuwachs einstellen

1. Klicken Sie auf **Punktzuwachs testen…**: Im Schritt **Gravieren** erscheint ein Testraster.
2. Gravieren Sie es auf Ihr Glas, mit der üblichen Auflösung, Geschwindigkeit und Leistung. Es hat eine
   Zeile pro Wert (0, 5, 10, 15 und 20, links angeschrieben) und 11 Felder, von 0 % (Farbe unberührt) bis
   100 % (Glas freigelegt).
3. Halten Sie das Glas vor eine Lichtquelle. Wählen Sie die Zeile, deren Felder gleichmäßig von Schwarz zu
   Hell übergehen: Das mittlere Feld (50 %) muss auf halbem Weg erscheinen.
4. Übertragen Sie den Wert dieser Zeile in **Punktzuwachs (%)**.

## Beispiel: ein Leuchtkasten von 150 × 100 mm

1. Material: eine auf einer Seite schwarz bemalte Glasplatte, eine Klarsichtfolie für Drucker (Tintenstrahl
   oder Laser, je nach Ihrem Drucker), ein Rahmen mit LED-Beleuchtung.
2. **Werkzeuge › Farbtrennung / Glas**, dann laden Sie ein farbiges, kontrastreiches Bild.
3. **Breite (mm)**: 150. Mit beibehaltenen Proportionen folgt die Höhe; für eine Platte von 100 mm entfernen
   Sie den Haken bei **Bildproportionen beibehalten**, wählen **Zuschneiden** und platzieren den Rahmen.
4. Falls noch nicht geschehen, stellen Sie den **Punktzuwachs (%)** mit dem Testraster ein.
5. Wechseln Sie zu **Vorbereiten**: Stellen Sie das Bild „Séparation“ ein (Helligkeit, Kontrast, Rasterung)
   und beobachten Sie dabei die Vorschau **Simulation** der Trennung.
6. Kehren Sie zur Trennung zurück, **Medium**: **Klarsichtfolie**, dann **Trennung exportieren…**.
7. Drucken Sie das PDF **mit 100 %**, ohne Skalierung (die Option „An Seite anpassen“ des Druckers muss
   ausgeschaltet sein).
8. Legen Sie das Glas mit der bemalten Seite nach oben, fahren Sie den Umriss ab und gravieren Sie dann im
   Schritt **Gravieren**.
9. Reinigen Sie das Glas, kleben Sie die Folie auf die Rückseite, sorgfältig auf die Gravur ausgerichtet,
   und setzen Sie alles in den Leuchtkasten.

## Fallstricke und Tipps

- **Die Gravur ist spiegelverkehrt**: Die horizontale Spiegelung des Bildes „Séparation“ wurde abgehakt. Man
  graviert die Rückseite des Glases: Sie muss angehakt bleiben.
- **Die Folie passt nicht auf die Gravur**: Das PDF wurde skaliert gedruckt. Drucken Sie es erneut mit 100 %
  und messen Sie den Ausdruck mit dem Lineal nach.
- **Die Farben wirken blass**, sobald sie beleuchtet sind: Erhöhen Sie die **Sättigung**, oder versuchen Sie
  **Transparentpapier**, das das Licht besser streut.
- **Die mittleren Töne sind zu hell**: Erhöhen Sie den **Punktzuwachs (%)**.
- **Die Meldung „Die schwarze Ebene wird noch berechnet“**: Warten Sie einen Augenblick, bevor Sie
  exportieren.
- **Kein PDF**: Die Platte ist größer als ein A4-Blatt. Drucken Sie die Datei `…_couleur.png` in ihrer
  Auflösung, mit 100 %, mit einem Programm, das die DPI beachtet.
