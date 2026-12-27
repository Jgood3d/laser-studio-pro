"""Tourne une vidéo de présentation à partir d'un scénario Markdown : écran virtuel, film, montage.

    python tools/videos/tourner.py videos/scenarios/graver-un-rectangle.md
    python tools/videos/tourner.py SCENARIO.md --sortie build/videos --ecran :99 [--sans-montage] [--explorer]

1. lit le scénario (une erreur s'arrête là, avec son numéro de ligne) ;
2. démarre Xvfb sur l'écran donné (1920 × 1080 × 24), jamais l'écran de la session ;
3. prépare un dossier de tournage neuf dans la sortie : réglages de départ (videos/reglages-neutres.ini, ou la clé
   « reglages » de l'en-tête) copiés dans un dossier de réglages jetable passé à l'application par
   LASER_STUDIO_CONFIG_DIR (--config-dir), HOME et XDG_* dans ce dossier, bus D-Bus de session coupé ;
4. filme l'écran avec ffmpeg (x11grab) pendant que pilote.py lance l'application et joue le scénario ;
5. arrête par leur pid tout ce qu'il a lancé, supprime le dossier de réglages, puis monte la vidéo (montage.py).

Sortie : <sortie>/<nom du scénario>.mp4 et .srt ; le film brut et la timeline restent dans
<sortie>/<nom>-tournage/ (pour remonter sans retourner : python tools/videos/montage.py DOSSIER SORTIE.mp4).
Prérequis : Xvfb, xdotool, ffmpeg (voir videos/README.md).
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, ICI)

import lecteur                                                               # noqa: E402
import voix                                                                  # noqa: E402

LARGEUR, HAUTEUR, IMAGES_S = 1920, 1080, 30
REGLAGES_NEUTRES = os.path.join(DEPOT, "videos", "reglages-neutres.ini")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", help="fichier .md du scénario")
    parser.add_argument("--sortie", help="dossier des vidéos (par défaut build/videos du dépôt, ignoré par git, "
                                         "et build/videos/<langue> pour une autre langue que le français)")
    parser.add_argument("--ecran", default=os.environ.get("LSP_VIDEO_ECRAN", ":99"),
                        help="écran virtuel Xvfb à créer (par défaut :99)")
    parser.add_argument("--sans-montage", action="store_true", help="filmer seulement, sans monter")
    parser.add_argument("--explorer", action="store_true",
                        help="capture et liste des widgets au démarrage, sans scénario (pour en écrire un)")
    parser.add_argument("--delai", type=int, default=300, help="durée maximale du tournage, en secondes")
    return parser.parse_args()


def sortie_par_defaut(langue):
    """Default output folder: build/videos for French, build/videos/<language> otherwise (en, de, es)."""
    return os.path.join(DEPOT, "build", "videos", *([] if langue == "fr" else [langue]))


def verifier_outils():
    manquants = [outil for outil in ("Xvfb", "xdotool", "ffmpeg") if shutil.which(outil) is None]
    if manquants:
        sys.exit(f"Outils manquants : {', '.join(manquants)} (voir videos/README.md)")


def demarrer_xvfb(ecran):
    numero = ecran.lstrip(":").split(".")[0]
    if os.path.exists(f"/tmp/.X{numero}-lock") or os.path.exists(f"/tmp/.X11-unix/X{numero}"):
        sys.exit(f"L'écran {ecran} est déjà pris : choisissez-en un autre avec --ecran")
    if ecran == os.environ.get("DISPLAY"):
        sys.exit(f"{ecran} est l'écran de la session : choisissez un écran virtuel libre avec --ecran")
    xvfb = subprocess.Popen(["Xvfb", ecran, "-screen", "0", f"{LARGEUR}x{HAUTEUR}x24", "-nolisten", "tcp"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        if os.path.exists(f"/tmp/.X11-unix/X{numero}"):
            return xvfb
        if xvfb.poll() is not None:
            break
        time.sleep(0.1)
    arreter(xvfb)
    sys.exit(f"Xvfb n'a pas démarré sur {ecran}")


def arreter(processus, signal_=signal.SIGTERM, delai=10):
    """Arrête un processus que nous avons lancé, par son pid."""
    if processus is None or processus.poll() is not None:
        return
    processus.send_signal(signal_)
    try:
        processus.wait(delai)
    except subprocess.TimeoutExpired:
        processus.kill()
        processus.wait()


def environnement(dossier, ecran, scenario, reglages):
    """Environnement de l'application : écran virtuel, dossier de réglages neuf, rien de la session."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("WAYLAND_DISPLAY", "XDG_SESSION_TYPE", "XDG_RUNTIME_DIR", "SESSION_MANAGER")}
    maison = os.path.join(dossier, "maison")
    for sous in ("config", "data", "cache", "state"):
        os.makedirs(os.path.join(maison, sous), exist_ok=True)
    env.update(DISPLAY=ecran, LSP_VIDEO_ECRAN=ecran, QT_QPA_PLATFORM="xcb", NOWARNING="1",
               PYTHONDONTWRITEBYTECODE="1", HOME=maison, XDG_CONFIG_HOME=os.path.join(maison, "config"),
               XDG_DATA_HOME=os.path.join(maison, "data"), XDG_CACHE_HOME=os.path.join(maison, "cache"),
               XDG_STATE_HOME=os.path.join(maison, "state"),
               DBUS_SESSION_BUS_ADDRESS="unix:path=" + os.path.join(maison, "pas-de-bus"),
               LASER_STUDIO_CONFIG_DIR=reglages,
               LASER_STUDIO_SIMULATION=f"{scenario.meta['simulation']:g}")
    return env


