---
titre: The *Engrave* tab in detail
sous-titre: Preview, simulation, connection, manual controls · Laser Studio Pro
langue: en
simulation: 20
style: cadre
voix: en_US-mike-medium
locuteur: 0
debit: 1.1
pause-phrases: 0.3
---

# The Engrave tab

The path preview and the simulation, the display, the job position on the bed, generation and statistics, then
the bottom panel: connection, commands and manual moves (jog), jobs (frame, origin), G-Code console and job
queue. A full engraving with the simulated engraver.

## ouverture : The *Engrave* tab in detail

> Check the path, connect, engrave
voix: Let's look at the Engrave tab in detail.
voix: You check the path, you connect, and you engrave.
- image ../../../docs/screenshots/06-onglet-graver.png

## 1. A drawing to engrave

> A rectangle and a circle, drawn in Prepare
voix: Let's start from a simple drawing: a rectangle and a circle.

- cliquer « Draw text and shapes »
- outil Rectangle
- tracer de 40,150 à 140,70 mm
- outil Circle
- tracer de 200,110 à 225,110 mm
- touche Esc

## 2. The path preview

> The laser path, computed automatically: its colors are those of the layers
voix: The preview shows the laser path, computed automatically.
voix: Its colors are those of the layers.

- onglet Engrave
- pause 2 s
- cliquer « Zoom in »
- cliquer « Zoom in »
- pause 1 s
- cliquer « Zoom out »
- cliquer « Zoom out »

## 3. Simulate

> Simulate replays the path in G-Code order; a click on the duration changes it
voix: The Simulate button replays the path, in the exact order of the G-Code.

- cliquer « Simulate »
- pause 5 s
- encadrer « 15 s »
- pause 1.5 s

## 4. The display

> Flip the preview or show it as a negative, hide rapid moves (laser off)
voix: You can change the display, or hide the moves made with the laser off.

- zoomer sur « Display »
- cliquer « Hide Rapid Moves »
- pause 2 s
- cliquer « Hide Rapid Moves »
- dézoomer

## 5. The position on the bed

> Anchor point and offsets: where the job lands on the workpiece
voix: The anchor point and the offsets place the job on your workpiece.

- zoomer sur « Job Position on the Bed »
- cliquer « Bottom-Left (0,0) »
- pause 2 s
- touche Esc
- dézoomer

## 6. Generation and statistics

> The optimized drawing order; the number of lines and the estimated time
voix: Here, the drawing order, the number of lines, and the estimated time.

- zoomer sur « Job statistics »
- pause 2.5 s
- dézoomer

## 7. The connection

> At the bottom: the port (here the simulated engraver), the link speed, then Connect GRBL
voix: At the bottom, the connection.
voix: Choose the port, here a simulated engraver, then connect.

- zoomer sur « Connection »
- pause 2 s
- cliquer « Connect GRBL »
- pause 2 s
- dézoomer

## 8. Manual moves

> The arrows move the head by one step; the house runs the homing
voix: The arrows move the head step by step.
voix: The house button sends the machine back to its home position.

- zoomer sur « Commands and Manual Moves »
- cliquer « Homing »
- pause 2 s
- cliquer « X+ »
- pause 1 s
- cliquer « Y+ »
- pause 1 s
- dézoomer

## 9. The jobs

> Frame (F6), tight frame, set the origin, go to the origin, repeat, macros
voix: Before engraving, framing shows where the laser will go.

- zoomer sur « Jobs »
- pause 2.5 s
- dézoomer

## 10. Console and job queue

> The console sends GRBL commands; the job queue keeps the jobs to engrave
voix: The console sends commands to the engraver.
voix: The job queue keeps the upcoming jobs.

- cliquer « Console / G-Code »
- pause 2 s
- cliquer « Job Queue »
- pause 2 s
- cliquer « Engraver »
- pause 1 s

## 11. Engrave

> The big button guides you: home, frame, start, countdown
voix: Just follow the big button: home, frame, start.

- encadrer « Launch »
- accélérer ×4
- graver jusqu'à la fin
- vitesse normale

## 12. Fold the panels

> Ctrl+J folds the bottom panel, Ctrl+B the right column: the preview takes all the room
voix: To see better, fold the panels.
voix: The preview then takes all the room.

- touche Ctrl+J
- pause 1.5 s
- touche Ctrl+B
- pause 2 s
- touche Ctrl+B
- touche Ctrl+J
- pause 1 s

## fin

voix: Laser Studio Pro is free and open source. Happy engraving!
