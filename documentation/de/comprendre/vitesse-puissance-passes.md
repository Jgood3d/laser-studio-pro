# Geschwindigkeit, Leistung und Durchgänge

Drei Einstellungen entscheiden, was der Laser mit dem Material macht. Sie werden für jede Ebene im Schritt
**Konfigurieren** festgelegt und für jedes Material gespeichert.

## Die Idee: eine Energiemenge

Entscheidend ist **die Energie, die jeder Millimeter** des Materials erhält. Sie steigt, wenn:

- die **Leistung** steigt: Der Strahl ist stärker;
- die **Geschwindigkeit** sinkt: Der Strahl bleibt länger an derselben Stelle;
- die Anzahl der **Durchgänge** steigt: Der Laser fährt noch einmal über dieselbe Stelle.

Die Leistung zu verdoppeln oder die Geschwindigkeit zu halbieren ergibt ungefähr dieselbe Energie, aber
nicht ganz dasselbe Ergebnis: Hohe Leistung und hohe Geschwindigkeit markieren schärfer, niedrige Leistung
und langsame Geschwindigkeit erhitzen tiefer und bräunen die Umgebung der Linie stärker.

## Die drei Einstellungen

**Leistung (%)**: die Stärke des Lasers in Prozent seiner maximalen Leistung. 100 % entsprechen dem Wert
`$30` Ihres Lasergravierers (oft 1000), eingestellt unter **Datei › Einstellungen… › GRBL-Konfiguration** im
Feld **Maximaler S-Wert ($30)**: Prüfen Sie, dass er dem der Maschine entspricht, sonst stimmen die
Prozentwerte nicht. Im G-Code wird die Leistung `S` geschrieben (zum Beispiel `S350` für 35 % bei
`$30=1000`).

**Geschwindigkeit (mm/min)**: die Geschwindigkeit des Kopfes, während er graviert oder schneidet. Im G-Code
wird sie `F` geschrieben. Liegt sie über der maximalen Geschwindigkeit der Maschine
(**Lasergravierer-Einstellungen**), warnt Laser Studio Pro Sie vor dem Senden.

**Durchgänge**: wie oft der Laser über die Ebene fährt. Nützlich, um dickes Material zu schneiden: Zwei
oder drei mittlere Durchgänge sind oft besser als ein einziger sehr langsamer, der die Kanten verbrennt und
Feuer fangen kann. Beim Schneiden (und für Markierungs- oder Perforationspfade) erlaubt die Einstellung
**Rampe: Leistung des letzten Durchgangs (%)** einen sanfteren letzten Durchgang.

## Anhaltswerte

Es gibt keinen universellen Wert: Zwei Lasergravierer mit derselben angegebenen Leistung gravieren nicht gleich,
und zwei Bretter aus demselben Holz auch nicht. Die **eingebauten Materialien** (Sperrholz 3 mm, MDF 4 mm,
Acryl 3 mm, Schiefer, Leder 2 mm…) geben **Ausgangspunkte**. So finden Sie Ihre eigenen:

1. Wählen Sie das nächstliegende Material in der Liste **Material**;
2. gravieren Sie eine **Testmatrix** (**Werkzeuge › Testmatrix**) auf ein Reststück desselben Materials:
   ein Raster aus Quadraten, jedes mit einer anderen Leistung und Geschwindigkeit;
3. übertragen Sie die Werte des besten Quadrats in die Ebene und speichern Sie sie dann in Ihrem eigenen
   Materialprofil (**Neues Profil**).

Die vollständige Anleitung steht unter
[Die Einstellungen für ein Material finden](../guide/trouver-les-reglages.md).

## Einstellungen nach Art des Auftrags

| Auftrag | Leistung | Geschwindigkeit | Durchgänge | Worauf achten |
|---|---|---|---|---|
| **Gravur** (Foto, gefüllte Fläche) | niedrig bis mittel | schnell | 1 | dunkel, ohne verbrannt zu sein, scharfe Kanten |
| **Markierung** (feine Linie) | niedrig | mittel bis schnell | 1 | sichtbare Linie, ohne zu vertiefen |
| **Schneiden** | hoch | langsam | 1 bis mehrere | das Teil fällt von selbst heraus, Kanten kaum verbrannt |

Beim Gravieren zählt der **Linienabstand** (rechter Bereich der Ebene) genauso viel wie die Leistung: Je
kleiner er ist, desto mehr Energie erhält die Oberfläche. Er kann automatisch der Spotgröße des Lasers
folgen: siehe [Fokus und Spotgröße](focale.md).

## Wenn das Ergebnis nicht stimmt

- **Zu hell**: Senken Sie die Geschwindigkeit oder erhöhen Sie die Leistung, in kleinen Schritten. Prüfen
  Sie den Fokus.
- **Verbrannt, unscharfe Ränder**: Erhöhen Sie die Geschwindigkeit oder senken Sie die Leistung. Prüfen
  Sie den Fokus.
- **Dunklere Ecken**: Verwenden Sie den Laserbefehl **M4 dynamisch**, der die Leistung senkt, wenn der
  Kopf langsamer wird (siehe [Graviermodi](../aide/modes-de-gravure.md)).
- **Der Schnitt geht nicht durch**: Fügen Sie einen Durchgang hinzu oder senken Sie die Geschwindigkeit.
