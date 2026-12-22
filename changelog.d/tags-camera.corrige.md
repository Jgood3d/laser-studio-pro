**Les tags de calibration de la caméra arrivent de nouveau dans l'éditeur.** Dans l'assistant d'alignement de la
caméra, « Ajouter les tags à l'éditeur » (et le gabarit de pose) ne faisait plus rien depuis la 3.0.2 : les AprilTags
sont de nouveau posés sur le calque de gravure, aux positions exactes du plateau. Code : `controllers/window.py`.
Test : `test_main_window.py`.
