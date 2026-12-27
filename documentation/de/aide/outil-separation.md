# Farbtrennung / Glas

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › Farbtrennung / Glas** bereitet ein Farbbild für einen **Leuchtkasten** vor: eine schwarz
lackierte Glasplatte, mit dem Laser graviert, mit einer farbig bedruckten Folie auf der Rückseite. Das Bild
wird in zwei gleich große Ebenen getrennt:

- die **schwarze Ebene (Gravur)**, Schatten und Details: Der Laser entfernt den Lack dort, wo das Bild hell
  ist;
- die **Farbebene (Druck)**, die Farben, zum Drucken auf Klarsichtfolie oder Transparentpapier.

Das Werkzeug öffnet sich als zusätzlicher Schritt der Kopfzeile und schließt sich über sein Kreuz. F1 öffnet
diese Seite.

## Der Bildschirm { #lécran }

Links die Einstellungen, in Abschnitte sortiert, die sich mit einem Klick auf ihren Titel einklappen. Werte,
die man nach Augenmaß einstellt, haben einen Schieberegler neben ihrem Feld; Auswahlen (Ausschnitt, Medium)
erfolgen über Schaltflächen. Rechts vier Vorschauen, ausgewählt über die Schaltflächen oben im Bereich:

- **Original**: das geladene Bild, mit einem roten Rahmen um den behaltenen Bereich, wenn es zugeschnitten
  ist;
- **Gravur**: die schwarze Ebene, so wie der Laser sie erhält;
- **Druck**: die Farbebene;
- **Simulation**: das erwartete Ergebnis, vor einer Lichtquelle.

Die Vorschau lässt sich zoomen (Schaltflächen, Mausrad, Strg++ / Strg+-, Doppelklick, um alles zu sehen).
Die Zeile darunter nennt die Größe der Platte und die der beiden Dateien. Unten setzt **Zurücksetzen** alle
Einstellungen auf ihre Standardwerte zurück, der Status zeigt **Berechnung…** während einer Berechnung, und
**Druckdateien exportieren…** bleibt immer sichtbar. Das Fenster friert während der Berechnungen nicht ein.

Die Einstellungen bleiben von einem Mal zum nächsten erhalten (nicht im Projekt).

## Ein Bild laden { #charger-une-image }

**Auswählen…**, oder ziehen Sie ein Foto auf den Reiter. Die Platte übernimmt seine Proportionen, und ein
Bild namens **Trennung** erscheint auf der Arbeitsfläche von **Vorbereiten**: Das ist die schwarze Ebene,
mit den Einstellungen für Glas (schwarzer Hintergrund, Negativ, horizontale Spiegelung, da die Rückseite des
Glases graviert wird).

Helligkeit, Kontrast, Gamma, Rasterung und Auflösung werden an diesem Bild in **Vorbereiten** eingestellt,
wie bei jedem Foto (siehe [Wie Sie ein Bild gravieren](graver-une-image.md)). Die Vorschauen folgen. Die Gravur wird
über **Gravieren** gestartet.

## Die Einstellungen { #les-réglages }

**Glasplatte**: **Bildproportionen beibehalten**, **Breite (mm)**, **Höhe (mm)** und, wenn die Proportionen
frei sind, der **Ausschnitt**: **Zuschneiden** schneidet ab, was übersteht, **Strecken** verzerrt das Bild.
Passt die Platte nicht auf ein A4-Blatt, warnt ein Hinweis, dass das PDF nicht erstellt wird, mit der
Schaltfläche **Auf A4 verkleinern**.

**Ausschnitt** (Abschnitt): aktiv, wenn die Proportionen frei sind und der Ausschnitt auf **Zuschneiden**
steht. **Zoom (%)** und die Position wählen den behaltenen Teil.

**Schwarze Ebene (Gravur)**: **Punktzuwachs (%)** gleicht verbrannte Punkte aus, die auslaufen und die
Mitteltöne aufhellen (0: keine Korrektur).

**Farbebene (Druck)**: Das **Medium** (**Klarsichtfolie**, **Transparentpapier**) stellt Sättigung,
Helligkeit und Streuung auf einmal ein; es wechselt zu **Benutzerdefiniert**, sobald Sie eine dieser
Einstellungen ändern. **Sättigung (%)**, **Helligkeit (%)**, **Druckauflösung (DPI)** (300 passt für die
meisten Drucker) und **Gespiegelt drucken** (Folie mit der Tintenseite nach außen geklebt).

**Simulation der Hintergrundbeleuchtung**: **Lichtstreuung (mm)** und **Intensität (%)** ändern nur die
Vorschau **Simulation**.

## Den Punktzuwachs einstellen { #régler-lengraissement-du-point }

1. **Punktzuwachs testen…** bereitet ein Testraster in **Gravieren** vor. Wird dort bereits ein G-Code
   angezeigt, fragt das Werkzeug, bevor es ihn ersetzt.
2. Gravieren Sie es mit Ihren üblichen Einstellungen auf Ihr Glas. Es hat eine Zeile pro Wert (0, 5, 10, 15
   und 20, links geschrieben) und 11 Felder, von 0 % bis 100 %.
3. Wählen Sie vor einer Lichtquelle die Zeile, deren Felder gleichmäßig von Schwarz zu Hell übergehen (das
   50-%-Feld in der Mitte).
4. Übertragen Sie ihren Wert in **Punktzuwachs (%)**.

## Exportieren { #exporter }

**Druckdateien exportieren…** fragt nach einem Ordner und schreibt hinein, nach dem Bild benannt:
`…_gravure.png` (die schwarze Ebene), `…_couleur.png` (die Farbebene in Druckauflösung) und `…_couleur.pdf`
(dieselbe im exakten Maßstab, wenn die Platte auf ein A4-Blatt passt). Liegen schon Dateien eines früheren
Exports im Ordner, fragt das Werkzeug, bevor es sie ersetzt.

Drucken Sie das PDF **zu 100 %**, ohne Skalierung, und kleben Sie die Folie dann auf die Rückseite des
Glases, genau an der Gravur ausgerichtet.

## Fallstricke { #pièges }

- **Die Gravur ist spiegelverkehrt**: **Horizontal spiegeln** am Bild „Trennung“ wurde abgehakt; es muss
  angehakt bleiben.
- **Die Folie passt nicht auf die Gravur**: Das PDF wurde skaliert gedruckt. Drucken Sie es erneut zu 100 %.
- **Blasse Farben**, sobald beleuchtet: Erhöhen Sie die **Sättigung**, oder versuchen Sie
  **Transparentpapier**.
- **Mitteltöne zu hell**: Erhöhen Sie den **Punktzuwachs (%)**.
