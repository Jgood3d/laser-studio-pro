"""Dialogue with the GRBL engraver, without a graphical interface (no Qt).

Shared by Laser Studio and Laser Studio Compagnon:

- connection: serial connection to the engraver (LaserUSBController);
- streaming: sending G-Code at GRBL's pace and meaning of its replies;
- commands: GRBL commands and settings;
- journal: log of the exchanges, personal data hidden;
- simulator: simulated GRBL engraver (SimulatedGrblSerial), to test without a machine (LASER_STUDIO_SIMULATION
  variable);
- ports: serial ports offered for connecting;
- macros: saved G-Code macros.
"""
