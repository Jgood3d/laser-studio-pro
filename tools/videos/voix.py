"""Voix off des vidéos : synthèse des lignes « voix: » d'un scénario avec Piper (piper-tts), en WAV, avec un cache.

Piper s'installe à part, hors de l'environnement du projet (voir la section « Voix off » de videos/README.md).
Jamais la commande « piper » du PATH : sous Fedora, c'est un autre logiciel (réglage des souris, libratbag).

    synthese = Synthese(modele("fr_FR-upmc-medium"), 1)
    chemin, duree = synthese("Bonjour.")       # WAV dans build/videos/voix/, refait seulement si le texte change

Réglages : LSP_PIPER (exécutable), LSP_PIPER_VOIX, LSP_PIPER_LOCUTEUR et LSP_PIPER_DEBIT (voix, numéro du
locuteur et débit quand l'en-tête du scénario n'en donne pas) ; « pause-phrases: » dans l'en-tête.
Par défaut : voix fr_FR-upmc-medium, locuteur 1 (« pierre »), débit 1,1, 0,3 s entre les phrases.
"""
import hashlib
import json
import os
import re
import subprocess
import wave

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
CACHE = os.path.join(DEPOT, "build", "videos", "voix")
PIPER = os.path.expanduser("~/.local/share/piper-venv/bin/piper")
VOIX_DOSSIER = os.path.expanduser("~/.local/share/piper-voices")
# upmc speaker 1 ("pierre"): the clearest at listening. mls (125 audiobook speakers) babbles on short sentences.
VOIX_DEFAUT, LOCUTEUR_DEFAUT, DEBIT_DEFAUT, PAUSE_DEFAUT = "fr_FR-upmc-medium", 1, 1.1, 0.3
# Credit of the datasets ("dataset" key of the .onnx.json) whose licence requires attribution.
CREDITS = {"mls": "Multilingual LibriSpeech (MLS, openslr.org/94), licence CC BY 4.0",
           "siwis": "SIWIS French Speech Synthesis Database (datashare.is.ed.ac.uk/handle/10283/2353), "
                    "licence CC BY 4.0",
           "upmc": "UPMC Jessica / Pierre (github.com/marytts/upmc-jessica-data, github.com/marytts/upmc-pierre-data), "
                   "licence CC BY-SA 4.0",
           "mike": "OHF-Voice voice-datasets (github.com/OHF-Voice/voice-datasets), licence CC0"}
# Share-alike datasets: the video that contains the voice must be published under the same licence.
PARTAGE = {"upmc": "Cette vidéo, qui contient cette voix, est sous licence CC BY-SA 4.0 "
                   "(creativecommons.org/licenses/by-sa/4.0/) : vous pouvez la partager et la modifier en citant "
                   "Laser Studio Pro et en gardant la même licence."}
DEBUT_S, FIN_S = 0.4, 0.6          # silence before the voice (after the fade-in), then before the next shot


class VoixIndisponible(RuntimeError):
    pass


def executable():
    return os.path.expanduser(os.environ.get("LSP_PIPER") or PIPER)


def modele(nom=None):
    """Chemin du modèle .onnx : `nom` (en-tête « voix: »), sinon LSP_PIPER_VOIX, sinon VOIX_DEFAUT. Un nom seul
    (« fr_FR-siwis-medium ») est cherché dans ~/.local/share/piper-voices/."""
    nom = os.path.expanduser(nom or os.environ.get("LSP_PIPER_VOIX") or VOIX_DEFAUT)
    if not nom.endswith(".onnx"):
        nom += ".onnx"
    return nom if os.sep in nom else os.path.join(VOIX_DOSSIER, nom)


def locuteur(numero=None):
    """Numéro du locuteur : `numero` (en-tête « locuteur: »), sinon LSP_PIPER_LOCUTEUR, sinon LOCUTEUR_DEFAUT."""
    valeur = numero if numero not in (None, "") else os.environ.get("LSP_PIPER_LOCUTEUR") or LOCUTEUR_DEFAUT
    try:
        return int(valeur)
    except ValueError:
        raise VoixIndisponible(f"numéro de locuteur illisible : « {valeur} »") from None


def debit(valeur=None):
    """Débit de parole : `valeur` (en-tête « debit: »), sinon LSP_PIPER_DEBIT, sinon DEBIT_DEFAUT ; 1,2 parle
    20 % plus vite."""
    valeur = valeur if valeur not in (None, "") else os.environ.get("LSP_PIPER_DEBIT") or DEBIT_DEFAUT
    try:
        nombre = float(str(valeur).replace(",", "."))
    except ValueError:
        nombre = 0
    if not 0.5 <= nombre <= 2:
        raise VoixIndisponible(f"débit de parole illisible ou hors de 0,5 à 2 : « {valeur} »")
    return nombre


