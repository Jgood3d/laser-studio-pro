# Die Bildvektorisierung

Die Vektorisierung verwandelt ein Bild aus Punkten (ein Logo als PNG, eine gescannte Zeichnung, das Foto
einer Skizze) in eine **Vektorzeichnung**: saubere Pfade, die sich ohne Unschärfe vergrößern, Knoten für
Knoten bearbeiten und vor allem mit dem Laser **schneiden** lassen. Zum Unterschied zwischen den beiden
Arten von Bildern siehe [Vektorbilder](../aide/images-vectorielles.md).

![Das Werkzeug Bildvektorisierung: links die Einstellungen, in der Mitte das Originalbild, rechts das Ergebnis](../images/screenshots/02-onglet-vectorisation-d-image.png)

## Wann Sie es verwenden

- **Ja** für ein Logo, ein Piktogramm, einen Text, eine Strichzeichnung, eine Silhouette: scharfe,
  kontrastreiche Formen.
- **Nein** für ein Foto, das so graviert werden soll, wie es ist: Importieren Sie es in **Vorbereiten**, wo
  die Rasterung seine Abstufungen wiedergibt (siehe [Wie Sie ein Bild gravieren](../aide/graver-une-image.md)).
  Ein vektorisiertes Foto wird zu einem Plakat mit wenigen Farbflächen, was auch ein gewollter Effekt sein
  kann.

## Wo Sie es finden

- Menü **Werkzeuge › Bildvektorisierung**;
- oder, auf einer leeren Arbeitsfläche von **Vorbereiten**, die große Schaltfläche **Bild vektorisieren**.

Das Werkzeug öffnet sich als zusätzlicher Schritt in der Kopfzeile des Fensters und schließt sich über sein
Kreuz.

Der Bildschirm hat drei Teile: links die **Einstellungen**, in der Mitte das **Originalbild**, rechts die
**SVG-Vorschau** (Schaltflächen **−**, **Einpassen** und **+** für den Zoom). Das Ergebnis wird bei jeder
Änderung einer Einstellung von selbst neu berechnet; unter den Schaltflächen zeigt eine Zeile die Anzahl der
erzeugten Pfade.

Zum Laden eines Bildes (PNG oder JPEG): die Schaltfläche **Bild laden (oder per Drag & Drop)**, die Datei
auf das Fenster ziehen, oder **Strg+V**, um ein anderswo kopiertes Bild einzufügen. Mit der Leiste über dem
Bild können Sie es drehen oder entfernen.

## Die Einstellungen

| Einstellung | Was sie bewirkt |
|---|---|
| **Modus** | **Schwarz-weiß**: Alles Dunkle wird zu einer einzigen schwarzen Form. **Farbe**: Das Bild wird auf wenige Farben reduziert, und jede Farbe wird zu einem eigenen Pfad. |
| **Darstellung** | **Füllung (Gravur)**: volle Formen zum Gravieren. **Kontur (Schneiden)**: nur der Rand der Formen, dem der Laser folgt. |
| **Mittellinie (vermeidet doppelte Linien)** | Nur in Schwarz-weiß. Ein gezeichneter Strich wird auf eine einzige Linie in seiner Mitte reduziert, statt von seinen beiden Rändern umschlossen zu werden. Ideal für eine Strichzeichnung, die in einem einzigen Durchgang graviert werden soll. |
| **Schwelle für Vollfüllung (px)** | Mit der Mittellinie: Ab dieser Dicke, in Pixeln des Bildes, bleibt eine Fläche eine volle Form, statt auf eine Linie reduziert zu werden. Große Flächen bleiben voll, feine Striche werden zu Linien. |
| **Strichstärke** | Die Dicke der Konturstriche und Mittellinien in der SVG-Datei, in Millimetern. Sie ändert die Anzeige, nicht die Breite der Laserlinie. |
| **Automatischer Schwellenwert** | Angehakt wählt die Software selbst, wo die Grenze zwischen Hell und Dunkel liegt. |
| **Schwellenwert** | Entfernen Sie den Haken bei **Automatischer Schwellenwert**, um diese Grenze von Hand einzustellen: nach links zählen nur sehr dunkle Töne, nach rechts auch die Grautöne. |
| **Invertieren** | Tauscht Hell und Dunkel: für eine weiße Zeichnung auf schwarzem Grund. |
| **Glättung** | Glättet das Bild vor der Berechnung: weniger kleine Zacken an den Rändern. 0: keine. |
| **Vereinfachung** | 0: Der Pfad folgt dem Bild so genau wie möglich. Je höher der Wert, desto weniger Knoten und desto glatter die Kurven, auf Kosten kleiner Details. |
| **Mindestfläche** | Flecken, die kleiner als diese Fläche sind (in Pixeln des Bildes), werden ignoriert: nützlich gegen den Staub eines Scans. |
| **Anzahl Farben** | Nur im Modus **Farbe**: die Anzahl der beibehaltenen Farben (2 bis 32). |

