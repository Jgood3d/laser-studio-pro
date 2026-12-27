# Die Reliefgravur

Die Reliefgravur trägt das Material je nach Bild mehr oder weniger tief ab: Ein Gesicht, ein Wappen, eine
Landschaft treten plastisch aus dem Holz hervor, statt nur auf der Oberfläche gezeichnet zu sein.

## Das Prinzip

Ein Diodenlaser hat keine einstellbare Tiefe: Bei gleicher Geschwindigkeit und Leistung trägt er bei jedem
Durchgang ungefähr dieselbe Dicke ab. Laser Studio Pro graviert das Relief deshalb **in Schichten**, wie ein
umgekehrter 3D-Drucker:

- Das Bild in Graustufen dient als **Tiefenkarte**: Standardmäßig ist Schwarz am tiefsten, und Weiß bleibt
  an der Oberfläche;
- diese Grautöne werden in eine Anzahl von **Schichten** eingeteilt, die Sie wählen;
- Durchgang 1 graviert alles, was mindestens eine Schicht tief gehen muss, Durchgang 2 alles, was mindestens
  zwei Schichten tief gehen muss, und so weiter. Ein Punkt der Schicht 5 wird 5-mal graviert.

Der beste Ausgangspunkt ist eine **Tiefenkarte** (*depth map*): ein eigens dafür erstelltes Graubild, das
man auf Vorlagenseiten findet oder das manche 3D-Programme erzeugen. Ein gewöhnliches Foto geht auch, aber
seine Schatten und Spiegelungen werden zu Vertiefungen und Erhebungen.

## Wo Sie es finden

Menü **Werkzeuge › Reliefgravur**. Das Werkzeug öffnet sich als zusätzlicher Schritt rechts von
**Vorbereiten**, **Konfigurieren** und **Gravieren**, in der Kopfzeile des Fensters. Sein Kreuz schließt es;
das Menü **Werkzeuge** öffnet es wieder.

Der Bildschirm hat drei Teile:

- links das **Quellbild**;
- in der Mitte das **Berechnete Relief**: hell = Oberfläche, dunkel = tief. Ziehen zum Verschieben,
  Mausrad zum Zoomen;
- rechts die Spalte der Einstellungen, von oben nach unten.

Zum Laden des Bildes: die Schaltfläche **Bild laden (oder per Drag & Drop)**, die Schaltfläche **Bild
öffnen** in der Mitte der leeren Vorschau, oder ziehen Sie die Datei auf das Fenster. Mit der Leiste über
der Vorschau können Sie das Bild drehen oder entfernen.

## Die Einstellungen

Jede Einstellung zeigt eine Erklärung, wenn Sie die Maus darauf ruhen lassen. Die Vorschau wird bei jeder
Änderung aktualisiert.

### Größe

| Einstellung | Was sie bewirkt |
|---|---|
| **Breite (mm)** und **Höhe (mm)** | Die Größe des Reliefs auf dem Werkstück. |
| **Seitenverhältnis beibehalten** | Angehakt ändert eine Abmessung auch die andere, damit die Proportionen des Bildes erhalten bleiben. |
| **Linien pro mm (Gravur)** | Der Abstand zwischen zwei Gravurlinien. Ausgegraut: Er wird aus der Spotgröße des Lasers übernommen (siehe [Fokus und Spotgröße](../comprendre/focale.md)). |

Direkt darunter platziert der Rahmen **Position des Jobs auf der Arbeitsfläche** (**Ankerpunkt**,
**X-Versatz (mm)**, **Y-Versatz (mm)**) das Relief auf der Arbeitsfläche. Es sind dieselben Einstellungen
wie bei einem gewöhnlichen Auftrag: siehe [Ursprung, Referenzfahrt und Umriss](../comprendre/origine-et-cadrage.md).

### Bild

