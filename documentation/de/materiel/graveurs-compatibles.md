# Kompatible Gravierer

Laser Studio Pro steuert Lasergravierer und -schneider, die mit **GRBL** laufen und per **USB** an den
Computer angeschlossen werden. Das gilt für die meisten Diodengravierer, die an Privatleute und Werkstätten
verkauft werden.

## GRBL in zwei Sätzen

**GRBL** ist ein kleines kostenloses Programm auf der Elektronikplatine des Gravierers. Es empfängt vom
Computer Textzeilen, den **G-Code** („fahre zu X 10 Y 20“, „schalte den Laser auf 50 % ein“), und verwandelt
sie in Motorbewegungen und Laserleistung. Laser Studio Pro bereitet diesen G-Code aus Ihren Zeichnungen und
Fotos vor und sendet ihn dann Zeile für Zeile an GRBL.

Da viele Hersteller GRBL verwenden (oder eine kompatible Variante wie grblHAL oder die ESP32-Platinen, die es
nachahmen), kann ein und dasselbe Programm Maschinen verschiedener Marken steuern.

## Woran erkennen Sie, ob Ihr Gravierer mit Laser Studio Pro funktioniert? { #tester-son-graveur }

Ihr Gravierer funktioniert sehr wahrscheinlich, wenn einer dieser Sätze zutrifft:

- sein Handbuch erwähnt **GRBL** oder empfiehlt **LaserGRBL** als Programm;
- er funktioniert mit **LightBurn**, wenn man ein Gerät vom Typ „GRBL“ wählt;
- er wird per **USB** angeschlossen und erscheint als serieller Port (COM3, `/dev/ttyUSB0`…).

Um sicher zu sein, probieren Sie es am einfachsten aus:

1. [Installieren Sie Laser Studio Pro](../installation.md), schließen Sie den Gravierer an und schalten Sie
   ihn ein;
2. wählen Sie im Bereich **Graviergerät** des Schritts **Gravieren** den Port und klicken Sie auf
   **Verbinden** (siehe [Den Gravierer einrichten](../guide/regler-le-graveur.md));
3. wechselt der Zustand zu **Bereit**, spricht Ihr Gravierer GRBL. Bei der Verbindung liest Laser Studio Pro
   seine Konfiguration und warnt Sie, wenn eine wichtige Einstellung ein Problem ist (Lasermodus deaktiviert,
   keine Referenzfahrt…).

Der Gravierer antwortet nicht? Prüfen Sie die **Geschwindigkeit** der Verbindung neben dem Port (115.200 Baud
passt für die meisten Gravierer, andere verlangen 250.000 oder einen älteren Wert) und dass kein anderes
Programm (LightBurn, LaserGRBL…) den Port schon nutzt. **Hilfe › Diagnoseprotokoll…** zeigt die
Verbindungsversuche: Genau das sollten Sie einer [Hilfeanfrage](../obtenir-de-l-aide.md) beilegen.

## Getestete Gravierer

Diese Gravierer wurden vom Team oder von Benutzern mit Laser Studio Pro verwendet. Die Daten stammen aus dem
im Programm eingebauten **Maschinenkatalog**, der nur übernimmt, was der Hersteller veröffentlicht
(Produktblatt, Handbuch), mit Quellenangabe.

Die **Referenzgravierer** des Teams sind der **Elegoo Phecda 10 W** und der **Elegoo Phecda 20 W**: Auf ihnen
wird Laser Studio Pro zuerst getestet.

| Gravierer | Arbeitsfläche | Spotgröße | Maximale Geschwindigkeit | Laser | Hinweise |
|---|---|---|---|---|---|
| **Elegoo Phecda 10 W** | 400 × 400 mm | 0,06 × 0,06 mm | X 25.000, Y 18.000 mm/min | Diode 10 W, 455 nm | Referenzgravierer des Teams |
| **Elegoo Phecda 20 W** | 400 × 400 mm | 0,07 × 0,13 mm | X 25.000, Y 18.000 mm/min | Diode 20 W, 455 nm | Referenzgravierer des Teams |
| **Longer Ray5** | 400 × 400 mm (Version 10 W) | 0,06 × 0,06 mm (Version 10 W) | 10.000 mm/min (Version 10 W) | Diode, 455 nm | Gravierer mit zwei Achsen, ohne Z: siehe unten |

