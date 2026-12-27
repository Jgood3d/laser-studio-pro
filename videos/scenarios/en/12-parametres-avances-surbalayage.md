---
titre: Advanced settings and *overscan*
sous-titre: GRBL, engraver, camera, power · Laser Studio Pro
langue: en
simulation: 20
style: cadre
voix: en_US-mike-medium
locuteur: 0
debit: 1.1
pause-phrases: 0.3
---

# Advanced settings and overscan

The Settings window in detail: spot size, GRBL configuration (laser command, max S, framing power, countdown,
overscan, return-line offset, rotary axis, $$ settings), camera and power. Then overscan on an engraving layer
and what it changes in the preview.

## ouverture : Advanced settings and *overscan*

> Set up the machine once and for all
voix: Let's move on to the advanced settings.
voix: You set them once and for all.
- image ../../../docs/screenshots/11-page-configuration-grbl.png

## 1. The engraver

> File › Settings…: machine profiles, bed size, spot size
voix: In the File menu, choose Settings.
voix: Here you describe the engraver: the size of the bed, the size of the laser spot.

- cliquer menu « File » › « Settings… »
- pause 1 s
- zoomer sur « Laser characteristics »
- pause 3 s
- dézoomer

## 2. The machine catalog

> “From the catalog…” fills in everything from the model of your engraver
voix: The easiest way: pick your engraver in the catalog.
voix: Everything is filled in for you.

- encadrer « From the catalog… »
- pause 2 s

## 3. The GRBL configuration

> Laser command M4 (dynamic) or M3 (constant), maximum S value ($30), framing power
voix: The GRBL configuration sets the laser command and its maximum power.

- cliquer « GRBL Configuration »
- pause 1 s
- zoomer sur « Laser command: »
- pause 3 s
- dézoomer

## 4. The countdown

> A few seconds, with a beep, between the confirmation and the start of the engraving
voix: A countdown, with a beep, leaves a few seconds before the start.

- encadrer « 5 s »
- pause 2 s

## 5. Overscan

> The laser runs a little past each line, with the power off: the edges of the engraving stay sharp
voix: Overscan makes each line run a little further, with the laser off.
voix: The edges of the engraving stay nice and sharp.

- zoomer sur « Enable Overscan »
- pause 2 s
- encadrer « 2,5 mm »
- pause 2.5 s
- dézoomer

## 6. The return-line offset

> If the edges look doubled in back-and-forth mode, this offset realigns them; a test helps to find it
voix: If the edges look doubled, this offset puts them back in line.
voix: A test pattern helps you find it.

- zoomer sur « Return-line offset: »
- pause 3 s
- dézoomer

## 7. The rotary axis

> To engrave a cylindrical object: axis, drive, diameter
voix: To engrave a round object, like a glass, set up the rotary axis.

- cliquer « Rotary axis (cylindrical object) »
- pause 1 s
- zoomer sur « Rotary axis »
- pause 2.5 s
- dézoomer
- cliquer « Rotary axis (cylindrical object) »

## 8. The full GRBL settings

> The $$ settings are read from the machine, sent, exported or linked to the profile
voix: All the GRBL settings can be read from the machine, and saved.

- zoomer sur « Full GRBL settings ($$) »
- pause 3 s
- dézoomer

## 9. The camera

> A webcam above the bed: lens calibration, alignment with AprilTags
voix: A webcam above the bed shows the workpiece, once calibrated.

- cliquer « Camera »
- pause 1 s
- zoomer sur « Prepare the calibration »
- pause 3 s
- dézoomer

## 10. Power

> Prevent sleep mode during an engraving
voix: And the computer does not go to sleep during an engraving.

- cliquer « Power »
- pause 2 s
- touche Esc

## 11. The overscan of a layer

> In Configure, each fill engraving layer has its own overscan
voix: Back in Configure: each engraving layer has its own overscan.

- cliquer « Draw text and shapes »
- outil Rectangle
- tracer de 80,140 à 200,70 mm
- touche Esc
- outil Select
- cliquer au plateau 140,140 mm
- cliquer « Cut [Cut] »
- cliquer « Engraving [Fill engraving] »
- onglet Configure
- sélectionner le calque « Engraving »
- zoomer sur « Overscan »
- pause 3 s
- dézoomer

## 12. In the preview

> The Engrave preview shows the overscan segments, outside the rectangle
voix: The preview shows these extra strokes, on both sides of the rectangle.

- onglet Engrave
- pause 2 s
- zoomer sur « Display »
- pause 3 s
- dézoomer

## fin

voix: Laser Studio Pro is free and open source. Happy engraving!
