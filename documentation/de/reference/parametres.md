# Die Einstellungen

**Datei › Einstellungen…** öffnet ein Fenster, das die Einstellungen des Programms zusammenfasst: links die
Liste der Kategorien, rechts die gewählte Seite. Das Fenster hindert Sie nicht am Arbeiten: Sie können es
neben sich geöffnet lassen. Es öffnet sich auch mit **F3**: Tippen Sie den Namen einer Seite („Makros“,
„Kamera“…).

## Lasergravierer-Einstellungen

![Die Seite Lasergravierer-Einstellungen: Maschinenprofile, Maße, Laser, Grenzen](../images/screenshots/10-page-parametres-du-graveur.png)

- **Maschinenprofile**: ein Profil pro Lasergravierer, mit **+ Neue Maschine**, **Aus dem Katalog…** (die
  [bekannten Lasergravierer](../materiel/graveurs-compatibles.md)), **Aktualisieren** und **Löschen**. Ein Profil
  zu wählen lädt seine Maße.
- **Abmessungen des Lasergravierers**: **Bettbreite (X)** und **Betttiefe (Y)**, die echte Arbeitsfläche. Sie
  zeichnen die Arbeitsfläche in **Vorbereiten** und **Gravieren**.
- **Lasereigenschaften**: **Spotgröße (Fokus)**, dient zum Vorschlagen des Linienabstands (siehe
  [Fokus und Spotgröße](../comprendre/focale.md)).
- **Maschinengrenzen (zur Information)**: **Maximale Geschwindigkeit** und **Beschleunigung**. Sie dienen
  dazu, Sie zu warnen, wenn eine Ebene zu schnell ist, und die Dauer zu schätzen; sie ändern die
  GRBL-Einstellungen nicht.

## GRBL-Konfiguration

![Die Seite GRBL-Konfiguration](../images/screenshots/11-page-configuration-grbl.png)

- **Laserbefehl**: **M4 dynamisch** (empfohlen für eine Diode) oder **M3 konstant**, der Standardwert für
  Ebenen auf **Auto** (siehe [Graviermodi](../aide/modes-de-gravure.md)).
- **Maximaler S-Wert ($30)**: muss der Einstellung `$30` des Lasergravierers entsprechen (oft 1000), sonst
  stimmen die Leistungsprozente nicht.
- **Leistung beim Fokussieren** (standardmäßig 3 %, höchstens 5 %): der ruhende Laser von **Werkzeuge › Laser zum
  Fokussieren einschalten** (siehe [Werkzeuge](../aide/outils.md)).
- **Leistung beim Umriss** (standardmäßig 0,5 %) und **Countdown vor dem Gravieren** (5 s; 0 schaltet ihn
  aus).
- Die Schalter: **$H einbeziehen (Referenzfahrt am Start)**, **Overscan aktivieren**, **Sichere
  Schneidreihenfolge** (erst gravieren, innen vor außen), **Teil für Teil gravieren und schneiden**,
  **Gemeinsame Kanten nur einmal schneiden**.
- **Overscan** (Modus, Wert) und **Versatz der Rücklauf-Zeilen**, mit **Hin-/Rücklauf-Test erzeugen**, um
  ihn einzustellen, wenn die in der einen und der anderen Richtung gravierten Linien nicht genau
  übereinanderliegen.
- **Rotationsachse (zylindrisches Objekt)**: um ein Glas oder eine Flasche zu gravieren, mit der Achse, die
  sie ersetzt, dem Antrieb (Futter oder Rollen), den Durchmessern und dem Weg für eine Umdrehung.
- **Start-G-Code** und **End-G-Code**: am Anfang und Ende jedes Auftrags hinzugefügt.
- **Vollständige GRBL-Einstellungen ($$)**: **Von Maschine lesen** holt alle Einstellungen `$0` bis `$132`
  des Lasergravierers; **An Maschine senden** schreibt sie (mit Vorsicht); **Exportieren…** und **Importieren…**
  sichern sie; **Mit aktivem Maschinenprofil verknüpfen** hängt sie an das gewählte Profil.

## Makros

![Die Seite Makros](../images/screenshots/12-page-macros.png)

Ein **Makro** sendet mit einem Klick ein paar Zeilen G-Code, aus dem Rahmen **Aufträge** des Bereichs
Lasergravierer (nur bei verbundenem Lasergravierer, nie während einer Gravur). Für jedes: ein **Name**, ein **Tooltip**,
**Vor dem Senden bestätigen lassen**, die **Maschinenprofile**, bei denen es erscheint (kein Kästchen
angehakt: alle Maschinen) und der **G-Code**. **Speichern** bestätigt die Liste; **Importieren…** und
**Exportieren…** teilen sie (Datei `macros.yaml`).

## Kamera

Für eine Webcam über der Arbeitsfläche: Wahl des **Geräts**, **Objektiv kalibrieren…** und **Auf
Arbeitsfläche ausrichten…** (zwei Assistenten mit Blättern zum Ausdrucken), dann **Kamera im Editor
anzeigen**, das das Bild der Arbeitsfläche unter die Zeichnung von **Vorbereiten** legt, um den Auftrag auf
dem Werkstück zu platzieren.

