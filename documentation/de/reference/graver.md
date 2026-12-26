# Der Schritt Gravieren

**Gravieren** zeigt, was der Laser tun wird, platziert den Auftrag auf der Arbeitsfläche und steuert den
Lasergravierer. Der G-Code wird dort von selbst berechnet, ohne Schaltfläche.

![Der Schritt Gravieren: die Vorschau des Laserwegs, die rechte Spalte und unten der Bereich Lasergravierer](../images/screenshots/06-onglet-graver.png)

## Die Vorschau

In der Mitte die **2D-Vorschau des Laserwegs**: der Auftrag auf der Arbeitsfläche, an seinem echten Platz,
in den Farben des gewählten Materials. Sie wird kurz nach jeder Änderung neu berechnet (Zeichnung,
Ebenen, Einstellungen, Position); während der Berechnung stoppt **Abbrechen** sie und behält den
vorherigen G-Code.

Rechts neben der Vorschau zoomen die Lupen **+** und **−**, und die Schaltfläche **Simulieren** (▶) spielt
den Weg des Lasers in etwa fünfzehn Sekunden ab, in der Reihenfolge der Gravur.

## Die rechte Spalte

**Start.** Eine einzige große Schaltfläche, deren Text sagt, was noch zu tun ist: **Verbinden**,
**Referenzfahrt**, **Umriss fahren**, dann **Starten**; während einer Gravur **Pause** oder **Fortsetzen**;
**Entsperren** bei einem Alarm; **Auftrag fortsetzen** nach einem Stopp. Wenn nichts gesendet werden kann,
sagt ein Satz warum, mit einer Schaltfläche zu der Seite, auf der Sie es beheben können. Zwei kleine
Schaltflächen sind manchmal nützlich: **Ohne Umriss starten** (ein schon platziertes Werkstück noch einmal
gravieren) und **Referenzfahrt überspringen** (Lasergravierer ohne Referenzfahrt, siehe
[Ursprung und Umriss](../comprendre/origine-et-cadrage.md)).

**Anzeige.** Das Material der Vorschau und Schalter: **Vorschau spiegeln**, **Negative Vorschau**,
**Eilgänge ausblenden**. Darunter die Legende: Bewegungen, Overscan, was beim Senden schon graviert ist,
Segmente jeder Ebene.

**Position des Jobs auf der Arbeitsfläche.** **Ankerpunkt** (**Unten links (0,0)** oder **Mitte**) und
**X- / Y-Versatz (mm)**: wo der Auftrag graviert wird (siehe
[Ursprung und Umriss](../comprendre/origine-et-cadrage.md)).

**Erzeugung.** **Weg optimieren**: Die Reihenfolge der Pfade wird so gewählt, dass Leerfahrten möglichst
kurz sind.

Darunter die **Statistik** des Auftrags: Anzahl der Linien, Maße, **geschätzte Zeit**. Nach einigen Gravuren
auf derselben Maschine wird die Schätzung an die echten Dauern angepasst.

Der kleine Pfeil **»** oben in der Spalte, oder **Strg+B**, klappt sie ein, damit die Vorschau die ganze
Breite erhält.

## Der untere Bereich

Er erscheint nur unter **Gravieren**. **Strg+J** oder ein Klick auf einen seiner Reiter klappt ihn auf oder
zu; er klappt sich von selbst auf, wenn eine Gravur startet, und bei einem Alarm.

**Lasergravierer**

- **Gesendeter G-Code**: Die Zeilen erscheinen dort, während sie gesendet werden.
- **Verbindung**: der Port, die Geschwindigkeit der Verbindung (115.200 Baud für die meisten Lasergravierer),
  die Schaltfläche zum Aktualisieren der Portliste, **Port nicht gefunden?** (ⓘ) und **Verbinden**. Das
  Feld darunter sendet einen von Hand getippten GRBL-Befehl (`$$`, `$H`, `$X`…).
- **Befehle und manuelle Bewegungen**: Die Pfeile bewegen den Kopf um den gewählten **Schritt (mm)**, mit
  der gewählten **Geschwindigkeit**; das Haus startet die Referenzfahrt. Darunter die Position des Kopfes
  in X, Y und Z.
- **Aufträge**: Umriss fahren, Kontur abfahren, **Mitte des Jobs**, **Ursprung hier setzen**, zum Ursprung
  fahren, den letzten Job wiederholen, einen unterbrochenen Auftrag fortsetzen, dann eine Schaltfläche pro
  **Makro** (und die, die ihre Einstellungen öffnet). Der Tooltip jeder Schaltfläche nennt ihren Namen.

**Konsole / G-Code**: alle Antworten des Lasergravierers, auch Fehlermeldungen (`error:N`, `ALARM:N`: siehe
[GRBL-Fehler und -Alarme](../materiel/erreurs-grbl.md)).

**Warteschlange**: mehrere Aufträge, die nacheinander graviert werden.

**Compagnon**: die an einen [Compagnon](../compagnon.md) gesendeten Aufträge, um aus der Ferne zu gravieren.

## Eine Gravur starten

1. Legen Sie das Material hin und **fokussieren** Sie ([Fokus](../comprendre/focale.md)).
2. **Umriss abfahren** (F6): Der Kopf fährt bei kaum eingeschaltetem Laser um den Auftrag. Zurechtrücken,
   erneut abfahren.
3. Brille, Absaugung, dann **Starten** (oder **Strg+Enter**). Ein einziges Fenster fasst die Sicherheit
   und alles, was nicht stimmen könnte, zusammen (Überschreiten der Arbeitsfläche, Lasergravierer ohne
   Referenzfahrt…); bestätigen Sie.
4. Ein **Countdown** von 5 Sekunden, mit einem Piepton pro Sekunde, gibt Ihnen Zeit, die Brille
   aufzusetzen; **Abbrechen** (oder Esc) stoppt alles. Seine Dauer wird in der **GRBL-Konfiguration**
   eingestellt.
5. Die Gravur öffnet sich in **einem eigenen Reiter** neben **Gravieren**, mit ihrem Fortschritt und den
   Schaltflächen **Pause**, **Stoppen** und **Not-Halt**. **Gravieren** bleibt frei, um das Nächste
   vorzubereiten.

Ein G-Code, der nicht mehr zur Zeichnung passt, wird **nie** an den Lasergravierer gesendet. Die rote
Schaltfläche **Not-Halt** (oder **F9**), oben im Fenster, sobald ein Lasergravierer verbunden ist, stoppt alle
Gravuren. Wie es weitergeht, steht unter [Während der Gravur](../guide/pendant-la-gravure.md).

## Weiterführend

Die ausführliche Hilfe beschreibt jeden Fall des Blocks **Start** (Fortsetzen nach einem Alarm, Fragen zur
Berechnung, importierter G-Code…): siehe
[Die drei Hauptreiter](../aide/index.md#les-trois-onglets-principaux).
