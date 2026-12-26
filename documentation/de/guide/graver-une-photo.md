# 6. Wie Sie ein Foto gravieren

**Beispiel: „Ich habe noch nie etwas graviert und möchte ein Foto meines Hundes auf ein Holzbrettchen von
10 × 10 cm gravieren.“**

## Schritt 1 — Ein gutes Foto wählen

Ein **kontrastreiches** Foto mit einem scharfen Motiv und einem einfachen Hintergrund ergibt die besten
Ergebnisse. Vermeiden Sie dunkle oder unscharfe Fotos: Die Gravur kann ein schlechtes Foto nicht retten.

## Schritt 2 — Das Foto laden

1. Öffnen Sie den Schritt **Vorbereiten** (oben im Fenster). Wählen Sie zuerst Ihr Material in der Liste
   **Material** oben rechts über der Arbeitsfläche: Das Foto erhält dann sofort die passende
   Bildvoreinstellung (Schritt 4).
2. Klicken Sie auf der leeren Arbeitsfläche auf **Datei importieren** (oder auf die große Schaltfläche
   **SVG / DXF / Bild importieren** über der Arbeitsfläche), oder ziehen Sie die Datei einfach in das
   Fenster. PNG, JPEG, BMP, WebP und TIFF werden angenommen.

![Die leere Arbeitsfläche von Vorbereiten: eine Datei importieren, zeichnen oder von einer Vorlage ausgehen](images/17-accueil-du-canevas.png)

Das Foto wird zu einem Objekt der Arbeitsfläche. Wenn es ausgewählt ist, zeigt es seine Einstellungen im
Eigenschaftenbereich rechts und seine Schaltflächen in der Leiste über der Arbeitsfläche (zuschneiden,
drehen, spiegeln, löschen…).

![Das Foto auf der Arbeitsfläche: die gerasterte Vorschau, rechts seine Einstellungen](images/14-photo-reglages.png)

## Schritt 3 — Die Größe festlegen

Geben Sie im **Eigenschaftenbereich** rechts, unter den Bildeinstellungen, die gewünschte **Breite** in
Millimetern ein (hier 100), oder ziehen Sie an den Griffen des Fotos. Lassen Sie die kleine Kette rechts
neben den Feldern **Breite** und **Höhe** geschlossen (**Seitenverhältnis beibehalten**): Die Höhe folgt,
und das Foto wird nicht verzerrt.

> **Fangen Sie klein an.** Ein 30-cm-Foto dauert mehrere Stunden, eines mit 10 cm etwa eine halbe
> Stunde. Die geschätzte Zeit erscheint unten rechts im Fenster, sobald der G-Code berechnet ist; die
> Schaltfläche mit der Stoppuhr oben im Fenster (**Gravurzeit schätzen**) gibt sie auch an, ohne alles zu
> berechnen.

## Schritt 4 — Die Bildvoreinstellung wählen

In den Einstellungen des Fotos bietet die Liste **Bildvoreinstellung** Ausgangseinstellungen für jedes
Material an. Wenn Sie das Material vor dem Import des Fotos gewählt haben, hat es seine Voreinstellung
schon; sonst wählen Sie:

- **Helles Holz**, **Leder** oder **Kork**: Der Laser dunkelt ab, was er verbrennt;
- **Schiefer**, **Eloxiertes Aluminium**, **Schwarz lackiertes Glas**…: Der Laser hellt auf, und das
  Programm invertiert das Foto (**Farben invertieren (Negativ)**), damit das Ergebnis ihm ähnelt.

## Schritt 5 — Das Bild anpassen

Stellen Sie **Helligkeit**, **Kontrast** und **Gamma** ein, während Sie das Foto auf der Arbeitsfläche
beobachten; etwas **Schärfe** (20 bis 40) hebt Details hervor, zum Beispiel die Augen eines Porträts.
Jede Änderung lässt sich mit **Strg+Z** rückgängig machen.

Auf Holz ist eine etwas **hellere** Vorschau als gewünscht oft richtig: Holz dunkelt beim Gravieren nach.

## Schritt 6 — Das Rasterverfahren wählen

Ein Laser kann kein Grau: An jedem Punkt graviert er oder nicht. Das **Rastern** ahmt Graustufen durch
die Dichte der Punkte nach, wie ein Foto in der Zeitung.

