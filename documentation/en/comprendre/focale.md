# Focus and spot size

## Focusing

The beam of a diode laser is concentrated by a lens: it is thinnest at a certain distance below the
head, the **focal distance**. That is the height where the surface of the material must be. Too high or
too low, and the point gets wider: the engraving becomes blurry and pale, and the cut no longer goes
through.

Each engraver has its own way of setting this height: a supplied spacer to put under the head, a knob,
a distance given in the manual. Follow the manufacturer's method, and **do it again every time the
material thickness changes**. A blurry or too wide engraving almost always comes from forgotten
focusing.

Laser Studio Pro does not set the height of the head: most diode engravers have no motorized Z axis.

> **Tip**: to check the focus, engrave a few short lines at low power, changing the height a little
> between each line: the thinnest line shows the right height.

## The spot size

Once properly focused, the point of light still has a small width: the **spot size**, often between
0.06 and 0.15 mm for a diode. Some manufacturers publish it, and the
[machine catalog](../materiel/graveurs-compatibles.md) includes it when it is known.

It is set in **File › Settings… › Engraver Settings**, **Spot Size (focal)** field. Laser Studio Pro
uses it to:

- suggest the right number of **lines per millimeter** to engrave an image: lines closer together than
  the point overlap and burn, lines further apart leave stripes;
- set the **line spacing** of fill engraving layers. When the small button to the right of the field is
  pressed ("linked to the spot size"), the spacing follows the spot size and updates by itself if you
  change lens or laser; click it to unlink it and set the spacing by hand.

## The point is not always round

On many diodes, the point is a small rectangle, longer in one direction than the other (for example
0.07 × 0.13 mm for the Elegoo Phecda 20 W). That is why an engraving can be sharper in one direction:
the layer's **Line direction** setting lets you engrave in the direction where the point is thinnest.

## See also

- [Speed, power and passes](vitesse-puissance-passes.md)
- [The kerf](kerf.md): the width of material removed when cutting, linked to the spot size.
