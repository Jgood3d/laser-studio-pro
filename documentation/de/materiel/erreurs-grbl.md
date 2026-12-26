# GRBL-Fehler und -Alarme

Der Lasergravierer antwortet auf jede Zeile, die Laser Studio Pro ihm sendet. Wenn etwas nicht stimmt, antwortet
er mit einem Code: `error:N` (eine abgelehnte Zeile) oder `ALARM:N` (die Maschine geht in einen sicheren
Zustand). Diese Seite sagt, was jeder Code bedeutet und was zu tun ist.

Die folgenden Codes sind die von **GRBL 1.1**, der Version der meisten Diodengravierer. Varianten (grblHAL,
ESP32-Platinen, eigene Firmware mancher Hersteller) behalten meist dieselben Nummern, können aber weitere
hinzufügen: Im Zweifel gilt das Handbuch des Herstellers.

## Wo sehen Sie die Meldung?

- Im Schritt **Gravieren**, unterer Bereich, Reiter **Konsole / G-Code**: Jede Antwort des Lasergravierers steht
  dort. Ein Fehler während einer Gravur erscheint als `!!! ERREUR GRBL : error:N` (diese Konsolenzeile ist in
  jeder Sprache französisch).
- Das Statusabzeichen oben im Fenster und der Bereich **Lasergravierer** zeigen **Alarm**, wenn der Lasergravierer im
  Alarm ist.
- **Hilfe › Diagnoseprotokoll…** zeichnet Verbindungen und Fehler auf, zum Beilegen zu einer
  [Hilfeanfrage](../obtenir-de-l-aide.md).

## Was Laser Studio Pro macht

**Ein Fehler (`error:N`) während einer Gravur** stoppt den Auftrag: Laser Studio Pro pausiert den Lasergravierer
und setzt ihn dann zurück, damit er die schon gesendeten Zeilen nicht ausführt (der Lasergravierer hält einen
kleinen Vorrat an Zeilen im Voraus). Die Meldung `>>> GRBL-Fehler: Maschine gestoppt` steht dazu in der
Konsole. Die Position des Kopfes kann dann verloren sein: Vor der nächsten Gravur wird eine neue
Referenzfahrt angeboten, und **Auftrag fortsetzen** (oder **F8**) setzt am Haltepunkt fort
([Während der Gravur](../guide/pendant-la-gravure.md)).

**Ein Alarm (`ALARM:N`)** sperrt den Lasergravierer: Er verweigert jede Bewegung und jeden G-Code, bis er entsperrt
ist. Auch Laser Studio Pro verweigert dann das Senden eines Auftrags oder das Bewegen des Kopfes, und der
Block **Start** von **Gravieren** bietet **Entsperren** (der Befehl `$X`) und dann **Referenzfahrt** an. Das
Entsperren bleibt immer eine bewusste Handlung: Ein Alarm kann ein echtes mechanisches Problem melden.
**Sehen Sie sich die Maschine an, bevor Sie entsperren.**

Laser Studio Pro vermeidet manche Fehler auch, bevor sie auftreten: Hat Ihr Lasergravierer zum Beispiel keine
Referenzfahrt (`$22=0`), ist das Kästchen **$H einbeziehen (Referenzfahrt am Start)** abgehakt und
ausgegraut, damit GRBL den Auftrag nicht mit `error:5` ablehnt.

## Die Alarme

| Code | Was er bedeutet | Was zu tun ist |
|---|---|---|
| `ALARM:1` | **Endschalter berührt** während einer Bewegung (Hardware-Grenzen). Die Position ist wahrscheinlich verloren. | Prüfen Sie, dass nichts den Kopf blockiert und dass der Auftrag auf die Arbeitsfläche passt, dann **Entsperren** und erneut Referenzfahrt. |
| `ALARM:2` | **Software-Grenzen**: Die verlangte Bewegung verlässt die dem Lasergravierer bekannte Arbeitsfläche. Die Position bleibt erhalten. | Der Auftrag ragt über die Arbeitsfläche hinaus: Prüfen Sie seine Position in **Gravieren** und die Größe der Arbeitsfläche in den **Lasergravierer-Einstellungen**. Dann **Entsperren**. |
| `ALARM:3` | **Zurücksetzen während einer Bewegung** (Not-Halt, Reset). Die Position ist wahrscheinlich verloren. | Normal nach einem **Not-Halt (F9)**. **Entsperren**, dann Referenzfahrt, dann bei Bedarf **Auftrag fortsetzen**. |
| `ALARM:4` | Sonde: Sie war zu Beginn nicht im erwarteten Zustand. | Betrifft Maschinen mit Sonde (selten bei einem Lasergravierer). Prüfen Sie die Sonde und ihre Verkabelung. |
| `ALARM:5` | Sonde: Sie hat im vorgesehenen Weg nichts berührt. | Wie oben. |
| `ALARM:6` | Referenzfahrt durch ein Zurücksetzen unterbrochen. | Starten Sie die Referenzfahrt erneut, ohne sie zu unterbrechen. |
| `ALARM:7` | Referenzfahrt unterbrochen: Sicherheitstür offen. | Schließen Sie Deckel oder Tür und starten Sie die Referenzfahrt erneut. |
| `ALARM:8` | Referenzfahrt: Der Kopf konnte sich nicht vom Endschalter lösen. | Prüfen Sie den Schalter und sein Kabel. Die Einstellung `$27` (Rückzugsweg) ist vielleicht zu klein. |
| `ALARM:9` | Referenzfahrt: **Endschalter nicht gefunden** innerhalb des Suchwegs. | Prüfen Sie die Schalter und ihre Kabel. Ein Lasergravierer **ohne Endschalter** kann keine Referenzfahrt: Deaktivieren Sie sie (siehe [Den Lasergravierer einrichten](../guide/regler-le-graveur.md), § 3.3). |

