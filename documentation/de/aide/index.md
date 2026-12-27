# Laser Studio Pro

Laser Studio Pro ist mehr als ein Gravierprogramm: Es ist ein echtes **Kreativstudio**. Sie bereiten Ihre
Bilder vor, zeichnen oder importieren Ihre Formen, erstellen schnittfertige Gegenstände (Boxen, Puzzles,
Weihnachtskugeln, Schlüsselanhänger…) und steuern dann Ihren Lasergravierer bis zum fertigen Werkstück.

Im Programm öffnet sich diese Hilfe in Ihrem Browser mit der Taste **F1** oder über das Menü
**Hilfe › Dokumentation**.

Beim ersten Start bietet das Fenster **Erste Schritte** vier Schritte an: Maschine im Katalog wählen,
verbinden, Referenzfahrt ausführen und eine Umrissfahrt ausprobieren. Jeder Schritt erhält ein Häkchen,
wenn er erledigt ist. Das Fenster erscheint wieder, solange „Beim Start anzeigen“ angehakt bleibt, und
öffnet sich auch über **Hilfe › Erste Schritte**.

Um eine Frage zu stellen, Ihre Gravuren zu teilen oder das Projekt zu unterstützen, fasst **Hilfe › Über
und Unterstützung** die E-Mail-Adresse des Supports, den QR-Code der WhatsApp-Community (mit dem Telefon zu
scannen, oder sein Link zum Anklicken am Computer) und die ko-fi-Seite zusammen.

## ⚠ Sicherheitshinweis

> **Ein Lasergravierer ist eine gefährliche Maschine, die nie unbeaufsichtigt laufen darf.**
>
> - Bleiben Sie während des ganzen Auftrags neben der Maschine: Eine Flamme kann innerhalb von Sekunden
>   entstehen. Halten Sie einen Feuerlöscher bereit.
> - Tragen Sie eine Schutzbrille, die zur Wellenlänge Ihres Lasers passt, und lassen Sie auch die
>   Personen in Ihrer Nähe eine tragen.
> - Lüften Sie oder saugen Sie den Rauch ab. Gravieren Sie nie PVC oder Vinyl: Sie setzen giftige,
>   ätzende Gase frei.
> - Prüfen Sie den Weg im Reiter *Gravieren*, bevor Sie einen Auftrag starten.
>
> Für die an die Maschine gesendeten Dateien ist allein der Benutzer verantwortlich.

## Inhalt

**Gut anfangen**

- [Rundgang durch die Oberfläche](../interface.md): was Sie auf dem Bildschirm sehen
- [Einstieg](../guide/index.md): Sicherheit, erster Start, Gravierer einrichten, erste Projekte Schritt
  für Schritt
- [Glossar](../glossaire.md): die Begriffe des Lasers und des Programms

**Einen Auftrag vorbereiten**

- [Wie Sie ein Bild gravieren](graver-une-image.md): Foto, Zeichnung
- [Wie Sie mit einem Vektorbild gravieren oder schneiden](graver-decouper-vectoriel.md): der
  Vektoreditor und alle seine Befehle
- [Vektorbilder](images-vectorielles.md): Was ist ein Vektor?
- [Die Werkzeuge](outils.md): Bibliothek, Generatoren, Serie, Verschachtelung…

**Einstellen und gravieren**

- [Ebenen und Materialien verstehen](calques-et-materiaux.md)
- [Die verschiedenen Graviermodi verstehen](modes-de-gravure.md): konstante oder variable Leistung,
  Überfahren
- [Der Schritt Konfigurieren](../reference/configurer.md), [Der Schritt Gravieren](../reference/graver.md)
  und [Einstellungen](../reference/parametres.md)
- [Die Kamera](camera.md), [Makros](macros.md) und [Gravierer parallel](graveuses-en-parallele.md)

**Wenn etwas schiefgeht**

- [Diagnoseprotokoll](journal-de-diagnostic.md), [GRBL-Fehler und -Alarme](../materiel/erreurs-grbl.md)
  und [Häufige Fragen](../faq.md)

## Erste Schritte