Für den Longer Ray5 kennt der Katalog nur die Version mit 10 W; die anderen Versionen legen Sie mit **+ Neue
Maschine** an, nach den Maßen aus ihrem Handbuch.

**Gravierer mit zwei Achsen (ohne Z).** Manche Gravierer, wie der Longer Ray5, haben keinen Motor, um den Kopf
zu heben oder zu senken, und melden ihre Position nur in X und Y. Bis Version 3.0.5 hielt Laser Studio Pro sie
direkt nach der Verbindung für stumm. Seit **3.0.6** werden sie normal gelesen: Verwenden Sie mindestens diese
Version. Der Ray5 (wie andere ESP32-Platinen) startet außerdem langsam: Laser Studio Pro wartet bei der
Verbindung bis zu 10 Sekunden auf seine erste Antwort.

## Die anderen Gravierer des Katalogs

Der Katalog kennt weitere handelsübliche GRBL-Modelle: Atomstack, Creality, Elegoo, Longer, Ortur, Sculpfun und
xTool (GRBL-Modelle wie der D1 Pro). Die Wahl Ihres Modells stellt Größe der Arbeitsfläche, Spotgröße und
maximale Geschwindigkeit auf einmal ein:

- beim ersten Start im Fenster **Erste Schritte**, Schaltfläche **Katalog öffnen**;
- oder unter **Datei › Einstellungen… › Gravierer-Einstellungen › Aus dem Katalog…**.

Nichts wird an den Gravierer gesendet: Nur das Maschinenprofil wird in Laser Studio Pro angelegt. Nicht alle
diese Modelle wurden vom Team getestet; wenn sie GRBL über USB sprechen, sollten sie funktionieren.

Ihre Maschine ist nicht dabei? Klicken Sie in **Gravierer-Einstellungen** auf **+ Neue Maschine** und geben Sie
Breite und Tiefe der Arbeitsfläche sowie die Spotgröße laut Handbuch ein. Wer sich damit auskennt, kann seine
Maschine auch in einer YAML-Datei beschreiben, im Ordner `machines/` der Programmdaten (Format beschrieben
[im Repository](https://github.com/Jgood3d/laser-studio-pro/blob/Dev/src/laser_studio/resources/machines/README.md)).

Ihr Gravierer funktioniert gut mit Laser Studio Pro und steht nicht in der Tabelle? Sagen Sie es uns
([Hilfe erhalten](../obtenir-de-l-aide.md)): Er kommt auf die Liste.

## Was nicht unterstützt wird

- **CO2-Laser mit Ruida-Steuerung** (oder Trocen, TopWisdom): Sie sprechen kein GRBL.
- **Galvo**-Laser (mit Spiegeln, oft zum Markieren von Metall) und **Faser**laser mit EZCAD-Steuerung.
- Gravierer, die sich nur über ihre eigene App oder über das Netzwerk steuern lassen, wie die neueren
  xTool-Modelle (S1, F1…).
- Die direkte Verbindung per **WLAN** oder über das Netzwerk: Laser Studio Pro spricht über das USB-Kabel mit
  dem Gravierer. Um aus der Ferne zu gravieren, stellt der [Compagnon](../compagnon.md) (ein Raspberry Pi oder
  ein PC am Gravierer) die Verbindung her.

## Siehe auch

- [GRBL-Fehler und -Alarme](erreurs-grbl.md): was die Meldungen des Gravierers bedeuten.
- [Den Gravierer ein für alle Mal einrichten](../guide/regler-le-graveur.md).
