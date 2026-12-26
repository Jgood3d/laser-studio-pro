"""Pilote d'une vidéo : lance Laser Studio Pro (celui de ce dépôt, comme main.py) dans ce processus et y joue un
scénario Markdown (lecteur.py, gestes.py). Les moments utiles au montage sont écrits dans timeline.json.

Lancé par tourner.py, qui prépare l'écran virtuel, le dossier de réglages neuf (--config-dir), l'environnement
et le film ; il ne se lance pas seul :

    python tools/videos/pilote.py SCENARIO.md DOSSIER_DU_TOURNAGE

Variables posées par tourner.py : DISPLAY et LSP_VIDEO_ECRAN (le même écran virtuel), LASER_STUDIO_CONFIG_DIR,
LASER_STUDIO_SIMULATION, LSP_VIDEO_T0 (heure du début du film, pour la timeline). EXPLORER=1 : capture et liste
des widgets visibles au lieu du scénario (pour écrire un scénario).
"""
import json
import os
import sys
import time
import traceback

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
sys.path[:0] = [os.path.join(DEPOT, "src"), ICI]
sys.dont_write_bytecode = True

import lecteur                                                               # noqa: E402

SCENARIO_MD, SORTIE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
# Jamais l'écran ni les réglages de la session : seulement ce que tourner.py a préparé.
if not os.environ.get("LASER_STUDIO_CONFIG_DIR") or os.environ.get("DISPLAY") != os.environ.get("LSP_VIDEO_ECRAN"):
    sys.exit("pilote.py se lance par tourner.py (écran virtuel et dossier de réglages neufs)")
SCENARIO = lecteur.lire_fichier(SCENARIO_MD)
sys.argv = ["laser-studio-pro"]

from PyQt6.QtCore import QPoint, Qt, QTimer                                      # noqa: E402
from PyQt6.QtGui import QCursor                                              # noqa: E402
from PyQt6.QtWidgets import QApplication                                     # noqa: E402

app = QApplication(sys.argv)
# Boîtes « Ouvrir » de Qt, au thème de l'application : la boîte GTK montrerait les signets de la session.
app.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs)

# Jamais de vraie caméra : l'énumération d'OpenCV ouvrirait /dev/video*.
import cv2                                                                   # noqa: E402


class _PasDeCamera:
    def __init__(self, *args, **kwargs):
        pass

    def isOpened(self):
        return False

    def release(self):
        pass

    def read(self):
        return False, None

    def get(self, *args):
        return 0

    def set(self, *args):
        return False


cv2.VideoCapture = _PasDeCamera

import laser_studio                                                          # noqa: E402

if not os.path.abspath(laser_studio.__file__).startswith(os.path.join(DEPOT, "src")):
    sys.exit(f"Laser Studio Pro chargé ailleurs que dans le dépôt : {laser_studio.__file__}")
from laser_studio.core.preferences import ui_preferences                    # noqa: E402

PREFS = ui_preferences()
PREFS.set("language", SCENARIO.meta["langue"])
PREFS.set("first_steps/show_at_launch", False)
if SCENARIO.meta["theme"]:
    PREFS.set("app_theme", SCENARIO.meta["theme"])

import gestes as module_gestes                                               # noqa: E402

# Dossier courant neutre : les boîtes « Ouvrir » s'ouvrent là, pas dans le dépôt de la personne qui tourne.
os.makedirs(module_gestes.DOSSIER_NEUTRE, exist_ok=True)
os.chdir(module_gestes.DOSSIER_NEUTRE)


class Timeline:
    """Moments du film (secondes depuis le début de l'enregistrement), écrits dans timeline.json à la fin."""

    def __init__(self, t0):
        self.t0, self.timeline = t0, []

    def __call__(self, cle, **extra):
        self.timeline.append(dict(t=round(time.time() - self.t0, 2), cle=cle, **extra))
        print(f"[{self.timeline[-1]['t']:7.2f}] {cle} {extra.get('texte') or extra.get('nom') or ''}", flush=True)

    def ecrire(self):
        with open(os.path.join(SORTIE, "timeline.json"), "w", encoding="utf-8") as f:
            json.dump(self.timeline, f, indent=1, ensure_ascii=False)


MARQUE = Timeline(float(os.environ.get("LSP_VIDEO_T0") or time.time()))
FENETRE = []


def capture(nom):
    app.primaryScreen().grabWindow(0).save(os.path.join(SORTIE, nom + ".png"))


def arbre(nom="widgets.txt"):
    """Widgets visibles (classe, objectName, texte, position, taille) : pour écrire un scénario."""
    g = module_gestes.Gestes(app, FENETRE[0], MARQUE, SCENARIO, SCENARIO_MD)
    with open(os.path.join(SORTIE, nom), "w", encoding="utf-8") as f:
        for w in g.visibles():
            p = w.mapToGlobal(QPoint(0, 0))
            f.write(f"{type(w).__name__:28} {w.objectName()!r:32} {module_gestes.texte(w)[:50]!r:54} "
                    f"{p.x()},{p.y()} {w.width()}x{w.height()}\n")


def fin(code=0):
    MARQUE("fin")
    MARQUE.ecrire()
    os._exit(code)  # pas de fermeture de projet ni de question « Enregistrer ? »


def joue(gen):
    def suivant():
        try:
            d = next(gen)
        except StopIteration:
            fin(0)
            return
        except lecteur.ErreurScenario as erreur:
            print(f"ERREUR : {erreur}", flush=True)
            capture("erreur")
            arbre("widgets-erreur.txt")
            fin(1)
            return
        except Exception:
            traceback.print_exc()
            capture("erreur")
            arbre("widgets-erreur.txt")
            fin(1)
            return
        QTimer.singleShot(max(1, int(d or 1)), suivant)
    suivant()


def explorer():
    yield 3000
    capture("explorer")
    arbre()


# ---------------------------------------------------------------- lancement comme main.py
import laser_studio.main as lsmain                                           # noqa: E402
from laser_studio.ui.app import main_window                                 # noqa: E402
from laser_studio.ui.splashscreen import StartupSplash                       # noqa: E402

lsmain.QApplication = lambda argv: app


def _plein_ecran(self):
    FENETRE.append(self)
    self.setGeometry(app.primaryScreen().geometry())  # pas de gestionnaire de fenêtres sur Xvfb
    self.show()


main_window.FullLaserStudio.showMaximized = _plein_ecran
_finish = StartupSplash.finish


def _apres_splash(self, w):
    _finish(self, w)
    if w is None:
        return
    if os.environ.get("EXPLORER") == "1":
        joue(explorer())
    else:
        joue(module_gestes.Gestes(app, w, MARQUE, SCENARIO, SCENARIO_MD).jouer())


StartupSplash.finish = _apres_splash
QCursor.setPos(1500, 820)
MARQUE("debut")
QTimer.singleShot(int(os.environ.get("LSP_VIDEO_DELAI", "300")) * 1000, lambda: (print("délai dépassé"), fin(2)))
lsmain.main()