1. **Verbinden Sie den Gravierer**: USB-Kabel einstecken, Gravierer einschalten, dann im Schritt
   *Gravieren* auf **Verbinden** klicken; danach die **Referenzfahrt** (Homing, die Rückkehr des Kopfes zu
   seinem Ausgangspunkt) ausführen, wenn Ihre Maschine Endschalter hat.
2. **Bringen Sie Ihre Arbeit auf die Arbeitsfläche**, im Schritt *Vorbereiten*: ein Foto, eine SVG- oder
   DXF-Zeichnung importieren, mit einer Vorlage beginnen oder direkt zeichnen.
3. **Sagen Sie dem Laser, was er tun soll**: Jedes Element liegt auf einer Ebene (Gravur, Markierung,
   Schnitt), deren Geschwindigkeit und Leistung der Schritt *Konfigurieren* nach Ihrem Material einstellt.
4. **Prüfen Sie die Vorschau** im Schritt *Gravieren*: Der G-Code (die an den Gravierer gesendeten
   Anweisungen) wird automatisch berechnet.
5. **Fahren Sie den Rahmen ab** (**F6**), um zu sehen, wo der Laser entlangfährt, dann **starten** Sie die
   Arbeit und bleiben Sie in der Nähe.

Wenn das USB-Kabel abgezogen wird, wechselt das Abzeichen zu „Lasergravierer getrennt“: Stecken Sie es
wieder ein, verbinden Sie neu und führen Sie erneut eine Referenzfahrt aus. Wird der Lasergravierer
ausgeschaltet, während das Kabel eingesteckt bleibt, zeigt er „Reagiert nicht“ und die Befehle sind
ausgegraut; alles kommt zurück, sobald der Lasergravierer wieder eingeschaltet ist, aber die Referenzfahrt muss
wiederholt werden, da die Position nicht mehr zuverlässig ist.

Wählen Sie neben dem Port die **Geschwindigkeit** der Verbindung in Baud: 115.200 passt für die meisten
Lasergravierer, andere verlangen 250.000 oder einen älteren Wert (9.600 bis 57.600). Wählen Sie ihn in der Liste
oder tippen Sie einen anderen; der zuletzt funktionierende wird gespeichert.

Bei der Verbindung wartet das Programm bis zu 10 Sekunden auf eine Antwort des Lasergravierers, ohne ihn neu zu
starten. Antwortet er nicht, prüfen Sie den Port, die Geschwindigkeit und dass kein anderes Programm
(LightBurn, LaserGRBL…) diesen Port nutzt.

Wenn etwas schiefgeht, zeigt **Hilfe › Diagnoseprotokoll…** Ihre Installation, den Start des Programms und
die Verbindungsversuche zum Lasergravierer: Klicken Sie auf **Kopieren** und fügen Sie den Text in Ihre
Nachricht an den Support ein. Er enthält weder Ihre Zeichnungen noch Ihre Dateien.

Die folgenden Abschnitte erklären die Begriffe, die das Programm verwendet.

## Die drei Arbeitsweisen eines Lasers

Jeder Laserauftrag beruht auf drei Vorgängen.

**Gravieren**: Der Laser tastet eine Fläche Zeile für Zeile ab und dunkelt das Material ab oder vertieft
es. So geben Sie ein Foto, ein gefülltes Logo oder einen gefüllten Text wieder.

**Schneiden**: Der Laser folgt einem Umriss, langsam und mit viel Leistung, in einem oder mehreren
Durchgängen, bis er das Material durchtrennt. Das löst das Teil aus der Platte.

**Markieren**: Der Laser folgt ebenfalls einem Umriss, aber mit wenig Leistung. Er hinterlässt eine feine
Linie auf der Oberfläche, ohne durchzugehen: dekorativer Umriss, Montagemarke, Falzlinie…

## Die Ebenen

In Laser Studio Pro werden diese drei Vorgänge durch **Ebenen** ausgeführt. Jedes Element Ihres Auftrags
liegt auf einer Ebene, und die Ebene sagt dem Laser, wie er es behandeln soll.

Drei Basisebenen gibt es immer: **Gravur**, **Schneiden** und **Markierung**. Sie lassen sich nicht
löschen (Sie deaktivieren sie, wenn sie nicht gebraucht werden). Sie können weitere hinzufügen, zum
Beispiel zwei Gravuren, eine dunkler als die andere.

