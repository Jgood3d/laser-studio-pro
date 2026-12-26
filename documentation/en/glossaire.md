# Glossary

The words of laser engraving and of Laser Studio Pro, explained in one or two sentences, with a link to
the page that covers them at more length.

## A

**Air assist**: a small compressor blows air onto the laser spot. It drives away smoke and flames, gives
cleaner cuts and dirties the lens less. It is switched on layer by layer (`M8` command). See [Understanding
layers and materials](aide/calques-et-materiaux.md).

**Alarm**: safety state of the engraver (`ALARM:` message followed by a number): it refuses to move until it
has been unlocked. See [GRBL errors and alarms](materiel/erreurs-grbl.md).

## B

**Bed (work area)**: the surface the head can travel over, in millimeters. Its size is set in the **Engraver
Settings**. See [Settings](reference/parametres.md).

**Bridge (tab)**: a short section left uncut on the outline of a piece, so that it stays attached to the sheet
until the end of the job. You then free it with a cutter. See [The kerf](comprendre/kerf.md).

## C

**Color / glass separation**: preparing a color image for a light box: the shadows engraved on painted glass,
the colors printed on a film stuck on the back. See [Color / glass
separation](reference/separation-couleur-verre.md).

**Compagnon**: small program installed on a Raspberry Pi (or a PC) connected to the engraver, which lets you
engrave remotely from Laser Studio Pro. See [Compagnon](compagnon.md).

**Cut**: layer mode in which the laser follows the outline of the objects, slowly and at high power, to go
through the material. See [The Configure step](reference/configurer.md).

## D

**Depth map**: a grayscale image in which each gray gives a depth. It is used for relief engraving. See
[Relief engraving](reference/gravure-en-relief.md).

**Diode laser**: the type of laser of the most common consumer engravers: a small module mounted on the head.
Laser Studio Pro is made for them. See [Compatible engravers](materiel/graveurs-compatibles.md).