- **Floyd-Steinberg**: die richtige Wahl für ein erstes Foto.
- **Jarvis, Judice & Ninke** oder **Stucki**: ein feineres Korn, sehr gut für Porträts.
- **Seuil Simple (Binaire)** (einfacher Schwellwert): schwarz oder weiß, ohne Graustufen, für ein Logo
  oder Text.

Die Namen der Rasterverfahren erscheinen im Programm in jeder Sprache so wie hier. Das Rasterverfahren
wählen Sie in der Liste **Algorithmus** in den Einstellungen des Fotos. Unsicher? Die Schaltfläche
**Rasteralgorithmus** in der Leiste über der Arbeitsfläche, wenn das Foto ausgewählt ist, zeigt Ihr Foto
mit jedem Verfahren: Klicken Sie auf das, das Ihnen gefällt.

## Schritt 7 — Die Ebene prüfen

Das Foto wird mit den Einstellungen seiner Ebene graviert (im Modus *Gefüllte Gravur*, standardmäßig
**Gravur**), die im Eigenschaftenbereich gewählt wird. Prüfen Sie im Schritt **Konfigurieren**, dass das
richtige **Material** gewählt ist, mit der in Kapitel 5 gefundenen Leistung.

## Schritt 8 — In Gravieren prüfen

Öffnen Sie den Schritt **Gravieren**: Der G-Code wird von selbst berechnet, ohne Schaltfläche, und nach
jeder Änderung neu berechnet. Sie sehen, was der Laser tun wird, in den Farben des gewählten Materials,
die Position auf der Arbeitsfläche, die Anzahl der Linien und die **geschätzte Zeit**. Ein großes Foto
braucht länger zur Berechnung: Die Berechnung startet trotzdem von selbst, und **Abbrechen** stoppt sie
bei Bedarf.

![Der Schritt Gravieren: der Auftrag auf der Arbeitsfläche, seine Position und seine Statistik](images/15-photo-apercu-2d.png)

Die Schaltfläche **Simulieren** (▶, rechts neben der Vorschau) spielt den Weg des Lasers in etwa fünfzehn
Sekunden ab.

## Schritt 9 — Platzieren, Umriss abfahren, gravieren

Oben rechts in **Gravieren** hat der Block **Start** eine einzige große Schaltfläche, deren Text sagt,
was noch zu tun ist: **Verbinden**, **Referenzfahrt**, **Umriss fahren**, dann **Starten**. Folgen Sie
ihr:

1. Legen Sie das Brettchen auf die Arbeitsfläche und **fokussieren** Sie (§ 3.5).
2. Klicken Sie auf **Umriss fahren** (oder F6): Der Kopf fährt um das Foto herum. Rücken Sie das
   Brettchen bei Bedarf zurecht und fahren Sie den Umriss erneut ab.
3. Setzen Sie Ihre **Brille** auf und schalten Sie die Absaugung ein.
4. Klicken Sie auf **Starten** (oder **Strg+Enter**). Ein einziges Fenster fasst die Sicherheit und alles,
   was nicht stimmen könnte, zusammen; lesen Sie es und bestätigen Sie dann.

![Vor jeder Gravur ein einziges Bestätigungsfenster](images/12-confirmation-avant-gravure.png)

5. Ein **Countdown** von 5 Sekunden, mit einem leisen Piepton pro Sekunde, gibt Ihnen Zeit, die Brille
   aufzusetzen. **Abbrechen** (oder Esc) stoppt alles.

![Der Countdown: Zeit, die Schutzbrille aufzusetzen](images/12b-compte-a-rebours.png)

6. Die Gravur öffnet sich in einem eigenen Reiter neben **Gravieren**. **Bleiben Sie während der ganzen
   Gravur neben der Maschine**: Im Reiter zeigt die rote Spur, was schon graviert ist, mit dem
   Fortschritt in Prozent.

Wenn die Gravur fertig ist, warten Sie ein paar Sekunden, bis sich der Rauch gelegt hat, bevor Sie den
Deckel öffnen; reinigen Sie die Oberfläche mit einem leicht feuchten Tuch, um den Ruß zu entfernen.
