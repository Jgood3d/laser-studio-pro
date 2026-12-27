# Box

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › Box-Generator…** Eine Box mit Fingerzinken, deren Seiten wie Finger ineinandergreifen. Die
Einstellungen sind in Abschnitte sortiert, von oben nach unten in der Reihenfolge, in der Sie entscheiden:
die Box, das Material, der Deckel, die Fächer, Gravur und Dekor, die Füße, die Ebenen. Klicken Sie auf den
Titel eines Abschnitts, um ihn einzuklappen: Seine Zusammenfassung erscheint neben dem Titel (zum Beispiel
die Anzahl der Trennwände). Die Seite merkt sich die eingeklappten Abschnitte.

## Von einer Vorlage ausgehen { #partir-dun-modèle }

**Ausgehen von** bietet fertige Boxen an (Einfache Box, Schmuckkästchen, Teebox) und Ihre eigenen
Voreinstellungen. Die gewählte Vorlage gilt sofort; die Laserlinie (Schnittfuge), das Spiel, die Breite der
Zinken und der Abstand zwischen den Teilen, für Ihr Material eingestellt, ändern sich nicht. Die Schaltfläche
**⋯** speichert die angezeigten Einstellungen unter einem Namen (das Werkzeug fragt, bevor es eine
gleichnamige Voreinstellung ersetzt) oder löscht Ihre. **Zurücksetzen** unten im Fenster kehrt zur einfachen
Box zurück; Dekore, Ebenen und das Material der 3D-Vorschau bleiben erhalten.

## Außen- oder Innenmaße { #cotes-extérieures-ou-intérieures }

- **Außen**: die Größe der geschlossenen Box, von außen gesehen.
- **Innen (nutzbar)**: der Raum, den Sie wirklich füllen können. Die Höhe reicht vom Boden bis knapp unter
  den Deckel: unter die Platte und ihren Rand bei einem aufgelegten Deckel, unter die Schiebeplatte oder bis
  zur Kante bei einer offenen Box. Praktisch, um Karten oder Gewürzgläser aufzubewahren.

Eine Box misst höchstens 1.000 mm pro Seite.

## Die sechs Deckel { #les-six-couvercles }

![Die sechs Deckel](images/boite-couvercles.jpg)

- **Offen**: kein Deckel (Tablett, Ablage).
- **Fingerzinken**: Der Deckel wird wie die anderen Seiten zusammengesteckt, verleimt oder befestigt.
- **Aufgelegt**: eine Platte in der Größe der Box und ein darunter zu klebender Rand, der sie zentriert.
- **Schiebedeckel**: Die Platte gleitet von vorn in eine Nut der Wände; die Vorderseite ist niedriger.
- **Filmscharnier**: Die Rückwand geht in einen geschlitzten Bereich über, der sich biegt, dann in den
  Deckel, in einem einzigen Teil.
- **Achsscharnier**: Gebohrte Platten stapeln sich um eine Stange (nicht mitgeliefert); jede zweite wird in
  die Rückwand geklebt, die anderen in den Deckel.

Nur die Einstellungen des gewählten Deckels werden angezeigt: Länge des geschlitzten Bereichs, Anzahl und
Form der Scharniere, Durchmesser der Stange, Verschlussmagnete, Griffmulde. Was Sie separat kaufen müssen
(Stange, Magnete), steht unter der Vorschau in der Zeile **Zusätzlich nötig**.

## Das Material und die Schnittfuge { #la-matière-et-le-kerf }

Die **Schnittfuge** (Kerf) ist die vom Laser verbrannte Materialbreite, oft 0,1 bis 0,2 mm: Das Werkzeug
verbreitert jedes Teil um die Hälfte dieses Werts, damit die Zinken ohne Spiel passen. Um sie zu messen,
schneiden Sie einen kleinen Testkamm (ein 50-mm-Streifen mit ein paar Zinken und der Streifen, der seine
Schlitze aufnimmt) mit einer Schnittfuge von 0: Ist die Verbindung locker, erhöhen Sie die Schnittfuge um
0,02 mm und beginnen von vorn, bis sie von Hand fest sitzt.

Unter **Feineinstellungen**: die Breite der Zinken (automatisch: das Dreifache der Stärke), das
**Passungsspiel** der Teile, die gleiten müssen (aufgelegter Deckel, Schiebeplatte, Trennwände) und der
Abstand zwischen den Teilen auf der Platte.

## Fächer { #compartiments }

Trennwände teilen das Innere in Breite und Tiefe. Die Fächer sind gleich groß oder folgen Proportionen:
„1:2:1“ ergibt ein mittleres Fach, das doppelt so breit ist wie die beiden anderen.

## Gravur und Dekor { #gravure-et-décor }

- **+ Text** fügt einen Text auf der gewählten Seite hinzu: Tippen Sie ihn direkt in die Liste. **+ SVG-Bild…**
  fügt eine Zeichnung hinzu.
- Die Seite wird in der Liste **Seite** gewählt oder mit einem Klick auf die Seite im Zuschnittplan.
- Unter der Liste stellt der Editor das gewählte Dekor ein: Schrift, Höhe, fett, kursiv, Versatz. Sie können
  das Dekor auch mit der Maus in der Vorschau ziehen.
- Ein Dekor auf einer Seite, die die Box nicht hat (der Deckel einer offenen Box), wird unter der Vorschau
  gekennzeichnet und nicht graviert.
- Das Werkzeug kann auch ein Motiv auf den Deckel gravieren (Schmetterling, Blatt, Stern, Mandala) und die
  Nummer jedes Teils, für den Zusammenbau.

Die Dekore werden mit den übrigen Einstellungen von einem Öffnen zum nächsten gespeichert.

## Die Vorschau { #laperçu }

Der **Zuschnittplan** zeigt die Teile so, wie sie platziert werden. Er zoomt mit dem Mausrad oder mit den
Schaltflächen, verschiebt sich durch Ziehen und kehrt mit einem Doppelklick zur Gesamtansicht zurück. Die
Zeile unter der Vorschau nennt die Maße, die Anzahl der Teile, die Größe der Platte und ob sie auf die
Arbeitsfläche passt. Der Reiter **Zusammengebaute Box (3D)** zeigt die zusammengebaute Box: Ziehen dreht sie,
öffnen Sie den Deckel, ziehen Sie die Teile auseinander, um den Zusammenbau zu sehen, wählen Sie das Material
oder speichern Sie das Bild als PNG.

Die Box wird im Hintergrund berechnet: Das Fenster friert nicht ein, auch nicht bei einer großen Box oder
vielen Trennwänden.

## Fehler { #erreurs }

Eine unmögliche Box (Höhe zu gering für die Stärke…) wird unten im Fenster rot gemeldet, und unter dem
betroffenen Feld, das rot umrandet ist. Wenn die Korrektur sicher ist, erledigt sie eine Schaltfläche mit
einem Klick („18,0 mm einstellen“). **Importieren** bleibt ausgegraut, bis es behoben ist.

## Importieren { #importer }

**Importieren** legt ein Teil pro Objekt auf die Schnittebene: Löcher und Schlitze bleiben bei ihrem Teil,
das sich mit einem einzigen Klick verschiebt. Gravuren kommen auf die Gravurebene. Ist die Platte größer als
die Arbeitsfläche, bleibt der Import möglich: Die Teile bleiben ausgewählt, und **Auto-Anordnung** verteilt
sie auf der Arbeitsfläche.
