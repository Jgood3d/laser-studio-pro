# Rundgang durch die Oberfläche

Laser Studio Pro passt in ein einziges Fenster. Die ganze Arbeit folgt drei Schritten, von links nach
rechts: die Zeichnung **vorbereiten**, die Ebenen und das Material **konfigurieren**, **gravieren**. Diese
Seite zeigt, was Sie auf dem Bildschirm sehen.

![Das Fenster von Laser Studio Pro mit deutscher Oberfläche](images/screenshots/31-interface-en-allemand.png)

## Die Kopfzeile

Das Band oben bleibt in jedem Schritt gleich.

- **Die Menüs** **Datei**, **Job**, **Werkzeuge** und **Hilfe** (**Alt+D**, **Alt+J**, **Alt+W**,
  **Alt+H**). Auf einem kleinen Bildschirm wandern sie hinter die Schaltfläche **☰**.
- **Das Abzeichen LSP und der Projektname**. Darunter sein Zustand („Noch nicht gespeichert“) und die Größe
  der Arbeitsfläche der gewählten Maschine. Um das Projekt umzubenennen, ändern Sie einfach hier seinen
  Namen.
- **Die Schritte** **Vorbereiten**, **Konfigurieren** und **Gravieren**. Die über das Menü **Werkzeuge**
  geöffneten Werkzeuge (Reliefgravur, Bildvektorisierung, Farbtrennung / Glas) fügen rechts ihre
  Schaltfläche hinzu; ab zwei werden sie unter einer einzigen Schaltfläche **Werkzeuge (N)**
  zusammengefasst.
- **Eine kleine Werkzeugleiste**: **Projekt öffnen** und **Gravurzeit schätzen**, ohne alles zu berechnen.
  Ein Rechtsklick darauf passt sie an.
- **Rechts**: **Vollbild** (F11) und die Tasse, die die Unterstützungsseite des Projekts öffnet.

Sobald ein Lasergravierer verbunden ist, zeigt die Kopfzeile außerdem ein **Statusabzeichen** (Verbunden,
Graviert, Alarm…) und die rote Schaltfläche **Not-Halt** (**F9**), immer sichtbar. Während einer Gravur
erscheint daneben eine Schaltfläche **Pause**; jede gestartete Gravur hat ihren eigenen Reiter neben den
Schritten.

## Vorbereiten: die Zeichnung

Das ist der Editor, oben zu sehen.

- **Über der Arbeitsfläche**: **Generatoren** (die [Werkzeuge](aide/outils.md), die Boxen, Puzzles,
  Schlüsselanhänger… herstellen), Rückgängig und Wiederholen, **Anordnen** (in Serie duplizieren,
  Auto-Anordnung…). Wenn ein Objekt ausgewählt ist, zeigt die Leiste seine eigenen Schaltflächen. Rechts
  liegen der **Zoom**, der Schalter **Laseransicht** (der echte Weg des Lasers auf der Zeichnung), die
  Liste **Material** und das Menü **Ansicht** (Kamera-Hintergrund, Fangen).
- **Links** die Zeichenwerkzeuge: Auswahl, Knoten, Linie, Text, Pfad, Formen, Messen, Schere… Fahren Sie
  mit der Maus über eine Schaltfläche: Ihr Tooltip nennt Namen und Tastenkürzel.
- **In der Mitte** die **Arbeitsfläche**: die Arbeitsfläche Ihrer Maschine, maßstabsgetreu, mit Linealen
  in Millimetern. Legen Sie ein Foto, ein SVG oder ein DXF darauf ab, oder gehen Sie von einer Vorlage aus.
- **Rechts** die Liste der **Objekte** (Sichtbarkeit, Sperre, Ebene jedes Objekts) und, wenn ein Objekt
  ausgewählt ist, seine Eigenschaften: Größe, Position, Bildeinstellungen… **Strg+B** klappt diese Spalte
  ein.
- **Unten** die Statusleiste: die Hilfe des aktiven Werkzeugs, die **geschätzte Zeit** und der Zustand
  des Lasergravierers.

Siehe [Mit einem Vektorbild gravieren oder schneiden](aide/graver-decouper-vectoriel.md) und
[Ein Bild gravieren](aide/graver-une-image.md).

## Konfigurieren: Ebenen und Material

![Der Schritt Konfigurieren](images/screenshots/05-onglet-configurer.png)

Oben das **Materialprofil**, die Liste der **Ebenen** (Gravur, Schneiden, Markierung…) mit Modus,
Leistung, Geschwindigkeit und Durchgängen, und rechts die übrigen Einstellungen der ausgewählten Ebene.
Siehe [Der Schritt Konfigurieren](reference/configurer.md).

## Gravieren: die Vorschau und der Lasergravierer

![Der Schritt Gravieren](images/screenshots/06-onglet-graver.png)

In der Mitte die **Vorschau** des Laserwegs. Rechts der Block **Start** (eine einzige Schaltfläche, die
sagt, was als Nächstes kommt: Verbinden, Referenzfahrt, Umriss fahren, Starten), die Anzeige, die
Position des Auftrags auf der Arbeitsfläche und die geschätzte Zeit. Unten der **Bereich Lasergravierer**:
Verbindung, manuelle Bewegungen, Job-Aktionen, Konsole, Warteschlange. Siehe
[Der Schritt Gravieren](reference/graver.md).

## Wichtige Fenster

- **Erste Schritte** (beim ersten Start und unter **Hilfe › Erste Schritte…**): Maschine wählen,
  verbinden, Referenzfahrt, Umriss abfahren ausprobieren.

    ![Das Fenster Erste Schritte](images/screenshots/23-boite-premiers-pas.png)

- **Datei › Einstellungen…**: Maschine, GRBL, Makros, Kamera, Compagnon, Sprache und Design, Energie,
  Werkzeugleiste. Siehe [Einstellungen](reference/parametres.md).
- **Hilfe › Über und Unterstützung…**: E-Mail an den Support, WhatsApp-Community, Unterstützungsseite.
  Siehe [Hilfe erhalten](obtenir-de-l-aide.md).
- **Hilfe › Diagnoseprotokoll…**: was Sie einer Hilfeanfrage beilegen.

## Einen Befehl finden

Sie wissen nicht mehr, wo ein Befehl ist? Drücken Sie **F3** (oder **Strg+Umschalt+P**) und tippen Sie ein
paar Buchstaben seines Namens, ohne auf Akzente zu achten: Die Liste sagt, wo er ist, und nennt sein
Tastenkürzel. Die wichtigsten Kürzel stehen unter [Tastenkürzel](guide/raccourcis.md).

## Auf einem kleinen Bildschirm

Auf einem Bildschirm mit weniger als 900 Pixeln Höhe (zum Beispiel ein 15-Zoll-Laptop mit 125 oder 150 %
Skalierung) rückt die Oberfläche von selbst zusammen: Menüs hinter **☰**, kompaktere Felder, nur Symbole in
der Bearbeitungsleiste, Bereich Lasergravierer eingeklappt, solange er nicht gebraucht wird. **Strg+B**
(rechte Spalte) und **Strg+J** (unterer Bereich) geben der Zeichnung noch mehr Platz.