Jede Ebene hat ihre Einstellungen im Reiter *Konfigurieren*. Die Liste zeigt das Wesentliche; der rechte
Bereich zeigt die übrigen Einstellungen der ausgewählten Ebene, nur die in ihrem Modus genutzten (klicken
Sie auf eine Zeile, um sie auszuwählen):

![Der Reiter Konfigurieren](images/onglet-calques.jpg)

| Einstellung       | Rolle |
|-------------------|------|
| Modus             | *Gefüllte Gravur*, *Schneiden* oder *Markierung (Kontur)* |
| Leistung (%)      | Stärke des Lasers. Je höher, desto tiefer die Spur |
| Geschwindigkeit (mm/min) | Geschwindigkeit des Kopfes. Je langsamer, desto mehr erhitzt der Laser das Material |
| Durchgänge        | Wie oft der Auftrag wiederholt wird, nützlich zum Schneiden von dickem Material |
| Aktiv             | Eine nicht angehakte Ebene wird nicht an den Lasergravierer gesendet |
| Linienabstand     | Bereich, gefüllte Gravur: Abstand zwischen zwei Gravurlinien (siehe unten) |
| Overscan          | Bereich, gefüllte Gravur: Der Kopf fährt etwas über die Zeichnung hinaus, um mit konstanter Geschwindigkeit zu gravieren |
| Laserbefehl       | Bereich: *M3 konstant*, *M4 dynamisch* oder *Auto* (siehe unten) |

**Die Füllung.** Bei der gefüllten Gravur wird die Fläche mit parallelen Linien bedeckt. Der
*Füllschritt* ist der Abstand zwischen diesen Linien: zu groß, und man sieht Streifen; zu klein, und man
verbrennt das Material und der Auftrag dauert länger. Er kann an die Größe des Laserpunkts gebunden werden:
Dann aktualisiert er sich von selbst, wenn Sie Linse oder Fokus wechseln.

**Konstante oder angepasste Leistung.** Im Modus *M3 konstant* behält der Laser immer dieselbe Leistung.
Im Modus *M4 dynamisch* passt er seine Leistung an die tatsächliche Geschwindigkeit des Kopfes an: In den
Ecken, wo der Kopf langsamer wird, erhitzt er weniger, was verbrannte Stellen vermeidet. *Auto* verwendet
die unter **Datei › Einstellungen › GRBL-Konfiguration** getroffene Wahl.

**Die Reihenfolge der Ebenen** zählt: Sie laufen von oben nach unten. Legen Sie den Schnitt ans Ende,
damit sich das Teil während der Gravur nicht bewegt.

Weiterführend: [Ebenen und Materialien verstehen](calques-et-materiaux.md) und
[Die Graviermodi verstehen](modes-de-gravure.md).

## Die drei Hauptreiter { #les-trois-onglets-principaux }

Die drei Reiter sind Schaltflächen in der Kopfzeile oben im Fenster. In derselben Zeile rechts eine kleine
Werkzeugleiste: **Projekt öffnen**, **Gravurzeit schätzen**, dann **Vollbild** (F11). Der G-Code wird von
selbst berechnet, wenn Sie **Gravieren** öffnen; um ihn von Hand zu starten: Menü *Job* › *G-Code
erzeugen* (F5). Der Rest steht in den Menüs (die Zeitschätzung und die **Warteschlange** sind auch im Menü
*Job*) und in der Suche (F3). Rechtsklick auf die Leiste: **Werkzeugleiste anpassen…**, um dort die Symbole
Ihrer Wahl abzulegen. Ab fünf landen die nächsten im Menü **…** am Ende der Leiste. Eine bereits angepasste
Leiste behält ihre Symbole.

**Vorbereiten**: der Editor. Importieren Sie eine SVG- oder DXF-Datei oder ein Bild (Foto, Zeichnung,
Logo), fügen Sie Text und Formen hinzu, ordnen Sie alles auf der Arbeitsfläche an und weisen Sie dann jedes
Element einer Gravur-, Schnitt- oder Markierungsebene zu. Siehe
[Wie Sie mit einem Vektorbild gravieren oder schneiden](graver-decouper-vectoriel.md) und
[Wie Sie ein Bild gravieren](graver-une-image.md); um zu verstehen, was eine Vektorzeichnung ist, lesen Sie
die Seite [Vektorbilder](images-vectorielles.md). Über der Zeichnung folgt die Bearbeitungsleiste dem
ausgewählten Objekt; rechts bleiben der Zoom (**−** und **+**), der Schalter **Laseransicht**, die Liste
**Material** und das Menü **Ansicht** (Kamera-Hintergrund, Fangen) immer sichtbar.

