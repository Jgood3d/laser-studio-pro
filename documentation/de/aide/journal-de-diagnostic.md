# Das Diagnoseprotokoll

Wenn etwas nicht funktioniert (der Gravierer verbindet sich nicht, eine Gravur bricht ab, das Programm
startet schlecht), zeigt das **Diagnoseprotokoll**, was passiert ist. Einer Hilfeanfrage beigefügt, spart es
viel Zeit.

## Öffnen und senden

1. Öffnen Sie **Hilfe › Diagnoseprotokoll…**, möglichst direkt nach dem Problem, ohne Laser Studio Pro
   dazwischen zu schließen.
2. Klicken Sie auf **Kopieren**: Unten erscheint „Protokoll kopiert: Fügen Sie es in Ihre Nachricht ein.“
3. Fügen Sie den Text in Ihre Nachricht an den Support ein (siehe [Hilfe erhalten](../obtenir-de-l-aide.md)).

**Aktualisieren** liest das Protokoll neu (zum Beispiel nach einem neuen Verbindungsversuch), **Schließen**
schließt das Fenster. Das Protokoll öffnet sich bei seinen letzten Zeilen.

## Was es enthält

Oben Ihre Installation:

- die Version von Laser Studio Pro;
- das System, die Version von Python, Qt und PyQt;
- die Art der Installation (eigenständige Programmdatei oder Quellen und Python-Paket);
- den Programmordner (Zeile „Programme“) und den **Datenordner** (Zeile „Données“): Dort liegen die
  automatische Sicherung, die Warteschlange, der Gravurverlauf und die [Makros](macros.md);
- die Systemsprache und die aktiven Startoptionen.

Das Protokoll selbst ist teilweise auf Französisch geschrieben, unabhängig von der Sprache der Oberfläche:
Der Support liest es.

Dann die letzten Meldungen der Sitzung (höchstens die letzten 3 000 Zeilen): der Start des Programms, die
Verbindungsversuche zum Gravierer und seine Antworten, die Warteschlange, das Senden des G-Codes, die
Unterbrechungen der seriellen Schnittstelle.

Es enthält weder Ihre Zeichnungen noch Ihre Dateien. Persönliche Daten, die manche Gravierer beim Verbinden
senden (WLAN-Passwort und -Name, IP- und MAC-Adressen), und Ihr Benutzername in Dateipfaden werden durch
Sternchen ersetzt.

Das Protokoll bleibt im Speicher: Es beginnt bei jedem Start von Laser Studio Pro von vorn. Kopieren Sie es
also **vor** dem Beenden des Programms.

## Nach einem Fehler oder Absturz

Tritt ein unerwarteter Fehler auf, läuft Laser Studio Pro weiter und zeigt ein Fenster **Unerwarteter
Fehler**, ohne Ihre Arbeit zu blockieren: Speichern Sie Ihr Projekt vorsichtshalber, klicken Sie dann auf
**Bericht kopieren** und fügen Sie ihn in Ihre Nachricht an den Support ein. Die Schaltfläche
**Diagnoseprotokoll…** öffnet das vollständige Protokoll. Folgen mehrere Fehler aufeinander, erscheint nur
ein Fenster.

Wurde Laser Studio Pro abrupt beendet, meldet ein Fenster dies beim nächsten Start, mit derselben
Schaltfläche **Bericht kopieren**.

Auch ohne das ausführliche Protokoll bleiben zwei Dateien im **Datenordner** (Zeile „Données“ des
Protokolls) von einem Start zum nächsten erhalten:

- `errors.log`: die Warnungen und Fehler, ohne persönliche Daten; sie wird nie größer als 1 MB, und die
  drei vorherigen werden aufbewahrt (`errors.log.1` bis `errors.log.3`);
- `crash_trace.previous.log`: was beim letzten Absturz aufgezeichnet wurde, Ihr Benutzername ausgeblendet
  (`crash_trace.log` für die laufende Sitzung).

Wenn der Support Sie darum bittet, hängen Sie sie an Ihre Nachricht an.

## Das ausführliche Protokoll

Bei einem schwierigen Problem kann der Support Sie um das ausführliche Protokoll bitten. Starten Sie Laser
Studio Pro mit der Umgebungsvariablen `LASER_STUDIO_DEBUG=1`, zum Beispiel aus einem Terminal unter Linux:

```bash
LASER_STUDIO_DEBUG=1 laser-studio-pro
```

Die Meldungen erscheinen dann auch im Terminal, und eine Datei `gravure_debug.log` im Datenordner speichert
zusätzlich jede an den Gravierer gesendete Zeile und jede seiner Antworten. Diese Datei wird bei jedem Start
neu geschrieben. Die Zeile „Options“ des Diagnoseprotokolls zeigt `LASER_STUDIO_DEBUG`, wenn dieser Modus
aktiv ist.

Diese Datei kann lang sein: Senden Sie sie lieber als Anhang, statt sie in die Nachricht einzufügen, und
lesen Sie sie vor dem Teilen durch.
