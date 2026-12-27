# Ebenen und Materialien verstehen

In Laser Studio Pro arbeiten zwei Begriffe zusammen:

- die **Ebenen** sagen, **was zu tun ist**: gravieren, schneiden oder markieren;
- die **Materialien** sagen, **wie stark**: Derselbe Schnitt braucht in 3-mm-Sperrholz nicht dieselbe
  Leistung wie in Leder.

Beides wird im Reiter **Konfigurieren** eingestellt.

## Die Ebenen

Eine Ebene fasst die Elemente zusammen, die gleich behandelt werden. Drei Basisebenen sind immer da:
**Gravur**, **Schneiden** und **Markierung**. Sie lassen sich nicht löschen; haken Sie *Aktiv* ab, wenn
eine davon nicht gebraucht wird.

Mit **+ Ebene** können Sie eigene Ebenen hinzufügen, zum Beispiel:

- eine „Leichte Gravur“ für Schattierungen, neben der normalen Gravur;
- einen „Innenschnitt“, der vor dem Umriss kommt;
- eine „Feine Markierung“ für Falzlinien.

Die Schaltflächen **Nach oben** und **Nach unten** direkt rechts neben der Liste ändern die Reihenfolge der
Ebenen: Sie laufen von oben nach unten.

Die Ebenenliste zeigt das Wesentliche: Farbe, Name, Modus, Leistung, Geschwindigkeit, Durchgänge und
*Aktiv*. Klicken Sie auf eine Zeile (bloßes Überfahren mit der Maus wählt sie nicht aus): Der rechte
Bereich zeigt die übrigen Einstellungen dieser Ebene, nur die in ihrem Modus genutzten. So erscheinen
Haltestege und Ausgleich der Schnittfuge nur bei einem Schnitt, der Linienabstand nur bei einer gefüllten
Gravur. Ein Wechsel des Modus ändert die angezeigten Einstellungen; keine Einstellung geht verloren.

Die Einstellung **Air Assist (Luft)** des Bereichs schaltet während der Ebene das Gebläse ein (Air Assist,
Befehl M8) und danach aus (M9): nützlich beim Schneiden, für weniger Flammen und einen saubereren Schnitt.

Eine Ebene hat zwei Arten von Einstellungen:

- **gleich für alle Materialien**: Name, Farbe, Modus (gefüllte Gravur, Schneiden, Markierung), Overscan,
  Laserbefehl (M3 / M4), Air Assist, aktiv;
- **eigen für jedes Material**: Leistung, Geschwindigkeit, Anzahl der Durchgänge, Füllschritt.

## Die Materialien

Ein **Materialprofil** speichert für jede Ebene ihre **Leistung**, **Geschwindigkeit**, **Anzahl der
Durchgänge** und ihren **Füllschritt**.

**Jede Ebene existiert in jedem Material, mit möglicherweise anderen Einstellungen.** Die Ebene
*Schneiden* ist überall dieselbe, kann aber für Sperrholz auf 95 % und 2 Durchgänge eingestellt sein und
für Leder auf 70 % und 1 Durchgang.

Wenn Sie das Material in der Liste **Materialprofil** wechseln (oder in der Liste **Material** von
*Vorbereiten*, die dieselbe ist), übernehmen alle Ebenen die Einstellungen dieses Materials. Die Zeichnung
ändert sich nicht: Dieselbe Datei lässt sich in Holz oder Acryl schneiden, nur durch Wechsel des Materials.

Zu Beginn sind einige Profile mitgeliefert: *Benutzerdefiniert* (das Standardprofil), *Sperrholz 3mm*,
*MDF 4mm*, *Acryl 3mm*, *Schiefer / Fliese* und *Leder 2mm*. Es sind Ausgangspunkte: Jeder Laser ist
anders, prüfen Sie sie mit einer Testmatrix.

Das gewählte Material wird im Projekt gespeichert: Wenn Sie das Projekt wieder öffnen, finden Sie sein
Material wieder. Es gibt der Vorschau von *Gravieren* auch seine Farben und schlägt eine
**Bildvoreinstellung** (Hintergrund, Negativ, Töne, Rasterung) für die Bilder vor, die Sie nie bearbeitet
haben.

