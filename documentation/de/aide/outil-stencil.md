# Stencil Studio

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › Stencil Studio…** Ein Foto oder eine Zeichnung wird zu einer Platte zum
Schneiden: eine Schablone, eine Platte für einen Lichteffekt, ein gerastertes Foto oder ein QR-Code. Das
Werkzeug hat seinen Platz im Fenster der Generatoren, bei den anderen.

Es ersetzt die frühere Version, eine im Fenster angezeigte Webseite, die aus der Software entfernt wurde.

## Schritt für Schritt { #pas-à-pas }

1. Öffnen Sie ein Bild (Schaltfläche **Bild wählen…** im Abschnitt **Bild**, oder ziehen Sie es auf die
   Seite). **Bild der Arbeitsfläche** übernimmt das Bild, das bereits im Editor liegt. Der Stil wird nach
   dem Bild gewählt: **Porträt** für ein Foto, **Strichzeichnung** für eine Zeichnung, **Silhouette** für
   ein Logo. Sie können ihn ändern.
2. Rahmen Sie im Reiter **Foto** das Bild ein (Mausrad, Ziehen) und umranden Sie bei Bedarf das Motiv, um
   es freizustellen.
3. Stellen Sie Form und Größe der Platte ein und sehen Sie sich dann den Reiter **Schablone** an: Zu kleine
   Details, die entfernt würden, sind orange; zu dünne Stege sind blau. Die Schaltfläche der Warnung
   behebt das mit einem Klick („Mit Stegen behalten“, „Verbreitern“).
4. Der Reiter **Darstellung** zeigt die Platte aus Holz, von hinten beleuchtet (wählen Sie Material und
   Lichtfarbe oben in der Vorschau). **Zusammengebaut** zeigt die gestapelten Platten eines Reliefbilds in
   Schichten oder den montierten Leuchtkasten; **Box** zeigt seine Teile zum Schneiden.
5. Klicken Sie auf **Importieren**.

## Einstellungen, Ansichten und Statistiken { #réglages-vues-et-statistiques }

- Das Feld **Einstellung suchen…** über den Einstellungen behält nur die, deren Name oder Hilfe das gesuchte
  Wort enthält (ohne Rücksicht auf Akzente), und öffnet ihre Abschnitte; leeren Sie es, um zur vorherigen
  Anzeige zurückzukehren.
- Eine geänderte Einstellung zeigt **↺** rechts neben ihrem Feld: Ein Klick setzt sie auf ihren Startwert
  zurück. Ihr Abschnitt trägt einen **•**.
- Jede Darstellung hat ihren fertigen Stil im Abschnitt **Darstellung** (Punktraster, Linien, Low Poly,
  QR-Code, Reliefbild in Schichten); **Standard** setzt die Einstellungen zurück, die dieser Stil ändert.
- Der Reiter **Darstellung** bietet auch **Material**, **Original** und **Überlagerung** (das Foto unter
  dem Ergebnis), um die Berechnung zu prüfen.
- Unter den Reitern stehen die vollständigen Statistiken der letzten Berechnung: Konturen, Stege, entfernte
  Teile, Schwelle, Anteil des Motivs, Dauer und in seinen Ansichten die Zusammenfassung des Leuchtkastens.

## Reliefbild in Schichten { #relief-en-couches }

Die Darstellung **Reliefbild in Schichten** schneidet mehrere Platten zum Stapeln und Kleben: Die erste,
hinten, ist voll; die folgenden sind immer stärker durchbrochen. Passlöcher helfen beim Ausrichten: Der Rand
verbreitert sich von selbst, um sie aufzunehmen.

Um die Platten nach Farbe zu trennen (Abschnitt **Details**, „Platten trennen nach“: „Dominante Farben“),
können Sie mit der **Farbpipette** die Farben durch Klicken auf das Foto wählen (höchstens acht). Klicken Sie
auf die Farbe einer Platte, um sie zu ändern; die Pfeile ändern die Reihenfolge der Platten. **Esc** beendet
die Pipette.

Der Tab **Darstellung** zeigt dann jede Platte in ihrer eigenen Farbe statt in Holz. Die Reihenfolge geht von
hinten nach vorne; „Helle Bereiche liegen am tiefsten“ oder ein neues Bild stellt die automatische Reihenfolge wieder her.

