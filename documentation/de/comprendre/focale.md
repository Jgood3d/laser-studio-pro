# Fokus und Spotgröße

## Fokussieren

Der Strahl eines Diodenlasers wird von einer Linse gebündelt: Am dünnsten ist er in einem bestimmten
Abstand unter dem Kopf, dem **Fokusabstand**. In dieser Höhe muss die Oberfläche des Materials liegen. Zu
hoch oder zu tief, und der Punkt wird breiter: Die Gravur wird unscharf und blass, und der Schnitt geht
nicht mehr durch.

Jeder Lasergravierer hat seine eigene Art, diese Höhe einzustellen: ein mitgelieferter Abstandshalter, den man
unter den Kopf legt, ein Drehknopf, ein im Handbuch angegebener Abstand. Folgen Sie der Methode des
Herstellers, und **wiederholen Sie es jedes Mal, wenn sich die Materialstärke ändert**. Eine unscharfe oder
zu breite Gravur kommt fast immer von einer vergessenen Fokussierung.

Laser Studio Pro stellt die Höhe des Kopfes nicht ein: Die meisten Diodengravierer haben keine motorisierte
Z-Achse.

> **Tipp**: Um den Fokus zu prüfen, gravieren Sie ein paar kurze Linien mit niedriger Leistung und ändern
> zwischen jeder Linie die Höhe ein wenig: Die dünnste Linie zeigt die richtige Höhe.

## Die Spotgröße

Auch richtig fokussiert hat der Lichtpunkt noch eine kleine Breite: die **Spotgröße**, bei einer Diode oft
zwischen 0,06 und 0,15 mm. Manche Hersteller veröffentlichen sie, und der
[Maschinenkatalog](../materiel/graveurs-compatibles.md) enthält sie, wenn sie bekannt ist.

Sie wird unter **Datei › Einstellungen… › Lasergravierer-Einstellungen** im Feld **Spotgröße (Fokus)**
eingestellt. Laser Studio Pro nutzt sie, um:

- die richtige Anzahl **Linien pro Millimeter** zum Gravieren eines Bildes vorzuschlagen: Linien, die enger
  liegen als der Punkt, überlappen und verbrennen; weiter auseinanderliegende Linien hinterlassen Streifen;
- den **Linienabstand** der Ebenen mit gefüllter Gravur festzulegen. Wenn die kleine Schaltfläche rechts
  neben dem Feld gedrückt ist (an die Spotgröße gebunden), folgt der Abstand der Spotgröße und
  aktualisiert sich von selbst, wenn Sie Linse oder Laser wechseln; klicken Sie darauf, um die Bindung zu
  lösen und den Abstand von Hand einzustellen.

## Der Punkt ist nicht immer rund

Bei vielen Dioden ist der Punkt ein kleines Rechteck, in einer Richtung länger als in der anderen (zum
Beispiel 0,07 × 0,13 mm beim Elegoo Phecda 20 W). Deshalb kann eine Gravur in einer Richtung schärfer sein:
Die Einstellung **Linienrichtung** der Ebene erlaubt es, in der Richtung zu gravieren, in der der Punkt am
dünnsten ist.

## Siehe auch

- [Geschwindigkeit, Leistung und Durchgänge](vitesse-puissance-passes.md)
- [Die Schnittfuge (Kerf)](kerf.md): die beim Schneiden entfernte Materialbreite, die mit der Spotgröße
  zusammenhängt.