**Dithering**: a laser cannot make gray: at each dot, it engraves or not. Dithering imitates shades through
the density of the dots, like a photo in a newspaper. See [How to engrave an
image](aide/graver-une-image.md#dithering).

**Dot gain**: on painted glass, each burnt dot spreads a little; the mid tones come out lighter than expected.
The color / glass separation can compensate for it. See [Color / glass
separation](reference/separation-couleur-verre.md).

**DPI**: *dots per inch* (one inch = 25.4 mm). Another way of stating the resolution of an image: 254 DPI make
10 lines per mm. See [How to engrave an image](aide/graver-une-image.md#resolution).

**DXF**: technical drawing file format, coming from CAD software. It is imported like an SVG. See [How to
engrave or cut with a vector image](aide/graver-decouper-vectoriel.md).

## E

**Emergency stop**: the red **EMERGENCY STOP** button (**F9** key) switches off the laser and stops the
machine at once. See [During the engraving](guide/pendant-la-gravure.md).

## F

**Fill engraving**: layer mode in which the laser sweeps the inside of the shapes, line after line, like a
printer. This is also how images are engraved. See [The Configure step](reference/configurer.md).

**Focus**: the right distance between the laser and the material, the one at which the spot of light is
smallest and strongest. See [Focus and spot size](comprendre/focale.md).

**Framing**: the laser head goes round the job, with the laser barely on, to check that it falls on the piece
before engraving. See [Origin, homing and framing](comprendre/origine-et-cadrage.md).

## G

**G-Code**: the language the engraver understands: lines of text such as "go to X 10 Y 20" or "switch the
laser on at 50 %". Laser Studio Pro computes it from your drawing, then sends it line by line. See [Compatible
engravers](materiel/graveurs-compatibles.md).

**Grayscale**: an image without colors, made only of grays, from black to white. See [Understanding the
engraving modes](aide/modes-de-gravure.md).

**GRBL**: the small program that runs on the electronic board of most diode engravers. It receives the G-Code
and moves the motors and the laser. Laser Studio Pro talks to GRBL engravers. See [Compatible
engravers](materiel/graveurs-compatibles.md).

## H

**Homing**: the head goes to touch its limit switches to learn its exact position on the bed. An engraver
without limit switches cannot do it, which does not prevent engraving. See [Origin, homing and
framing](comprendre/origine-et-cadrage.md).

## J

**Jog**: moving the head by hand, with the arrows of the **Engraver** panel, for example to place it above the
piece. See [The Engrave step](reference/graver.md).

## K

**Kerf**: the width of the strip of material burnt by the laser when cutting, often 0.1 to 0.2 mm. A cut piece
is therefore slightly smaller than the drawing. See [The kerf](comprendre/kerf.md).

## L

**Layer**: a group of objects engraved with the same settings: mode (fill engraving, cut, marking), speed,
power, number of passes. Each object of the drawing belongs to a layer. See [Understanding layers and
materials](aide/calques-et-materiaux.md).

**Lead-in and lead-out arc**: when cutting, the laser switches on next to the outline and joins it with a
quarter circle, so that the piercing mark does not land on the edge of the piece. See [The
kerf](comprendre/kerf.md).

**Limit switch**: small switch placed at the end of an axis. It tells the engraver that the head has reached
the edge; it is needed for homing. See [Origin, homing and framing](comprendre/origine-et-cadrage.md).

**Lines per mm**: the number of lines engraved per millimeter when the laser sweeps a surface or an image. The
more there are, the finer and longer the engraving; 5 to 10 usually suit. See [How to engrave an
image](aide/graver-une-image.md#resolution).

## M

**M3 and M4**: the two ways of switching the laser on in GRBL. **M3** keeps a fixed power; **M4** (dynamic)
lowers the power when the head slows down, which avoids over-burnt corners. See [Understanding the engraving
modes](aide/modes-de-gravure.md).

**Macro**: a few lines of G-Code sent to the engraver in one click (switch on the air assist, go to a point…).
See [Settings](reference/parametres.md#macros).

**Marking**: layer mode in which the laser follows the outline of the objects without going through the
material: a line engraved on the surface. See [The Configure step](reference/configurer.md).

**Material (profile)**: a set of layer settings (speed, power, passes) stored for a material: 3 mm plywood,
leather, slate… See [Understanding layers and materials](aide/calques-et-materiaux.md).

## N

**Negative**: swapping the light and dark of an image. Essential on a dark material (slate, painted glass,
anodized aluminum), on which the laser lightens what it burns. See [How to engrave an
image](aide/graver-une-image.md).

**Nesting**: automatic placement of the pieces as tightly as possible on the sheet, to waste as little
material as possible. See [The tools](aide/outils.md#auto-nesting).

## O

**Origin**: the starting point of the job, from which the engraver places the drawing: a corner of the piece,
its center, or the current position of the head. See [Origin, homing and
framing](comprendre/origine-et-cadrage.md).

**Overscan**: in fill engraving, the head goes a little beyond each side, laser off, so as to have reached its
speed when it engraves. Without it, the edges are darker. See [Understanding the engraving
modes](aide/modes-de-gravure.md#overscan).

## P

**Pass**: one complete run of the laser over a layer. To cut a thick material, you make several passes rather
than a single one that is too slow. See [Speed, power and passes](comprendre/vitesse-puissance-passes.md).

**Power**: the strength of the laser, as a percentage of its maximum. See [Speed, power and
passes](comprendre/vitesse-puissance-passes.md).

## R

**Raster image**: an image made of dots (pixels): photo, PNG, JPEG. It is engraved line by line, with
dithering. The opposite of vector. See [Vector images](aide/images-vectorielles.md).

**Relief engraving**: engraving the material more or less deeply according to an image, in successive layers,
to obtain a volume. See [Relief engraving](reference/gravure-en-relief.md).

## S

**Speed**: the speed of the head during engraving, in millimeters per minute (mm/min). The slower it is, the
more the laser burns. See [Speed, power and passes](comprendre/vitesse-puissance-passes.md).

**Spot size**: the diameter of the laser's spot of light, once well focused: often 0.08 to 0.1 mm for a diode.
Laser Studio Pro uses it to suggest the gap between lines. See [Focus and spot size](comprendre/focale.md).

**SVG**: the most common vector drawing format, read by Inkscape and most drawing programs. See [Vector
images](aide/images-vectorielles.md).

## T

**Test matrix**: a grid of small squares, each engraved with a different speed and power, to find the right
setting for a material at a glance. See [How to find the right settings for a
material](guide/trouver-les-reglages.md).

## U

**Unlock**: command (`$X`) that gets the engraver out of an alarm. Only do it after checking the machine. See
[GRBL errors and alarms](materiel/erreurs-grbl.md).

**USB port (serial port)**: the socket through which the computer talks to the engraver. On Windows, it
sometimes needs a driver ("CH340" or "CP210x"); on Linux, permissions. See [Installation](installation.md).

## V

**Vector drawing**: a drawing described by paths (lines, curves) and not by dots. It can be enlarged without
blur and can be cut. See [Vector images](aide/images-vectorielles.md).

**Vectorization**: turning a raster image (a PNG logo, for example) into a vector drawing. See [Image
vectorization](reference/vectorisation.md).
