# Glossar

Die Begriffe der Lasergravur und von Laser Studio Pro, in ein oder zwei Sätzen erklärt, mit einem Link zu
der Seite, die ausführlicher davon handelt.

## A

**Air Assist**: Ein kleiner Kompressor bläst Luft auf den Laserpunkt. Er vertreibt Rauch und Flammen, sorgt
für sauberere Schnitte und verschmutzt die Linse weniger. Er wird Ebene für Ebene eingeschaltet (Befehl `M8`).
Siehe [Ebenen und Materialien verstehen](aide/calques-et-materiaux.md).

**Alarm**: Sicherheitszustand des Lasergravierers (Meldung `ALARM:` gefolgt von einer Nummer): Er verweigert jede
Bewegung, bis er entsperrt wurde. Siehe [GRBL-Fehler und -Alarme](materiel/erreurs-grbl.md).

**Arbeitsfläche**: Die Fläche, die der Kopf abfahren kann, in Millimetern. Ihre Größe wird in den
**Lasergravierer-Einstellungen** festgelegt. Siehe [Die Einstellungen](reference/parametres.md).

**Automatische Anordnung (Nesting)**: Die Teile werden automatisch so eng wie möglich auf der Platte
platziert, um möglichst wenig Material zu verlieren. Siehe [Die Werkzeuge](aide/outils.md#auto-anordnung).

## C

**Compagnon**: Kleines Programm, das auf einem Raspberry Pi (oder einem PC) am Lasergravierer installiert wird und
das Gravieren aus der Ferne von Laser Studio Pro aus ermöglicht. Siehe [Compagnon](compagnon.md).

## D

**Diodenlaser**: Die Laserart der verbreitetsten Lasergravierer für Privatanwender: ein kleines Modul, das auf dem
Kopf sitzt. Laser Studio Pro ist für sie gemacht. Siehe [Kompatible
Lasergravierer](materiel/graveurs-compatibles.md).

**DPI**: *dots per inch*, Punkte pro Zoll (ein Zoll = 25,4 mm). Eine andere Art, die Auflösung eines Bildes
anzugeben: 254 DPI ergeben 10 Linien pro mm. Siehe [Wie Sie ein Bild
gravieren](aide/graver-une-image.md#die-auflösung).

**Durchgang**: Ein vollständiges Abfahren einer Ebene durch den Laser. Um ein dickes Material zu schneiden,
macht man lieber mehrere Durchgänge als einen einzigen zu langsamen. Siehe [Geschwindigkeit, Leistung und
Durchgänge](comprendre/vitesse-puissance-passes.md).

**DXF**: Dateiformat für technische Zeichnungen aus CAD-Programmen. Es wird wie ein SVG importiert. Siehe [Wie
Sie mit einem Vektorbild gravieren oder schneiden](aide/graver-decouper-vectoriel.md).

## E

**Ebene**: Eine Gruppe von Objekten, die mit denselben Einstellungen graviert werden: Modus (gefüllte Gravur,
Schneiden, Markierung), Geschwindigkeit, Leistung, Anzahl der Durchgänge. Jedes Objekt der Zeichnung gehört zu
einer Ebene. Siehe [Ebenen und Materialien verstehen](aide/calques-et-materiaux.md).

**Ein- und Auslaufbogen**: Beim Schneiden geht der Laser neben dem Umriss an und erreicht ihn mit einem
Viertelkreis, damit die Einstichstelle nicht auf der Kante des Teils landet. Siehe [Die Schnittfuge
(Kerf)](comprendre/kerf.md).

**Endschalter**: Kleiner Kontakt am Ende einer Achse. Er meldet dem Lasergravierer, dass der Kopf den Rand erreicht
hat; er ist für die Referenzfahrt nötig. Siehe [Ursprung, Referenzfahrt und
Umriss](comprendre/origine-et-cadrage.md).

**Entsperren**: Befehl (`$X`), der den Lasergravierer aus einem Alarm holt. Erst nach Prüfung der Maschine
ausführen. Siehe [GRBL-Fehler und -Alarme](materiel/erreurs-grbl.md).

## F

**Farbtrennung / Glas**: Ein Farbbild für einen Leuchtkasten vorbereiten: die Schatten auf bemaltes Glas
graviert, die Farben auf eine Folie gedruckt, die auf die Rückseite geklebt wird. Siehe [Die Farbtrennung /
Glas](reference/separation-couleur-verre.md).

**Fokus**: Der richtige Abstand zwischen Laser und Material, bei dem der Lichtpunkt am kleinsten und am
stärksten ist. Siehe [Fokus und Spotgröße](comprendre/focale.md).

## G

**G-Code**: Die Sprache, die der Lasergravierer versteht: Textzeilen wie „fahre nach X 10 Y 20“ oder „schalte den
Laser mit 50 % ein“. Laser Studio Pro berechnet ihn aus Ihrer Zeichnung und sendet ihn dann Zeile für Zeile.
Siehe [Kompatible Lasergravierer](materiel/graveurs-compatibles.md).

**Gefüllte Gravur**: Ebenenmodus, bei dem der Laser das Innere der Formen Zeile für Zeile abfährt, wie ein
Drucker. So werden auch Bilder graviert. Siehe [Der Schritt Konfigurieren](reference/configurer.md).

**Geschwindigkeit**: Die Geschwindigkeit des Kopfes während der Gravur, in Millimetern pro Minute (mm/min). Je
langsamer, desto stärker brennt der Laser. Siehe [Geschwindigkeit, Leistung und
Durchgänge](comprendre/vitesse-puissance-passes.md).

**Graustufen**: Ein Bild ohne Farben, nur aus Grautönen, von Schwarz bis Weiß. Siehe [Die Graviermodi
verstehen](aide/modes-de-gravure.md).

**GRBL**: Das kleine Programm, das auf der Elektronikplatine der meisten Diodengravierer läuft. Es empfängt
den G-Code und bewegt Motoren und Laser. Laser Studio Pro spricht mit GRBL-Lasergravierern. Siehe [Kompatible
Lasergravierer](materiel/graveurs-compatibles.md).

## H

**Haltesteg**: Ein kurzes, nicht geschnittenes Stück auf dem Umriss eines Teils, damit es bis zum Ende des
Auftrags an der Platte hängen bleibt. Danach trennt man es mit einem Cutter ab. Siehe [Die Schnittfuge
(Kerf)](comprendre/kerf.md).

## J

**Joggen**: Den Kopf von Hand bewegen, mit den Pfeilen des Bereichs **Lasergravierer**, zum Beispiel um ihn über
dem Werkstück zu platzieren. Siehe [Der Schritt Gravieren](reference/graver.md).

## L

**Leistung**: Die Stärke des Lasers, in Prozent seines Maximums. Siehe [Geschwindigkeit, Leistung und
Durchgänge](comprendre/vitesse-puissance-passes.md).

**Linien pro mm**: Die Anzahl der pro Millimeter gravierten Linien, wenn der Laser eine Fläche oder ein Bild
abfährt. Je mehr, desto feiner und länger die Gravur; 5 bis 10 passen im Allgemeinen. Siehe [Wie Sie ein Bild
gravieren](aide/graver-une-image.md#die-auflösung).

## M

**M3 und M4**: Die beiden Arten, den Laser in GRBL einzuschalten. **M3** hält eine feste Leistung; **M4**
(dynamisch) senkt die Leistung, wenn der Kopf langsamer wird, was zu stark verbrannte Ecken vermeidet. Siehe
[Die Graviermodi verstehen](aide/modes-de-gravure.md).

**Makro**: Einige Zeilen G-Code, die mit einem Klick an den Lasergravierer gesendet werden (Air Assist einschalten,
zu einem Punkt fahren…). Siehe [Die Einstellungen](reference/parametres.md#makros).

**Markierung**: Ebenenmodus, bei dem der Laser dem Umriss der Objekte folgt, ohne das Material zu
durchtrennen: eine an der Oberfläche gravierte Linie. Siehe [Der Schritt
Konfigurieren](reference/configurer.md).

**Material (Profil)**: Ein Satz von Ebeneneinstellungen (Geschwindigkeit, Leistung, Durchgänge), der für ein
Material gespeichert ist: Sperrholz 3 mm, Leder, Schiefer… Siehe [Ebenen und Materialien
verstehen](aide/calques-et-materiaux.md).

## N

**Negativ**: Hell und Dunkel eines Bildes vertauschen. Unverzichtbar auf einem dunklen Material (Schiefer,
bemaltes Glas, eloxiertes Aluminium), auf dem der Laser aufhellt, was er brennt. Siehe [Wie Sie ein Bild
gravieren](aide/graver-une-image.md).

**Not-Halt**: Die rote Schaltfläche **NOT-HALT** (Taste **F9**) schaltet den Laser aus und stoppt die Maschine
sofort. Siehe [Während der Gravur](guide/pendant-la-gravure.md).

## O

**Overscan**: Bei der gefüllten Gravur fährt der Kopf mit ausgeschaltetem Laser auf jeder Seite etwas über den
Rand hinaus, damit er beim Gravieren seine Geschwindigkeit erreicht hat. Ohne ihn werden die Ränder dunkler.
Siehe [Die Graviermodi verstehen](aide/modes-de-gravure.md#der-overscan).

## P

**Punktzuwachs**: Auf bemaltem Glas läuft jeder gebrannte Punkt etwas aus; die mittleren Töne werden heller
als erwartet. Die Farbtrennung / Glas kann das ausgleichen. Siehe [Die Farbtrennung /
Glas](reference/separation-couleur-verre.md).

## R

**Rasterbild**: Ein Bild aus Punkten (Pixeln): Foto, PNG, JPEG. Es wird Zeile für Zeile graviert, mit
Rasterung. Das Gegenteil eines Vektorbildes. Siehe [Vektorbilder](aide/images-vectorielles.md).

**Rasterung**: Ein Laser kann kein Grau: An jedem Punkt graviert er oder nicht. Die Rasterung ahmt die
Abstufungen durch die Dichte der Punkte nach, wie ein Foto in einer Zeitung. Siehe [Wie Sie ein Bild
gravieren](aide/graver-une-image.md#die-rasterung).

**Referenzfahrt (Homing)**: Der Kopf fährt seine Endschalter an, um seine genaue Position auf der
Arbeitsfläche zu lernen. Ein Lasergravierer ohne Endschalter kann das nicht, was das Gravieren aber nicht
verhindert. Siehe [Ursprung, Referenzfahrt und Umriss](comprendre/origine-et-cadrage.md).

**Reliefgravur**: Das Material je nach Bild mehr oder weniger tief gravieren, in aufeinanderfolgenden
Schichten, um ein Volumen zu erhalten. Siehe [Die Reliefgravur](reference/gravure-en-relief.md).

## S

**Schneiden**: Ebenenmodus, bei dem der Laser langsam und stark dem Umriss der Objekte folgt, um das Material
zu durchtrennen. Siehe [Der Schritt Konfigurieren](reference/configurer.md).

**Schnittfuge (Kerf)**: Die Breite des Materialstreifens, den der Laser beim Schneiden verbrennt, oft 0,1 bis
0,2 mm. Ein ausgeschnittenes Teil ist daher etwas kleiner als die Zeichnung. Siehe [Die Schnittfuge
(Kerf)](comprendre/kerf.md).

**Spotgröße**: Der Durchmesser des Lichtpunkts des Lasers bei guter Fokussierung: oft 0,08 bis 0,1 mm bei
einer Diode. Laser Studio Pro schlägt daraus den Abstand zwischen den Linien vor. Siehe [Fokus und
Spotgröße](comprendre/focale.md).

**SVG**: Das verbreitetste Format für Vektorzeichnungen, lesbar mit Inkscape und den meisten
Zeichenprogrammen. Siehe [Vektorbilder](aide/images-vectorielles.md).

## T

**Testmatrix**: Ein Raster aus kleinen Quadraten, die jeweils mit einer anderen Geschwindigkeit und Leistung
graviert werden, um auf einen Blick die richtige Einstellung für ein Material zu finden. Siehe [Wie Sie die
richtigen Einstellungen für ein Material finden](guide/trouver-les-reglages.md).

**Tiefenkarte**: Ein Graustufenbild, in dem jedes Grau eine Tiefe angibt. Sie dient der Reliefgravur. Siehe
[Die Reliefgravur](reference/gravure-en-relief.md).

## U

**Umriss (Umrissfahrt)**: Der Laserkopf fährt mit kaum eingeschaltetem Laser um den Auftrag herum, um vor dem
Gravieren zu prüfen, ob er richtig auf dem Werkstück liegt. Siehe [Ursprung, Referenzfahrt und
Umriss](comprendre/origine-et-cadrage.md).

**Ursprung**: Der Ausgangspunkt des Auftrags, von dem aus der Lasergravierer die Zeichnung platziert: eine Ecke des
Werkstücks, seine Mitte oder die aktuelle Position des Kopfes. Siehe [Ursprung, Referenzfahrt und
Umriss](comprendre/origine-et-cadrage.md).

**USB-Anschluss (serieller Port)**: Die Buchse, über die der Computer mit dem Lasergravierer spricht. Unter Windows
braucht sie manchmal einen Treiber („CH340“ oder „CP210x“), unter Linux Berechtigungen. Siehe
[Installation](installation.md).

## V

**Vektorisierung**: Ein Rasterbild (zum Beispiel ein Logo als PNG) in eine Vektorzeichnung verwandeln. Siehe
[Die Bildvektorisierung](reference/vectorisation.md).

**Vektorzeichnung**: Eine Zeichnung, die durch Pfade (Linien, Kurven) und nicht durch Punkte beschrieben ist.
Sie lässt sich ohne Unschärfe vergrößern und schneiden. Siehe [Vektorbilder](aide/images-vectorielles.md).