Beim Import landet jede Platte auf ihrer eigenen Ebene (LAYER_1, LAYER_2…), jede in ihrer Farbe: Sie können
sie nacheinander schneiden.

## Manuelle Stege und Hilfspunkte { #ponts-manuels-et-guides }

Im Reiter **Schablone** hält **Manueller Steg** einen Teil fest, den die Berechnung abtrennt: Ziehen Sie einen
kleinen Strich quer über den Schnitt. Ziehen Sie einen Steg, um ihn zu verschieben, klicken Sie darauf, um
ihn zu entfernen. **Manuelle Stege löschen** entfernt sie alle.

Bei **Low Poly** setzen die **Low-Poly-Hilfspunkte** Markierungen für die Facetten: Ein Klick setzt einen
Eckpunkt (Auge, Nase, Ohrspitze), Ziehen setzt eine Kante; ein Klick auf einen Hilfspunkt entfernt ihn.

**Strg+Z** macht auch Stege und Hilfspunkte rückgängig.

## Aufhängeöse und Text auf dem Ring { #accroche-et-texte-dans-lanneau }

Der Abschnitt **Aufhängeöse** fügt ein Loch oder eine Lasche hinzu, um die Platte aufzuhängen. **Text auf dem
Ring** schreibt einen Text oben und unten in den Rand (runde, ovale und rechteckige Formen); der Rand
verbreitert sich, um ihn aufzunehmen.

## Leuchtkasten { #caisson-lumineux }

Der eingeklappte Abschnitt **Leuchtkasten** bereitet den Kasten vor, der die Platte von hinten beleuchtet:
Front, Diffusor, Rahmen und Rückwand, oder Wände mit Zinken, die der Form folgen.

- **Teile des Leuchtkastens zum Import hinzufügen**: Die Teile werden rechts neben die Platte gelegt, auf die
  Schnittebene.
- **Biegetest zum Import hinzufügen**: Streifen zum Schneiden aus Ihrem echten Material, um die Wände zu
  wählen, die sich am besten biegen.
- **Diffusorschablone speichern (PDF)…**: der Diffusor in Originalgröße, zum Drucken bei 100 % (ohne
  Skalierung), um seine Kontur auf die Streufolie zu übertragen.
- **Exportieren**: die Teile des Leuchtkastens oder der Flexibilitätstest allein, als SVG oder DXF, in
  eine Datei gespeichert, ohne Umweg über den Editor.

## Meine Einstellungen { #mes-réglages }

Im Abschnitt **Darstellung** bewahrt **Meine Einstellungen** Ihre Einstellungen unter einem Namen auf
(Schaltfläche **⋯**, **Speichern unter…**), um sie später wieder aufzurufen; **⋯**, **Löschen** entfernt die
gewählten Einstellungen. Ausschnitt und Motiv, die zu jedem Bild gehören, werden nicht gespeichert.

**⋯**, **Meine Einstellungen exportieren…** schreibt sie alle in eine Datei, zum Aufbewahren oder Teilen;
**Meine Einstellungen importieren…** fügt die einer solchen Datei hinzu (auch aus der vorherigen Version von
Stencil Studio exportiert). **Einstellungen speichern** und **Einstellungen laden** bewahren die
Einstellungen einer Platte mit ihrem Rahmen und ihrem Motiv in einer Datei auf; beide Versionen von Stencil
Studio lesen sie wieder ein.

## Im Editor { #dans-léditeur }

Die Konturen werden auf ihre Ebenen verteilt: Schneiden, Markierung des Rahmens, Gravur. Eine Platte eines
Mehrschichtstücks erhält ihre eigene Ebene, die bei Bedarf angelegt wird. **Strg+Z** macht das Hinzufügen
in einem Schritt rückgängig.

Bild, Einstellungen und Fenstergröße bleiben für das nächste Öffnen erhalten. **Zurücksetzen** setzt die
Einstellungen auf ihre Ausgangswerte zurück; das Bild bleibt. Auf der Seite macht **Strg+Z** die letzte
Einstellung rückgängig.