Die Liste **Material** von **Vorbereiten** ist dieselbe wie die Liste **Materialprofil** von
**Konfigurieren**: Ein Material an einer Stelle zu wählen, wählt es auch an der anderen und überträgt seine
Einstellungen auf die Ebenen. Die Arbeitsfläche von **Vorbereiten** bleibt neutral; die Vorschau von
**Gravieren** zeigt die Gravur in den Farben des Materials (das steht in ihrem Rahmen **Anzeige**), und die
Bilder, die Sie nie bearbeitet haben, erhalten die **Bildvoreinstellung**, die es vorschlägt, wie die
danach importierten. Das Material wird im Projekt gespeichert und beim nächsten Start wiedergefunden.

**Konfigurieren**: Verwaltung der Ebenen und **Materialprofile**. Ein Materialprofil (Holz, Bambus, Leder,
Glas, Schiefer…) fasst die Einstellungen aller Ebenen für dieses Material zusammen. Erstellen Sie ein Profil
pro Material, stellen Sie jede Ebene ein, und dann genügt es, das Material zu wählen, um die richtigen
Einstellungen wiederzufinden. Profile lassen sich exportieren und importieren, um sie zu teilen. Siehe
[Ebenen und Materialien verstehen](calques-et-materiaux.md).

**Gravieren**: die Vorschau des erzeugten G-Codes, die Position des Auftrags auf der Arbeitsfläche und die
geschätzte Dauer, vor dem Start der Gravur. Die Legende der Vorschau (Bewegungen, gravierte Linien,
Segmente jeder Ebene) steht im Rahmen **Anzeige** der rechten Spalte.

Oben in der rechten Spalte hat der Block **Start** eine einzige Schaltfläche, deren Text sagt, was noch zu
tun ist: **Verbinden**, **Referenzfahrt** (nur wenn die Maschine sie unterstützt und sie noch nicht
ausgeführt wurde), **G-Code berechnen**, **Umriss fahren**, dann **Starten**; während einer Gravur **Pause**
oder **Fortsetzen**, und **Entsperren** bei einem Alarm. Sie macht genau dasselbe wie die Schaltflächen
des unteren Bereichs, mit derselben Sicherheitsbestätigung vor dem Start. Im Schritt **Umriss fahren**
dient die kleine Schaltfläche **Ohne Umriss starten** dazu, ein schon platziertes Werkstück noch einmal zu
gravieren. Im Schritt **Referenzfahrt** sendet die kleine Schaltfläche **Referenzfahrt überspringen**
nichts an den Lasergravierer und geht zum nächsten Schritt: Ohne Referenzfahrt ist der Nullpunkt des Auftrags
die Position des Kopfes beim Einschalten des Lasergravierers oder die mit **Ursprung hier setzen** festgelegte
(Rahmen *Aufträge*). Diese Wahl gilt bis zur Trennung, bis zu einem Alarm oder einem Positionsverlust;
danach wird die Referenzfahrt wieder verlangt. Die Umrissfahrt wird wieder verlangt, sobald sich die
Position des Auftrags oder der G-Code ändern. Wenn sie ihre Rolle wechselt (außer bei **Pause**), bleibt
die Schaltfläche einen kurzen Moment inaktiv, damit ein Doppelklick nichts weiter auslöst; und ein Klick
macht immer nur das, was die Schaltfläche im Moment des Klicks anzeigte.

