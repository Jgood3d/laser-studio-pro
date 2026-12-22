**Porte-clés : l'aperçu se calcule en quelques centièmes de seconde.** La plaque (bordure, ponts, anneau) est
maintenant calculée sur une image, comme pour le porte-clés image : 16 à 50 ms au lieu de 0,2 à 6 s selon le prénom, et
de 4 à 20 s avec la police manuscrite. Le contour suit les lettres à quelques centièmes de millimètre près ; le
prénom gravé reste le tracé exact de la police. Le porte-clés image calcule sa bordure de la même façon (160 ms de
moins à chaque réglage), et la pose d'une planche est un peu plus rapide.
Code : `tools/keychain/generator.py`, `image.py`, `sheet.py`. Tests : `test_keychain_plaque.py`.
