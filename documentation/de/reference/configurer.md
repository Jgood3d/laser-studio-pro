# Der Schritt Konfigurieren

**Konfigurieren** sagt dem Laser, **was er** mit jedem Element **tun soll** (die Ebenen) und **wie stark**
(das Material). Sie kommen hierher, nachdem Sie Ihre Zeichnung vorbereitet haben, vor dem Gravieren.

![Der Schritt Konfigurieren: links die Liste der Ebenen, rechts die Einstellungen der gewählten Ebene](../images/screenshots/05-onglet-configurer.png)

## Oben: das Material

- **Materialprofil**: das Material, das Sie gravieren (Sperrholz 3 mm, MDF 4 mm, Acryl 3 mm, Schiefer /
  Fliese, Leder 2 mm… oder Ihre eigenen Profile). Es ist dieselbe Auswahl wie in der Liste **Material**
  von **Vorbereiten**: Ändern Sie die eine, ändert sich die andere. Ein Material zu wählen überträgt seine
  Leistung, Geschwindigkeit, Durchgänge und seinen Linienabstand auf alle Ebenen auf einmal; die
  Zeichnung ändert sich nicht.
- **Farben…**: die Farbe des Materials und die der Gravur, damit die Vorschau von **Gravieren** dem
  Ergebnis ähnelt.
- Die Symbole rechts: **Neues Profil...**, **Profil löschen**, **Profile exportieren (.json)...** und
  **Profile importieren (.json)...**, um Ihre Einstellungen zu sichern oder zu teilen.

Ihre Einstellungen werden automatisch im gewählten Profil gespeichert, Maschine für Maschine.

## Links: die Liste der Ebenen

Eine Zeile pro Ebene, ausgeführt **von oben nach unten**:

| Spalte | Rolle |
|---|---|
| **Farbe** | die Farbe der Elemente dieser Ebene auf der Arbeitsfläche |
| **Name** | „Gravur“, „Schneiden“, „Markierung“ oder der Name, den Sie ihr geben |
| **Modus** | **Gefüllte Gravur** (zeilenweises Abtasten), **Schneiden**, **Markierung (Kontur)** oder **Perforieren** (Striche und Lücken, zum Falzen oder Abreißen) |
| **Leistung (%)**, **Geschwindigkeit (mm/min)**, **Durchgänge** | die Stärke des Lasers, siehe [Geschwindigkeit, Leistung und Durchgänge](../comprendre/vitesse-puissance-passes.md) |
| **Aktiv** | eine deaktivierte Ebene wird nicht an den Lasergravierer gesendet |

Die Schaltflächen rechts neben der Liste fügen eine Ebene hinzu, löschen die gewählte (die drei
Basisebenen lassen sich nicht löschen, sie werden deaktiviert) und verschieben sie nach oben oder unten.
Legen Sie den Schnitt ans Ende: Das Teil darf sich während der Gravur nicht bewegen.

## Rechts: die Einstellungen der gewählten Ebene

Klicken Sie auf eine Zeile: Der rechte Bereich zeigt die übrigen Einstellungen dieser Ebene, **nur die in
ihrem Modus genutzten**. Beim Wechsel des Modus geht keine Einstellung verloren.

- Gefüllte Gravur: **Linienabstand (mm)**, **Linienrichtung**, **Overscan**, **Objekt für Objekt
  gravieren**;
- Schneiden: **Haltestege**, **Schnittfuge ausgleichen (mm)**, **Ein- und Auslaufbogen** (siehe
  [Die Schnittfuge](../comprendre/kerf.md));
- Perforieren: **Strichlänge (mm)** und **Lückenlänge (mm)**;
- Schneiden, Markierung und Perforieren: **Rampe: Leistung des letzten Durchgangs (%)**;
- für alle: **Laserbefehl** (**Auto (global)**, **M4 dynamisch** oder **M3 konstant**, siehe
  [Graviermodi](../aide/modes-de-gravure.md)) und **Air Assist (Luft)**, das während der Ebene das Gebläse
  einschaltet.

## Weiterführend

- [Ebenen und Materialien verstehen](../aide/calques-et-materiaux.md): jede Einstellung im Detail und was
  zu jedem Material gehört.
- [Die Einstellungen für ein Material finden](../guide/trouver-les-reglages.md): die Testmatrix.
