# Die Graviermodi verstehen

Zwei Einstellungen beeinflussen die Qualität einer Gravur stark: die Art, wie der Laser **seine Leistung
dosiert** (konstant oder variabel), und der **Overscan**.

## Konstante oder variable Leistung

### Das Problem

Der Laserkopf bewegt sich nicht immer mit derselben Geschwindigkeit: Er **wird langsamer**, um anzufahren,
zu bremsen und in den Ecken zu wenden. Je langsamer der Kopf aber ist, desto länger bleibt der Laser an
derselben Stelle und desto mehr erhitzt er das Material.

### M3: konstante Leistung

Im Modus **M3** behält der Laser **genau dieselbe Leistung**, unabhängig von der Geschwindigkeit. Wo der
Kopf langsamer wird (Ecken, Anfang und Ende der Linien), ist die Gravur dunkler und manchmal verbrannt.

Dieser Modus bleibt nützlich zum **Schneiden**: Eine konstante Leistung hilft, das Material gleichmäßig zu
durchtrennen, Ecken inbegriffen.

### M4: variable (dynamische) Leistung

Im Modus **M4** **passt der Lasergravierer die Leistung an die tatsächliche Geschwindigkeit an**: Wird der Kopf
halb so schnell, sinkt die Leistung um die Hälfte. Die Energiemenge, die das Material erhält, bleibt
überall gleich.

Das ist der empfohlene Modus zum **Gravieren** und **Markieren**: scharfe Ecken, keine verbrannten Stellen,
ein gleichmäßiger Farbton.

### Wo man ihn einstellt

- Für die ganze Maschine: **Datei › Einstellungen › GRBL-Konfiguration**, Einstellung *Laserbefehl*.
- Für eine Ebene: die Einstellung **Laserbefehl** im rechten Bereich des Reiters *Konfigurieren*:
  - **Auto (global)** verwendet die Wahl der GRBL-Konfiguration;
  - **M4 dynamisch** oder **M3 konstant** erzwingt ihn nur für diese Ebene.

Sie können zum Beispiel im selben Auftrag in M4 gravieren und in M3 schneiden.

> ⚠ **Der Lasermodus von GRBL ($32) muss aktiviert sein.** Ohne ihn kann der Laser in M4 bei Eilgängen
> eingeschaltet bleiben und Brandspuren hinterlassen. Laser Studio Pro prüft diese Einstellung bei der
> Verbindung und warnt Sie, wenn sie deaktiviert ist. Um sie zu aktivieren, senden Sie `$32=1` in der
> Konsole, dann `$$` zur Kontrolle.

### Graustufen

Die Rasterung ahmt Graustufen mit Alles-oder-nichts-Punkten nach. Der Algorithmus **Graustufen**
(in den Einstellungen eines Bildes der Arbeitsfläche) arbeitet anders: Jeder Punkt wird mit
einer **Leistung proportional zu seinem Grau** graviert. Das Ergebnis ist weicher, hängt aber stark vom
Material ab: Machen Sie einen Test. Der Modus M4 wird empfohlen.

## Der Overscan

### Das Problem

Bei der gefüllten Gravur fährt der Kopf hin und her. An jedem Zeilenende muss er **bremsen, anhalten und
wieder anfahren**. In dieser Zeit ist seine Geschwindigkeit nicht die verlangte: Der linke und rechte Rand
der Gravur werden dunkler oder bilden Streifen.

### Die Lösung

Mit dem **Overscan** fährt der Kopf auf jeder Seite **etwas über die Zeichnung hinaus**, bei
ausgeschaltetem Laser. So hat er Platz, um vor dem Eintritt in die Zeichnung zu beschleunigen und nach dem
Verlassen zu bremsen: Die ganze gravierte Fläche wird mit konstanter Geschwindigkeit graviert.

```
   Laser aus      Laser an          Laser aus
  |<---------->|=================|<---------->|
  beschleunigt  gleichm. Tempo       bremst
```

### Wo man ihn einstellt

- **Datei › Einstellungen › GRBL-Konfiguration**: *Overscan aktivieren*, dann der Modus (**Feste Distanz
  (mm)** oder **Prozent der Geschwindigkeit (%)**) und der Wert.
- Reiter *Konfigurieren*: das Kästchen **Overscan** im rechten Bereich, für jede Ebene mit gefüllter
  Gravur. Es gilt nur, wenn der Overscan in der GRBL-Konfiguration aktiviert ist.

In Prozent folgt die Distanz der Geschwindigkeit jeder Ebene: **Distanz in mm = Geschwindigkeit in
mm/min ÷ 60 × Prozentsatz**. Mit 2,5 %, dem Standardwert, ergeben 3000 mm/min auf jeder Seite 1,25 mm und
6000 mm/min 2,5 mm. Ändert man die Geschwindigkeit einer Ebene, ändert sich also auch der Platzbedarf um die
Zeichnung. Bleiben die Ränder dunkel, erhöhen Sie den Prozentsatz.

Der Overscan hat keine Wirkung auf Schneiden und Markieren, die den Umrissen folgen.

Wenn er aktiviert ist, wird das zu gravierende Bild um die Overscan-Distanz nach rechts verschoben (der
Versatz des Auftrags kommt hinzu), und in den Vektoreditor importierte Zeichnungen erhalten links denselben
Rand: Mit einem Versatz von 0 startet der Kopf am Rand der Arbeitsfläche. Ohne Overscan wird kein Rand
hinzugefügt.

> **Achtung**: Der Kopf fährt aus der Zeichnung heraus. Beginnt die Gravur zu nah am linken Rand der
> Arbeitsfläche, läge der Start außerhalb der Maschine: Laser Studio Pro verweigert dann das Erzeugen des
> G-Codes. Verschieben Sie die Zeichnung oder verringern Sie den Overscan.

## Versatz der Rücklauf-Zeilen

Wenn der Kopf in beide Richtungen graviert, können mechanisches Spiel und die Einschaltverzögerung des
Lasers die Rücklauf-Zeilen verschieben: Senkrechte Kanten sehen wie Sägezähne aus. Die Einstellung
**Versatz der Rücklauf-Zeilen** (GRBL-Konfiguration) behebt das. Die Schaltfläche **Hin-/Rücklauf-Test
erzeugen** graviert ein Muster aus Spalten: Wählen Sie die Spalte mit der geradesten Kante und geben Sie
den passenden Wert ein.