**Ausgabegröße**: **Breite**, **Höhe** und **Einheit** (mm, cm oder Zoll) der erzeugten Zeichnung.
**Seitenverhältnis beibehalten** behält das Verhältnis von Breite zu Höhe des Bildes bei.

## Das Ergebnis übernehmen

- **An den Vektoreditor senden**: Die Zeichnung landet auf der Arbeitsfläche von **Vorbereiten**, bereit zum
  Platzieren, Bearbeiten, Gravieren oder Schneiden. Volle Formen kommen auf die Ebenen wie bei einer
  importierten SVG-Datei (Schwarz zur Gravur, Rot zum Schneiden); Konturen und Mittellinien kommen auf die
  Schnittebene. Ändern Sie danach bei Bedarf die Ebene eines Objekts (siehe
  [Wie Sie mit einem Vektorbild gravieren oder schneiden](../aide/graver-decouper-vectoriel.md)).
- **Als SVG exportieren…**: speichert die Zeichnung in einer Datei, um sie in Inkscape oder einem anderen
  Programm weiterzubearbeiten.

## Beispiel: ein Logo aus Sperrholz schneiden

1. **Werkzeuge › Bildvektorisierung**, dann laden Sie das Logo (schwarz auf weißem Grund).
2. **Modus**: **Schwarz-weiß**; **Darstellung**: **Kontur (Schneiden)**.
3. Sehen Sie sich die Vorschau an: Löcher oder störende Flecken? Erhöhen Sie **Glättung** und
   **Mindestfläche** ein wenig. Treppenförmige Ränder? Stellen Sie die **Vereinfachung** auf 1 oder 2.
4. **Breite**: 100 mm, **Seitenverhältnis beibehalten** angehakt.
5. Klicken Sie auf **An den Vektoreditor senden**.
6. Platzieren Sie das Logo in **Vorbereiten**; prüfen Sie in **Konfigurieren** Geschwindigkeit, Leistung und
   Durchgänge der Schnittebene, dann erzeugen und gravieren Sie wie gewohnt.

## Fallstricke und Tipps

- **Gehen Sie von einem scharfen Bild aus**, groß genug (mindestens 1.000 Pixel breit für ein Logo) und
  kontrastreich. Ein unscharfes Bild oder ein stark komprimiertes JPEG ergibt angefressene Ränder.
- **Eine Strichzeichnung wird zweimal geschnitten**: In **Kontur (Schneiden)** hat jeder Strich zwei Ränder,
  also zwei Pfade nebeneinander. Haken Sie **Mittellinie** an, um nur einen zu behalten.
- **Alles ist schwarz oder alles ist verschwunden**: Entfernen Sie den Haken bei **Automatischer
  Schwellenwert** und stellen Sie den **Schwellenwert** von Hand ein, oder versuchen Sie **Invertieren**.
- **Zu viele Knoten** (langsamer Editor, ruckelnder Schnitt): Erhöhen Sie die **Vereinfachung**.
- **In Farbe** behalten Sie wenige Farben: Jede wird zu einem Pfad, den Sie auf seine Ebene legen müssen.
- Um ein Foto zu **gravieren**, verwenden Sie dieses Werkzeug nicht: Importieren Sie es direkt in
  **Vorbereiten**.
