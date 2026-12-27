---
titre: Engrave and cut *a vector image*
sous-titre: One SVG, two layers, a single job · simulated engraver
langue: en
simulation: 40
style: cadre
voix: en_US-mike-medium
locuteur: 0
debit: 1.1
pause-phrases: 0.3
---

# How to engrave and cut a vector image

An SVG file (the house number from the library of the repository): the black fill goes on the Engraving layer,
the red line on the Cut layer. Size, placement, safe cutting order, settings of both layers, then simulated
engraving and cutting.

## ouverture : Engrave and cut *a vector image*

> The fill engraved, the outline cut
voix: Let's engrave and cut a vector image.
voix: The fill is engraved, the outline is cut.

## 1. Import the SVG

> “Import SVG / DXF / image”: the colors of the file choose the layers
voix: Import the SVG file.
voix: Its colors choose the layers.

- cliquer « Import SVG / DXF / image (or drag drop) »
- ouvrir le fichier « ../../../src/laser_studio/resources/library/maison/numero-de-maison/numero-de-maison.svg »
- pause 2 s
- touche 4
- pause 1.5 s

## 2. Two layers

> The black fill is engraved (blue), the red line is cut
voix: The black will be engraved, the red line will be cut.

- zoomer sur « Objects »
- pause 3 s
- dézoomer

## 3. Size and position

> Once selected, the object is set on the right: position, width and height (the ratio is kept)
voix: On the right, set the position and the size of the object.

- tracer de -5,86 à 138,-3 mm
- pause 1 s
- zoomer sur « Selected Object Properties »
- pause 3 s
- dézoomer

## 4. The layer settings

> Configure: engraving fast with low power, cutting slow with high power
voix: In Configure, the engraving runs fast, with low power.
voix: The cutting runs slowly, with high power.

- onglet Configure
- sélectionner le calque « Engraving »
- pause 1.5 s
- sélectionner le calque « Cut »
- zoomer sur « Cut »
- pause 3 s
- dézoomer

## 5. The order of the work

> Engraving comes before cutting, inside before outside: the part does not move
voix: The order is automatic: engraving first, then cutting.
voix: That way, the part does not move.

- onglet Engrave
- pause 2 s
- cliquer « Simulate »
- pause 5 s

## 6. Engrave then cut

> A single job: the fill first, the outline last (sped up)
voix: A single job: the fill, then the outline.
voix: The video is sped up.

- accélérer ×8
- graver jusqu'à la fin
- vitesse normale

## fin

voix: Laser Studio Pro is free and open source. Happy engraving!