## Laser Studio Compagnon

Die gekoppelten [Compagnons](../compagnon.md) (**Vergessen**, **Neu starten…**, **Herunterfahren…**) und das
Koppeln eines neuen Compagnon: Wählen Sie ihn in der Liste der im Netzwerk gefundenen oder geben Sie seine
Adresse ein, prüfen Sie den Fingerabdruck seines Zertifikats und geben Sie dann den 6-stelligen Code ein,
den er anzeigt.

## Sprache und Design

![Die Seite Sprache und Design](../images/screenshots/13-page-langue-et-theme.png)

- **Sprache**: Französisch, Englisch, Deutsch oder Spanisch, wirksam beim nächsten Start.
- **Oberflächenthema**: **Dunkel**, **Dunkel Petrolblau** oder **Hell**.

## Energie

**Ruhezustand verhindern** des Computers, damit die USB-Verbindung während einer langen Gravur nicht
abbricht: **Während einer Gravur** (Standard, Warteschlange inbegriffen), **Solange der Lasergravierer verbunden
ist** oder **Nie**. **Bildschirm ebenfalls eingeschaltet lassen** verhindert außerdem, dass sich der
Bildschirm ausschaltet.

## Werkzeugleiste

Die Schaltflächen der kleinen Leiste in der Kopfzeile, oben im Fenster: links alle Befehle, nach Menü
gruppiert, mit einer Suche; rechts die Schaltflächen der Leiste, in ihrer Reihenfolge. **Hinzufügen**,
**Entfernen**, **Nach oben**, **Nach unten**, eine **Trennlinie** oder **Standard wiederherstellen**. Ein
Rechtsklick auf die Leiste, **Werkzeugleiste anpassen…**, öffnet ebenfalls diese Seite.

## Die Testmatrix

**Werkzeuge › Testmatrix** hat ein eigenes Fenster: Es graviert ein Raster aus Quadraten, jedes mit einer
anderen Leistung und Geschwindigkeit (oder einer Anzahl Durchgänge), um die Einstellungen für ein Material
zu finden. Das Vorgehen Schritt für Schritt steht in
[Die Einstellungen für ein Material finden](../guide/trouver-les-reglages.md); hier die Einstellungen im
Einzelnen.

![Das Fenster Testmatrix](../images/screenshots/14-page-matrice-de-test.png)

- **Testmodus**: **Gravur** (die Quadrate werden Zeile für Zeile gefüllt), **Schneiden** (ein Umriss pro
  Quadrat) oder **Relief** (jedes Quadrat ist eine Treppe von Tiefen, für die
  [Reliefgravur](gravure-en-relief.md#geschwindigkeit-leistung-und-tiefe-pro-durchgang-finden)).
- **Matrix-Versatz X** und **Matrix-Versatz Y**: wo das Raster auf der Arbeitsfläche beginnt.
- **Minimale Leistung**, **Maximale Leistung** und **Leistungsschritt**: die getesteten Leistungen, eine
  pro Spalte (Gravur und Relief). Beim Schneiden eine **Einzelleistung** für alle Quadrate, und stattdessen
  ändern sich die Durchgänge: **Minimale Durchgänge**, **Maximale Durchgänge** und **Durchgangsschritt**.
- **Minimale Geschwindigkeit**, **Maximale Geschwindigkeit** und **Geschwindigkeitsschritt**: die
  getesteten Geschwindigkeiten, eine pro Zeile.
- **Quadratgröße** und **Abstand** zwischen den Quadraten.
- **Linien pro mm (Gravur)**: der Abstand der Füllinien, aus dem Fokus des Lasers übernommen (mit seinem
  DPI-Gegenwert).
- **Laserbefehl** (**M4 dynamisch** oder **M3 konstant**) und **$H einbeziehen (Referenzfahrt am Start)**.
- Im **Relief**: **Treppenstufen** (die Anzahl der Stufen jedes Quadrats); **Feines Relief (um eine
  Einstellung)** ersetzt die Bereiche durch eine Starteinstellung (**Startgeschwindigkeit**,
  **Startleistung**), Plus-Minus-Bereiche (**Geschwindigkeitsbereich**, **Leistungsbereich**) und die
  **Breite eines Bandes**.
- **Test mit einem Bild** (nur Gravur): Jedes Quadrat graviert ein Stück Ihres Bildes mit seinen
  Einstellungen statt einer Vollfläche. **Bild auswählen …** oder **Geladenes Bild** (das auf der
  Arbeitsfläche ausgewählte Bild oder das einzige dort), **Reale Bildbreite**, **Negativ (Farben
  invertieren)** und der gravierte Ausschnitt (**Ausschnitt: Breite**, **Ausschnitt: Höhe**, in der
  Vorschau zu platzieren): Die Größe der Quadrate wird die dieses Ausschnitts.

**TESTMATRIX GENERIEREN** berechnet das Raster, mit seinen Werten beschriftet, und öffnet den Schritt
**Gravieren**.
