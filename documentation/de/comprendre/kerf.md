# Die Schnittfuge (Kerf)

## Was das ist

Beim Schneiden schneidet der Laser nicht entlang einer unendlich dünnen Linie: Er verbrennt einen kleinen
Materialstreifen, der auf dem Weg zentriert ist. Die Breite dieses Streifens heißt **Schnittfuge** (auf
Englisch *kerf*). Bei einem Diodengravierer beträgt sie oft 0,1 bis 0,2 mm; sie hängt von der Spotgröße,
dem Fokus, dem Material und seiner Stärke ab.

Dadurch ist ein ausgeschnittenes Teil etwas **kleiner** als die Zeichnung (um die halbe Schnittfuge auf
jeder Seite) und ein Loch etwas **größer**. Bei einer Medaille sieht man das nicht. Bei einer Box mit
Fingerzinken oder einem Deckel, der passen muss, entscheidet es darüber, ob die Verbindung hält oder
wackelt.

## Messen

1. Zeichnen Sie ein Quadrat von 20 mm und schneiden Sie es ohne Ausgleich aus Ihrem Material aus.
2. Messen Sie das entstandene Quadrat mit einem Messschieber, zum Beispiel 19,85 mm.
3. Die Schnittfuge ist die Differenz: 20 − 19,85 = **0,15 mm**.

Für mehr Genauigkeit schneiden Sie eine Reihe von 5 oder 10 Quadraten nebeneinander und teilen die
Gesamtdifferenz durch die Anzahl der Quadrate.

Für eine Box mit Fingerzinken bietet die Seite des [Werkzeugs Box](../aide/outil-boite.md#la-matière-et-le-kerf)
eine andere Methode: einen kleinen Testkamm, der angepasst wird, bis er von Hand fest sitzt.

## Ausgleichen

**In der Schnittebene.** Klicken Sie im Schritt **Konfigurieren** auf die Ebene **Schneiden**: Ihr rechter
Bereich bietet **Schnittfuge ausgleichen (mm)**. Geben Sie Ihre Schnittfuge ein und haken Sie das Kästchen
an: Äußere Umrisse werden um die halbe Schnittfuge nach außen versetzt und Löcher nach innen, damit das
Teil und seine Löcher die Maße der Zeichnung behalten. Offene Pfade ändern sich nicht. Das Abhaken schaltet
den Ausgleich aus, ohne den Wert zu verlieren.

**In den Werkzeugen.** Die [Box mit Fingerzinken](../aide/outil-boite.md) hat ihre eigene Einstellung für
die Schnittfuge, die jedes Teil verbreitert, damit die Zinken ohne Spiel passen. Gleichen Sie nicht doppelt
aus: Wenn das Werkzeug schon ausgleicht, lassen Sie den Ausgleich der Ebene abgehakt (oder umgekehrt).

**Zur Kontrolle** zeigt der Schalter **Laseransicht** im Schritt **Vorbereiten** die echte Linie des Lasers
auf der Zeichnung, bei aktivem Ausgleich um die Schnittfuge versetzt, mit den Haltestegen und der
Schneidreihenfolge.

## Verwandte Einstellungen

Der Bereich der Schnittebene enthält außerdem:

- **Haltestege (Anzahl)** und **Stegbreite (mm)**: kleine ungeschnittene Stellen an jedem äußeren Umriss,
  damit das Teil bis zum Ende des Auftrags an der Platte hängen bleibt;
- **Ein- und Auslaufbogen (Radius, mm)**: Der Laser geht im Abfall neben dem Umriss an und erreicht ihn mit
  einem Viertelkreis, damit die Einstichstelle nicht auf der Kante des Teils landet.

Unter **Datei › Einstellungen… › GRBL-Konfiguration** verhindert **Gemeinsame Kanten nur einmal schneiden**,
dass die gemeinsame Kante zweier Teile, die Kante an Kante liegen, zweimal geschnitten wird; es gilt nach
dem Ausgleich der Schnittfuge.
