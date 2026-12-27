# Vektorbilder

## Zwei Arten, ein Bild zu beschreiben

Ein **Rasterbild** (JPEG- oder PNG-Foto…) ist ein Raster aus kleinen farbigen Quadraten, den *Pixeln*. Es
beschreibt die Abstufungen eines Fotos sehr gut, aber beim Vergrößern werden die Pixel sichtbar und die
Ränder treppenförmig.

Ein **Vektorbild** (SVG, DXF…) enthält keine Pixel: Es beschreibt **geometrische Formen** durch ihre
Koordinaten. Statt „diese 10.000 Pixel sind schwarz“ sagt es „ein Kreis mit 20 mm Durchmesser, hier
zentriert“. Sie können es beliebig vergrößern, und die Linie bleibt vollkommen scharf.

## Was ist ein Vektor?

Eine Vektorzeichnung besteht aus **Pfaden**. Ein Pfad ist eine Folge von Punkten, die durch gerade
Segmente oder durch **Bézierkurven** verbunden sind, deren Form durch Griffe bestimmt wird.

- Ein **geschlossener** Pfad kehrt zu seinem Startpunkt zurück: Er umschließt eine Fläche (ein Kreis, ein
  Herz, ein Buchstabe).
- Ein **offener** Pfad hat zwei Enden: Er ist eine einfache Linie.

Jeder Pfad kann haben:

- eine **Kontur**: die Linie, die dem Pfad folgt, mit einer Stärke und einer Farbe;
- eine **Füllung**: die Farbe der Fläche im Inneren eines geschlossenen Pfades.

Auch Text ist eine Vektorform: Jeder Buchstabe wird mit Pfaden gezeichnet.

## Warum das ideal für den Laser ist

Der Laser fährt von einem Punkt zum anderen: Ein Vektorpfad gibt ihm direkt den Weg vor. Dadurch kann er
präzise und maßgenau **schneiden** und **markieren**.

Im Vektoreditor wird jedes Element einer Ebene zugewiesen:

| Element der Zeichnung       | Empfohlene Ebene |
|-----------------------------|------------------|
| Äußerer Umriss eines Teils, Löcher | Schneiden (der Laser folgt dem Pfad und geht durch) |
| Dekorative Linie, Falzlinie | Markierung (der Laser folgt dem Pfad auf der Oberfläche) |
| Gefüllte Fläche, gefüllter Text | Gefüllte Gravur (der Laser tastet das Innere ab) |

Dieselbe Form kann doppelt genutzt werden: Ein Kreis kann gefüllt graviert und dann ausgeschnitten werden,
indem man ihn auf zwei Ebenen dupliziert. Wie das geht, erklärt
[Wie Sie mit einem Vektorbild gravieren oder schneiden](graver-decouper-vectoriel.md).

## Woher kommen Vektorzeichnungen?

- **Zeichenprogramme**: Inkscape (kostenlos), Illustrator oder CAD-Programme für DXF-Dateien. Importieren
  Sie sie mit **Werkzeuge › SVG / DXF / Bild importieren…**
- **Der Editor von Laser Studio Pro**: Text, einfache Formen und die Generatoren des Menüs Werkzeuge (siehe
  [Die Werkzeuge](outils.md)).
- **Die Vorlagenbibliothek**, gravierfertig.
- **Der Reiter Bildvektorisierung**, der ein Rasterbild (ein Logo, eine Strichzeichnung) in Vektorpfade
  verwandelt, in Schwarz-Weiß oder in Farbe. Siehe [Die Bildvektorisierung](../reference/vectorisation.md).

> **Tipp**: Die Vektorisierung liefert gute Ergebnisse bei scharfen, kontrastreichen Zeichnungen. Ein Foto
> importieren Sie so, wie es ist, in den Editor: Es graviert die Abstufungen durch Rasterung.
