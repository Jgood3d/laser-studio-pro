---
hide:
  - toc
---

# Laser Studio Pro

<div class="lsp-accroche" markdown>

**Das freie und kostenlose Kreativstudio für Ihren GRBL-Lasergravierer.**
Bereiten Sie ein Foto vor, zeichnen oder importieren Sie Ihre Formen, erstellen Sie mit wenigen
Einstellungen eine Box, ein Puzzle oder einen Schlüsselanhänger, und steuern Sie Ihren Lasergravierer bis
zum fertigen Werkstück: alles in einem einzigen Programm, unter Windows, macOS und Linux.

[Laser Studio Pro herunterladen](#herunterladen){ .md-button .md-button--primary }
[Installation](installation.md){ .md-button }

</div>

![Laser Studio Pro mit deutscher Oberfläche](images/screenshots/31-interface-en-allemand.png)

## Im Video ansehen

Der Einstieg in Laser Studio Pro in wenigen Minuten (auf Französisch). Weitere Videos finden Sie auf dem [YouTube-Kanal von Laser Studio Pro](https://www.youtube.com/@LaserStudioPro).

<div class="lsp-video">
<iframe src="https://www.youtube-nocookie.com/embed/aAe80fY_a7U?start=38" title="Einstieg in Laser Studio Pro" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
</div>

## Was Sie damit machen können

<div class="grid cards" markdown>

-   **Fotos gravieren**

    ---

    Bildvorlagen, Helligkeit, Kontrast und Schärfe, mehrere Rasterverfahren: Das Foto wird
    eingestellt und geprüft, bevor das erste Brett warm wird.

-   **Vektoren schneiden und gravieren**

    ---

    Ein vollständiger Vektoreditor: Formen, Text, Bézier-Knoten, boolesche Operationen, Import von
    SVG und DXF, Vektorisierung von Bildern, automatische Verschachtelung der Teile.

-   **Erstellen, ohne zu zeichnen**

    ---

    Werkzeuge bauen das Werkstück für Sie: Box mit Fingerzinken, Puzzle, Weihnachtskugel,
    Schlüsselanhänger, Untersetzer, Namensgirlande und eine Bibliothek fertiger Modelle.

-   **Die richtigen Einstellungen finden**

    ---

    Ebenen und Materialien für jede Maschine gespeichert, Testmatrix für Geschwindigkeit und
    Leistung, Katalog der Maschinen im Handel.

-   **Mit Vertrauen gravieren**

    ---

    Vorschau des Laserwegs in den Farben des Materials, Rahmenfahrt, Pause und Fortsetzen,
    Not-Aus-Knopf immer sichtbar.

-   **Weiter gehen**

    ---

    Reliefgravur, Farb- / Glastrennung für Leuchtkästen, Stencil Studio für Schablonen und der
    Compagnon, um aus der Ferne über einen Raspberry Pi zu gravieren.
    Siehe auch [Die Reliefgravur](reference/gravure-en-relief.md) und
    [Die Farbtrennung / Glas](reference/separation-couleur-verre.md).

</div>

## In Bildern

<div class="grid" markdown>

![Die Simulation des Laserwegs](images/shot-path-simulation.png)

![Der Schlüsselanhänger-Generator](images/shot-keychain-generator.png)

</div>

Und das Ergebnis auf bemaltem Glas: die schwarze Ebene graviert, die Farbebene gedruckt, dann beide
zusammengesetzt, mit Licht dahinter.

<div class="grid" markdown>

![Die schwarze Ebene, auf bemaltes Glas graviert](images/result-black-layer.jpg)

![Das Ergebnis, von hinten beleuchtet](images/result-backlit.jpg)

</div>

## Herunterladen { #herunterladen }

Laser Studio Pro ist kostenlos, ohne Konto und ohne Werbung. Die neueste Version finden Sie auf der
[Seite der Veröffentlichungen](https://github.com/Jgood3d/laser-studio-pro/releases/latest) des
Projekts.

| Ihr System | Zu nehmende Datei | |
|---|---|---|
| **Windows** 10 und 11 | `LaserStudioPro_Setup-<version>-Windows.exe` | [Herunterladen](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Apple Silicon (M1, M2…) | `LaserStudioPro_<version>_macos_arm64.dmg` | [Herunterladen](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Intel | `LaserStudioPro_<version>_macos_x86_64.dmg` | [Herunterladen](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Fedora** 43 bis 45, **RHEL / Rocky / Alma** 10 | Copr-Repository, Updates mit dem System | [Installieren](installation.md#fedora){ .md-button } |
| **Debian** 13, **Ubuntu** 25.04 und neuer | `laser-studio-pro_<version>_all.deb` | [Herunterladen](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Andere Linux** (Ubuntu 22.04 und 24.04, Debian 12, RHEL 9…) | `LaserStudioPro-<version>-x86_64.AppImage` | [Herunterladen](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |

Jedes System hat beim ersten Start seine Eigenheiten (Warnung von Windows, nicht signierte
Anwendung unter macOS, Rechte am USB-Anschluss unter Linux): Die Seite
[Installation](installation.md) erklärt sie Schritt für Schritt.

## Ist Ihr Lasergravierer kompatibel?

Laser Studio Pro steuert Lasergravierer und -schneider mit **GRBL-Firmware**, die über **USB**
angeschlossen sind: Das gilt für die meisten Diodengravierer im Handel, also jene, die mit LaserGRBL
oder mit LightBurn im GRBL-Modus funktionieren. Der eingebaute Katalog kennt bereits unter anderem
Modelle von Atomstack, Creality, Elegoo, Longer, Ortur, Sculpfun und xTool: Sie wählen Ihre Maschine
beim ersten Start, und ihre Maße werden automatisch eingestellt. Die Referenzgeräte des Teams sind
die Elegoo Phecda 10 W und 20 W, und der Longer Ray5 (zwei Achsen, ohne Z) funktioniert seit Version 3.0.6.

Maschinen, die kein GRBL sprechen (Ruida-Steuerungen von CO2-Lasern, Galvo-Laser, neuere
xTool-Modelle wie S1 oder F1), werden nicht unterstützt.

## Erste Schritte

1. **[Installieren](installation.md)** Sie Laser Studio Pro und lesen Sie die Sicherheitsregeln: Ein
   Lasergravierer darf nie unbeaufsichtigt laufen, und eine zur Wellenlänge passende Schutzbrille ist
   Pflicht.
2. Beim ersten Start führt Sie das Fenster **Erste Schritte**: Maschine wählen, verbinden,
   Referenzfahrt ausführen, Rahmenfahrt ausprobieren.
3. Finden Sie mit einer Testmatrix (**Werkzeuge › Testmatrix**) die richtigen Einstellungen für Ihr
   Material.
4. Fertigen Sie Ihr erstes Werkstück: ein Foto, eine Medaille aus der Bibliothek oder einen
   Schlüsselanhänger mit Namen.

Im Programm öffnet die Taste **F1** diese Dokumentation.

## Warum ist Laser Studio Pro kostenlos, und bleibt es das? { #gratuit }

Laser Studio Pro wurde von Begeisterten der Lasergravur für Begeisterte der Lasergravur entwickelt,
auch weil die Referenzsoftware LaserGRBL seit Anfang 2025 nicht mehr weiterentwickelt wird.

Seine Entwickler haben die freie Lizenz [GNU GPL Version 3](https://www.gnu.org/licenses/gpl-3.0.html)
gewählt, damit diese Software frei und quelloffen bleibt. Jeder darf sie kostenlos für alle seine
Projekte nutzen, ihren Code kopieren, verändern, verbessern und das Ergebnis mit der Gemeinschaft
teilen. Die GPL garantiert auch, dass es so bleibt: Jede veränderte und weitergegebene Version muss
unter derselben Lizenz und mit ihrem Quellcode veröffentlicht werden.

Brauchen Sie Hilfe? Schreiben Sie an
[laserstudiopro.support@proton.me](mailto:laserstudiopro.support@proton.me), oder treten Sie der Gemeinschaft bei: **Hilfe › Über und Unterstützung…** im Programm.
