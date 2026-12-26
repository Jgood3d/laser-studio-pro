# Makros

Ein Makro sendet mit einem Klick ein paar Zeilen G-Code: den Kopf um 20 mm verschieben, zum Ursprung der
Maschine zurückkehren, einen Pointer mit geringer Leistung einschalten… Seine Schaltflächen erscheinen unter
den Job-Aktionen (Umriss, Ursprung, Wiederholen), im Rahmen **Aufträge** des Bereichs **Lasergravierer**, neben den manuellen Bewegungen. Sie lassen
sich auch bei abgestecktem Gravierer vorbereiten.

**Datei › Einstellungen…**, Seite *Makros*, oder die Schaltfläche rechts neben den Job-Aktionen öffnet den
Editor (**Speichern** übernimmt die Liste, **Änderungen verwerfen** kehrt zur gespeicherten Liste zurück):

- **Hinzufügen**, **Duplizieren**, **Löschen**, **Nach oben**, **Nach unten**: die Liste der Makros, in der
  Reihenfolge der Schaltflächen;
- **Name** (der Text der Schaltfläche) und **Tooltip**;
- **Vor dem Senden bestätigen lassen**;
- **Maschinenprofile**: die Maschinen, bei denen das Makro erscheint. Kein Kästchen angehakt: alle
  Maschinen;
- **G-Code**: ein Befehl pro Zeile. Kommentare nach „;“ werden entfernt.

Ein Makro wird nur gesendet, wenn der Lasergravierer verbunden ist, und nie, während ein Auftrag gesendet wird.
Wenn es **den Laser einschaltet** (M3 oder M4 mit einer Leistung S über 0), ist es mit einem ⚠ markiert und
es wird immer eine Bestätigung verlangt, mit **Nein** als Standard.

Makros werden in der Datei `macros.yaml` im Datenordner von Laser Studio Pro gespeichert. **Exportieren…**
und **Importieren…** erlauben, sie zu teilen. Die Datei lässt sich auch von Hand lesen und bearbeiten:

```yaml
macros:
  - name: Verschieben +20 X +10 Y
    tooltip: Verschiebt den Kopf, Laser aus
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Pointer 1 %
    confirm: true
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

Jedes Makro hat einen `name` (Pflicht) und einen `gcode` (mindestens eine Zeile). Die übrigen Felder sind
freiwillig:

| Feld | Bedeutung |
|------|-----------|
| `tooltip` | der Tooltip-Text der Schaltfläche |
| `confirm` | `true`: vor dem Senden bestätigen lassen |
| `machines` | die Maschinenprofile, in denen das Makro erscheint (alle, wenn es fehlt) |

Der `gcode` wird als Block (`|`, ein Befehl pro Zeile) oder als Liste geschrieben. Der Datenordner steht in
der Zeile „Données“ des [Diagnoseprotokolls](journal-de-diagnostic.md).

Ist die Datei fehlerhaft (ungültiges YAML, Makro ohne Namen oder ohne G-Code), meldet es der Editor beim
Öffnen, mit der Nummer des betroffenen Makros oder der Zeile. Die Datei wird erst ersetzt, wenn Sie neue
Makros speichern: Korrigieren Sie sie zuerst von Hand, wenn Sie sie behalten wollen.

> **Achtung**: Denken Sie in G91 (relative Bewegungen) daran, am Ende des Makros zu G90 zurückzukehren,
> sonst würde der nächste Auftrag an der falschen Stelle beginnen.

Bei einem Gravierer, der an einem **Laser Studio Compagnon** hängt, laufen die Makros über den Compagnon und
verlangen einen als Administrator gekoppelten Rechner: siehe
[Die Werkzeuge](outils.md#konsole-grbl-einstellungen-und-makros).
