# Platzierungsschablone

[‹ Zurück zu den Werkzeugen](outils.md)

Um bereits hergestellte Objekte zu gravieren (Schlüsselanhänger, Stifte, Flaschenöffner, fertig gekaufte
Rohlinge), müssen sie immer an dieselbe Stelle gelegt werden. Die **Platzierungsschablone** ist eine Platte
mit einer Tasche pro Objekt, in seiner Form und Größe, mit etwas Spiel: Sie schneiden sie einmal, befestigen
sie auf der Arbeitsfläche, und jedes in seine Tasche gelegte Objekt liegt genau unter seiner Gravur.

## Das Werkzeug öffnen

Wählen Sie das aufzunehmende Objekt aus (seinen Umriss oder die darauf zu gravierende Zeichnung), dann Menü
**Anordnen** der Bearbeitungsleiste › **Platzierungsschablone…** (auch unter **Mehr › Duplizieren** oder über
die Suche **F3**). Die Maße des Objekts werden aus der Auswahl übernommen; ohne Auswahl tippen Sie Breite und
Höhe des Objekts ein.

## Die Einstellungen

- **Breite des Objekts** und **Höhe des Objekts**: bei Bedarf korrigieren, zum Beispiel nach einer Messung
  mit dem Messschieber.
- **Spiel um das Objekt**: der Platz auf jeder Seite, damit sich das Objekt leicht einlegen und entnehmen
  lässt (meist 0,2 bis 0,5 mm, je nach Laser und Material).
- **Form der Taschen**: **Rechteck** (mit **Eckenradius der Taschen**) oder **Ellipse / Kreis**.
- **Taschen in der Breite** und **Taschen in der Höhe**: die Anzahl der Taschen (höchstens 400).
- **Horizontaler Abstand zwischen Objekten** und **Vertikaler Abstand zwischen Objekten**: der Abstand
  Kante zu Kante zwischen zwei benachbarten Objekten, derselbe Begriff wie bei *In Serie duplizieren*. Er
  muss größer sein als das Doppelte des Spiels, sonst überlappen sich die Taschen.
- **Folgende Reihen**: **Nach oben** (erste Tasche unten links) oder **Nach unten**.
- **Plattenrand** und **Eckenradius der Platte**.
- **Vollständige Bodenplatte hinzufügen (gleiche Kontur)**: eine zweite Platte ohne Taschen, die darunter
  geklebt wird, um den Boden zu schließen.
- **Position der Platte**: **Neben der Auswahl**, **Um die Auswahl (die 1. Tasche umschließt das Objekt)**
  oder **Position X / Y**.
- **Schnittebene**: die Ebene der Umrisse von Platte und Taschen.

Unter den Einstellungen nennt das Fenster die Größe einer Tasche und der Platte, den Taschenabstand und die
Dicke des Stegs zwischen zwei Taschen. Es warnt, wenn der Steg zerbrechlich ist (weniger als 2 mm: Abstand
vergrößern oder Spiel verringern) und wenn die Platte den Arbeitsbereich überschreitet. Die Schablone wird
mit einem einzigen **Strg + Z** rückgängig gemacht.

## Eine Serie in der Schablone gravieren

Die Taschen sind wie die Exemplare von [In Serie duplizieren](serie-et-csv.md) angeordnet: Mit denselben
Spalten, denselben Abständen und derselben Reihenrichtung landet jedes Exemplar in seiner Tasche.

1. Zeichnen Sie die Gravur eines Objekts, an ihrer Stelle auf dem Objekt.
2. **Platzierungsschablone…**, Position **Um die Auswahl**, dann schneiden Sie die Platte (und die
   Bodenplatte) aus einem Reststück. Bewegen Sie die Platte nicht mehr oder markieren Sie ihren Platz auf
   der Arbeitsfläche.
3. Löschen Sie die Umrisse der Schablone von der Arbeitsfläche (oder deaktivieren Sie ihre Ebene), wählen
   Sie die Gravur aus, dann **In Serie duplizieren…** mit denselben Spalten, Abständen und derselben
   Reihenrichtung.
4. Legen Sie die Objekte in ihre Taschen und starten Sie die Gravur.

> **Tipp**: Um die Platzierung vor dem Gravieren echter Objekte zu prüfen, legen Sie die Gravur auf die
> Ebene **Markierung**, mit geringer Leistung, und lassen Sie sie auf einem Stück Papier auf der Schablone
> laufen.