Der G-Code wird von selbst berechnet, wenn die Seite **Gravieren** angezeigt wird und er fehlt oder nicht
mehr zur Zeichnung passt, dann einen kurzen Moment nach jeder Änderung (Zeichnung, Ebenen, Einstellungen,
Position). Diese Berechnung füllt nur die Vorschau: Sie fährt nie einen Umriss ab, sendet nichts und bewegt
nichts. Wer ohne Änderung zu **Gravieren** zurückkehrt, löst keine neue Berechnung aus, und ein importierter
oder von Hand bearbeiteter G-Code wird nie ersetzt. Während der Berechnung stoppt **Abbrechen** sie sofort
und behält den vorherigen G-Code; sie startet dann erst bei der nächsten Änderung wieder. Die Berechnung
startet unabhängig von ihrer Dauer, auch für ein großes Foto: Der Fortschrittsbalken verfolgt sie. Während
einer Gravur wird nichts von selbst berechnet. Ein unterbrochener Auftrag, der auf seine Fortsetzung wartet,
verhindert die Berechnung nicht: Das Fortsetzen behält den G-Code so, wie er gesendet wurde. Eine Frage der
Berechnung (Geschwindigkeit über dem Grenzwert, doppelte Pfade) erscheint im Block, statt ein Fenster zu
öffnen: Die Schaltfläche der Berechnung stellt sie; Ihre Antwort gilt dann für dieselbe Situation, bis Sie
das Programm schließen. Eine leere Zeichnung zeigt **Nichts zu gravieren**.

Ein veralteter G-Code (Zeichnung oder Einstellungen haben sich seit seiner Berechnung geändert) oder ein
gerade berechneter wird nie an den Lasergravierer gesendet, weder über die Schaltfläche noch über das Menü, die
Warteschlange, **Letzten Job wiederholen** oder den Compagnon. Nur das Fortsetzen eines unterbrochenen
Auftrags (**F8**, **Auftrag fortsetzen**) sendet den G-Code erneut so, wie er gesendet wurde: Ein neu
berechneter G-Code hätte den Haltepunkt nicht mehr in derselben Zeile.

Nach einem Alarm, einem Not-Halt oder einem Stromausfall mitten in einer Gravur führt der Block in der
Reihenfolge, die die Sicherheit verlangt, zum Fortsetzen: **Entsperren**, wenn ein Alarm vorliegt,
**Referenzfahrt**, wenn die Position verloren ist (hier Pflicht: ohne sie würde das Ende des Auftrags
versetzt graviert; eine vor dem Vorfall übersprungene Referenzfahrt wird erneut verlangt), dann **Auftrag
fortsetzen**, das genau dasselbe macht wie **F8** (Fortsetzen am Haltepunkt, mit Bestätigung und Countdown).
Solange das Fortsetzen nicht möglich ist, erinnert ein Hinweis daran, dass ein Auftrag wartet. Die kleine
Schaltfläche **Fortsetzen verwerfen** bringt den Block zur normalen Abfolge zurück, ohne etwas zu senden,
wieder mit **Referenzfahrt überspringen**; das Fortsetzen bleibt mit **F8** möglich, bis der nächste Auftrag
gesendet wird.

Wenn Sie nach dem Stopp eine Einstellung ändern (Helligkeit eines Bildes, Leistung einer Ebene,
Position…), wird der G-Code wie gewohnt neu berechnet und die große Schaltfläche kehrt zur normalen Abfolge
zurück (**Umriss fahren**, **Starten**): eine neue Gravur von vorn, mit Ihren neuen Einstellungen.
**Auftrag fortsetzen** wird direkt darunter weiter angeboten, mit einem Satz, der daran erinnert: Es setzt
am Haltepunkt mit den vorherigen Einstellungen fort. Die neue Gravur zu starten verwirft das Fortsetzen der
alten.

Wenn nichts gesendet werden kann, sagt der Block warum: Lasergravierer nicht verbunden, im Alarm oder beschäftigt,
oder G-Code **neu zu berechnen**, weil sich Zeichnung oder Einstellungen seit der Berechnung geändert
haben. Wenn die Berechnung stoppt (nichts zu gravieren, Objekte auf einer deaktivierten Ebene, Overscan, der
über die Arbeitsfläche hinausginge), steht der Grund rot im Block (die Seite **Gravieren** öffnet sich, wenn
Sie die Berechnung von einer anderen Seite aus gestartet haben), mit einer Schaltfläche zu der Seite, auf
der Sie ihn beheben können (*Vorbereiten*, *Konfigurieren* oder *GRBL-Konfiguration*); er bleibt auch in der
Statusleiste und im Protokoll und verschwindet bei der nächsten Berechnung oder sobald sich Zeichnung oder
Einstellungen ändern. Sicherheitsfragen (Geschwindigkeit über dem Grenzwert der Maschine, Bestätigung und
Countdown vor dem Senden) bleiben Fenster.