> ⚠ Die mitgelieferten Werte ersetzen keinen Test. Zu viel Leistung kann das Material in Brand setzen:
> Beaufsichtigen Sie die Maschine immer.

## Ein Material erstellen

1. Wählen Sie das Material, das Ihrem am nächsten kommt.
2. Klicken Sie auf **Neues Profil...**, geben Sie ihm einen Namen („Bambus 4mm“, „Pflanzlich gegerbtes
   Leder“…) und wählen Sie seine beiden Farben für die Vorschau von *Gravieren*: die **Materialfarbe** (der
   Hintergrund) und die **Gravurfarbe** (was aus dem verbrannten Material wird). Es beginnt mit den
   aktuellen Einstellungen.
3. Stellen Sie Leistung, Geschwindigkeit, Durchgänge und Schritt jeder Ebene ein.

Änderungen werden **automatisch** im gewählten Material gespeichert: keine Schaltfläche „Speichern“ nötig.

**Profil löschen** entfernt das gewählte Material (außer *Benutzerdefiniert*, dem Standardprofil).

## Die Farben eines Materials ändern

**Farben…** neben der Profilliste ändert die beiden Farben der Vorschau von *Gravieren* für das gewählte
Material, auch für ein mitgeliefertes (zum Beispiel ein Acryl in einem anderen Farbton als Schwarz): die
**Materialfarbe** und die **Gravurfarbe**. Die Vorschau folgt sofort, und die Farben gehen beim Export mit
dem Profil mit.

**Zurücksetzen** stellt die ursprünglichen Farben wieder her: die des mitgelieferten Materials oder den
hellen Hintergrund bei einem selbst erstellten Material.

Die Farben ändern nur die Vorschau: weder den G-Code noch die von einem mitgelieferten Material
vorgeschlagene Bildvoreinstellung. Wenn Sie ein dunkles Material wählen, das der Laser aufhellt, prüfen
Sie, dass das Bild das Negativ eingeschaltet hat (**Farben invertieren (Negativ)** oder eine
Bildvoreinstellung mit schwarzem Hintergrund): Sonst zeigt die Vorschau zu Recht eine negative Gravur.

## Ihre Materialien teilen

**Profile exportieren (.json)...** speichert alle Ihre Materialien in einer Datei, als Sicherung oder um sie
mit anderen Benutzern zu teilen. **Profile importieren (.json)...** fügt sie hinzu; ein Material mit
demselben Namen wird aktualisiert.

Die Materialien gehören zu jedem **Maschinenprofil** (Menü *Datei › Einstellungen ›
Lasergravierer-Einstellungen*): Zwei Lasergravierer unterschiedlicher Leistung behalten jeweils ihre eigenen
Einstellungen.

Um das Profil eines handelsüblichen Lasergravierers zu erstellen (Elegoo Phecda, Ortur Laser Master 3,
Sculpfun, Creality Falcon, Longer Ray5, xTool D1 Pro…), klicken Sie auf **Aus dem Katalog…**: Wählen Sie
Marke und Modell, dann **Profil erstellen**. Arbeitsfläche, Spotgröße und maximale Geschwindigkeit, die der
Hersteller veröffentlicht, werden übernommen, mit Links zu seinen Unterlagen. Die Beschleunigung wird nicht
veröffentlicht: Einmal verbunden, liest **Von Maschine lesen** (*Datei › Einstellungen ›
GRBL-Konfiguration*) die echten Einstellungen der Maschine, die die geschätzte Gravurdauer nutzt. Der
Katalog sendet nichts an den Lasergravierer.

## Die richtigen Einstellungen finden

**Werkzeuge › Testmatrix** graviert ein Raster aus Quadraten, jedes mit einer anderen Leistung und
Geschwindigkeit. Gravieren Sie es auf ein Reststück Ihres Materials, finden Sie das beste Quadrat und
übertragen Sie seine Werte in die passende Ebene.

Zum Schneiden: Suchen Sie die höchste Geschwindigkeit, die das Material sauber durchschneidet, in einem oder
mehreren Durchgängen. Zum Markieren: die niedrigste Leistung, die eine gut sichtbare Linie hinterlässt.

Siehe auch [Die Graviermodi verstehen](modes-de-gravure.md).