## Die häufigsten Fehler

| Code | Was er bedeutet | Was zu tun ist |
|---|---|---|
| `error:1` | Eine Zeile beginnt nicht mit einem Befehlsbuchstaben. | Oft ein G-Code aus einem anderen Programm oder in die Konsole getippter Text. Prüfen Sie die Datei; bei einem G-Code von Laser Studio Pro berechnen Sie ihn neu. |
| `error:2` | Zahl falsch geschrieben oder fehlend. | Wie oben. |
| `error:3` | `$`-Befehl, den dieser Lasergravierer nicht kennt. | Der in die Konsole getippte Befehl existiert auf dieser Firmware nicht. |
| `error:5` | **Referenzfahrt deaktiviert** auf diesem Lasergravierer (`$22=0`), aber eine Referenzfahrt (`$H`) wurde verlangt. | Haken Sie **$H einbeziehen** unter **Datei › Einstellungen… › GRBL-Konfiguration** ab oder aktivieren Sie die Referenzfahrt (`$22=1`), wenn die Maschine Endschalter hat. |
| `error:8` | `$`-Befehl abgelehnt: Der Lasergravierer ist nicht im Ruhezustand (Gravur läuft, Pause). | Warten Sie das Ende des Auftrags ab oder stoppen Sie ihn, bevor Sie Einstellungen lesen oder schreiben. |
| `error:9` | **G-Code abgelehnt: Der Lasergravierer ist im Alarm** (oder in einer manuellen Bewegung). | **Entsperren** oder Referenzfahrt, dann erneut starten. |
| `error:15` | Manuelle Bewegung über die Grenzen der Arbeitsfläche hinaus. | Bewegen Sie den Kopf weniger weit oder führen Sie eine Referenzfahrt aus, damit der Lasergravierer seine Position kennt. |
| `error:20` | G-Code-Befehl nicht unterstützt. | Oft ein G-Code für eine andere Maschine (Fräse, 3D-Drucker). |
| `error:22` | Vorschub (`F`) nicht festgelegt. | Unvollständige G-Code-Datei: Berechnen Sie sie neu oder fügen Sie eine Geschwindigkeit hinzu. |
| `error:33` | Ungültiges Bewegungsziel (oft ein schlecht definierter Bogen). | Berechnen Sie den G-Code neu; stammt die Datei von anderswo, erstellen Sie sie in ihrem Ursprungsprogramm neu. |

## Weitere Fehlercodes

Sie treten bei einem von Laser Studio Pro erzeugten G-Code selten auf. Meist deuten sie auf eine Datei aus
einem anderen Programm, einen von Hand getippten Befehl oder eine Einstellung der Platine hin.

| Code | Was er bedeutet |
|---|---|
| `error:4` | Negativer Wert, wo nur ein positiver erlaubt ist. |
| `error:6` | Schrittimpuls des Motors zu kurz (`$0` unter 3 µs). |
| `error:7` | Der Speicher der Platine (EEPROM) konnte nicht gelesen werden: Einstellungen auf Standardwerte zurückgesetzt. Lesen und prüfen Sie die Konfiguration erneut (**Von Maschine lesen**). |
| `error:10` | Software-Grenzen ohne aktivierte Referenzfahrt unmöglich. |
| `error:11` | Zeile zu lang. |
| `error:12` | Schrittrate zu hoch (über 30 kHz): Geschwindigkeit zu hoch für diese Einstellung. |
| `error:13` | Sicherheitstür offen. |
| `error:14` | Start- oder Build-Infozeile zu lang für den Speicher. |
| `error:16` | Fehlerhaft geformter Befehl für eine manuelle Bewegung. |
| `error:17` | Lasermodus unmöglich: Der Leistungsausgang (PWM) ist nicht verfügbar. |
| `error:21` | Zwei unverträgliche Befehle in derselben Zeile. |
| `error:23` | Ganzzahliger Wert erwartet. |
| `error:24` | Zwei Befehle, die beide Achsen brauchen, in derselben Zeile. |
| `error:25` | Dasselbe Wort in einer Zeile wiederholt. |
| `error:26` | Achsen erwartet, aber fehlend. |
| `error:27` | Ungültige Zeilennummer. |
| `error:28` | Ein vom Befehl verlangter Wert fehlt. |
| `error:29` | Arbeitskoordinatensystem G59.x nicht unterstützt. |
| `error:30` | G53 ist nur mit G0 und G1 erlaubt. |
| `error:31` | Achsen vorhanden ohne einen Befehl, der sie nutzt. |
| `error:32` | Bogen ohne Achse in der gewählten Ebene. |
| `error:34` | Ungültiger Bogenradius. |
| `error:35` | Bogen ohne Versatz in der gewählten Ebene. |
| `error:36` | Werte vorhanden, aber in der Zeile ungenutzt. |
| `error:37` | Werkzeuglängenkorrektur nicht der richtigen Achse zugewiesen. |
| `error:38` | Werkzeugnummer zu groß. |

## Der Lasergravierer antwortet überhaupt nicht?

Das ist kein GRBL-Code: Das Abzeichen zeigt **Reagiert nicht**, oder die Verbindung scheitert. Siehe
[Kompatible Lasergravierer](graveurs-compatibles.md#tester-son-graveur) (Port, Verbindungsgeschwindigkeit, ein
anderes Programm am Port) und [Es funktioniert nicht – was tun?](../guide/depannage.md).

*Quelle der Codes: die öffentliche Dokumentation von GRBL 1.1 (Projekt gnea/grbl, Dateien
`error_codes_en_US.csv` und `alarm_codes_en_US.csv`), mit eigenen Worten wiedergegeben.*
