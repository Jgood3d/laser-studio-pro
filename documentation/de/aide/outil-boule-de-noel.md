# Weihnachtskugel

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › Weihnachtskugel…** Eine durchbrochene Kugel zum Aufhängen am Baum, mit einem Namen und einem
Motiv: Schneeflocken, Sterne, Tannen, Weihnachtsmann, Schneemann, Geschenke, Stechpalme, Glocke, Kerze,
Girlande… Eine Liste von Namen ergibt eine Kugel pro Name. Die Vorschau hat einen Reiter **Zuschnitt**, der
die tatsächlich geschnittenen Umrisse zeigt (das Mausrad zoomt), und einen Reiter **3D**.

Die Einstellungen sind in Abschnitte sortiert, die dieser Seite. Eine Einstellung ohne Wirkung ist
verborgen: Die Kontur erscheint nur bei einem gravierten Namen, Anzahl und Größe der Motive nur, wenn ein
Motiv gewählt ist, das Loch nur, wenn die Kugel einen Aufhänger hat.

## Von einer Vorlage ausgehen { #partir-dun-modèle }

Das Band oben zeigt die Vorlagen, gezeichnet mit Ihrem Namen und Ihrer Schrift. Ein Klick auf eine Vorlage
übernimmt ihre Einstellungen (Motiv, Anordnung, Band, Füllung…); Name, Schrift, Maße und Ebenen bleiben
Ihre, und alles lässt sich danach weiter ändern. Die Vorlage, deren Einstellungen genau der Seite
entsprechen, bleibt ausgewählt.

## Name { #prénom }

- **Namen**: ein Name pro Zeile, eine Kugel pro Name (höchstens 100). **CSV importieren…** füllt die Liste
  aus einer Tabelle.
- **Schrift**, **Fett**, **Kursiv**: alle Schriften des Systems. Die mit dem Programm gelieferten Schriften
  (Rubik, Dancing Script) stehen unter der Lizenz SIL OFL: Sie dürfen Ihre Kugeln gravieren und verkaufen;
  eine Systemschrift behält ihre eigene Lizenz. Ein Zeichen, das die Schrift nicht zeichnen kann (zum
  Beispiel ein Emoji), wird unter dem Namen gekennzeichnet: Es würde im Schnitt fehlen.
- **Der Name ist**:
    - **Ausgeschnitten**: Die Buchstaben werden aus dem Holz ausgeschnitten und mit dem Ring verschweißt,
      die Kugel ist durchbrochen;
    - **Auf ein Band graviert**: Der Name wird auf ein volles Band quer über die Kugel graviert, mit einer
      gravierten Kontur darum, wenn Sie sie anhaken.
- **Buchstaben gehalten von** (ausgeschnittener Name): **Einem Steg** unter den Buchstaben, **Zwei Stegen**
  (unten und oben) oder **Nur dem Ring**, für eine breite Schreibschrift, die den Ring auf beiden Seiten
  berührt.
- **Punkte und Akzente verbinden** (standardmäßig angehakt): Der Punkt eines i oder j, ein Akzent, ein
  Umlaut, ein Bindestrich oder ein Buchstabe, der nichts berührt, wären getrennte Teile, die beim Schneiden
  herausfielen. Sie werden mit **Stegen** von 1,5 mm mit dem Rest verbunden, in der Vorschau **grün**
  gezeichnet. Bei abgehaktem Kästchen wird gelb-orange gezeichnet, was herausfallen wird, und eine Warnung
  bietet die drei Auswege an: verbinden, zwei Stege oder gravieren.
- **Buchstabenhöhe**: die Höhe der **Großbuchstaben** (des Buchstabens „H“), wie in den anderen
  Textwerkzeugen; im Automatikmodus füllt der Name den freien Raum. **Vertikale Position**: die Höhe des
  Namens bezogen auf die Mitte der Kugel.

Ein langer Name wird klein: Unter **4 mm** Höhe sind ausgeschnittene Buchstaben zu dünn, um zu halten; unter
**3 mm** sind gravierte Buchstaben schwer lesbar. Eine Warnung sagt es, ohne den Import zu blockieren:
Vergrößern Sie die Kugel, kürzen Sie den Namen oder gravieren Sie ihn. Ein Name mit mehr als 40 Zeichen wird
abgelehnt.

## Kugel { #boule }

- **Durchmesser**: von 30 bis 400 mm. **Ring**: die Breite des Holzrings, bis zu einem Viertel des
  Durchmessers (das Feld hält dort an).
- **Aufhänger**: ein Ring, ein Stopfen, eine Kappe oder keiner. Die Wand um das Loch für die Schnur beträgt
  mindestens 1,8 mm, bei einer großen, schwereren Kugel 3 % des Durchmessers.
- **Silhouette**: die Kugel allein oder mit Rentiergeweih.

## Motiv { #motif }

Das Motiv, seine Anordnung (am Ring hängend, oben und unten, oben oder unten), sein Stil, die Anzahl der
Motive und ihre Größe. **Abstand zum Ring** rückt sie näher zur Mitte; **Aufhänger** stellt die Breite des
Fadens ein, der ein hängendes Motiv mit dem Ring verbindet (standardmäßig automatisch). Die Sterne und die
Schneeflocke „Stern“ werden an ihrem Körper gehalten, nicht an einer Spitze, und keine Verbindung ist
schmaler als 1,2 mm.

## Musterfüllung { #remplissage }

Streifen, Gitter, Strickmuster, Wellen oder Blätter über und unter dem Namen, mit der Schrittweite des
Musters.

## Ebenen und Blatt { #calques-et-feuille }

Die Schnittebene, die Gravurebene (gravierter Name) und die Größe der Materialplatte.

## Serie von Namen { #série-de-prénoms }

Bei mehreren Namen zeigt eine Liste den **Zustand** jedes Namens: ✓, die Anzahl der hinzugefügten Stege oder
was nicht stimmt (Teil, das herausfallen würde, zu kleine Buchstaben, fehlendes Zeichen, zu langer Name).
Klicken Sie auf einen Namen, um seine Kugel in der Vorschau zu sehen. Unten im Fenster stehen die Anzahl der
Kugeln und der Platten; die Kugeln werden beim Tippen berechnet, und der Import legt sie nur noch ab.

Die Kugeln werden in einem Raster auf Platten der gewählten Größe angeordnet, nebeneinander gelegt. Braucht
die Serie mehr als eine, sind die Kugeln nach dem Import ausgewählt, und die Meldung bietet
**Auto-Anordnung** an, um sie möglichst dicht zu verteilen.

## Auf der Arbeitsfläche { #sur-le-canevas }

Jede Kugel ist **eine Gruppe**: Ihr Umriss, ihr Inneres und ihre Gravur bewegen sich mit einem Klick
(Doppelklick, um die Gruppe zu öffnen). Die Umrisse kommen auf die Schnittebene, der gravierte Name und seine
Kontur auf die Gravurebene.

**Zurücksetzen** unten im Fenster stellt die Standardwerte für Maße, Aufhänger, Motive, ausgeschnittenen
Namen, Stege und Füllung wieder her; Namen, Schrift, Ebenen und Platte bleiben erhalten. Eine unmögliche
Einstellung (Ring zu breit für den Durchmesser…) wird an derselben Stelle rot gemeldet, und **Importieren**
bleibt ausgegraut, bis es behoben ist.
