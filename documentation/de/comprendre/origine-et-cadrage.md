# Ursprung, Referenzfahrt und Umriss

Damit eine Zeichnung **an der richtigen Stelle** auf dem Material graviert wird, muss der Lasergravierer
wissen, wo sein Kopf ist, und Sie müssen wissen, wo er gravieren wird. Drei Begriffe beantworten das.

## Die Referenzfahrt: Der Kopf lernt seine Position

Die **Referenzfahrt** (Homing) schickt den Kopf gegen seine Anschläge (die **Endschalter**) in eine Ecke
der Arbeitsfläche. Dort angekommen, kennt er seine genaue Position: Das ist der Punkt 0, 0 der Maschine.
Ein Werkstück, das in die Ecke der Arbeitsfläche gelegt wird, wird dann jedes Mal in der Ecke der
Arbeitsfläche graviert.

- Führen Sie die Referenzfahrt **bei jedem Einschalten** des Lasergravierers aus, sowie nach einem Alarm oder
  einem Not-Halt: Die Position ist dann nicht mehr zuverlässig.
- Sie wird über die Schaltfläche **Referenzfahrt** im Block **Start** (Schritt **Gravieren**), über das
  Haus-Symbol im Bereich **Lasergravierer** oder im Fenster **Erste Schritte** gestartet. Das Kästchen
  **$H einbeziehen (Referenzfahrt am Start)** der **GRBL-Konfiguration** führt außerdem zu Beginn jedes
  Auftrags eine aus.

**Keine Endschalter?** Manche Lasergravierer haben keine. Laser Studio Pro erkennt das bei der Verbindung
(GRBL-Einstellung `$22`) und sendet dann nie den Befehl für die Referenzfahrt. Der Ursprung ist die
Position des Kopfes **beim Einschalten des Lasergravierers**: Schieben Sie den Kopf von Hand in die vordere
linke Ecke, bevor Sie ihn einschalten.

## Der Ursprung des Auftrags: wo die Zeichnung liegt

Im Schritt **Gravieren** sagt der Rahmen **Position des Jobs auf der Arbeitsfläche**, wo der Auftrag
graviert wird:

- **Ankerpunkt**: **Unten links (0,0)** legt die linke untere Ecke des Auftrags auf den Ursprung,
  **Mitte** legt seine Mitte dorthin;
- **X-Versatz (mm)** und **Y-Versatz (mm)** verschieben den Auftrag von diesem Punkt aus.

Die Vorschau zeigt den Auftrag an seinem echten Platz auf der Arbeitsfläche. Laser Studio Pro warnt Sie
vor dem Senden, wenn der Auftrag über den Rand der Arbeitsfläche hinausragt.

**Ursprung hier setzen.** Im Rahmen **Aufträge** des Bereichs **Lasergravierer** macht diese Schaltfläche
die aktuelle Position des Kopfes zum Punkt 0, 0 des Auftrags (Befehl `G92 X0 Y0`). Praktisch ohne
Endschalter oder um auf einem schon platzierten Gegenstand zu gravieren: Bringen Sie den Kopf mit den
Pfeilen für manuelle Bewegungen über die gewünschte Ecke und klicken Sie dann. Mit dem Ankerpunkt **Mitte**
bringen Sie den Kopf über die Mitte des Werkstücks.

**Referenzfahrt überspringen.** Im Schritt **Referenzfahrt** des Blocks **Start** sendet diese kleine
Schaltfläche nichts an den Lasergravierer und geht zum nächsten Schritt über: Der Nullpunkt des Auftrags ist
dann die Position des Kopfes beim Einschalten oder die mit **Ursprung hier setzen** festgelegte. Diese
Wahl gilt bis zur Trennung, bis zu einem Alarm oder einem Positionsverlust.

## Umriss abfahren: vor dem Gravieren prüfen

Fahren Sie vor jeder Gravur **den Umriss ab**: Der Kopf fährt um den Auftrag herum, mit kaum
eingeschaltetem Laser (standardmäßig 0,5 % Leistung), gerade genug, um den Lichtpunkt zu sehen, ohne das
Material zu markieren.

| Befehl | Was der Kopf macht |
|---|---|
| **Umriss fahren**, **F6** | fährt um das Rechteck, das den ganzen Auftrag enthält |
| **Kontur abfahren**, **Umschalt+F6** | fährt möglichst eng um das, was graviert oder geschnitten wird, nützlich bei einer runden Form |
| **Mitte des Jobs** | der Laser bleibt eingeschaltet und still in der Mitte des Auftrags (höchstens 30 Sekunden oder bis zum zweiten Klick): praktisch, um eine runde Medaille zu platzieren |

Wenn das Werkstück über den Rand des Materials hinausragt, verschieben Sie das Material (oder den Auftrag)
und fahren den Umriss erneut ab. Der Block **Start** verlangt erneut eine Umrissfahrt, sobald sich die
Position des Auftrags oder der G-Code ändern; die kleine Schaltfläche **Ohne Umriss starten** dient dazu,
ein Werkstück, das schon an seinem Platz liegt, noch einmal zu gravieren.

Der Lichtpunkt ist nicht zu sehen? Erhöhen Sie **Leistung beim Umriss** unter **Datei › Einstellungen… ›
GRBL-Konfiguration**: Bei manchen Dioden reichen 1 oder 2 %. Setzen Sie Ihre Schutzbrille auf, auch zum
Abfahren des Umrisses.

## Siehe auch

- [Den Lasergravierer ein für alle Mal einrichten](../guide/regler-le-graveur.md)
- [Während der Gravur](../guide/pendant-la-gravure.md): Fortsetzen nach einem Stopp.
