# Wie Sie mit einem Vektorbild gravieren oder schneiden

Der Reiter **Vorbereiten** ist der Vektoreditor. Dort bereiten Sie jeden Auftrag vor, der **Gravieren,
Markieren und Schneiden** mischt: ein ausgeschnittenes Teil mit graviertem Motiv, auf eine Form markierter
Text, mehrere Gegenstände auf derselben Platte…

Wenn der Begriff Vektor für Sie neu ist, beginnen Sie mit der Seite [Vektorbilder](images-vectorielles.md).

## Wo anfangen

Neu hier? Hier ist der kürzeste Weg von der Idee zum Werkstück:

1. **Bringen Sie eine Zeichnung auf die Arbeitsfläche**: Importieren Sie eine
   Datei (siehe [Eine Zeichnung importieren](#eine-zeichnung-importieren)),
   beginnen Sie mit einer Vorlage der [Bibliothek](outil-bibliotheque.md) oder
   einem [Generator](outils.md), oder zeichnen Sie mit den Werkzeugen der
   linken Leiste (siehe [Hinzufügen und zeichnen](#hinzufügen-und-zeichnen)).
2. **Sagen Sie dem Laser, was er mit jedem Element tun soll**, indem Sie ihm
   eine Ebene geben: Gravur, Markierung oder Schnitt (siehe
   [Eine Ebene zuweisen](#eine-ebene-zuweisen)).
3. **Prüfen Sie** mit der [Laseransicht](#laseransicht): Die
   Schneidreihenfolge und die Probleme (Objekt außerhalb der Arbeitsfläche,
   offener Pfad…) erscheinen auf der Zeichnung.
4. Gehen Sie zum Schritt **Konfigurieren**, um Geschwindigkeit und Leistung
   jeder Ebene einzustellen (siehe
   [Ebenen und Materialien](calques-et-materiaux.md)), dann zum Schritt
   **Gravieren**.

Einige Wörter kommen auf dieser Seite oft vor (die anderen stehen im
[Glossar](../glossaire.md)):

- **Objekt**: alles, was auf der Arbeitsfläche liegt (Form, Text, importierter
  Pfad, Bild, Gruppe);
- **Form**: ein Rechteck, ein Kreis, ein Polygon…, das seine Einstellungen
  (Größe, Anzahl der Seiten, Eckenradius) behält, solange Sie seine Knoten
  nicht anfassen;
- **Pfad**: ein Umriss aus **Knoten** (den Punkten), die durch gerade oder
  gebogene **Segmente** verbunden sind. Die Kurven sind **Bézierkurven**:
  Jeder Knoten hat zwei **Griffe**, die die Krümmung einstellen;
- **geschlossener Umriss**: ein Pfad, dessen Ende seinen Anfang erreicht. Nur
  ein geschlossener Umriss kann gefüllt graviert werden.

Sie kennen schon ein Vektorzeichenprogramm? Die Tastenkürzel sind denen von
Inkscape ähnlich, die der Knoten folgen Blender. Alle Befehle, mit ihrem Ort
und ihrem Tastenkürzel, stehen in der [Befehlsreferenz](#befehlsreferenz) am
Ende der Seite.

## Das Prinzip: eine Ebene pro Element

Jedes Element der Zeichnung liegt auf einer **Ebene**, und die Ebene entscheidet, was der Laser macht:
gravieren, markieren oder schneiden. Sie können also eine andere Ebene zuweisen:

- **einem einzelnen Element** (ein Kreis, ein Buchstabe, eine Linie);
- **einer Gruppe von Elementen** (ein ganzes Logo, alle Innenschnitte);
- **der ganzen Zeichnung**.

So können Sie ein Vektorbild **ganz oder teilweise** gravieren, markieren oder schneiden. Eine Form erscheint
in der Farbe ihrer Ebene: Sie sehen auf einen Blick, was graviert, markiert oder geschnitten wird.

## Eine Zeichnung importieren

**SVG / DXF / Bild importieren** (oder die Datei in den Editor ziehen). Ein SVG kommt so an, wie Ihr
Zeichenprogramm (Inkscape, Illustrator…) es zeigt:

- **seine Ebenen und Gruppen bleiben erhalten**: Jede wird zu einer Gruppe in der Objektliste, mit ihrem
  Namen;
- **jedes Objekt kommt je nach Farbe auf eine Ebene**: Schwarz oder Dunkelgrau auf **Gravur**, Rot auf
  **Schneiden**, Grün auf **Markierung** (ähnliche Töne zählen auch); jede andere Farbe kommt auf die erste
  Schnittebene;
- **Weiß über einer Gravur spart sie aus**: Weißer Text auf einem schwarzen Band bleibt ungraviert, wie auf
  dem Bildschirm. Die beiden Objekte bilden in der Liste eine **Differenz**: Der Text bleibt bearbeitbar, und
  **Gruppierung aufheben** gibt die gefüllte Form zurück. Ein weißes Objekt, das keine Gravur bedeckt (zum
  Beispiel der Seitenhintergrund), kommt auf die Ebene **Ignoriert**, und nichts wird graviert;
- **Text bleibt Text**, mit Doppelklick bearbeitbar, mit seinen Zeilen und seinem Zeichenabstand;
- **was Laser Studio Pro nicht lesen kann** (Bilder, Verläufe und Muster, Pfeilspitzen, Text auf einem Pfad)
  wird nicht importiert: Eine Meldung sagt, was und wie viel. Wandeln Sie diese Elemente vor dem Export in
  Pfade oder eine einfache Farbe um; ein Bild wird separat importiert;
- **was in der Datei verborgen ist** (verborgene Ebene, unsichtbares oder transparentes Objekt) kommt auf die
  Ebene **Ignoriert**: Nichts wird angezeigt oder graviert, aber der Laserkopf in der Liste macht es wieder
  sichtbar. Praktisch für eine Vorlage mit mehreren Varianten;
- **was durch einen Beschneidungspfad** (clipPath) oder eine Maske verdeckt ist, wird nicht graviert: Nur
  der auf dem Bildschirm sichtbare Teil bleibt;
- **eine gepunktete Linie** ergibt Striche (Falz- oder Perforationslinien), keine durchgehende Linie;
- unten links auf der Arbeitsfläche, um die **Overscan**-Distanz nach rechts verschoben, wenn er aktiviert
  ist, damit der Kopf links Platz zum Überfahren hat.

Enthält der Editor schon Objekte (zum Beispiel einen ersten Schlüsselanhänger), fragt Laser Studio Pro, was
mit der neuen Zeichnung geschehen soll:

- **Hinzufügen, Objekte behalten**: Sie kommt an dieselbe Stelle, obenauf;
- **Vorhandene Objekte löschen**: Sie ersetzt sie;
- **Rechts hinzufügen**: Sie wird rechts neben die vorhandenen Objekte gelegt;
- **Oben hinzufügen**: Sie wird über die vorhandenen Objekte gelegt.

Dasselbe gilt für die Bibliothek, die Generatoren (Box, Weihnachtskugel, Schlüsselanhänger, Puzzle), die
Vektorisierung und Stencil Studio. Das Puzzle behält die in seinem Fenster gewählte Position (an das Bild
angepasst), außer Sie fügen es rechts oder oben hinzu. **Strg+Z** macht das Hinzufügen in einem Schritt
rückgängig, gelöschte Objekte inbegriffen.

Ein DXF kommt gruppiert auf der ersten Schnittebene an. Um seinen Teilen verschiedene Ebenen zu geben,
**heben Sie die Gruppierung auf**: Rechtsklick › **Gruppierung aufheben**. Jeder Pfad wird zu einem eigenen
Objekt.

Das Menü **Datei** geht schneller, wenn Sie wissen, was Sie wollen:

- **Datei öffnen…** ersetzt die Zeichnung der angezeigten Platte, nach einer Bestätigung;
- **Datei hinzufügen…** behält immer die vorhandenen Objekte und fragt nur, wohin die neue Zeichnung soll
  (ebenso die Schaltfläche über der Arbeitsfläche);
- **Letzte Datei neu laden** liest das zuletzt importierte SVG, DXF oder Bild erneut, zum Beispiel nach einer
  Änderung in Inkscape. Die neue Version nimmt den Platz der alten ein: In LSP gewählte Position, Drehung, Größe
  und Ebene bleiben erhalten. Andere Änderungen in LSP an dieser Zeichnung (Knoten, Text) gehen verloren;
  **Strg+Z** stellt sie wieder her. Wurde die Gruppierung aufgehoben, die Zeichnung gelöscht oder LSP neu
  gestartet, wird die Datei mit der üblichen Frage erneut importiert;
- **Zuletzt importierte Dateien**: die letzten zehn.

## Eine Ebene zuweisen

1. Wählen Sie ein oder mehrere Objekte aus: Klick, dann **Umschalt + Klick**, um weitere hinzuzufügen, oder
   ziehen Sie einen Rahmen um sie.
2. Wählen Sie die Ebene in der Liste **Ebene** des Eigenschaftenbereichs oder per Rechtsklick › **Ebene
   zuweisen**.

Um mehrere Objekte wie eines zu behandeln, gruppieren Sie sie (siehe unten): Jedes behält seine Ebene.

## Ein Bild zum Gravieren importieren

**SVG / DXF / Bild importieren** nimmt auch ein Foto oder eine Zeichnung in PNG, JPEG, BMP, WebP oder TIFF an
(oder ziehen Sie das Bild auf die Arbeitsfläche, wenn der Editor angezeigt wird). Das Bild kommt in
Schwarz-Weiß in seiner Originalgröße an (nach seiner Auflösung, standardmäßig 96 DPI), verkleinert, wenn es
über die Arbeitsfläche hinausragt, auf der Ebene **Gravur**. Sie verschieben, drehen und skalieren es wie
jedes Objekt.

Hat das Bild leere (weiße oder transparente) Ränder um die Zeichnung, bietet eine Frage **Nur die Zeichnung**
oder **Die ganze Seite** an, mit der jeweiligen Größe. Nur die Zeichnung lässt sich leichter mit einem Schnitt
zur Deckung bringen und behält ihre wahre Größe, wenn die Seite größer als die Arbeitsfläche ist und verkleinert
worden wäre. Das ganze Bild bleibt im Projekt: Mit **Zuschneiden** ändern Sie die Wahl oder **entfernen die
Ränder** eines bereits importierten Bildes.

Wenn es als einziges ausgewählt ist, zeigt das Bild im Eigenschaftenbereich die Einstellungen eines Bildes:
**Helligkeit**, **Kontrast**, **Gamma**, **Schärfe**, **Filter anwenden** (Comic-Effekt), **Material** (mit
**+**, um Ihre Einstellungen als Material zu speichern, und **−**, um Ihre zu löschen), **Negativ**,
**Algorithmus** der Rasterung, **bereits gerastertes Bild** und **Auflösung** (Linien/mm, DPI oder Fokus).
Sie gehören zu jedem Bild: Zwei Fotos im selben Projekt können verschiedene Einstellungen haben, die mit dem
Projekt gespeichert werden.

Die Bearbeitungsleiste oben über der Arbeitsfläche zeigt dann die Aktionen des Bildes: **zuschneiden**,
nach links oder rechts **drehen**, horizontal und vertikal **spiegeln**, die Einstellungen **zurücksetzen**,
**löschen**, **die Algorithmen vergleichen** und **das Original anzeigen**. Die Arbeitsfläche zeigt das
gerasterte Bild so, wie es graviert wird; **das Original anzeigen** zeigt es ohne Einstellungen oder
Rasterung. Das Zuschneiden behält das ganze Bild im Projekt: Sie können den Rahmen später vergrößern.

## Die Objektliste

Rechts neben der Arbeitsfläche zeigt die Liste **Objekte** alles, was auf dem Raster liegt, von oben nach
unten im Stapel, mit der Ebene jedes Objekts. Ein Klick auf eine Zeile wählt das Objekt auf der
Arbeitsfläche aus (**Umschalt + Klick** oder **Strg + Klick**, um mehrere zu wählen); seine Eigenschaften
erscheinen direkt darunter. Doppelklicken Sie auf einen Namen, um ihn umzubenennen.

In jeder Zeile:

- das **Auge** in der ersten Spalte verbirgt das Objekt auf der Arbeitsfläche, damit Sie besser sehen, auch
  ein Objekt in einer Gruppe (die Gruppe wird ohne es gezeichnet). Ein verborgenes Objekt **wird trotzdem
  graviert**: Sein Name wird kursiv.
- das **Vorhängeschloss** in der zweiten Spalte sperrt das Objekt: Es lässt sich auf der Arbeitsfläche nicht
  mehr anklicken und hat keinen Transformationsrahmen (praktisch für eine Schablone oder ein
  Hintergrundbild). Es wird weiter graviert und lässt sich in der Liste immer wählen; Rechtsklick auf die
  Arbeitsfläche › **Alle entsperren** gibt alle frei.
- der **Laserkopf** in der dritten Spalte (roter Strahl: Das Objekt wird graviert) legt das Objekt beim
  Anklicken auf die Ebene **Ignoriert**: Es wird nicht mehr angezeigt, graviert oder geschnitten, und sein
  Name und der Laserkopf sind durchgestrichen. Das Objekt merkt sich seine Ebene: Ein weiterer Klick gibt
  sie zurück, mit ihren Gravur- oder Schnitteinstellungen. Bei einer Gruppe wirkt er auf alle ihre Objekte,
  und jedes erhält seine eigene Ebene zurück; in einer kombinierten Gruppe zählt ein ignoriertes Objekt nicht
  mehr für die Operation.
- der **Papierkorb** ganz am Ende löscht das Objekt. In einer Gruppe entfernt er es aus der Gruppe (eine
  geleerte Gruppe verschwindet ebenfalls). **Strg+Z** macht es rückgängig. **Entf** macht dasselbe für alle
  in der Liste gewählten Zeilen.

Ein verborgenes oder ignoriertes Objekt reagiert auf der Arbeitsfläche nicht mehr auf die Maus, aber Sie
können es in der Liste wählen: Sein Umriss erscheint grau gepunktet und seine Eigenschaften öffnen sich. Eine
Ebene in der Liste **Ebene** zu wählen, lässt ein ignoriertes Objekt auf dieser Ebene wieder erscheinen (bei
einer Gruppe auf allen ihren Objekten).

Die Ebene einer Gruppe zu ändern (Liste **Ebene** der Eigenschaften oder Rechtsklick › **Ebene zuweisen**),
ändert sie für alle Objekte der Gruppe.

## Gruppieren und kombinieren (boolesche Operationen)

Die Schaltflächen unter der Liste:

- **Nach oben** / **Nach unten**: ändert den Platz des Objekts im Stapel.
- **Gruppieren** (Strg+G): Die Objekte bewegen sich als Block, und jedes behält seine Ebene und Füllung.
  Eine Gruppe klappt sich in der Liste auf, um ihre Objekte zu zeigen.
- **Gruppierung aufheben** (Strg+Umschalt+G): gibt die Objekte der Gruppe an Ort und Stelle zurück. Text
  wird wieder bearbeitbarer Text.
- **Kombinieren**: gruppiert die Objekte und behält nur eine Fläche, graviert auf der Ebene des untersten
  Objekts:

| Operation | Was graviert wird |
|-----------|------------------|
| Vereinigung | Alles, was mindestens ein Objekt bedeckt |
| Differenz | Das Innere des untersten Objekts, abzüglich dessen der darüberliegenden (um eine Form auszuhöhlen) |
| Schnittmenge | Nur der allen Objekten gemeinsame Teil |
| Ausschluss | Was ein einziges Objekt bedeckt; Überlappungen bleiben leer |

Die Kurven der Objekte bleiben im Ergebnis Kurven: Eine Vereinigung aus einer Bézierkurve und einer Linie
behält bei der Knotenbearbeitung die Knoten und Griffe der Kurve.

Bei einer Differenz zählt die Reihenfolge: Klappen Sie die Gruppe auf und verwenden Sie **Nach oben** /
**Nach unten** für ihre Objekte. Eine andere Operation bei ausgewählter Gruppe zu wählen, ändert sie;
**Gruppieren** kehrt zu einer einfachen Gruppe zurück. Dieselben Möglichkeiten stehen unter **Mehr ›
Kombinieren** in der Bearbeitungsleiste und im Rechtsklick auf die Liste, wenn dort mehrere Objekte gewählt
sind (Gruppieren, Vereinigung, Differenz, Schnittmenge, Ausschluss, Gruppierung aufheben).

Direkter: **Vereinigung**, **Differenz**, **Schnittmenge** und **Ausschluss** des Menüs **Kombinieren** der
Bearbeitungsleiste oben über der Arbeitsfläche (es erscheint, sobald zwei Objekte gewählt sind), oder mit der
Tastatur **Alt + +**, **Alt + -**, **Alt + \*** und **Alt + ^**. Wie in Inkscape verschmelzen sie die Objekte
direkt zu **einem einzigen Pfad**, mit einem einzigen Satz Knoten, auf der Ebene des untersten Objekts. Mit
**Umschalt + Klick** auf den Eintrag erhalten Sie stattdessen die oben beschriebene kombinierte Gruppe, deren
Objekte bearbeitbar bleiben.

- **Teilen** (dasselbe Menü oder **Alt + /**): Sich überlappende Objekte werden durch alle Flächen ersetzt,
  die sie ausschneiden, eine pro Objekt; zwei sich kreuzende Kreise ergeben drei Teile. Praktisch für
  Marketerie und Schablonen.
- **Zu Pfad abflachen** (**Mehr**, bei einer kombinierten Gruppe): Die Gruppe wird zu einem einfachen Pfad,
  der Knoten für Knoten bearbeitet werden kann; ihre Objekte lassen sich nicht mehr wiederfinden.
- **Vorschau**: Lassen Sie die Maus einen Moment auf einer Operation des Menüs, und das Ergebnis erscheint
  blau auf der Arbeitsfläche, bevor Sie klicken. Bei einer sehr komplexen Auswahl gibt es keine Vorschau; eine
  Meldung unten im Fenster sagt es, und der Klick funktioniert normal.
- **Mit oberstem Objekt ausstanzen** (**Mehr › Kombinieren**, zwei Objekte oder mehr): Das oberste Objekt
  schneidet seine Form aus jedem der anderen aus, die getrennt bleiben, und verschwindet dann.
- **Mit der Linie schneiden** (**Mehr**, bei einer offenen Linie und Formen): Die Linie schneidet die Formen,
  die sie kreuzt, ganz durch; jedes Stück wird zu einem Objekt. Die Linie bleibt, um erneut zu schneiden.
- **Die Objekte einer Gruppe bearbeiten**: Ein Doppelklick auf eine Gruppe öffnet sie; ihre Objekte werden
  einzeln bearbeitet, und der Rest der Zeichnung, abgeblendet, lässt sich nicht mehr anklicken. Was Sie in
  der Zwischenzeit zeichnen oder einfügen, kommt in die Gruppe. Eine Gruppe in der Gruppe öffnet sich
  genauso. **Esc** (ohne Auswahl) schließt sie, mit derselben Operation. Wird sie geöffnet gespeichert oder
  graviert, wird sie gespeichert oder graviert, als wäre sie geschlossen.
- **Die Knoten eines Objekts in einer Gruppe bearbeiten**, ohne die Gruppe zu öffnen: Werkzeug **Knoten**
  (**N**), dann ein Klick auf die Linie des Objekts. **Enter** oder **Esc** beendet: Die Gruppe bleibt eine
  Gruppe, und eine Vereinigung oder Differenz wird neu berechnet. Eine geänderte Form wird zu einem Pfad;
  Text wird nicht umgewandelt.
- **Überlappende Teile verschweißen** (**Mehr › Pfad**, bei einem Pfad): Ein in einer einzigen, sich selbst
  kreuzenden Linie gezeichneter Stern oder zusammengefügte, sich überlappende Stücke lassen dort ein Loch,
  wo sie sich überlappen (die Arbeitsfläche zeigt es). Verschweißen macht daraus eine einzige Fläche, die
  vollständig graviert wird. Text wird automatisch verschweißt: Eng stehende Buchstaben, die sich berühren,
  lassen kein Loch mehr, und das Innere eines „o“ bleibt leer.

## Die Werkzeuge des Editors

### Rechtsklick, Bearbeitungsleiste und Suche

**Der Rechtsklick auf eine Auswahl bleibt kurz**: Ausschneiden, Kopieren, Einfügen, Duplizieren, **Ebene**,
**Reihenfolge**, eine Zeile, die zur Auswahl passt (**Knoten bearbeiten** bei einer Form, **Gruppieren** bei
mehreren Objekten, **Gruppierung aufheben** bei einer Gruppe, **Bild zuschneiden** bei einem Bild, **Skizze
bearbeiten** bei einer Skizze), dann **Löschen**. Alle anderen Aktionen (Pfad, Transformieren, Kombinieren,
Sperren, Auswählen…) stehen in der Bearbeitungsleiste oben über der Arbeitsfläche und in ihrem Menü
**Mehr**; die Suche **F3** findet sie auch: Tippen Sie ein paar Buchstaben ihres Namens. Im leeren Raum
bietet der Rechtsklick an, eine Form oder eine Hilfslinie hinzuzufügen, auszuwählen, die Zoomstufen und
**Alles löschen**.

### Dieselben Tasten für jedes Werkzeug

Unter der Arbeitsfläche sagt eine Zeile, was das Werkzeug erwartet
und welche Tasten gerade nützlich sind.

- **Esc** bricht das Begonnene ab (das Werkzeug bleibt gewählt); ein zweites Esc kehrt zur Auswahl zurück;
  in der Auswahl hebt es alles auf. Bei den Knoten hebt es zuerst die Auswahl der Knoten auf und beendet dann.
- **Enter** bestätigt: beendet eine Linie oder Kurve, übernimmt die eingetippten Maße. Nichts in Arbeit:
  zurück zur Auswahl.
- **Rücktaste** oder **Strg+Z** beim Zeichnen entfernt den letzten Punkt (oder die letzte eingetippte
  Ziffer).
- **Rechtsklick** während einer Linie oder Kurve beendet sie; während einer anderen Form bricht er sie ab;
  nichts in Arbeit, kehrt er zur Auswahl zurück.
- **Doppelklick** beendet eine Linie oder Kurve am angeklickten Punkt.
- **Leertaste** gedrückt halten: Die Ansicht folgt der Maus, ohne die Zeichnung loszulassen.
- Ein Buchstabe pro Werkzeug: **V** Auswahl, **N** Knoten, **R** Rechteck, **P** Polygon, **C** Kreis, **E**
  Ellipse, **L** Linienzug, **B** Kurve, **M** Messen, **K** Ändern, **S** Schere, **T** Text. Der Tooltip
  jeder Schaltfläche erinnert daran.

### Ausschneiden, kopieren, gruppieren mit der Tastatur

Für die gewählten Objekte:

| Taste | Wirkung |
| --- | --- |
| **Strg+X**, **Strg+C** | ausschneiden, kopieren |
| **Strg+V**, **Strg+Umschalt+V** | daneben einfügen, an Ort und Stelle einfügen |
| **Strg+D** | duplizieren |
| **Strg+G**, **Strg+Umschalt+G** | gruppieren, Gruppierung aufheben |
| **Strg+Umschalt+C** | in Pfad umwandeln |
| **Entf** | löschen |
| **Strg+Z**, **Strg+Y** | rückgängig, wiederholen |
| **Strg+0** | die ganze Arbeitsfläche sehen (auf einer AZERTY-Tastatur mit oder ohne **Umschalt**) |

Diese Tasten funktionieren auch, wenn Sie gerade in die Objektliste geklickt haben. Bei den Knoten löst
**Strg+X** die gewählten Knoten auf; es schneidet nur ganze Objekte aus. In der Liste entfernt **Entf** bei
einem Objekt einer Gruppe nur dieses Objekt; auf der Arbeitsfläche löscht es die Gruppe.

### Umschalt, Alt und Strg während einer Geste

**Umschalt, Alt und Strg** bedeuten überall dasselbe und werden während der Geste gelesen: Drücken oder
Loslassen ändert die Vorschau.

| Geste | Umschalt | Alt | Strg |
| --- | --- | --- | --- |
| Rechteck | Grundlinie in 15°-Schritten, dann ein Quadrat | — | ohne Fangen |
| Ellipse | ein Kreis | von der Mitte aus | ohne Fangen |
| Kreis, Polygon | Ecke in 15°-Schritten (Polygon) | von einem Rand aus: der Durchmesser | ohne Fangen |
| Linie, Kurve | Segment in 15°-Schritten (waagerecht, senkrecht, 45°…) | — | ohne Fangen |
| Verschieben mit der Maus | nur auf einer Achse | lässt eine Kopie am Ausgangsort | ohne Raster |
| Klick auf ein Objekt | zur Auswahl hinzufügen oder daraus entfernen | das Objekt darunter | hinzufügen oder entfernen |
| Pfeiltasten | 10 mm | 0,1 mm | — |
| Mausrad | waagerechtes Scrollen | — | — |

### Fangen

Beim Zeichnen oder Messen rastet der Cursor an den Punkten der Objekte ein, jeder mit seinem
Symbol und Namen daneben: Ende oder Ecke (Quadrat), Mitte einer Seite oder eines Bogens (Dreieck), Mittelpunkt
(Kreis), Quadrant eines Kreises oder einer Ellipse (Raute), Schnittpunkt zweier Umrisse (Kreuz). Sonst richtet
er sich an der Senkrechten oder Waagerechten eines dieser Punkte aus (rosa gepunktete Linie), dann an einer
Hilfslinie, dann am **magnetischen Raster** (unten im Menü **Ansicht › Fangen**, mit seiner Schrittweite).
Dieses Menü **Fangen** wählt die Ziele; **Strg** gedrückt halten schaltet alle aus. Beim Verschieben von
Objekten richten sich ihre Kanten und ihre Mitte an denen anderer Objekte aus (haken Sie „Ausrichtung“ ab, um
das zu vermeiden), und ein Teil wird im **gleichen Abstand** wie zwei andere benachbarte Teile platziert (die
beiden gleichen Abstände erscheinen rosa).

Im selben Menü: der **Fangradius** (klein, mittel, groß: der Abstand auf dem Bildschirm, ab dem der Cursor
angezogen wird) und die Form des **magnetischen Rasters**: quadratisch, **isometrisch** (Dreiecke, um
perspektivisch zu zeichnen) oder **polar** (Kreise und Strahlen alle 15° um die Mitte der Arbeitsfläche). Die
Knoten des isometrischen und des polaren Rasters erscheinen schwach, wenn das magnetische Raster angehakt ist.

### Plattengröße

Standardmäßig hat die Arbeitsfläche die Größe des Maschinenbetts. Um auf der Platte zu zeichnen, die Sie
gravieren, klicken Sie auf das **Plattensymbol** neben dem Zoom und wählen Sie:

- eine gängige Größe: A5, A4, A3, 20 × 20, 30 × 20, 30 × 30 oder 40 × 30 cm;
- **Querformat** oder **Hochformat**;
- **Eigene Größe**, zum Beispiel für ein Reststück;
- **Maschine**, um zur Größe der Maschine zurückzukehren.

Legen Sie die Platte in die **Ecke unten links** des Betts, den Ursprung der Maschine. Ein Wechsel der Platte
verschiebt und skaliert kein Objekt. Das Zeichen ⚠ steht für eine Platte, die größer als das Bett ist: Die
Maschine erreicht nur einen Teil davon. Vor dem Gravieren prüft das Programm immer die Grenzen der
**Maschine**, nicht die der Platte. Die gewählte Größe wird im Projekt gespeichert.

### Lineale und Hilfslinien

Lineale in mm umrahmen die Arbeitsfläche, mit der Cursorposition rot markiert.
Ziehen vom oberen Lineal setzt eine waagerechte Hilfslinie, vom linken eine senkrechte; eine Hilfslinie wird
mit der Maus verschoben und verschwindet, wenn sie außerhalb der Arbeitsfläche losgelassen wird. Ein
**Doppelklick** auf eine Hilfslinie erlaubt, ihre Position und ihren Winkel einzutippen; Rechtsklick >
**Hilfslinie hinzufügen…** setzt eine am angeklickten Punkt, waagerecht (0°), senkrecht (90°) oder **schräg**
(jeder andere Winkel), an der die Zeichnung wie an den anderen einrastet. Hilfslinien werden mit dem Projekt
gespeichert und nie graviert. Unter Linux verschiebt Alt + Ziehen manchmal das ganze Fenster: Die
Arbeitsumgebung (KDE, GNOME) behält diese Geste für sich; sie lässt sich in ihren Einstellungen ändern.

### Transformationsrahmen

Die Auswahl ist von einem blauen Rahmen mit acht quadratischen Griffen und einem
Kreis darüber umgeben:

- eine **Ecke** ändert Breite und Höhe zusammen (**Umschalt**: unter Beibehaltung der Proportionen), eine
  **Mitte** nur eine Richtung; die gegenüberliegende Seite bleibt an ihrem Platz, oder mit **Alt** der
  Ankerpunkt;
- **Strg** + eine **Mitte** schert die Auswahl (die gegenüberliegende Seite bleibt an ihrem Platz); gescherte
  Objekte werden zu Pfaden;
- der **Kreis** dreht die Auswahl um den Ankerpunkt (**Umschalt**: in 15°-Schritten);
- der **Ankerpunkt** (das Kreuz in der Mitte, bei einem ausreichend großen Rahmen) lässt sich überallhin
  ziehen: Drehung und Alt gehen von ihm aus. Er kehrt zur Mitte zurück, wenn sich die Auswahl ändert;
- Größe, Winkel oder Scherung erscheinen nahe am Cursor. Tippen Sie während der Geste **den gewünschten Wert**
  ein („55“, „5cm“, „30°“, Tab für das nächste Maß), dann **Enter**; **Esc** setzt alles zurück, und
  **Strg+Z** macht es danach in einem Schritt rückgängig.

**Transformieren…** (**Strg+Umschalt+M** oder **Mehr › Transformieren**): Verschieben, Skalieren in %,
Drehung und Scherung per Zahlenwert. Mit **Kopien** erhält jede Kopie die Transformation der vorherigen:
eine Reihe immer kleinerer Teile, eine Spirale gedrehter Kopien.

### Nach einer Messung skalieren

Ein im falschen Maßstab importierter Plan: Messen Sie ein bekanntes Maß mit
dem Werkzeug **Messen**, wählen Sie die Zeichnung aus, dann **Mehr › Transformieren** › *Nach Messung
skalieren…* und tippen Sie die echte Länge ein.

Mit der Tastatur: **Umschalt+H** Spiegelung links-rechts, **Umschalt+V** Spiegelung oben-unten (um die
Mitte der Auswahl), **Umschalt+R** Vierteldrehung, **[** und **]** drehen um 15° (auch in **Mehr ›
Transformieren**).

### Vorschau und eingetippte Maße

Beim Zeichnen erscheint die endgültige Form gestrichelt, in der Farbe der
Ebene gefüllt, und wird **rot**, wenn sie über die Arbeitsfläche hinausragt. Neben dem Cursor folgen ihre
Maße der Maus. Tippen Sie einfach eine Zahl, um das Maß in Klammern festzulegen: Die Maus bestimmt dann nur
noch die anderen. **Tab** (oder **x**) geht zum nächsten Maß, **Umschalt+Tab** zurück zum vorherigen,
**Enter** übernimmt.

- Rechteck und Ellipse: Breite, dann Höhe („30x20“ und dann Enter ergibt ein gerades Rechteck von
  30 × 20 mm). Eine Breite allein ergibt die Grundlinie eines Rechtecks in Richtung des Cursors; dann tippen
  oder ziehen Sie seine Tiefe.
- Kreis und Polygon: der Radius.
- Linie, Kurve und Messen: die Länge, dann der Winkel (0° nach rechts). Enter setzt den Punkt; ohne Eingabe
  beendet Enter den Pfad.
- Einheiten werden nach der Zahl getippt (standardmäßig **mm**, **cm**, **m**, **in**, **°**), ein Komma gilt
  als Dezimaltrennzeichen, und Rechnungen sind erlaubt: „2,5cm“, „1in+3“, „120/4“.

## Hinzufügen und zeichnen

- **+ Text** (oder **T**): Klicken Sie auf die Arbeitsfläche, wo Sie schreiben möchten, und tippen Sie
  direkt; **Enter**, **Esc** oder ein Klick an eine andere Stelle beendet (**Umschalt + Enter**: neue Zeile).
  Ein Doppelklick auf den Text öffnet dann sein Fenster: Schriftart, fett, kursiv, Größe, Zeichenabstand,
  gerade oder auf einem Kreis gebogen. Rechtsklick › Form hinzufügen › Text öffnet dieses Fenster direkt.
  **Variabler Text**: Felder in geschweiften Klammern werden auf der Zeichnung und beim Gravieren ersetzt:
  `{date}` (12/12/2026), `{heure}` (Uhrzeit), `{annee}` (Jahr) und `{n}`, die Nummer des Exemplars bei **In
  Serie duplizieren** (`{n:03}` schreibt sie dreistellig: 001, 002…). „Los {n} — {date}“ aktualisiert sich
  von selbst.
- Die Werkzeugleiste links neben der Arbeitsfläche beginnt mit den Werkzeugen, die auf die Zeichnung wirken:
  **Auswahl**, **Knoten** und **Skizze**; nach einer Trennlinie kommen die, die hinzufügen: **Text**, dann die
  Formen.
- Formen in der Werkzeugleiste links neben der Arbeitsfläche: **Rechteck**, **Polygon**, **Kreis** und
  **Ellipse**, durch Klicken und Ziehen auf der Arbeitsfläche oder mit zwei Klicks (Esc zum Abbrechen).
  Rechteck und Ellipse gehen von einer Ecke ihres Rahmens zur anderen (**Umschalt**: Quadrat, Kreis;
  **Alt**: von der Mitte aus); Kreis und Polygon werden von ihrer Mitte aus gezeichnet (beim Polygon zu
  einer Ecke hin, zu Beginn sechseckig, das dem Cursor folgt).
- Schaltflächen mit einem kleinen Pfeil haben weitere **Modi** (gedrückt halten oder den Buchstaben des
  Werkzeugs erneut tippen, um zum nächsten zu wechseln):
  - Rechteck: **Rechteck (2 Ecken)**, **Rechteck aus 3 Punkten (geneigt)** (Grundlinie, dann Tiefe),
    **Langloch** (die beiden Mittelpunkte, dann die Breite: ein Langloch für Zapfen und Nuten);
  - Polygon: **Regelmäßiges Vieleck**, **Stern** (zu Beginn fünf Zacken) oder **Spirale** (von der Mitte bis
    zum äußeren Radius, zu Beginn vier Windungen, in den Eigenschaften einstellbar);
  - Kreis: **Kreis (Mitte und Radius)**, **Kreis durch 2 Punkte** (der Durchmesser), **Kreis durch 3 Punkte**
    (der Kreis durch drei Punkte, um ein Loch auf dem Kamerafoto zu finden), **Bogen durch 3 Punkte**
    (Anfang, Ende, dann ein Punkt, durch den er geht).
- Größe und Position einer Form werden in den Eigenschaften unter der Objektliste geändert, ebenso die
  **Anzahl der Seiten** eines Polygons, die **Zacken** und der **Innenradius** eines Sterns und der
  **Eckenradius** eines Rechtecks, eines Polygons oder eines Sterns (abgerundete Ecken).
- **X** bei einer Auswahl macht daraus **Konstruktionslinien**: gestrichelt, die Zeichnung rastet an ihnen
  ein, aber sie werden nie graviert; erneut **X** macht sie wieder normal (auch unter **Mehr**). Für eine
  Linie: der **Linienzug**, unten.
- **Linienzug** und **Bézierkurve**: Ein Klick setzt jeden Punkt, **Enter**, ein Doppelklick oder ein
  Rechtsklick beendet den Pfad (**Rücktaste** entfernt den letzten Punkt, **Esc** gibt auf). Jeder gesetzte
  Punkt ist mit einem gelben Punkt markiert (bei einer Kurve mit seinen Griffen). Ein Klick auf den ersten
  Punkt schließt die Form und beendet den Pfad: Er wird blau, wenn der Cursor darüber ist. Der Linienzug
  verbindet die Punkte mit Geraden; die Kurve geht durch die Punkte und bleibt dabei glatt. Mit gedrückter
  **Umschalt**-Taste folgt das Segment vom vorherigen Punkt einem Vielfachen von 15° (waagerecht, senkrecht,
  45°…). Mit eingeschaltetem magnetischem Raster rastet jeder Punkt am Raster ein (standardmäßig 5 mm, in der
  Leiste des Editors einstellbar). Das Werkzeug bleibt für den nächsten Pfad aktiv. Danach wechselt jedes
  **Enter**: ein erstes Mal zurück zur Auswahl (das gezeichnete Objekt bleibt ausgewählt); dann öffnen sich
  seine Knoten, um die Griffe einer Kurve zu ziehen; dann wieder zurück zur Auswahl, und so weiter. Dieses Hin
  und Her funktioniert auch nach einem Rechteck, einem Polygon, einem Kreis oder einer Ellipse.
- Im **Linienzug** wechselt die Taste **A** zwischen Gerade und **Tangentenbogen**: Das nächste Segment setzt
  das vorherige fort und biegt sich zum angeklickten Punkt (praktisch für die abgerundeten Kanten eines
  Teils). Erneut **A** kehrt zu Geraden zurück.
- Fertige Formen, mit **Rechtsklick › Form hinzufügen** auf der Arbeitsfläche: ein **Punkt (Bohrmarke)**
  (kleiner Kreis von 0,5 mm auf der Schnittebene, um ein Bohrloch zu markieren) und ein **Schraubenloch** (M2
  bis M8, im Durchgangsdurchmesser). Bei einer Auswahl bietet **Mehr › Pfad** außerdem **Konzentrische
  Kreise…** (um einen Kreis: Anzahl und Abstand, negativ nach innen) und **Kerben hinzufügen…** bei einem
  Rechteck (ineinandergreifende Zinnen: Breite der Zinnen, Tiefe gleich der Materialstärke).
- **Messen**: einen Abstand auf der Arbeitsfläche messen.
- **Ändern** (**K**, unter Messen) bearbeitet Pfade mit einem Klick, wie das Menü Ändern von Fusion. Beim
  Überfahren erscheint rot, was sich ändern wird; das Werkzeug bleibt aktiv, und jeder Klick lässt sich mit
  Strg+Z rückgängig machen. Seine Modi (Schaltfläche gedrückt halten oder erneut **K**):
  - **Stutzen**: Ein Klick entfernt das Stück Umriss zwischen den beiden Kreuzungen um ihn herum (ein Umriss,
    der nichts kreuzt, verschwindet ganz);
  - **Verlängern**: Ein Klick nahe am Ende einer Linie verlängert sie bis zum nächsten Umriss;
  - **Abrunden** und **Fase**: Ein Klick auf eine Ecke rundet sie ab oder schneidet sie an; **Umschalt +
    Klick** behandelt alle Ecken des Umrisses. Tippen Sie den Radius (oder den Abstand) und dann **Enter**:
    Er bleibt für die nächsten Klicks (zu Beginn 2 mm und 1 mm);
  - **Versetzen**: Ein Klick wählt das Objekt, die Maus bestimmt den Abstand (nach außen oder innen), oder
    tippen Sie ihn; ein zweiter Klick oder **Enter** fügt den versetzten Umriss hinzu.
  - **Haltesteg**: Ein Klick auf einen geschlossenen Umriss eines geschnittenen Objekts setzt dort einen Steg
    (das Teil bleibt an der Platte hängen); ein Klick auf einen Steg entfernt ihn, Ziehen verschiebt ihn
    entlang des Umrisses. Von Hand gesetzte Stege ersetzen auf diesem Umriss die von der Ebene verteilten und
    folgen dem Objekt, wenn es sich bewegt oder seine Größe ändert.
  - **Bereich füllen**: Ein Klick in eine Fläche, die von mehreren sich kreuzenden Linien umschlossen ist
    (auch getrennte Objekte), erzeugt die Form dieser Fläche auf der Ebene der gezeichneten Formen.
  Eine bearbeitete Form wird zu einem Pfad.
- **Schere** (**S**): Ein Klick teilt einen Pfad am angeklickten Punkt, ohne
  dass ein Schnittpunkt nötig ist. Das Stück zwischen zwei Schnitten ist
  ausgewählt: **Entf** entfernt es. **Umschalt + Klick** entfernt das Segment
  bis zum nächsten Knoten oder Schnittpunkt. **Esc** kehrt zur Auswahl zurück.
- **Bibliothek** (Menü *Werkzeuge*) und **Generatoren** (am Anfang der Bearbeitungsleiste oben über der
  Arbeitsfläche: Box, Puzzle, Weihnachtskugel, Schlüsselanhänger, Untersetzer, Girlande): siehe
  [Die Werkzeuge](outils.md).
- **Bild vektorisieren**, neben *SVG / DXF / Bild importieren*: öffnet den Reiter *Bildvektorisierung*, um
  ein Foto oder eine Zeichnung in einen Pfad zu verwandeln. Diese beiden großen Schaltflächen gibt es nur auf
  einer leeren Arbeitsfläche; danach fügt **Datei hinzufügen** an derselben Stelle ein SVG, ein DXF
  oder ein Bild zur aktuellen Zeichnung hinzu. Das Menü **Datei** bietet es ebenfalls an (siehe oben).
- Auf einer leeren Arbeitsfläche bietet der Begrüßungsbildschirm an, zu beginnen oder weiterzumachen:
  - **Datei importieren** (SVG, DXF oder Bild);
  - **Zeichnen**: Der Begrüßungsbildschirm blendet sich aus, damit Sie mit den Werkzeugen links Text und Formen
    zeichnen können; er kommt zurück, wenn die Arbeitsfläche geleert wird;
  - **Von einer Vorlage ausgehen**: ein Menü mit der **Vorlagenbibliothek** und jedem der Generatoren (Box,
    Puzzle, Weihnachtskugel, Schlüsselanhänger…);
  - **ein Projekt wieder aufnehmen**: die vier letzten Projekte, mit ihrem Datum („gestern“, „vor 4 Tagen“),
    und **Anderes Projekt öffnen…**. Alle zuletzt verwendeten Projekte bleiben unter **Datei › Zuletzt
    verwendete Projekte**.

  Sie können eine Datei auch an eine beliebige Stelle des Fensters ziehen. Um ein Foto zu vektorisieren,
  verwenden Sie **Bild vektorisieren** oben oder importieren Sie das Bild.

## Einen Pfad bearbeiten

Diese Befehle ändern einen ganzen Pfad, ohne über seine Knoten zu gehen. Sie
stehen im Menü **Mehr › Pfad** der Bearbeitungsleiste, das nur die zur
Auswahl passenden zeigt, und in der Suche **F3**.

- **Vereinfachen** (**Strg + L**, wiederholbar): weniger Knoten, auf ein
  Zehntel Millimeter genau; nützlich nach einer Vektorisierung oder einem
  Import.
- **Glätten**: Ein eckiger Pfad wird zu einer weichen Kurve durch dieselben
  Knoten.
- **Richtung umkehren**: Der Laser fährt den Umriss in die andere Richtung.
- **Lücken schließen…**: verbindet fast zusammenstoßende Enden (ein Linie für
  Linie importiertes DXF wird zu einem geschlossenen Umriss, der gefüllt
  graviert werden kann).
- **Form schließen** (**Mehr**, bei einer offenen Linie oder Kurve):
  verbindet den letzten Punkt mit dem ersten, mit einer Geraden bei einem
  Linienzug, mit einer Kurve bei einer Kurve.
- **Kontur der Linie…**: Eine Linie wird zur Fläche ihrer Breite, zum
  Gravieren oder Schneiden.
- **Kontur versetzen…** (auch im Menü **Pfade und Text**) fügt eine Kontur
  im gewählten Abstand hinzu, nach außen oder innen, und fragt nach einer
  Anzahl Kopien: 3 Kopien mit 2 mm ergeben Umrisse bei 2, 4 und 6 mm. Die
  Ecken der vergrößerten Kontur sind abgerundet, welche Form es auch ist
  (auch ein Rechteck), sich berührende Formen ergeben eine einzige Kontur
  und Löcher werden kleiner. Bei Text umschließt die vergrößerte Kontur alle
  Buchstaben, mit gefüllten Löchern, wie der Sockel eines
  Schlüsselanhängers. Zum Versetzen mit der Maus siehe den Modus
  **Versetzen** des Werkzeugs **Ändern** (**K**).
- **Kontur vergrößern** (**Strg + )**) und **Kontur verkleinern**
  (**Strg + (**): Der erste Druck erzeugt eine Kontur 1 mm um das gewählte
  Objekt, die folgenden vergrößern oder verkleinern dieselbe Kontur um
  1 mm, ob das Objekt oder seine Kontur gewählt ist. Zurück bei 0 mm
  verschwindet die Kontur. Schnell aufeinanderfolgende Drücke werden mit
  einem einzigen **Strg+Z** rückgängig gemacht.
- **Schablonenstege…** (bei Text oder einer Form): Bei einer Schablone würde
  das Innere geschlossener Buchstaben (O, A, B, D…) beim Schneiden
  herausfallen; ein Materialsteg der gewählten Breite verbindet es mit dem
  Rest. Der Text wird zu einem Pfad.
- **In Pfad umwandeln** (**Strg+Umschalt+C**, Schaltfläche der Bearbeitungsleiste, auch unter **Mehr ›
  Pfad** und in der Aktionssuche **F3**): Der Text, die Form (Rechteck, Ellipse, Vieleck, Stern, Spirale…)
  oder die Skizze wird zu einem gewöhnlichen Pfad mit bearbeitbaren Knoten, an derselben Stelle, mit
  derselben Größe, Drehung, Spiegelung und Ebene; die Löcher der Buchstaben bleiben Löcher. Er lässt sich
  nicht mehr neu tippen oder über seine Maße einstellen. Bei einer Gruppe werden ihre Objekte umgewandelt,
  Untergruppen eingeschlossen: Die Gruppe bleibt eine Gruppe, mit ihrer Operation (um daraus einen einzigen
  Pfad zu machen, verwenden Sie **Zu Pfad abflachen**). Mehrere Objekte werden auf einmal umgewandelt, in
  einem einzigen Rückgängig-Schritt; Pfade und Bilder der Auswahl bleiben unverändert.

**Überlappende Teile verschweißen**, **Konzentrische Kreise…**, **Kerben
hinzufügen…** und **Parametrisch machen (Skizze)** stehen im selben Menü:
siehe [Gruppieren und kombinieren](#gruppieren-und-kombinieren-boolesche-operationen),
[Hinzufügen und zeichnen](#hinzufügen-und-zeichnen) und
[Die parametrische Skizze](#die-parametrische-skizze).

## Bearbeiten

- Ein Objekt mit **gefüllter Gravur** hat ein graues Inneres und wird mit einem Klick irgendwo darin
  ausgewählt. Ein Objekt mit **Schneiden**, **Markierung** oder **Perforation** wird mit einem Klick auf seine
  Linie ausgewählt: Ein Klick ins Innere eines Schnittumrisses erreicht, was er umschließt (zum Beispiel den
  Text eines Schlüsselanhängers).

- Eigenschaftenbereich: Position **X / Y**, **Breite**, **Höhe**, **Drehung** und **Anker** (die Ecke, die bei
  einer Größenänderung an ihrem Platz bleibt, bei einer Form). Breite und Höhe gelten für jedes Objekt
  (importierter Pfad, Text, Bild, Gruppe) und für mehrere Objekte zugleich: Das Ganze ändert seine Größe,
  und seine linke untere Ecke bleibt an ihrem Platz. Die Kettenschaltfläche rechts neben den beiden Werten
  **behält das Seitenverhältnis bei**: Die Höhe folgt der Breite und umgekehrt.
- Bei Text zeigt der Bereich außerdem seinen **Text**, seine **Schriftart**, **fett** und **kursiv**, seine
  **Größe**, den **Zeichenabstand** und seine **Streckung** (in %): direkt bearbeitbar, und die
  Arbeitsfläche folgt bei jedem Tastendruck. Eine Änderung seiner Höhe ändert auch seine Schriftgröße; seine
  Breite ebenfalls, wenn das Seitenverhältnis beibehalten wird, sonst streckt sich der Text (breitere oder
  schmalere Buchstaben, gleiche Höhe). Text auf einem Kreis oder entlang eines Pfades streckt sich nicht: Das
  Seitenverhältnis bleibt dann beibehalten. Der Bogen, Text auf einem Pfad und die Vorlagen bleiben im
  Fenster Text (Doppelklick).
- **Die Bearbeitungsleiste folgt dem gewählten Objekt.** Oben über der Arbeitsfläche, mit ausgeschriebenen
  Namen: ohne Auswahl **Generatoren**, **Rückgängig** (Strg+Z), **Wiederholen** (Strg+Y) und **Anordnen**;
  eine Form oder Text fügt **Auswahl bearbeiten**, **90° drehen**, **Duplizieren**, das Symbol **In Pfad umwandeln** (wenn es etwas umzuwandeln gibt), **Pfade und Text** und
  **Löschen** hinzu; zwei Objekte oder mehr **Kombinieren**; ein Bild seine eigenen Aktionen (zuschneiden,
  drehen, spiegeln, zurücksetzen, Rasterung, Original). **Mehr** fasst alle übrigen Aktionen der Auswahl
  zusammen: Pfad, Transformieren, Reihenfolge, Sperren, Konstruktionslinie, Auswählen…
- **Alles löschen**: Rechtsklick in den leeren Raum (eine Frage bittet um Bestätigung).
- **Vergrößern** (Strg++), **Verkleinern** (Strg+-) und die ganze Arbeitsfläche (Strg+0): die Schaltflächen
  **+** und **−**, immer oben rechts über der Arbeitsfläche sichtbar, Rechtsklick in den leeren Raum oder das
  Mausrad, das um den Mauszeiger zoomt: Der angepeilte Punkt bleibt unter der Maus, so richten Sie beim Zoomen
  den Ausschnitt aus.
- **Alle Teile einpassen** (Taste **4**: auf einer AZERTY-Tastatur die Taste „' 4“ der oberen Reihe, mit oder
  ohne Umschalt, oder die 4 des Ziffernblocks), neben den Schaltflächen **−** und **+**: Der Zoom passt sich
  an, um alle Teile der Szene mit einem kleinen Rand zu zeigen, auch wenn ein Objekt gewählt ist; auf einer
  leeren Arbeitsfläche die ganze Arbeitsfläche.

## Knoten bearbeiten (Bézierkurven)

Ein Pfad besteht aus **Knoten**, die durch **Segmente** verbunden sind. Seine
Knoten zu bearbeiten ändert seine Form Punkt für Punkt: eine Ecke
verschieben, eine Kurve runden, Punkte hinzufügen oder entfernen.

### Hinein und hinaus

- **Hinein**: ein **Doppelklick auf einen Pfad** oder **Enter** beim
  ausgewählten Objekt; oder die Schaltfläche **Knoten** (**N**) unter dem
  Pfeil **Auswahl** der linken Leiste, dann ein Klick auf einen Pfad; oder
  **Pfade und Text › Knoten bearbeiten** in der Bearbeitungsleiste. Text
  öffnet sich so nur per Rechtsklick › **Knoten bearbeiten**: Ein
  Doppelklick auf Text öffnet sein Textfenster.
- **Hinaus**: **Enter** oder **Esc**, der Pfeil **Auswahl** (**V**) oder ein
  anderes Objekt wählen (Klick auf die Arbeitsfläche, Objektliste, **Tab**):
  Die Änderungen bleiben erhalten.
- Eine Form wird erst zu einem Pfad, wenn Sie ihre Knoten ändern: Ohne
  Änderung bleibt sie, wie sie war. Der Pfad behält seinen Namen, seine
  Ebene und seinen Platz im Stapel, und **Strg+Z** gibt die Form zurück. Die
  Einstellungen einer Form (Größe, Seiten, Ecken) ändern Sie besser in den
  Eigenschaften unter der Objektliste.
- Text mit geänderten Knoten lässt sich nicht mehr neu eintippen: Die
  Hilfezeile unter der Zeichnung warnt Sie.
- In einer Gruppe klicken Sie auf das zu bearbeitende Objekt. Um eine
  kombinierte Gruppe zu einem einzigen Pfad zu verschmelzen: **Mehr › Zu Pfad
  abflachen**.
- **In Segmente zerlegen** (Menü **Pfade und Text**) schneidet einen Pfad in
  getrennte Stücke, ohne über die Knoten zu gehen.

### Knoten und Segmente wählen

- Eine Kurve zeigt ihre echten Knoten (vier bei einer Ellipse): Sie an einem
  Knoten zu ziehen behält die Kurve, und ein **Doppelklick** auf sie fügt
  einen Knoten hinzu, ohne sie zu verformen.
- Ein **Klick auf einen Knoten** wählt ihn (er wird blau) und zeigt seine
  **Kurvengriffe**: Sie zu ziehen ändert die Kurve.
- **Umschalt + Klick** fügt einen Knoten zur Wahl hinzu oder entfernt ihn,
  ein im leeren Raum gezogener **Rahmen** wählt die Knoten darin,
  **Strg + A** wählt alle und **L** den ganzen Pfad unter der Maus. Einen
  davon zu ziehen verschiebt alle zusammen.
- Ein **Klick auf ein Segment** (die Linie zwischen zwei Knoten) wählt es mit
  seinen zwei Knoten: Es wird blau verdickt, und Ziehen verschiebt es.
  **Umschalt + Klick** wählt mehrere Segmente.

### Entfernen, teilen, verbinden

Der Rechtsklick bietet die zur Wahl passenden Aktionen; jede hat auch ihre
Taste:

- **Entf** (oder **Strg + X**, „auflösen“) entfernt die gewählten Knoten und
  behält die Form so gut wie möglich; **X** entfernt den Knoten mit den
  Segmenten, die ihn berühren: Der Pfad öffnet sich.
- **Entf** bei einem Segment (Rechtsklick › **Segment löschen**) entfernt
  es: Ein geschlossener Umriss öffnet sich an dieser Stelle, ein offener
  Pfad wird dort zweigeteilt.
- **Segment auflösen** (**Strg + X**): Seine zwei Knoten werden entfernt, der
  Umriss bleibt geschlossen und die Kurve verläuft so gut wie möglich dort,
  wo sie waren.
- **Segment teilen…** (**Strg + R**): Weiße Punkte zeigen die
  hinzuzufügenden Knoten in regelmäßigen Abständen; das **Mausrad** fügt
  welche hinzu oder entfernt sie, **Enter** fügt sie hinzu (ohne die Form zu
  ändern), **Esc** bricht ab.
- Zwei Knoten gewählt: **Die zwei Knoten verschmelzen** (**M**), in der
  Mitte, auf dem zuerst oder dem zuletzt gewählten; **Die zwei Enden
  verbinden** (**F**) verbindet sie mit einer Geraden (mit einem einzigen
  gewählten Knoten schließt **F** seinen Pfad).
- **Als neues Objekt ablösen** (**P**): Die gewählten Segmente werden zu
  einem eigenen Objekt.

### Millimetergenau platzieren und einrasten

- Die Felder **X** und **Y** der Eigenschaften zeigen die Position der
  gewählten Knoten auf der Arbeitsfläche: Einen Wert dort einzutippen, setzt
  sie dorthin. Bei mehreren Knoten ist ein **roter** Wert der des ersten, die
  anderen weichen ab; einen einzutippen setzt alle darauf und richtet sie so
  auf einmal aus.
- Ein gezogener Knoten **rastet ein** wie beim Zeichnen: an anderen Knoten,
  an Mitten, Mittelpunkten und Schnittpunkten, dann an Hilfslinien und am
  Magnetraster; eine rosa gepunktete Linie zeigt, dass er mit einem anderen
  Knoten ausgerichtet ist.
- Beim Ziehen hält **Umschalt** ihn auf der Waagerechten oder Senkrechten
  seines Ausgangspunkts und **Strg** schaltet das Fangen aus; **Alt** beim
  Ziehen eines Kurvengriffs verschiebt ihn allein (der Knoten wird spitz).
- Die **Pfeiltasten** verschieben die gewählten Knoten um 1 mm (**Umschalt**:
  10 mm, **Alt**: 0,1 mm), wie Objekte.

### Die Blender-Tasten

**Tasten wie in Blender** wirken auf die gewählten Knoten oder Segmente. Die
Maus bestimmt die Geste, ohne gedrückte Taste; ein Klick oder **Enter**
bestätigt sie, ein Rechtsklick oder **Esc** bricht sie ab:

| Taste | Wirkung |
| --- | --- |
| **G** | mit der Maus verschieben; dann **X** oder **Y**: nur auf einer Achse |
| **G**, dann **G** | entlang des Pfades gleiten, gerade oder gebogen |
| **S** | die Knoten ihrer Mitte annähern oder davon entfernen; **X** oder **Y**: nur auf einer Achse |
| **B** | eine Ecke zwischen zwei geraden Segmenten abschneiden; das **Mausrad** fügt Punkte hinzu, um sie abzurunden |
| **R** | um die Mitte der gewählten Knoten drehen; **Umschalt**: in 15°-Schritten |
| **O** | proportionale Bearbeitung: während **G**, **S** oder **R** folgen die benachbarten Knoten weich, bis zu dem mit dem **Mausrad** eingestellten Radius; erneut **O** beendet sie |
| **E** | einen offenen Pfad verlängern: Ein neuer Knoten geht vom gewählten Ende aus |
| **F** | zwei Enden mit einer Geraden verbinden; bei einem einzigen gewählten Knoten seinen Pfad schließen |
| **L** | den ganzen Pfad unter der Maus wählen |
| **P** | die gewählten Segmente in ein neues Objekt abtrennen |
| **Strg + R** | das Segment unter der Maus (oder die gewählten Segmente) teilen |
| **X** | löschen: Der Knoten verschwindet mit den Segmenten, die ihn berühren, der Pfad öffnet sich |
| **Strg + X** | auflösen: Der Knoten verschwindet, seine Nachbarn bleiben verbunden (wie **Entf** bei einem Knoten) |
| **M** | zwei benachbarte Knoten oder zwei Enden verschmelzen: in der Mitte, auf dem ersten oder auf dem zuletzt gewählten |

Ein während der Geste **eingetippter Wert** ersetzt die Maus: **G X 10**,
dann **Enter** verschiebt um 10 mm nach rechts, **G Y -5** um 5 mm nach
unten, **R 45** dreht um 45°, **S 2** verdoppelt den Abstand und **S X 0**
richtet die Knoten auf einer Senkrechten aus.

Deshalb wählen die Buchstaben **R**, **P**, **E**, **L**, **B**, **M** und
**S** während der Knotenbearbeitung kein Werkzeug: Beenden Sie sie zuerst
(**V** oder **Enter**).

### Knoten- und Segmenttypen

Die Leiste, die während der Knotenbearbeitung oben über der Arbeitsfläche
erscheint (und der Rechtsklick auf einen Knoten), ändert die gewählten
Knoten, wie in Inkscape:

- **Spitzer Knoten**: Seine zwei Griffe bewegen sich getrennt (ein Winkel);
- **Glatter Knoten**: Seine Griffe bleiben ausgerichtet (die Kurve verläuft
  ohne Winkel); an einer Ecke erscheinen Griffe und runden sie;
- **Symmetrischer Knoten**: ausgerichtet und gleich lang;
- **Automatisch glätten**: Griffe nach den Nachbarknoten gesetzt und neu
  gesetzt, wenn diese sich bewegen (einen Griff von Hand zu ziehen macht ihn
  zu einem glatten Knoten);
- **Segmente zu Linien** oder **Segmente zu Kurven**: die Segmente zwischen
  zwei gewählten Knoten, sonst die, die den gewählten Knoten berühren;
- **Startpunkt**: Der gewählte Knoten wird zu dem Punkt, an dem der Laser in
  den Umriss eintritt.

## Laseransicht

Der Schalter **Laseransicht** oben rechts über der Arbeitsfläche (neben dem Menü **Ansicht**) zeigt über der
Zeichnung, was die Maschine tun wird, und aktualisiert sich beim Zeichnen:

- die tatsächlich vom Laser verfolgte Linie auf den Umrissebenen, orange gestrichelt: bei aktivem Ausgleich
  um die Schnittfuge versetzt, an den Haltestegen offen;
- die **Schneidreihenfolge** (eine Zahl am Anfang jedes Pfades, innen vor außen, wenn die sichere
  Reihenfolge aktiv ist) und die **Richtung** (ein Pfeil);
- in Rot **Geometrieprobleme**, mit dem Grund daneben: Objekt **außerhalb der Arbeitsfläche**, **offener
  Pfad** auf einer Füllebene (er wird nicht gefüllt), **Detail feiner als der Laserpunkt** (eine zu füllende
  Linie dünner als der Punkt, ein zu schneidendes Loch kleiner als der doppelte Punkt: Es bliebe nur ein
  verbrannter Punkt; Spotgröße in den Maschineneinstellungen), **doppeltes** Objekt (zweimal geschnitten),
  **sich kreuzende Schnittumrisse**. Klicken Sie auf das Objekt, um es zu wählen und zu korrigieren.

## Organisieren

- **Mit der Maus wählen**: Ein **nach rechts gezogener Rahmen** (blau) wählt die Objekte, die ganz darin
  liegen; **nach links** (grün) die, die er berührt. **Alt + Ziehen** im leeren Raum zeichnet ein freies
  **Lasso** (**Umschalt** fügt zur Auswahl hinzu). **Alt + Klick** auf ein Objekt wählt das **darunter**
  (jeder Klick geht eine Stufe tiefer, dann zurück zum ersten). Beim Überfahren leuchtet das Objekt, das ein
  Klick wählen würde, blau auf. **Tab** / **Umschalt + Tab** gehen zum nächsten oder vorherigen Objekt (Esc
  leert die Auswahl, und Tab verlässt dann die Arbeitsfläche).
- **Mehr › Auswählen** (oder Rechtsklick in den leeren Raum): die Objekte mit **gleicher Ebene**, **gleichem
  Typ** oder **gleicher Größe** wie die Auswahl, **Auswahl umkehren** (Strg + I) und **offene Pfade** (eine
  Linie, ein schlecht geschlossener Umriss aus einem DXF: vor dem Schneiden prüfen).
- Der **Rechtsklick** passt sich an das Angeklickte an. Auf einem Objekt oder der Auswahl bleibt er kurz
  (siehe oben); das Menü **Mehr** der Bearbeitungsleiste bietet nur an, was für die Auswahl gilt, die
  selteneren Einträge in Untermenüs verstaut: **Pfad** (vereinfachen, glätten, versetzen, Schablonenstege,
  konzentrische Kreise, Kerben, parametrisch machen…), **Transformieren** (Größe, Transformieren…, Drehung,
  Spiegelungen, kreisförmige Anordnung), **Reihenfolge** und **Duplizieren** (duplizieren, in Serie,
  Schablone); **Kombinieren** enthält auch Teilen und Ausstanzen. Im leeren Raum bietet der Rechtsklick
  **Form hinzufügen**, eine Hilfslinie, **Auswählen**, die Zoomstufen und **Alles löschen** an. Bei der
  Knotenbearbeitung nur die Aktionen des angeklickten Knotens oder Segments.
- Rechtsklick › **Reihenfolge**: **Ganz nach vorne** (Pos1), **Eine Ebene nach vorne** (Bild auf), **Eine
  Ebene nach hinten** (Bild ab), **Ganz nach hinten** (Ende). Die Reihenfolge zählt bei einer Differenz.
- **Strg + Umschalt + V** fügt an derselben Stelle wie das Original ein (Strg + V versetzt um 5 mm).
- **Ein anderswo kopiertes Bild einfügen**: Ein Bildschirmfoto, ein im Browser oder in einem
  Zeichenprogramm kopiertes Bild wird mit **Strg + V** eingefügt. Es kommt in der Mitte der Ansicht an, auf der
  Gravurebene, in seiner Originalgröße (verkleinert, wenn es über die Arbeitsfläche hinausragt). Strg + V
  fügt immer das zuletzt Kopierte ein: Ein Strg + C im Editor löst das Bild ab.
- **Ausrichten / Verteilen**: Eine Reihe von Schaltflächen unter den Eigenschaften der Auswahl richtet
  Objekte links, mittig, oben… aus oder verteilt sie in gleichen Abständen (mindestens drei Objekte). Die
  Schaltfläche **⋯** wählt, woran ausgerichtet wird: **die ganze Auswahl** (Standard), **das zuerst gewählte
  Objekt** (es bewegt sich nicht, die anderen kommen zu ihm) oder **die Arbeitsfläche** (ein einziges Objekt
  genügt: rechts auf der Arbeitsfläche, zentriert…). Sie bietet auch an, **mit einem Abstand zu verteilen**,
  der in Millimetern eingetippt wird, waagerecht oder senkrecht (mindestens zwei Objekte, das am weitesten
  links oder unten liegende bleibt an seinem Platz).
  Mit der Tastatur: **Strg + Alt + Pfeiltaste** richtet an der entsprechenden Kante aus, **Strg + Alt + C**
  zentriert (Alt + Pfeiltaste allein bleibt die kleine Verschiebung).
- **Am Raster einrasten** (Menü **Ansicht › Fangen**, mit seiner Schrittweite), um Objekte millimetergenau zu
  platzieren.
- **In Serie duplizieren**, **Auto-Anordnung** und **Platzierungsschablone**: das Menü **Anordnen** der
  Bearbeitungsleiste. Diese Werkzeuge und **Text entlang eines Objekts** sind unter [Die Werkzeuge](outils.md)
  beschrieben.
- **Kreisförmiges Muster…** (Menü **Anordnen** oder **Mehr ›
  Transformieren**): kopiert die Auswahl auf einen Kreis, wie die Stunden
  einer Uhr. Stellen Sie die **Exemplare (inkl. Original)**, den
  **Radius** (0: um die Mitte der Auswahl), den **Abgedeckten Bogen** (360°
  für eine volle Umdrehung, weniger für einen Fächer) und **Kopien mit dem
  Kreis drehen** ein. Das Original bleibt oben, der Kreismittelpunkt liegt
  unter der Auswahl.
- **Vollbild**, um bequemer zu arbeiten.

## Die parametrische Skizze

Für ein technisches Teil (Box, Halterung, Schablone) behält eine **Skizze** die Verbindungen zwischen den
Linien: Sie ändern ein Maß, und der Rest folgt.

1. **Eine Skizze beginnen**, auf zwei Arten:
   - die Schaltfläche **Skizze** der linken Leiste (oder Rechtsklick › Form hinzufügen › **+ Skizze**) öffnet
     eine leere Skizze, mit dem **Linienzug** bereit. Diese Schaltfläche ist ein Schalter: Sie bleibt
     gedrückt, solange eine Skizze offen ist, und ein zweiter Klick beendet sie. Zeichnen Sie darin mit dem
     Linienzug (**L**), dem Rechteck (**R**), dem Polygon (**P**) oder dem Kreis (**C**): Jede gezeichnete Form
     kommt zur Skizze, statt ein eigenes Objekt zu werden. Eine Linie, die an einem Punkt der Skizze beginnt,
     hängt sich daran (das Fangen zeigt es), und eine fast waagerechte oder senkrechte Linie (auf 3° genau)
     wird es. **Esc** kehrt zur Auswahl zurück, ohne die Skizze zu verlassen; ein Kurvenwerkzeug (Bézier,
     Ellipse…) schließt sie. Eine leer gelassene Skizze verschwindet;
   - oder zeichnen Sie das Teil wie gewohnt (Geraden, Rechtecke, Polygone, Kreise), wählen Sie es aus, dann
     **Mehr › Pfad** › **Parametrisch machen (Skizze)**. Waagerechte und senkrechte Linien bleiben es, und
     sich berührende Enden werden zu einem einzigen Punkt. Ein gebogener Pfad bleibt separat.
2. Die Skizze öffnet sich (später: Doppelklick darauf). Ein Klick wählt einen Punkt, eine Linie oder einen
   Kreis, **Umschalt + Klick** fügt weitere hinzu. Ziehen an einem Punkt oder einer Linie verschiebt sie: Die
   Skizze wird unter Einhaltung ihrer Bedingungen neu berechnet.
3. Setzen Sie die **Bedingungen** auf die Auswahl, per Rechtsklick oder mit **Umschalt** und einem Buchstaben
   (Buchstaben allein bleiben die der Zeichenwerkzeuge): **Umschalt + H** waagerecht, **Umschalt + V**
   senkrecht, **Umschalt + P** parallel, **Umschalt + L** rechtwinklig, **Umschalt + E** gleiche Länge (oder
   gleicher Durchmesser), **Umschalt + M** in der Mitte einer Linie (ein Punkt oder der Mittelpunkt eines
   Kreises und eine Linie), **Umschalt + F** einen Punkt fixieren. **Entf** entfernt die Bedingungen der
   Auswahl. Eine Bedingung, die den anderen widerspricht, wird abgelehnt.
4. **D** setzt ein **Maß**: eine Linie (Länge), zwei Punkte (Abstand) oder ein Kreis (Durchmesser). Tippen Sie
   eine Zahl oder einen Ausdruck aus den Parametern, wie `largeur` oder `2 * epaisseur + 0,1`. Ein Doppelklick
   auf ein Maß ändert es.
5. Rechtsklick › **Parameter…**: ein Parameter pro Zeile, zum Beispiel `epaisseur = 3`. Ändern Sie auf
   `epaisseur = 5`: Alle Skizzen, die ihn nutzen, werden neu berechnet. Parameter werden mit dem Projekt
   gespeichert.

**Farben**: Was sich noch bewegen kann, ist **blau**; was die Bedingungen vollständig festhalten, nimmt die
Farbe der Zeichnung an. Die untere Leiste sagt, wie viele **Freiheitsgrade** bleiben. Fixieren Sie einen
Punkt, um die Skizze auf der Arbeitsfläche zu verankern. **Esc** oder **Enter** verlässt die Skizze.

Die Skizze wird wie andere Objekte auf ihrer Ebene graviert und geschnitten. Der Transformationsrahmen
verschiebt, dreht und skaliert sie (die Maße folgen dem Maßstab).

## Die Schneidreihenfolge

Das Kästchen **Sichere Schneidreihenfolge** (*Datei › Einstellungen › GRBL-Konfiguration*) lässt das Programm
vor dem Schneiden gravieren und das Innere eines Teils vor seinem Umriss schneiden. Sonst kann sich ein schon
losgeschnittenes Teil bewegen oder herausfallen, und der Rest des Auftrags wäre verschoben. Lassen Sie es
angehakt.

Standardmäßig wird die ganze Platte vor dem ersten Schnitt graviert: Stoppt die Gravur, ist kein Teil
fertig. Das Kästchen **Teil für Teil gravieren und schneiden** (dieselbe Seite oder das Fenster *In Serie
duplizieren*) graviert und schneidet jedes Teil, bevor es zum nächsten geht, von unten nach oben: Eine
Unterbrechung kostet nur das aktuelle Teil. Ein Teil ist ein Schnittumriss mit allem, was er enthält
(Löcher, Gravuren, Text); was in keinem Teil liegt, kommt ans Ende. Diese Wahl wird im Projekt gespeichert.

**Der Objektliste folgen.** Das Kästchen **In Listenreihenfolge gravieren** unter der Liste **Objekte** lässt den
Auftrag dieser Liste von oben nach unten folgen: Jedes Objekt wird fertig, bevor das nächste beginnt, unabhängig
von seiner Ebene. Ändern Sie die Reihenfolge mit den Pfeilen unter der Liste und erzeugen Sie den G-Code neu. Die
Laseransicht zeigt die Reihenfolge der Konturen.

- Eine Gruppe zählt als ein einziges Objekt: Ihr Inhalt behält die übliche Reihenfolge (gravieren, dann schneiden).
- Setzen Sie die Schnitte ans Ende der Liste. Rückt ein Schnitt vor eine Gravur, fragt das Programm nach; **Nein**
  setzt das Objekt zurück. Ein Teil, das vor seinem Inhalt geschnitten wird, wird auch beim Start gemeldet: Es kann
  sich bewegt haben.
- Viele einzeln gravierte Objekte dauern länger als die ganze Ebene in einem Durchgang.

Diese Wahl wird im Projekt gespeichert. Sie ersetzt **Teil für Teil**: Ein Haken entfernt den anderen. Gemeinsame
Kanten werden dann nicht zusammengefasst.

## Einige Anwendungsbeispiele

**Ein Schlüsselanhänger aus Holz mit einem Namen**
Der Umriss und das Loch für den Ring auf der Ebene **Schneiden**, der Name auf der Ebene **Gravur**. Zuerst
wird graviert, dann das Teil ausgeschnitten.

**Ein Untersetzer mit einem Logo**
Ein Kreis auf **Schneiden**. Das importierte Logo, Gruppierung aufgehoben: seine gefüllten Flächen auf
**Gravur**, sein feiner Umriss auf **Markierung**, um die Zeichnung zu betonen, ohne zu vertiefen.

**Eine Box zum Zusammenbauen**
Der Box-Generator legt die Seiten auf **Schneiden** und die Montagenummern auf **Gravur**. Wenn Sie die Box
beherrschen, deaktivieren Sie die Gravur der Nummern.

**Eine Serie von Namen**
Bereiten Sie ein Exemplar vor (Umriss auf **Schneiden**, Name auf **Gravur**), dann **In Serie duplizieren**
mit der Liste der Namen: ein Objekt pro Name, auf der Platte verteilt.

**Markieren ohne zu schneiden**
Um eine Position zu prüfen, bevor Sie ein teures Material schneiden, legen Sie den Umriss vorübergehend auf
**Markierung**: Der Laser zeichnet eine leichte Linie, statt durchzugehen.

## Befehlsreferenz

Alle Befehle des Editors, mit ihrem Ort und ihrem Tastenkürzel. Ein in der Suche **F3** ausgegrauter Befehl sagt, warum er gerade nicht möglich ist (nichts gewählt, zwei Objekte nötig…).

**Werkzeuge der linken Leiste**

| Werkzeug | Taste |
| --- | --- |
| Auswahl | **V** |
| Knoten | **N** |
| Linienzug | **L** |
| Bézierkurve | **B** |
| Rechteck | **R** |
| Polygon | **P** |
| Kreis | **C** |
| Ellipse | **E** |
| Messen | **M** |
| Ändern | **K** |
| Schere | **S** |
| + Text | **T** |
| Skizze | |

| Befehl | Wo zu finden | Tastenkürzel |
| --- | --- | --- |
| Bild zuschneiden | Bearbeitungsleiste (Bild gewählt) |  |
| Bild um 90° nach links drehen | Bearbeitungsleiste (Bild gewählt) |  |
| Bild um 90° nach rechts drehen | Bearbeitungsleiste (Bild gewählt) |  |
| Horizontal spiegeln | Bearbeitungsleiste (Bild gewählt) |  |
| Vertikal spiegeln | Bearbeitungsleiste (Bild gewählt) |  |
| Bildeinstellungen zurücksetzen | Bearbeitungsleiste (Bild gewählt) |  |
| Rasteralgorithmus | Bearbeitungsleiste (Bild gewählt) |  |
| Löschen | Bearbeitungsleiste | **Entf** |
| Generatoren | Bearbeitungsleiste |  |
| Rückgängig | Bearbeitungsleiste | **Strg+Z** |
| Wiederholen | Bearbeitungsleiste | **Strg+Y** |
| Auswahl bearbeiten | Bearbeitungsleiste |  |
| 90° drehen | Bearbeitungsleiste | **Umschalt+R** |
| Duplizieren | Bearbeitungsleiste | **Strg+D** |
| In Pfad umwandeln | Bearbeitungsleiste | **Strg+Umschalt+C** |
| In Serie duplizieren… | Bearbeitungsleiste › Anordnen |  |
| Kreisförmiges Muster… | Bearbeitungsleiste › Anordnen |  |
| Auto-Anordnung | Bearbeitungsleiste › Anordnen |  |
| Platzierungsschablone… | Bearbeitungsleiste › Anordnen |  |
| Vereinigung | Bearbeitungsleiste › Kombinieren | **Alt++** |
| Differenz | Bearbeitungsleiste › Kombinieren | **Alt+-** |
| Schnittmenge | Bearbeitungsleiste › Kombinieren | **Alt+\*** |
| Ausschluss | Bearbeitungsleiste › Kombinieren | **Alt+^** |
| Teilen | Bearbeitungsleiste › Kombinieren | **Alt+/** |
| Ausschneiden um… | Bearbeitungsleiste › Mehr |  |
| Mit der Linie schneiden | Bearbeitungsleiste › Mehr |  |
| Zu Pfad abflachen | Bearbeitungsleiste › Mehr |  |
| Form schließen | Bearbeitungsleiste › Mehr |  |
| Sperren | Bearbeitungsleiste › Mehr |  |
| Konstruktionslinie (nie graviert) | Bearbeitungsleiste › Mehr | **X** |
| Text mit seinem Objekt neu abgleichen | Bearbeitungsleiste › Mehr |  |
| Mit oberstem Objekt ausstanzen | Bearbeitungsleiste › Mehr › Kombinieren |  |
| Überlappende Teile verschweißen | Bearbeitungsleiste › Mehr › Pfad |  |
| Schablonenstege… | Bearbeitungsleiste › Mehr › Pfad |  |
| Konzentrische Kreise… | Bearbeitungsleiste › Mehr › Pfad |  |
| Kerben hinzufügen… | Bearbeitungsleiste › Mehr › Pfad |  |
| Parametrisch machen (Skizze) | Bearbeitungsleiste › Mehr › Pfad |  |
| Vereinfachen | Bearbeitungsleiste › Mehr › Pfad | **Strg+L** |
| Glätten | Bearbeitungsleiste › Mehr › Pfad |  |
| Richtung umkehren | Bearbeitungsleiste › Mehr › Pfad |  |
| Lücken schließen… | Bearbeitungsleiste › Mehr › Pfad |  |
| Kontur der Linie… | Bearbeitungsleiste › Mehr › Pfad |  |
| Kontur vergrößern | Bearbeitungsleiste › Mehr › Pfad | **Strg+)** |
| Kontur verkleinern | Bearbeitungsleiste › Mehr › Pfad | **Strg+(** |
| Größe ändern… | Bearbeitungsleiste › Mehr › Transformieren |  |
| Transformieren… | Bearbeitungsleiste › Mehr › Transformieren | **Strg+Umschalt+M** |
| Nach Messung skalieren… | Bearbeitungsleiste › Mehr › Transformieren |  |
| Horizontal spiegeln | Bearbeitungsleiste › Mehr › Transformieren | **Umschalt+H** |
| Vertikal spiegeln | Bearbeitungsleiste › Mehr › Transformieren | **Umschalt+V** |
| In Segmente zerlegen | Bearbeitungsleiste › Pfade und Text |  |
| Kontur versetzen… | Bearbeitungsleiste › Pfade und Text |  |
| Knoten bearbeiten | Bearbeitungsleiste › Pfade und Text | **N** |
| Text entlang der Kurve biegen | Bearbeitungsleiste › Pfade und Text |  |
| Medaillentext (oben + unten)… | Bearbeitungsleiste › Pfade und Text |  |
| Vereinigung | Bearbeitungsleiste › Umschalt + Klick (bearbeitbare Gruppe) |  |
| Differenz | Bearbeitungsleiste › Umschalt + Klick (bearbeitbare Gruppe) |  |
| Schnittmenge | Bearbeitungsleiste › Umschalt + Klick (bearbeitbare Gruppe) |  |
| Ausschluss | Bearbeitungsleiste › Umschalt + Klick (bearbeitbare Gruppe) |  |
| Verkleinern | über der Zeichnung | **Strg+-** |
| Vergrößern | über der Zeichnung | **Strg++** |
| Alle Teile einpassen | über der Zeichnung | **4** |
| Links ausrichten | Ausrichtung / Verteilung | **Strg+Alt+←** |
| Horizontal zentrieren | Ausrichtung / Verteilung |  |
| Rechts ausrichten | Ausrichtung / Verteilung | **Strg+Alt+→** |
| Oben ausrichten | Ausrichtung / Verteilung | **Strg+Alt+↑** |
| Vertikal zentrieren | Ausrichtung / Verteilung |  |
| Unten ausrichten | Ausrichtung / Verteilung | **Strg+Alt+↓** |
| Horizontal verteilen | Ausrichtung / Verteilung |  |
| Vertikal verteilen | Ausrichtung / Verteilung |  |
| An der gesamten Auswahl ausrichten | Ausrichtung / Verteilung |  |
| Am zuerst gewählten Objekt ausrichten | Ausrichtung / Verteilung |  |
| Am Bett ausrichten | Ausrichtung / Verteilung |  |
| Horizontal mit Abstand verteilen… | Ausrichtung / Verteilung |  |
| Vertikal mit Abstand verteilen… | Ausrichtung / Verteilung |  |
| Spitzer Knoten | Knotenleiste |  |
| Glatter Knoten | Knotenleiste |  |
| Symmetrischer Knoten | Knotenleiste |  |
| Automatisch glätten | Knotenleiste |  |
| Segmente zu Linien | Knotenleiste |  |
| Segmente zu Kurven | Knotenleiste |  |
| Startpunkt | Knotenleiste |  |
| Gruppieren | Rechtsklick | **Strg+G** |
| Gruppierung aufheben | Rechtsklick | **Strg+Umschalt+G** |
| Alle entsperren | Rechtsklick |  |
| Skizze bearbeiten | Rechtsklick |  |
| Ganzes Bett anzeigen | Rechtsklick | **Strg+0** |
| Alles löschen | Rechtsklick |  |
| Gleiche Ebene | Rechtsklick › Auswählen |  |
| Gleicher Typ | Rechtsklick › Auswählen |  |
| Gleiche Größe | Rechtsklick › Auswählen |  |
| Auswahl umkehren | Rechtsklick › Auswählen | **Strg+I** |
| Offene Pfade | Rechtsklick › Auswählen |  |
| In der Mitte | Rechtsklick › Die zwei Knoten verschmelzen (in der Knotenbearbeitung) |  |
| Auf dem zuerst gewählten | Rechtsklick › Die zwei Knoten verschmelzen (in der Knotenbearbeitung) |  |
| Auf dem zuletzt gewählten | Rechtsklick › Die zwei Knoten verschmelzen (in der Knotenbearbeitung) |  |
| + Skizze | Rechtsklick › Form hinzufügen |  |
| Ganz nach vorne | Rechtsklick › Reihenfolge | **Pos1** |
| Eine Ebene nach vorne | Rechtsklick › Reihenfolge | **Bild auf** |
| Eine Ebene nach hinten | Rechtsklick › Reihenfolge | **Bild ab** |
| Ganz nach hinten | Rechtsklick › Reihenfolge | **Ende** |
| Knotenbearbeitung beenden | Rechtsklick (in der Knotenbearbeitung) |  |
| Segment löschen (öffnet den Pfad) | Rechtsklick (in der Knotenbearbeitung) | **Entf** |
| Segment auflösen (entfernt seine zwei Knoten) | Rechtsklick (in der Knotenbearbeitung) | **Strg+X** |
| Segment teilen… (Mausrad: Anzahl der Knoten, Eingabe: bestätigen) | Rechtsklick (in der Knotenbearbeitung) | **Strg+R** |
| Knoten löschen (öffnet den Pfad) | Rechtsklick (in der Knotenbearbeitung) | **X** |
| Knoten auflösen (behält die Form) | Rechtsklick (in der Knotenbearbeitung) | **Strg+X** |
| Die zwei Enden verbinden | Rechtsklick (in der Knotenbearbeitung) | **F** |
| Als neues Objekt ablösen | Rechtsklick (in der Knotenbearbeitung) | **P** |
| Horizontal | Rechtsklick (in einer Skizze) | **Umschalt+H** |
| Vertikal | Rechtsklick (in einer Skizze) | **Umschalt+V** |
| Parallel | Rechtsklick (in einer Skizze) | **Umschalt+P** |
| Senkrecht | Rechtsklick (in einer Skizze) | **Umschalt+L** |
| Gleiche Länge (oder gleicher Durchmesser) | Rechtsklick (in einer Skizze) | **Umschalt+E** |
| In der Mitte der Linie | Rechtsklick (in einer Skizze) | **Umschalt+M** |
| Punkt fixieren | Rechtsklick (in einer Skizze) | **Umschalt+F** |
| Bemaßen… | Rechtsklick (in einer Skizze) | **D** |
| Bedingungen der Auswahl entfernen | Rechtsklick (in einer Skizze) | **Entf** |
| Parameter… | Rechtsklick (in einer Skizze) |  |
| Skizze verlassen | Rechtsklick (in einer Skizze) |  |
| Kopieren | Tastatur | **Strg+C** |
| Ausschneiden (in die Zwischenablage) | Tastatur | **Strg+X** |
| Einfügen | Tastatur | **Strg+V** |
| An Ort und Stelle einfügen | Tastatur | **Strg+Umschalt+V** |
| Nächstes Objekt auswählen | Tastatur |  |
| Vorheriges Objekt auswählen | Tastatur |  |
| Waagerecht und senkrecht zentrieren | Tastatur | **Strg+Alt+C** |
| Um 15° nach links drehen | Tastatur | **[** |
| Um 15° nach rechts drehen | Tastatur | **]** |
