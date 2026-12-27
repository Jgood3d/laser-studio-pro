# Mehrere Lasergravierer parallel

Bei einem Compagnon-Lasergravierer öffnet **An den Laser senden** einen Verfolgungsreiter für diese Gravur, nach
dem Lasergravierer benannt: 2D-Vorschau seines G-Codes mit dem Kopf und den schon gravierten Linien, Fortschritt
und seine Schaltflächen **Pause** / **Fortsetzen**, **Stoppen** und **Not-Halt**. Der Bereich
**Lasergravierer** wird sofort frei: Bereiten Sie den nächsten Auftrag vor, wählen Sie einen anderen Lasergravierer
(desselben oder eines anderen Compagnon) und starten Sie ihn; jede Gravur hat ihren Reiter.

Ein Lasergravierer, dessen Reiter offen ist, ist in der Portliste ausgegraut: Schließen Sie seinen Reiter (das
Kreuz), um ihn wieder zu wählen. Das Schließen des Reiters einer unbeendeten Gravur verlangt eine Bestätigung
und stoppt sie nicht: Sie läuft auf dem Compagnon weiter. Der **Not-Halt** der Kopfzeile (F9) stoppt alle
laufenden Gravuren; der eines Reiters nur seine eigene. Ebenso gilt **Pause** / **Fortsetzen** der Kopfzeile
für alle, die eines Reiters nur für seine eigene. Ein mit seinem Reiter beschäftigter Lasergravierer lässt sich
nicht wieder mit dem Bereich verbinden.

**Warteschlange starten (nacheinander)** (Reiter *Warteschlange* des unteren Bereichs) schickt die ganze
Warteschlange in **einen einzigen** Gravurreiter, auf den Lasergravierer des Bereichs (USB oder Compagnon): Er
zeigt den aktuellen Auftrag und seinen Platz in der Warteschlange („Job 2/5“), seinen Zustand und seinen
Fortschritt. Jeder gut beendete Auftrag startet den nächsten; der erste, der scheitert (Stopp, Alarm,
Stromausfall), stoppt die Warteschlange, und der Reiter zeigt, wo. Der Lasergravierer bleibt bis zum Ende der
Warteschlange beschäftigt und in der Portliste ausgegraut. Ist sie beendet, leert sich die Warteschlange; bei
einem Stopp bleibt sie im Reiter *Warteschlange*.

Stammt die Warteschlange von einer auf mehrere Platten verteilten Zeichnung, hält sie nach jeder an: Der Tab
zeigt **Material wechseln**. Legen Sie das neue Material ein und klicken Sie auf **Material eingelegt: fortsetzen**;
ohne diesen Klick startet nichts. Stoppen Sie die Warteschlange in diesem Moment, bleiben nur die noch zu
gravierenden Platten darin.

Eine vor dem Ende gestoppte USB-Gravur (Stopp, Alarm, Stromausfall) wird aus ihrem Reiter fortgesetzt:
**Von Gravieren aus fortsetzen** schließt den Reiter, gibt den Lasergravierer mit seinem Haltepunkt an den unteren
Bereich zurück und öffnet **Gravieren**, wo der Block *Start* zu **Entsperren**, **Referenzfahrt** und dann
**Auftrag fortsetzen** (F8) führt. Das Fortsetzen startet dann in einem neuen Gravurreiter: Seine Vorschau
zeigt den ganzen Auftrag mit den schon gravierten Linien, und der Gravurverlauf vermerkt „fortgesetzt ab
Zeile N“. Ein Fortsetzen lässt sich nur einmal starten. Der untere Bereich muss frei sein (trennen Sie
zuerst einen anderen Lasergravierer), und nach einem Stromausfall müssen Sie warten, bis der Port wieder geöffnet
ist.

Eine **unterbrochene** Compagnon-Gravur (Not-Halt, Stromausfall, Fehler des Lasergravierers) wird genauso
fortgesetzt: **Von Gravieren aus fortsetzen** schließt den Reiter, verbindet den unteren Bereich mit dieser
Maschine und öffnet **Gravieren**. Eine abgebrochene Gravur lässt sich nicht fortsetzen. Allgemeiner bietet
die Verbindung des Bereichs mit einer Compagnon-Maschine, deren letzte Gravur unterbrochen wurde, an, sie
fortzusetzen: derselbe Block *Start*, dieselbe Bestätigung, dasselbe F8. Der Compagnon setzt die Gravur fort,
und er verweigert:

- ein Fortsetzen ohne neue Referenzfahrt, wenn die Position verloren war: Führen Sie **Referenzfahrt** aus und
  setzen Sie dann fort. Nur eine Maschine, deren Einstellungen sagen, dass sie keine Referenzfahrt hat
  ($22=0), setzt ohne sie fort, mit der üblichen Warnung; im Zweifel (unlesbare Einstellungen) ist die
  Referenzfahrt Pflicht;
- ein zweites Fortsetzen derselben Gravur, selbst wenn zwei Computer gleichzeitig klicken.

Nur die letzte Gravur der Maschine wird angeboten: Ist eine weitere gefolgt, hat sich das Werkstück
wahrscheinlich geändert; ältere bleiben im Verlauf des Reiters **Compagnon**. Ein Compagnon, der zu alt für
diese Prüfungen ist, wird gekennzeichnet: Laser Studio verlangt dann selbst die Referenzfahrt und fordert Sie
auf, das Compagnon-Paket zu aktualisieren.

Gravuren, die beim Start von Laser Studio schon auf den Compagnons laufen (vor dem Schließen oder von einem
anderen Computer gestartet), öffnen jeweils wieder ihren Reiter, mit ihrem vom Compagnon heruntergeladenen
G-Code und dem schon Gravierten. Ebenso öffnet die Verbindung des Bereichs **Lasergravierer** mit einem
gravierenden Lasergravierer den Reiter seiner Gravur und gibt den Bereich frei.

Auch ein USB-Lasergravierer hat seinen Verfolgungsreiter: Der Bereich **Lasergravierer** übergibt ihm die schon
offene serielle Verbindung (ohne sie neu zu öffnen, so bleibt die Referenzfahrt erhalten) und wird für einen
anderen Lasergravierer frei. Dieser Computer sendet die Zeilen selbst: Der Reiter schließt sich nicht, bis die
Gravur beendet oder gestoppt ist, und das Beenden von Laser Studio stoppt sie. Wenn Sie den Reiter schließen,
kommt der Lasergravierer verbunden zum Bereich zurück; nach einem Stopp setzt **Fortsetzen** des Bereichs dort
fort, wo die Gravur angehalten hat.
