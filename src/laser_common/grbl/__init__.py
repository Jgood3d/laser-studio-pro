"""Dialogue avec le graveur GRBL, sans interface graphique (pas de Qt).

Partagé par Laser Studio et Laser Studio Compagnon :

- connection : connexion série au graveur (LaserUSBController) ;
- streaming : envoi du G-Code au rythme de GRBL et sens de ses réponses ;
- commands : commandes et réglages GRBL ;
- journal : journal des échanges, données personnelles masquées ;
- simulator : graveur GRBL simulé (SimulatedGrblSerial), pour tester
  sans machine (variable LASER_STUDIO_SIMULATION) ;
- ports : ports série proposés pour se connecter ;
- macros : macros G-Code enregistrées.
"""
