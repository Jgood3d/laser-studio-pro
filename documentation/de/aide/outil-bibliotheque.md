# Vorlagenbibliothek

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › Bibliothek…** (oder die Schaltfläche der leeren Arbeitsfläche): die erste Seite des Fensters
der Generatoren. Gravierfertige Vorlagen, nach Kategorien sortiert: Medaillen, Schlüsselanhänger, Totems,
Weihnachtskugeln, Schreibtisch…

## Eine Vorlage finden

- **Suche**: Tippen Sie ein oder mehrere Wörter („Kugel Name“); jedes Wort wird im Titel, in der
  Beschreibung, in den Stichwörtern und in der Kategorie gesucht, ohne Rücksicht auf Akzente.
- **Kategorien**: Jede zeigt die Anzahl der gefundenen Vorlagen; eine Kategorie ohne Ergebnis ist
  ausgegraut. Wenn nichts passt, bringt **Suche löschen** alle Vorlagen zurück.
- **Sortierung**: neueste zuerst oder nach Name.
- Unter jeder Miniatur kennzeichnet „Anpassbar“ eine Vorlage, deren Maße sich einstellen lassen, „Foto“ eine
  Vorlage mit Foto. Bei einer Konstruktion (Lampe, Bank, Leuchtkasten…) ist die Miniatur das Foto des
  zusammengebauten Stücks.

## Die Seite der Vorlage

Ein Doppelklick, **Enter** oder **Details…** öffnet die Seite der Vorlage im selben Fenster; **‹ Alle
Vorlagen** (oder Alt+Links) kehrt zum Raster zurück. Links die Einstellungen, in einklappbare Abschnitte
sortiert:

- **Vorlage**: die Optionen (Form, Motiv…);
- **Material**: die Stärke des Holzes (von 2,5 bis 6 mm für alle Konstruktionen) und das **Spiel der
  Schlitze** (standardmäßig 0,1 mm), das in jedem Schlitz zur Stärke addiert wird. Messen Sie Ihr Brett; ist
  die Konstruktion zu stramm, erhöhen Sie das Spiel. Es wird von einer Vorlage zur nächsten gespeichert;
- **Maße**, **Verzierung**, **Namen** bei anpassbaren Vorlagen;
- **Texte**: Inhalt, Schriftart und Größe jedes Textes;
- **Bilder**: Wenn die Vorlage einen Bereich für ein Bild vorsieht (zum Beispiel die Uhr), klicken Sie auf
  **Bild wählen…** und richten Sie es dann aus: ziehen, mit dem Mausrad oder dem Schieberegler zoomen,
  Doppelklick zum erneuten Zentrieren. Nur der im Bereich sichtbare Teil wird graviert, innerhalb seiner
  Form.

Rechts folgt die Vorschau Ihrer Wahl; sie wird berechnet, ohne das Fenster zu blockieren. Darunter: die
Größe dessen, was importiert wird, und die Anzahl der Teile. Die Reiter zeigen außerdem das **Foto** des
fertigen Stücks, die **SVG-Datei** und die **Lizenz**: Autoren, Lizenz (was sie Ihnen erlaubt), Herkunft,
Danksagungen und Montageanleitung. Ist die Vorlage größer als die Arbeitsfläche Ihres Lasergravierers, sagt es
eine Warnung (oder sagt, dass sie gedreht passt): Der Import bleibt möglich.

Ragt das Modell über den Arbeitsbereich hinaus, bietet der Import an, **seine Teile auf mehrere Platten zu
verteilen** (oder sie auf einer einzigen anzuordnen, wenn das genügt). Jedes Teil bleibt ganz, mit seinen Löchern
und Gravuren. Über der Zeichenfläche wechselt die Leiste **Platte** zwischen ihnen, fügt eine hinzu (**+**) oder
entfernt eine (**−**). Graviert wird nur die angezeigte Platte; **Alle in die Warteschlange** berechnet alle und
fügt sie der Warteschlange hinzu, die zwischen zwei Platten wartet, bis Sie das Material gewechselt haben. Für eine
Zeichnung im Editor: **Auf mehrere Platten verteilen…** im Menü mit der Verschachtelung.

**Importieren** legt die Vorlage mit den Einstellungen der Vorlagenseite in den Editor; aus dem Raster wird
sie mit ihren Standardeinstellungen importiert. **Zurücksetzen** stellt die Standardeinstellungen der
Vorlage wieder her (auf der Vorlagenseite) oder löscht die Suche (im Raster). Das Fenster merkt sich die
Kategorie, die Suche, die Sortierung und die zuletzt geöffnete Vorlage.

## Neue Vorlagen erhalten { #mettre-a-jour }

**Aktualisieren…** unter dem Raster lädt die neueste Bibliothek herunter, ohne die Version von Laser Studio
Pro zu ändern. Das Fenster zeigt die verwendete Bibliothek (Original oder heruntergeladen, mit Kanal und
Datum). Wählen Sie einen Kanal, dann **Herunterladen**:

- **Stabil**: die fertigen Vorlagen;
- **Entwicklung**: Vorlagen **in Vorbereitung**. Sie können sich noch ändern: Testen Sie sie zuerst an einem
  Reststück.

Das Herunterladen (einige Megabyte) lässt sich jederzeit abbrechen. Die Vorlagen erscheinen sofort im Raster.
Die empfangene Datei wird vor der Verwendung geprüft: Bei einer Unterbrechung oder einem Fehler bleibt Ihre
Bibliothek, wie sie war.

- Die heruntergeladene Bibliothek **ersetzt** die mit dem Programm gelieferte: Eine entfernte oder umbenannte
  Vorlage verschwindet also aus dem Raster. **Zur Originalbibliothek zurückkehren** löscht sie und verwendet
  wieder die des Programms.
- Ihre Projekte ändern sich nicht: Eine bereits importierte Vorlage bleibt, wie sie ist. Ihre eigenen Vorlagen
  in einem Ordner `resources/library/` neben dem Programm bleiben erhalten; trägt eine denselben Namen wie eine
  heruntergeladene Vorlage, wird Ihre angezeigt.
- Wenn Sie eine Version von Laser Studio Pro installieren, die neuer ist als die heruntergeladene Bibliothek,
  verwendet das Programm wieder seine eigene.
- **Erfordert eine neuere Version von Laser Studio Pro**: Diese Vorlage nutzt eine Funktion, die Ihre Version
  nicht hat. Sie können sie ansehen, aber nicht importieren.

Laser Studio Pro verbindet sich nur mit dem Internet, wenn Sie auf **Herunterladen** klicken.

Um eigene Vorlagen hinzuzufügen, siehe
[Vorlagen der Bibliothek](https://jgood3d.github.io/laser-studio-pro/contribuer/modeles-bibliotheque/) (auf
Französisch).

Das Fenster der Generatoren, seine Schaltflächen und seine Tastenkürzel sind unter
[Die Werkzeuge](outils.md) beschrieben.
