# 10. Es funktioniert nicht – was tun?

**Der Port des Lasergravierers erscheint nicht in der Liste.**
Siehe § 3.2: USB-Treiber unter Windows, Gruppe `dialout` unter Linux, USB-Kabel mit Datenübertragung.

**Die Gravur stoppt gleich nach dem Start, mit einer Fehlermeldung.**
Sehen Sie im Reiter **Konsole / G-Code** des unteren Bereichs nach (Schritt **Gravieren**): Dort steht die
Antwort des Lasergravierers (`error:…` oder `ALARM:…`). Ein Alarm nach einer Bewegung bedeutet oft, dass der
Auftrag die Arbeitsfläche verlässt: Prüfen Sie die Größe der Arbeitsfläche in den
Lasergravierer-Einstellungen und die Position des Auftrags im Schritt **Gravieren**. Die Bedeutung jedes Codes
erklärt die Seite [GRBL-Fehler und -Alarme](../materiel/erreurs-grbl.md).

**Der Lasergravierer ist im „Alarm“.**
Führen Sie eine Referenzfahrt aus oder klicken Sie auf **Entsperren** (im Block **Start** von
**Gravieren** oder im Bereich Lasergravierer). Ein Alarm weist manchmal auf ein echtes Problem hin
(Endschalter berührt, ein Stoß): Sehen Sie sich die Maschine an, bevor Sie entsperren.

**Die Schaltfläche im Block Start bietet kein Starten an.**
Sie sagt, was fehlt: Lasergravierer verbinden, Referenzfahrt ausführen, Umriss abfahren, Berechnung läuft… Wenn
die Berechnung stoppt (nichts zu gravieren, Objekte auf einer deaktivierten Ebene), steht der Grund rot im
Block, mit einer Schaltfläche zu der Seite, auf der Sie ihn beheben können.

**Die Gravur ist auf dem Material verschoben.**
Führen Sie nach jedem Einschalten eine Referenzfahrt aus und fahren Sie vor jeder Gravur den Umriss ab
(F6).

**Die Gravur ist zu hell.**
Senken Sie die Geschwindigkeit oder erhöhen Sie die Leistung der Ebene, in kleinen Schritten. Prüfen Sie
auch den Fokus.

**Die Gravur ist verbrannt, schwarz, mit unscharfen Rändern.**
Erhöhen Sie die Geschwindigkeit oder senken Sie die Leistung. Eine breite, unscharfe Gravur kommt oft vom
Fokus.

**Der Schnitt geht nicht durch.**
Fügen Sie der Ebene **Schneiden** einen Durchgang hinzu oder senken Sie ihre Geschwindigkeit. Prüfen Sie
den Fokus: Beim Schneiden zählt er noch mehr.

**Eine Meldung spricht von „G-Code veraltet“, oder die Schaltfläche zeigt „G-Code neu berechnen“.**
Sie haben seit der letzten Berechnung die Zeichnung oder eine Einstellung geändert. Öffnen Sie
**Gravieren**: Der G-Code wird dort von selbst neu berechnet. Keine Sorge: Ein G-Code, der nicht mehr zur
Zeichnung passt, wird nie an den Lasergravierer gesendet.

**Ich finde einen Befehl nicht.**
Drücken Sie **F3** und tippen Sie ein paar Buchstaben seines Namens: Die Liste sagt, wo er ist, und nennt
sein Tastenkürzel.

**Ich brauche mehr Details.**
Die vollständige Hilfe öffnet sich mit der Taste **F1** in Ihrem Browser: Jeder Reiter und jedes Werkzeug
ist dort beschrieben.