Weitere Reiter öffnen sich über das Menü *Werkzeuge* und schließen sich mit ihrem Kreuz:
*Bildvektorisierung* (ein Bild wird zu einer Vektorzeichnung), *Farbtrennung / Glas* und *Reliefgravur*. Siehe auch
[Die Bildvektorisierung](../reference/vectorisation.md),
[Die Farbtrennung / Glas](../reference/separation-couleur-verre.md) und
[Die Reliefgravur](../reference/gravure-en-relief.md).

**Der untere Bereich**, wie der von VS Code, erscheint nur im Schritt **Gravieren**: **Lasergravierer**
(Verbindung, Bewegungen des Kopfes, Start und Verfolgung des Auftrags), **Konsole / G-Code** und
**Warteschlange**. Eingeklappt zeigt er nur seine Reiter; ein Klick auf einen davon, **Strg+J** oder ein
Klick auf das Abzeichen des Lasergravierers unten rechts (dort steht sein Zustand: „Bereit“, „Läuft“, „Alarm“…;
bei Gravuren, die in eigenen Reitern gestartet wurden, „1 Gravur läuft“ oder die Anzahl der laufenden
Gravuren, zusätzlich zum Zustand des Lasergravierers des Bereichs, wenn dieser einen anderen hält) klappt ihn
auf und wechselt bei Bedarf zum Schritt **Gravieren**. Er ist beim ersten Wechsel zu **Gravieren**
aufgeklappt und klappt sich von selbst auf, wenn eine Gravur startet, und bei einem Alarm.

## Der G-Code

Wenn alles eingestellt ist, bleibt nur noch, **den G-Code zu erzeugen**: Laser Studio Pro wandelt das Bild
und die Vektorelemente in GRBL-Befehle um, die Sprache, die Ihr Lasergravierer versteht (Bewegungen,
Geschwindigkeit, Leistung). Prüfen Sie vor dem Start des Auftrags den Weg im Reiter *Gravieren*: Sie sehen
dort den Weg des Lasers und die geschätzte Dauer.

Die Schaltfläche **Simulieren** (▶, rechts neben der Vorschau) spielt den Weg des Lasers in etwa fünfzehn
Sekunden ab, in der Reihenfolge der Gravur.

**Umriss fahren** lässt den Kopf um den Auftrag fahren, mit auf 0,5 % eingeschaltetem Laser, um den Weg zu
sehen, ohne das Material zu markieren: das Rechteck, das den ganzen Auftrag enthält (**F6**), oder die
engste Kontur um das, was graviert oder geschnitten wird, Löcher inbegriffen (**Umschalt+F6**, nach dem
Erzeugen des G-Codes). Leuchtet der Punkt nicht, erhöhen Sie **Leistung beim Umriss** in der
*GRBL-Konfiguration* (1 oder 2 %).

**Mitte des Jobs** (der weiße Punkt im Kreis) schaltet den Laser mit derselben Leistung ein, still, in der
Mitte dessen, was graviert oder geschnitten wird, in X und in Y: praktisch, um die Mitte einer runden
Medaille zu finden und das Werkstück dort zu platzieren. Der Laser geht nach 30 Sekunden von selbst aus,
oder mit einem zweiten Klick auf die Schaltfläche.

Fahren Sie mit der Maus über eine Schaltfläche: Ihr Tooltip nennt auch ihr Tastenkürzel.

Sie finden eine Aktion nicht? Drücken Sie **F3** oder **Strg+Umschalt+P** (oder *Hilfe › Aktion suchen…*)
und tippen Sie ein paar Buchstaben ihres Namens, ohne auf Akzente zu achten. Die Liste sagt, wo jede Aktion
ist, und nennt ihr Tastenkürzel; wählen Sie mit den Pfeiltasten, **Enter** führt sie aus, **Esc** schließt.
Eine ausgegraute Aktion ist gerade nicht möglich: Der Grund steht daneben. Was den Lasergravierer bewegt oder
den Laser einschaltet, wird hier nie gestartet: Enter zeigt Ihnen die Schaltfläche, und Sie klicken darauf.