| Einstellung | Was sie bewirkt |
|---|---|
| **Kontrast automatisch dehnen** | Die dunkelsten Punkte werden am tiefsten, die hellsten zur Oberfläche, der Rest wird dazwischen verteilt. Nützlich bei einer Tiefenkarte, in der kein Punkt wirklich weiß ist: Ohne diese Option graviert die erste Schicht die ganze Fläche. |
| **Schwarzpunkt** und **Weißpunkt** | Dasselbe Prinzip von Hand, von 0 (Schwarz) bis 255 (Weiß): Bis zum Schwarzpunkt ist es am tiefsten; ab dem Weißpunkt ist es die Oberfläche, nicht graviert. |
| **Hintergrund ignorieren (unberührt lassen)** | Nur das Motiv wird graviert; was es umgibt, bleibt an der Oberfläche, auch wenn es dunkel ist. Das Motiv wird an seinen Details erkannt: Das funktioniert auch, wenn der Hintergrund nicht einfarbig ist. |
| **Rand um das Motiv (mm)** | Mit dem vorigen Kästchen: der Abstand, der über den Rand des Motivs hinaus graviert wird. Ein negativer Wert beschneidet den Rand, nützlich, wenn ein dunkler Saum das Motiv umgibt. |

### Tiefe

| Einstellung | Was sie bewirkt |
|---|---|
| **Schichten** | Die Anzahl der Tiefenschichten (2 bis 64). Mehr Schichten: ein feineres Relief, aber ein längerer Auftrag. |
| **Durchgänge pro Schicht** | Jede Schicht wird so oft hintereinander graviert: Man trägt tiefer ab, ohne Schichten hinzuzufügen. Nach einigen Durchgängen schwärzt sich das Material, und der Laser trägt immer weniger ab. |
| **Tiefe pro Durchgang (mm)** | Die Dicke, die ein Durchgang abträgt, gemessen auf Ihrem Material (siehe unten). Sie dient nur zur Anzeige der **geschätzten maximalen Tiefe**; 0 bedeutet „unbekannt“. |
| **Tiefenkurve** | 1: Die Tiefe folgt dem Grau des Bildes. Über 1 tragen nur die dunkelsten Töne ab; unter 1 tragen schon die mittleren Töne viel ab. |
| **Glättung (mm)** | Eine leichte Unschärfe, die die Stufen zwischen zwei Schichten mildert. 0: keine. |
| **Invertieren (Hell ist am tiefsten)** | Für eine umgekehrt erstellte Höhenkarte, zum Beispiel die einer Gussform oder einer Vertiefung. |
| **Gemessene Tiefen (mm)** | Optional. Die auf der Relief-Testmatrix gemessenen Tiefen für 1 Durchgang, 2 Durchgänge, 3 Durchgänge…, durch Leerzeichen getrennt (zum Beispiel `0,05 0,11 0,16 0,20`). Mit diesen Messwerten werden Schichten, Durchgänge pro Schicht und Kurve aus den Messungen abgeleitet: Das Relief folgt wirklich den Millimetern, auch wenn der Laser immer weniger abträgt. |

Unter diesem Rahmen zeigt eine Zeile die geschätzte maximale Tiefe, dann den Stand der eingegebenen
Messwerte (keine, berücksichtigt oder unlesbar: Es braucht mindestens zwei aufsteigende Zahlen).

### Laser

| Einstellung | Was sie bewirkt |
|---|---|
| **Geschwindigkeit (mm/min)** und **Leistung (%)** | Bei jedem Durchgang gleich. Ermitteln Sie sie mit der Relief-Testmatrix: Die Tiefe eines Durchgangs hängt vom Material ab. |
| **Linienrichtung** | Die Gravurrichtung von einem Durchgang zum nächsten. **Richtung bei jedem Durchgang umgekehrt** (die vorgeschlagene Wahl) verteilt die Wärme und vermeidet Spuren. **Immer in dieselbe Richtung**, **Abwechselnd 0° / 90° (Kreuzschraffur)** und **Rotierend 0° / 45° / 90° / 135°** gibt es ebenfalls; die beiden letzten brauchen länger. |

### Ausschneiden

| Einstellung | Was sie bewirkt |
|---|---|
| **Um das Relief ausschneiden** | Wenn alle Schichten graviert sind, wird ein Umriss um das Relief geschnitten. |
| **Form** | **Rechteck**, **Kreis / Ellipse** oder **Silhouette des Bildes** (der Umriss des Motivs). |
| **Rand (mm)** | Der Abstand zwischen dem Rand des Reliefs und dem Schnitt. |

Geschwindigkeit, Leistung, Durchgänge, Ausgleich der Schnittfuge, Haltestege und Einlaufbögen dieses
Schnitts sind die der **Schnittebene**, eingestellt im Schritt **Konfigurieren** (siehe
[Der Schritt Konfigurieren](configurer.md) und [Die Schnittfuge (Kerf)](../comprendre/kerf.md)). Ohne
Ebene im Modus Schneiden bittet Sie eine Meldung, eine hinzuzufügen.

