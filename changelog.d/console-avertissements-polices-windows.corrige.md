**Windows : la console n'affiche plus les avertissements de polices au démarrage.** Qt écrivait une ligne
« DirectWrite: CreateFontFaceFromHDC() failed » par vieille police bitmap du système (Fixedsys, Terminal, MS Sans
Serif…) dès que le programme listait les polices. Ces messages étaient sans conséquence et sont écartés ; les autres
erreurs de polices restent affichées. Code : `ui/app/qt_messages.py`.