Das Menü **Job** fasst die Tastenkürzel zusammen: **F5** erzeugen, **F6** und **Umschalt+F6** Umriss
abfahren, **Strg+Enter** an den Laser senden, **F7** Pause, **F8** fortsetzen (nach einer Pause oder einem
Stopp), **F9** Not-Halt.

Sobald ein Lasergravierer verbunden ist (USB oder Compagnon), erscheint die rote Schaltfläche **Not-Halt** oben
rechts im Fenster, auf allen drei Seiten. Ein Klick macht genau dasselbe wie **F9**: Der Lasergravierer stoppt
sofort, ebenso die Gravuren in den Verfolgungsreitern. Sie behält immer ihre Größe, egal wie breit das
Fenster ist.

Jede gestartete Gravur hat ihren Reiter, oben neben den Schritten. Sobald es mehr als einen gibt, werden sie
hinter einer einzigen Schaltfläche **Gravuren (N) ▾** zusammengefasst: Ihr Menü listet jede Gravur mit ihrem
Fortschritt auf, und ein Klick öffnet ihren Reiter; das Kreuz neben der Schaltfläche schließt die angezeigte
Gravur.

Während einer Gravur erscheint direkt links daneben eine Schaltfläche **Pause**, ebenfalls auf jeder Seite.
Wie der Not-Halt gilt sie für ALLE laufenden Gravuren, auch die in den Verfolgungsreitern: Ein Klick
pausiert sie alle, und die Schaltfläche wird zu **Fortsetzen**; ein zweiter Klick setzt sie alle fort.
Laufen einige noch und sind andere schon pausiert, zeigt sie **Pause**: Das Pausieren hat Vorrang. Sonst
macht sie nichts (keine Umrissfahrt, kein Start, kein Fortsetzen eines unterbrochenen Auftrags: Das bleibt
Sache des Blocks *Start* und von **F8**). Eine Gravur, die auf einem Compagnon noch nicht begonnen hat,
lässt sich noch nicht pausieren.

Links davon nennt ein Abzeichen den Zustand des Lasergravierers in einem Wort: **Verbunden**, **Graviert** (mit
dem Prozentsatz), **Pausiert**, **Alarm**, **Reagiert nicht**, **Neuverbindung…**, **Referenzfahrt** oder
**Beschäftigt**. Es zeigt auch eine in einem Verfolgungsreiter gestartete Gravur (USB oder Compagnon); bei
mehreren die erste, und sein Tooltip zählt die anderen. Der Tooltip nennt Maschine und Port; ein Klick
öffnet **Gravieren** oder den Reiter der verfolgten Gravur. Es verschwindet, wenn kein Lasergravierer verbunden
ist.

Nach der Bestätigung gibt Ihnen ein **Countdown** von 5 Sekunden Zeit, die Schutzbrille aufzusetzen, mit
einem leisen Piepton pro Sekunde: **Abbrechen** (oder Esc) stoppt alles. Seine Dauer wird in der
*GRBL-Konfiguration* eingestellt (0 zum Ausschalten, zum Beispiel bei einer geschlossenen Maschine).

Während einer Gravur, einer Referenzfahrt oder einer Umrissfahrt bleibt eine rote Schaltfläche **Not-Halt**
in der Werkzeugleiste, auch bei eingeklapptem Bereich Lasergravierer.

Wenn Sie nach dem Erzeugen des G-Codes eine Einstellung ändern, zeigt die Statusleiste **⚠ G-Code
veraltet** (klicken, um neu zu erzeugen), und der alte G-Code wird nicht mehr gesendet, bis er neu berechnet
ist.

In den Einstellungsbereichen scrollt das Mausrad den Bereich: Es ändert ein Feld erst, nachdem Sie hinein
geklickt haben.

Mit der Tastatur springt **Tab** von einem Feld oder einer Schaltfläche zur nächsten: Das Element mit dem
Fokus ist umrandet (bei einem Reiter unterstrichen), und die **Leertaste** aktiviert es.