### Das untere Ende der Spalte

Eine Zeile fasst den Auftrag zusammen: Anzahl der verwendeten Schichten, Anzahl der Durchgänge und
**geschätzte Zeit** (ohne Beschleunigungen und ohne den Schnitt). Die Schaltfläche **Relief-G-Code erzeugen**
berechnet die Durchgänge und zeigt sie im Schritt **Gravieren** an. Das Senden an den Laser läuft dann wie
bei jeder Gravur: siehe [Der Schritt Gravieren](graver.md).

## Geschwindigkeit, Leistung und Tiefe pro Durchgang finden

Die Testmatrix hat einen Modus für das Relief: **Werkzeuge › Testmatrix**, Modus **Relief**.

1. Jedes Feld der Matrix ist eine kleine **Treppe**: Ihr erster Streifen wird einmal graviert, der zweite
   zweimal, und so weiter bis zur Anzahl der **Treppenstufen**.
2. Gravieren Sie die Matrix auf einen Rest Ihres Materials.
3. Wählen Sie das Feld mit sauberem Grund und scharfen Stufen. In der Vorschau des Schritts **Gravieren**
   übernimmt ein Klick auf dieses Feld seine Geschwindigkeit und Leistung in die Reliefgravur.
4. Messen Sie die Tiefe jeder Stufe (Tiefenmesser oder Messschieber): Die erste ergibt die **Tiefe pro
   Durchgang**, alle zusammen bilden die **Gemessenen Tiefen**.

Der zweite Schritt, **Feines Relief (um eine Einstellung)**, graviert ein engeres Raster um die gefundene
Einstellung, mit Streifen, die breit genug sind, um sie leicht zu messen. Siehe auch
[Die Testmatrix](parametres.md#die-testmatrix).

## Beispiel: ein Wappen als Relief in Sperrholz

1. **Werkzeuge › Reliefgravur**, dann laden Sie die Tiefenkarte des Wappens.
2. **Breite (mm)**: 80. Die Höhe folgt.
3. Ist der Hintergrund des Bildes dunkelgrau? Haken Sie **Kontrast automatisch dehnen** oder **Hintergrund
   ignorieren (unberührt lassen)** an.
4. **Schichten**: 10; **Durchgänge pro Schicht**: 1.
5. Mit der Relief-Testmatrix haben Sie 2.000 mm/min bei 80 % und 0,08 mm pro Durchgang gefunden: Geben Sie
   diese Werte ein. Die geschätzte maximale Tiefe wird angezeigt: 0,80 mm.
6. Sehen Sie sich die Vorschau an: Das Wappen muss hell hervortreten, die Vertiefungen dunkel. Sonst
   versuchen Sie **Invertieren**.
7. Haken Sie **Um das Relief ausschneiden** an, Form **Silhouette des Bildes**, Rand 2 mm.
8. Klicken Sie auf **Relief-G-Code erzeugen**, prüfen Sie den Weg in **Gravieren**, fahren Sie den Umriss
   ab und starten Sie dann.

## Fallstricke und Tipps

- **Nichts wird graviert**: Bei Ihren Einstellungen erreicht kein Punkt die erste Schicht. Prüfen Sie
  **Invertieren**, die **Tiefenkurve** und den **Weißpunkt**.
- **Die ganze Fläche wird abgetragen**: Ihr Bild hat kein echtes Weiß. Haken Sie **Kontrast automatisch
  dehnen** an oder senken Sie den **Weißpunkt**.
- **Das Relief ist viel flacher als erwartet**: Das geschwärzte Material bremst den Laser. Fügen Sie
  vorsichtig Durchgänge hinzu oder geben Sie die **Gemessenen Tiefen** ein, die das berücksichtigen.
- **Der Auftrag dauert lange**: Das ist normal, jede Schicht ist eine vollständige Gravur. Die geschätzte
  Zeit wird vor dem Start angezeigt; weniger Schichten oder ein kleineres Relief verkürzen sie.
- **Rauch und Wärme**: Viele Durchgänge an derselben Stelle erhitzen das Werkstück. Air Assist hilft, und
  die Beaufsichtigung bleibt unverzichtbar (siehe die [Sicherheitsregeln](../guide/securite.md)).
- **Helles, gleichmäßiges Holz** (Linde, Ahorn, Birkensperrholz) ergibt gleichmäßigere Reliefs als ein Holz
  mit starker Maserung.
