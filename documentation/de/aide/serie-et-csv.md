# Eine Serie gravieren (CSV-Liste)

[‹ Zurück zu den Werkzeugen](outils.md)

**In Serie duplizieren…** vervielfältigt eine Vorlage (einen Schlüsselanhänger, eine Medaille, ein
Etikett…) in mehreren Exemplaren, die auf der Platte angeordnet werden. Jedes Exemplar kann seinen eigenen
Text erhalten: eine von Hand getippte oder aus einer CSV-Datei gelesene Namensliste (Serienbrief) oder eine
Nummer, die von selbst weiterzählt.

## Die Vorlage vorbereiten

1. Zeichnen Sie ein Exemplar: zum Beispiel den Umriss auf der Ebene **Schneiden** und den Namen auf der
   Ebene **Gravur**.
2. Wählen Sie das **ganze** Exemplar aus (Klick, Strg + Klick oder Auswahlrechteck): Umriss, Gravur und
   Text bilden zusammen ein Exemplar. Für einen anderen Namen auf jedem Exemplar muss der Text der Vorlage
   zur Auswahl gehören.
3. Menü **Anordnen** der Bearbeitungsleiste oben über der Arbeitsfläche › **In Serie duplizieren…** (auch im
   Menü **Mehr › Duplizieren** oder über die Suche **F3**).

Das Original wird zum ersten Exemplar.

## Die Einstellungen

- **Anzahl der Exemplare**: wird ignoriert, sobald eine Liste von Texten eingegeben ist; dann gibt es ein
  Exemplar pro Zeile.
- **Zu individualisierender Text**: enthält die Auswahl mehrere Texte, derjenige, der sich von Exemplar zu
  Exemplar ändert.
- **Ein Text pro Exemplar (einer pro Zeile)**: die Namensliste; **CSV importieren…** daneben füllt sie aus
  einer Datei (siehe unten). Höchstens 500 Exemplare.
- **Jeden Text auf der ursprünglichen Position zentriert halten**: Ein kurzer oder langer Name bleibt an der
  Stelle des Vorlagentexts zentriert. Ragt ein Text über das Motiv hinaus, nennt eine Meldung die
  betroffenen Exemplare.
- **Anordnung**:
  - **Raster**: **Spalten**, **Horizontaler Abstand**, **Vertikaler Abstand** (Abstand Kante zu Kante
    zwischen zwei Exemplaren) und **Folgende Reihen** (**Nach oben** oder **Nach unten**). Das Fenster zeigt
    die Fläche der Serie und warnt, wenn sie den Arbeitsbereich der Maschine überschreitet.
  - **Automatische Anordnung (Nesting)**: Jedes Exemplar wird als ein Block so dicht wie möglich auf einem
    Blatt platziert, dessen Größe Sie angeben, mit seiner unteren linken Ecke, dem Abstand zwischen den
    Teilen, dem Rand, den erlaubten Drehungen (standardmäßig keine, damit Texte richtig herum bleiben) und
    der Rasterfeinheit. **Bereits vorhandene Objekte aussparen** überdeckt die Objekte der Arbeitsfläche
    außerhalb der Auswahl nicht (zum Beispiel ein kurz zuvor duplizierter Satz): Deaktivieren Sie es, wenn
    ein Rahmen oder Hintergrund das ganze Blatt belegt. Die übrigen Kästchen sind die der
    **Auto-Anordnung** (siehe [Die Werkzeuge](outils.md#auto-anordnung)).
- **Teil für Teil gravieren und schneiden**: Jedes Exemplar wird graviert und dann geschnitten, bevor das
  nächste kommt, von unten nach oben; eine Unterbrechung kostet nur das aktuelle Teil. Siehe *Die
  Schneidreihenfolge* in [Vektorgravur und -schnitt](graver-decouper-vectoriel.md).
- **Gemeinsame Kanten nur einmal schneiden**: Bei Kante an Kante liegenden Exemplaren wird eine gemeinsame
  Kante nur einmal geschnitten.

Die Einstellungen bleiben für das nächste Mal erhalten, außer der Textliste. Die ganze Serie wird mit einem
einzigen **Strg + Z** rückgängig gemacht.

## Eine CSV-Liste importieren

**CSV importieren…** nimmt die Liste aus einer von einer Tabellenkalkulation exportierten Datei (Excel,
LibreOffice, Google Sheets) oder aus einer einfachen Textdatei (`.csv`, `.txt`, `.tsv`). Das Trennzeichen
(Semikolon, Komma, Tabulator oder senkrechter Strich) und die Kodierung werden automatisch erkannt.

Das Fenster **Liste importieren (CSV)** bietet:

- **Die erste Zeile ist eine Kopfzeile („Vorname“…)**: automatisch angekreuzt, wenn die erste Zeile danach
  aussieht;
- **Spalte der Namen**: die zu lesende Spalte, nach Titel oder Nummer; die Spalte namens „Vorname“ (oder
  „Name“…) wird automatisch gewählt;
- **Duplikate entfernen** (standardmäßig angekreuzt).

Darunter eine Vorschau der Liste und die Anzahl der Namen, mit den entfernten Duplikaten und den
überzähligen Namen jenseits der Grenze. **OK** ersetzt die Liste des Fensters durch die aus der Datei.
Leere Zeilen werden ignoriert.

Dieselbe Schaltfläche gibt es in den Generatoren, die Serien herstellen: der
[Weihnachtskugel](outil-boule-de-noel.md), dem [Schlüsselanhänger](outil-porte-cles.md) und dem
[Untersetzer](outil-dessous-de-verre.md).

## Die Exemplare nummerieren

Ohne Liste wird ein Text, der `{n}` enthält, nummeriert: „Nr. {n}“ ergibt „Nr. 1“, „Nr. 2“…; `{n:03}`
schreibt die Nummer dreistellig (001, 002…). Die anderen Felder des variablen Texts bleiben verfügbar:
`{date}`, `{heure}` und `{annee}`.

## Beispiel: eine Serie von Schlüsselanhängern

1. Ein Schlüsselanhänger: Umriss und Ringloch auf **Schneiden**, „Lea“ auf **Gravur**.
2. Wählen Sie die drei Objekte aus, dann **In Serie duplizieren…**.
3. **CSV importieren…**: die Datei der Klasse, Spalte „Vorname“.
4. **Anordnung**: **Automatische Anordnung (Nesting)**, in der Größe Ihrer Platte, dann **OK**.
5. Prüfen Sie unter **Gravieren**, dass alles auf die Platte passt, und starten Sie.

Um dieselbe Serie auf bereits geschnittene Objekte zu gravieren, siehe die
[Platzierungsschablone](gabarit.md).