Stoppt ein Auftrag vor dem Ende (Alarm, Stopp, Stromausfall), startet die grüne Schaltfläche zum
Fortsetzen (**F8**) oder **Auftrag fortsetzen** (Rahmen Aufträge des Bereichs Lasergravierer) ihn dort neu, wo
er angehalten hat, in einem neuen Gravurreiter: Der Kopf kehrt bei ausgeschaltetem Laser genau an den
Haltepunkt zurück und macht dann weiter. Nach einem Stromausfall konnte dieser Punkt nicht zurückgelesen
werden: Die letzten Zeilen vor dem Stopp werden dann noch einmal graviert. Nach einem Alarm (Not-Halt
inbegriffen) führen Sie zuerst eine Referenzfahrt aus oder entsperren den Lasergravierer (`$X`): Das Fortsetzen
erinnert Sie daran, solange es nicht geschehen ist.

Vor dem Senden fasst ein einziges Fenster den Sicherheitshinweis, die zu prüfenden Punkte (riskante Zeilen,
Lasergravierer ohne Referenzfahrt, Überschreiten der Arbeitsfläche) und die Frage zusammen. Erfolge (Projekt
gespeichert, G-Code exportiert, Datei importiert…) erscheinen einfach in der Statusleiste.

Projekte werden mit der Endung **.lsp** gespeichert (Datei › Projekt speichern). **Strg + S** (oder die
Schaltfläche Speichern) speichert ohne Nachfrage in die Projektdatei; der Speicherdialog öffnet sich nur bei
einem noch nie gespeicherten Projekt. Um ein Projekt **umzubenennen**, ändern Sie seinen Namen oben im
Fenster: Strg + S speichert es unter diesem neuen Namen im selben Ordner (die alte Datei bleibt), und
**Enter** im Namen öffnet den Speicherdialog mit diesem vorgeschlagenen Namen, um einen anderen Ordner zu
wählen. Alte .json-Projekte öffnen sich weiterhin; ihre nächste Speicherung schreibt daneben eine .lsp mit
demselben Namen, ohne die alte Datei anzurühren. Ein auf das Fenster gezogenes .lsp-Projekt öffnet sich
direkt, und ein Doppelklick auf eine .lsp im Dateimanager öffnet Laser Studio Pro mit diesem Projekt.

**Strg + Umschalt + S** (Datei › Projekt speichern unter…) wählt einen anderen Namen oder Ordner; Abbrechen
ändert nichts am Projekt. **Strg + N** (Datei › Neues Projekt) beginnt mit einer leeren Arbeitsfläche von
vorn: Die Zeichnung, die Hilfslinien, die Skizzenparameter, der Projektname, die Rückgängig-Schritte und der
erzeugte G-Code werden gelöscht, die Versätze des Auftrags gehen auf null und der Ankerpunkt auf den des
Maschinenprofils zurück; Maschine, Ebenen, Materialien und Reliefeinstellungen bleiben. Eine laufende Gravur
geht weiter.

Hat sich das Projekt seit der letzten Speicherung geändert, bietet Laser Studio Pro an, es vor einem neuen
Projekt, dem Öffnen eines anderen oder dem Schließen zu speichern: **Ja** speichert es, **Nein** verwirft die
Änderungen, **Abbrechen** rührt nichts an. Ein unverändertes Projekt oder ein leeres, nie gespeichertes
stellt keine Frage. Das Öffnen eines Projekts löscht die Rückgängig-Schritte und den G-Code des vorherigen;
ein unlesbares Projekt lässt Ihres unverändert.

Ein G-Code aus einem anderen Programm, der die Konfiguration des Lasergravierers ändern (`$130=…`, `$RST=*`) oder
die maximale Leistung überschreiten würde, wird erst nach Ihrer Bestätigung gesendet, mit Anzeige der
betroffenen Zeilen.

Nach einigen Gravuren auf derselben Maschine wird die geschätzte Dauer an die echten Dauern angepasst („an N
Gravuren angepasst“).

Im G-Code werden Leistung und Geschwindigkeit einer Ebene zum Beispiel `S1000 F3000` geschrieben: `S` ist
die Leistung des Lasers, `F` die Vorschubgeschwindigkeit in mm/min.

> ⚠ **Vor jedem Start**: Die Maschine wird beaufsichtigt, die Brille ist aufgesetzt, die Absaugung läuft.