def pause_phrases(valeur=None):
    """Silence between two sentences of a voice line, in seconds (header « pause-phrases: »), PAUSE_DEFAUT if empty."""
    valeur = PAUSE_DEFAUT if valeur in (None, "") else valeur
    try:
        nombre = float(str(valeur).replace(",", "."))
    except ValueError:
        nombre = -1
    if not 0 <= nombre <= 2:
        raise VoixIndisponible(f"pause entre les phrases illisible ou hors de 0 à 2 s : « {valeur} »")
    return nombre


def a_dire(texte):
    """Text actually sent to Piper: Markdown emphasis marks removed (espeak reads « * » as « astérisque »)."""
    return re.sub(r"[*`]", "", texte)


# Credit line in the language of the video: (voice, speaker, data).
MOTS_CREDIT = {"fr": ("Voix de synthèse : Piper (github.com/OHF-Voice/piper1-gpl), voix", ", locuteur",
                      " ; données : "),
               "en": ("Synthetic voice: Piper (github.com/OHF-Voice/piper1-gpl), voice", ", speaker", "; data: ")}


def credit(chemin_modele, numero=0, langue="fr"):
    """Crédit de la voix pour la description YouTube, dans la langue de la vidéo (français à défaut ; une ligne de
    plus pour la licence d'un jeu à partage identique)."""
    nom = os.path.basename(chemin_modele).removesuffix(".onnx")
    try:
        with open(chemin_modele + ".json", encoding="utf-8") as f:
            config = json.load(f)
    except (OSError, ValueError):
        config = {}
    voix_, locuteur_, donnees = MOTS_CREDIT.get(langue, MOTS_CREDIT["fr"])
    ligne = f"{voix_} {nom}"
    if config.get("num_speakers", 1) > 1:
        ligne += f"{locuteur_} {numero}"
    jeu = config.get("dataset", "")
    if jeu in CREDITS:
        ligne += donnees + (CREDITS[jeu] if langue == "fr" else CREDITS[jeu].replace("licence", "license"))
    # shortcut: the share-alike line is in French only, translate it if a share-alike voice is used in another language
    return ligne + (f"\n{PARTAGE[jeu]}" if jeu in PARTAGE else "")


def verifier(chemin_modele, piper=None):
    """Lève VoixIndisponible, avec quoi installer, si Piper ou la voix manquent."""
    piper = piper or executable()
    manque = []
    if not os.access(piper, os.X_OK):
        manque.append(f"Piper introuvable : {piper} (ou réglez LSP_PIPER)")
    for chemin in (chemin_modele, chemin_modele + ".json"):
        if not os.path.isfile(chemin):
            manque.append(f"voix introuvable : {chemin} (ou réglez « voix: » dans l'en-tête, ou LSP_PIPER_VOIX)")
    if manque:
        raise VoixIndisponible("Ce scénario a une voix off, mais " + " ; ".join(manque)
                               + ". Installation : section « Voix off » de videos/README.md.")


def duree_wav(chemin):
    with wave.open(chemin) as w:
        return w.getnframes() / w.getframerate()


def prolongement(duree_plan, duree_voix):
    """Secondes à ajouter à un plan (image figée à la fin) pour que la voix y tienne, silences compris."""
    return max(0.0, DEBUT_S + duree_voix + FIN_S - duree_plan)


class Synthese:
    """texte → (chemin du WAV, durée). Cache par empreinte du texte et de la voix : rien n'est refait sans
    changement. `lancer` remplace subprocess.run dans les tests (faux synthétiseur)."""

    def __init__(self, chemin_modele, numero=0, piper=None, cache=CACHE, lancer=subprocess.run, debit=1.0,
                 pause=0.0):
        self.modele, self.numero, self.piper, self.debit = chemin_modele, numero, piper or executable(), debit
        self.cache, self.lancer, self.pause = cache, lancer, pause

    def __call__(self, texte):
        texte = a_dire(texte)
        cle = f"{os.path.basename(self.modele)}\n{self.numero}\n{texte}"
        if self.debit != 1:
            cle += f"\n{self.debit}"                   # no rate: same hashes as before, cache kept
        if self.pause:
            cle += f"\npause {self.pause}"
        empreinte = hashlib.sha256(cle.encode()).hexdigest()[:16]
        chemin = os.path.join(self.cache, f"{empreinte}.wav")
        if not os.path.isfile(chemin):
            os.makedirs(self.cache, exist_ok=True)
            provisoire = chemin + ".tmp.wav"
            vitesse = ["--length-scale", f"{1 / self.debit:.3f}"] if self.debit != 1 else []
            if self.pause:
                vitesse += ["--sentence-silence", f"{self.pause:g}"]
            self.lancer(["nice", "-n", "19", self.piper, "--model", self.modele, "--speaker", str(self.numero),
                         *vitesse, "--output_file", provisoire],
                        input=texte.encode(), check=True, stdout=subprocess.DEVNULL)
            os.replace(provisoire, chemin)
        return chemin, duree_wav(chemin)