def preparer_reglages(dossier, scenario, chemin_scenario):
    """Dossier de réglages jetable : vide, sauf UIConfig.ini copié des réglages de départ."""
    reglages = tempfile.mkdtemp(prefix="reglages-", dir=dossier)
    depart = scenario.meta["reglages"]
    if depart:
        depart = os.path.join(os.path.dirname(chemin_scenario), depart)
    depart = depart or REGLAGES_NEUTRES
    if os.path.exists(depart):
        shutil.copy(depart, os.path.join(reglages, "UIConfig.ini"))
    elif scenario.meta["reglages"]:
        sys.exit(f"Réglages de départ introuvables : {depart}")
    return reglages


def tourner(args):
    chemin = os.path.abspath(args.scenario)
    try:
        scenario = lecteur.lire_fichier(chemin)
    except lecteur.ErreurScenario as erreur:
        sys.exit(str(erreur))
    verifier_outils()
    if any(e.dit for e in scenario.etapes) and not args.sans_montage and not args.explorer:
        try:                               # before filming: the voice would only be missed at editing
            voix.verifier(voix.modele(scenario.meta["voix"]))
            voix.locuteur(scenario.meta["locuteur"])
        except voix.VoixIndisponible as erreur:
            sys.exit(str(erreur))
    nom = os.path.splitext(os.path.basename(chemin))[0]
    sortie = os.path.abspath(args.sortie or sortie_par_defaut(scenario.meta["langue"]))
    dossier = os.path.join(sortie, f"{nom}-tournage")
    shutil.rmtree(dossier, ignore_errors=True)
    os.makedirs(dossier)
    if lecteur.filme(scenario) or args.explorer:
        filmer(args, chemin, scenario, dossier)
    else:                                  # cards only: nothing to film, the timeline is enough
        timeline = [dict(t=0, cle="titre", **lecteur.marque_titre(scenario.meta))]
        timeline += [dict(t=0, cle="carte", **lecteur.carte(e, os.path.dirname(chemin))) for e in scenario.etapes]
        with open(os.path.join(dossier, "timeline.json"), "w", encoding="utf-8") as f:
            json.dump(timeline + [{"t": 0, "cle": "fin"}], f, indent=1, ensure_ascii=False)
    if args.explorer:
        print(f"Capture et liste des widgets : {dossier}")
        return
    if args.sans_montage:
        print(f"Film brut et timeline : {dossier}")
        return
    video = os.path.join(sortie, f"{nom}.mp4")
    commande = [sys.executable, os.path.join(ICI, "montage.py"), dossier, video]
    if scenario.meta["musique"]:
        commande += ["--musique", os.path.join(os.path.dirname(chemin), scenario.meta["musique"])]
    subprocess.run(commande, check=True)
    print(f"Vidéo : {video}")


def filmer(args, chemin, scenario, dossier):
    """Écran virtuel, application pilotée et film ; tout ce qui a été lancé est arrêté à la fin."""
    reglages = preparer_reglages(dossier, scenario, chemin)
    env = environnement(dossier, args.ecran, scenario, reglages)
    xvfb = ffmpeg = pilote = None
    try:
        xvfb = demarrer_xvfb(args.ecran)
        if not args.explorer:
            ffmpeg = subprocess.Popen(
                ["nice", "-n", "19", "ffmpeg", "-loglevel", "error", "-y", "-f", "x11grab",
                 "-video_size", f"{LARGEUR}x{HAUTEUR}", "-framerate", str(IMAGES_S), "-draw_mouse", "1",
                 "-i", args.ecran, "-c:v", "libx264rgb", "-preset", "ultrafast", "-crf", "0",
                 os.path.join(dossier, "brut.mkv")], stdin=subprocess.PIPE, env=env)
        env["LSP_VIDEO_T0"] = repr(time.time())
        env["LSP_VIDEO_DELAI"] = str(args.delai)
        if args.explorer:
            env["EXPLORER"] = "1"
        pilote = subprocess.Popen([sys.executable, os.path.join(ICI, "pilote.py"), chemin, dossier], env=env)
        try:
            code = pilote.wait(args.delai + 30)
        except subprocess.TimeoutExpired:
            code = -1
    finally:
        arreter(pilote, signal.SIGKILL)
        if ffmpeg is not None and ffmpeg.poll() is None:
            try:
                ffmpeg.communicate(b"q", timeout=30)
            except subprocess.TimeoutExpired:
                arreter(ffmpeg)
        arreter(xvfb)
        shutil.rmtree(reglages, ignore_errors=True)
        shutil.rmtree(os.path.join(dossier, "maison"), ignore_errors=True)
    if code != 0:
        sys.exit(f"Tournage interrompu (code {code}) : voir {dossier} (erreur.png, widgets-erreur.txt)")


if __name__ == "__main__":
    tourner(arguments())
