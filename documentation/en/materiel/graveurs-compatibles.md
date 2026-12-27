# Compatible engravers

Laser Studio Pro drives laser engravers and cutters that run **GRBL** and connect to the computer over
**USB**. That is the case of most diode engravers sold to individuals and workshops.

## GRBL in a nutshell

**GRBL** is a small free program, installed on the engraver's electronic board. It receives lines of text
from the computer, the **G-Code** ("go to X 10 Y 20", "turn the laser on at 50 %"), and turns them into
motor movements and laser power. Laser Studio Pro prepares this G-Code from your drawings and photos,
then sends it line by line to GRBL.

Since many manufacturers use GRBL (or a compatible variant, such as grblHAL or the ESP32 boards that
imitate it), the same software can drive machines of different brands.

## How do you know if your engraver works with Laser Studio Pro? { #tester-son-graveur }

Your engraver has a good chance of working if one of these statements is true:

- its manual mentions **GRBL**, or **LaserGRBL** as recommended software;
- it works with **LightBurn** when you choose a "GRBL" type device;
- it connects over **USB** and shows up as a serial port (COM3, `/dev/ttyUSB0`…).

To be sure, the simplest is to try:

1. [install Laser Studio Pro](../installation.md), plug in and switch on the engraver;
2. in the **Engraver** panel of the **Engrave** step, choose the port and click **Connect** (see
   [Set up your engraver](../guide/regler-le-graveur.md));
3. if the state changes to **Idle**, your engraver speaks GRBL. On connection, Laser Studio Pro reads its
   configuration and warns you if an important setting is a problem (laser mode disabled, no homing…).

The engraver doesn't answer? Check the link **speed** next to the port (115,200 baud suits most
engravers, others ask for 250,000 or an older value), and that no other software (LightBurn, LaserGRBL…)
is already using the port. **Help › Diagnostic log…** shows the connection attempts: that is what to
attach to a [help request](../obtenir-de-l-aide.md).

## Engravers tried

These engravers have been used with Laser Studio Pro by the team or by users. The specifications come
from the **machine catalog** built into the software, which only includes what the manufacturer
publishes (product sheet, manual), with its sources.

The team's **reference engravers** are the **Elegoo Phecda 10 W** and the **Elegoo Phecda 20 W**: Laser
Studio Pro is tried on them first.

| Engraver | Work area | Spot size | Maximum speed | Laser | Notes |
|---|---|---|---|---|---|
| **Elegoo Phecda 10 W** | 400 × 400 mm | 0.06 × 0.06 mm | X 25,000, Y 18,000 mm/min | 10 W diode, 455 nm | team's reference engraver |
| **Elegoo Phecda 20 W** | 400 × 400 mm | 0.07 × 0.13 mm | X 25,000, Y 18,000 mm/min | 20 W diode, 455 nm | team's reference engraver |
| **Longer Ray5** | 400 × 400 mm (10 W version) | 0.06 × 0.06 mm (10 W version) | 10,000 mm/min (10 W version) | diode, 455 nm | two-axis engraver, no Z: see below |

For the Longer Ray5, the catalog only knows the 10 W version; the other versions are created with **+ New
machine**, from the dimensions in their manual.

**Two-axis engravers (no Z).** Some engravers, like the Longer Ray5, have no motor to raise or lower the
head, and only report their position in X and Y. Up to version 3.0.5, Laser Studio Pro thought they were
silent right after connecting. Since **3.0.6**, they are read normally: use at least that version. The
Ray5 (like other ESP32 boards) is also slow to start: Laser Studio Pro waits up to 10 seconds for its
first answer on connection.

## The other engravers in the catalog

The catalog knows other commercial GRBL models: Atomstack, Creality, Elegoo, Longer, Ortur, Sculpfun and
xTool (GRBL models such as the D1 Pro). Choosing your model sets the bed size, the spot size and the
maximum speed in one go:

- at first start, in the **First steps** window, **Open the catalog** button;
- or in **File › Settings… › Engraver Settings › From the catalog…**.

Nothing is sent to the engraver: only the machine profile is created in Laser Studio Pro. These models
have not all been tried by the team; if they speak GRBL over USB, they should work.

Your machine isn't there? In **Engraver Settings**, click **+ New machine** and enter the width and depth
of the work area, and the spot size, from the manual. Those who are comfortable with it can also
describe their machine in a YAML file, in the `machines/` folder of the application data (format
described in
[the repository](https://github.com/Jgood3d/laser-studio-pro/blob/Dev/src/laser_studio/resources/machines/README.md)).

Your engraver works well with Laser Studio Pro and isn't in the table? Let us know
([Getting help](../obtenir-de-l-aide.md)): it will join the list.

## What is not supported

- **CO2 lasers with a Ruida controller** (or Trocen, TopWisdom): they don't speak GRBL.
- **Galvo** lasers (with mirrors, often for marking metal) and **fiber** lasers with an EZCAD
  controller.
- Engravers that can only be driven by their own app or over the network, such as recent xTool models
  (S1, F1…).
- Direct connection over **Wi-Fi** or the network: Laser Studio Pro talks to the engraver through the USB
  cable. To engrave remotely, the [Compagnon](../compagnon.md) (a Raspberry Pi or a PC connected to the
  engraver) makes the link.

## See also

- [GRBL errors and alarms](erreurs-grbl.md): what the engraver's messages mean.
- [Set up your engraver, once and for all](../guide/regler-le-graveur.md).
