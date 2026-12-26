"""Lecteur des scénarios de vidéos en Markdown (videos/scenarios/*.md) : texte → étapes et actions. Fonction pure,
sans Qt ni écran : les tests la vérifient, le pilote (pilote.py) joue ce qu'elle rend.

    scenario = lire_fichier("videos/scenarios/graver-un-rectangle.md")
    scenario.meta["titre"]
    for etape in scenario.etapes:
        etape.titre, etape.texte, [(a.verbe, a.args, a.ligne) for a in etape.actions]

Format (détails et exemple dans videos/README.md) : en-tête YAML simple entre deux lignes « --- », une étape par
titre « ## », le texte incrusté en lignes « > », la voix off en lignes « voix: », les actions en lignes « - »
avec un vocabulaire fixe (ACTIONS).
Une étape dont le titre commence par « ouverture », « chapitre N », « avant/après » ou « fin » est une carte du
montage (CARTES, actions CARTE_ACTIONS), pas une séquence filmée. « ## 2. Titre » : étape numérotée.
Toute action inconnue, tout libellé ou toute touche illisible lève ErreurScenario avec le numéro de ligne.
"""
import os
import re
from dataclasses import dataclass, field

import touches as noms_touches

# Header keys: name → default value (None: optional; ...: mandatory).
EN_TETE = {"titre": ..., "sous-titre": "", "langue": "fr", "simulation": 20.0, "theme": None, "musique": None,
           "reglages": None, "style": "cadre", "voix": None,
           "locuteur": None, "debit": None, "pause-phrases": None}
STYLES = ("cadre", "plein")       # reduced capture, text underneath (cadre); full-screen capture and banner (plein)
LANGUES = ("fr", "en", "de", "es")

_LIB = r"[«\"]\s*(?P<{0}>[^»\"]*?)\s*[»\"]"           # label between « » quotes (or straight ones)
_NB = r"-?\d+(?:\.\d+)?"
_POINT = rf"(?P<{{0}}x>{_NB})\s*,\s*(?P<{{0}}y>{_NB})"


def _lib(nom):
    return _LIB.format(nom)


def _point(nom):
    return _POINT.format(nom)


# (verb, pattern of the line without the "- "). The first pattern that matches wins: the long forms first.
ACTIONS = (
    ("menu", r"cliquer menu (?P<chemin>.+)"),
    ("cliquer_plateau", rf"cliquer au plateau {_point('p')}\s*mm"),
    ("cliquer", rf"cliquer {_lib('libelle')}"),
    ("onglet", rf"onglet (?:{_lib('libelle')}|(?P<nom>.+))"),
    ("outil", rf"outil (?:{_lib('libelle')}|(?P<nom>.+))"),
    ("tracer", rf"tracer de {_point('a')}\s*à\s*{_point('b')}\s*mm"),
    ("taper", rf"taper {_lib('texte')}"),
    ("touche", r"touche (?P<touches>.+)"),
    ("calque", rf"sélectionner le calque {_lib('libelle')}"),
    ("survoler_plateau", rf"survoler le plateau {_point('p')}\s*mm"),
    ("survoler", rf"survoler {_lib('libelle')}"),
    ("pause", r"pause (?P<duree>\d+(?:[.,]\d+)?)\s*s"),
    ("attendre", rf"attendre {_lib('libelle')} visible"),
    ("accelerer", r"accélérer\s*[×x]\s*(?P<facteur>\d+(?:[.,]\d+)?)"),
    ("vitesse_normale", r"vitesse normale"),
    ("graver", r"graver jusqu['’]à la fin"),
    ("bandeau", r"bandeau en (?P<position>haut|bas)"),
    ("ouvrir", rf"ouvrir le fichier {_lib('chemin')}"),
    ("python", r"python (?P<module>[\w.]+):(?P<fonction>\w+)"),
    ("zoomer", rf"zoomer sur {_lib('libelle')}"),
    ("dezoomer", r"dézoomer"),
    ("encadrer", rf"encadrer {_lib('libelle')}"),
)
# Editing cards: kind → default duration (s). Their actions: CARTE_ACTIONS.
CARTES = {"ouverture": 4.0, "chapitre": 3.0, "avant-apres": 5.0, "fin": 4.0}
# "ouverture", "chapitre 2", "avant/après", "fin", alone or followed by ": title" ("Fin de la gravure"
# remains a filmed step).
_CARTE = re.compile(r"(?P<genre>ouverture|chapitre|avant\s*[/-]\s*après|fin)(?:\s+(?P<numero>\d+))?\s*"
                    r"(?::\s*(?P<titre>.*))?$", re.IGNORECASE)
_VOIX = re.compile(r"voix\s*:\s*(?P<texte>.*)$", re.IGNORECASE)   # "voix: …": text spoken by the voice-over
_NUMERO = re.compile(r"(?P<numero>\d+)\s*[.)]\s+(?P<titre>.+)$")
_CHEMIN = r"(?:[«\"]\s*(?P<{0}>[^»\"]+?)\s*[»\"]|(?P<{0}_nu>\S+))"
CARTE_ACTIONS = (
    ("cote", r"image à (?P<cote>gauche|droite)"),
    ("image", r"image " + _CHEMIN.format("chemin")),
    ("duree", r"durée (?P<duree>\d+(?:[.,]\d+)?)\s*s"),
    ("avant", rf"avant {_lib('legende')}\s+" + _CHEMIN.format("chemin")),
    ("apres", rf"après {_lib('legende')}\s+" + _CHEMIN.format("chemin")),
)
_MOTIFS = [(verbe, re.compile(motif + r"\s*$", re.IGNORECASE)) for verbe, motif in ACTIONS]
_MOTIFS_CARTE = [(verbe, re.compile(motif + r"\s*$", re.IGNORECASE)) for verbe, motif in CARTE_ACTIONS]


class ErreurScenario(ValueError):
    """Erreur d'un scénario, avec son numéro de ligne (et son fichier, s'il est connu)."""

    def __init__(self, ligne, message, fichier=None):
        self.ligne, self.message, self.fichier = ligne, message, fichier
        super().__init__(f"{fichier or 'scénario'}, ligne {ligne} : {message}")


@dataclass
class Action:
    verbe: str
    args: dict
    ligne: int
    texte: str = ""                  # the line of the scenario, for the messages


@dataclass
class Etape:
    titre: str
    ligne: int
    textes: list = field(default_factory=list)
    actions: list = field(default_factory=list)
    voix: list = field(default_factory=list)
    genre: str = "logiciel"          # "logiciel" (filmed sequence) or a card of CARTES
    numero: str = ""

    @property
    def texte(self):
        """Texte incrusté de l'étape (lignes « > » mises bout à bout, une ligne du bandeau chacune)."""
        return "\n".join(self.textes)

    @property
    def dit(self):
        """Texte de la voix off (lignes « voix: » mises bout à bout), ou « »."""
        return " ".join(self.voix)


@dataclass
class Scenario:
    meta: dict
    etapes: list


def _nombre(texte):
    return float(texte.replace(",", "."))


def _valeur(brut):
    brut = brut.strip()
    if len(brut) >= 2 and brut[0] == brut[-1] and brut[0] in "\"'":
        return brut[1:-1]
    return brut


def _en_tete(lignes, fichier):
    """Lit l'en-tête entre deux « --- » (clé: valeur, une par ligne, # pour un commentaire). Renvoie (meta, index de
    la première ligne après l'en-tête)."""
    if not lignes or lignes[0].strip() != "---":
        raise ErreurScenario(1, "le scénario doit commencer par un en-tête entre deux lignes « --- »", fichier)
    meta = {}
    for i, ligne in enumerate(lignes[1:], 2):
        texte = ligne.strip()
        if texte == "---":
            break
        if not texte or texte.startswith("#"):
            continue
        cle, deux_points, valeur = texte.partition(":")
        cle = cle.strip().lower()
        if not deux_points:
            raise ErreurScenario(i, f"ligne d'en-tête sans « : » : « {texte} »", fichier)
        if cle not in EN_TETE:
            raise ErreurScenario(i, f"clé d'en-tête inconnue : « {cle} » (connues : {', '.join(EN_TETE)})", fichier)
        meta[cle] = (_valeur(valeur), i)
    else:
        raise ErreurScenario(len(lignes), "en-tête non fermé (ligne « --- » manquante)", fichier)
    sortie = {}
    for cle, defaut in EN_TETE.items():
        valeur, ligne = meta.get(cle, (None, 1))
        if valeur in (None, ""):
            if defaut is ...:
                raise ErreurScenario(1, f"clé d'en-tête obligatoire manquante : « {cle} »", fichier)
            sortie[cle] = defaut
            continue
        if cle == "simulation":
            try:
                valeur = _nombre(valeur)
            except ValueError:
                raise ErreurScenario(ligne, f"vitesse de simulation illisible : « {valeur} »", fichier) from None
        if cle == "locuteur" and not valeur.isdigit():
            raise ErreurScenario(ligne, f"numéro de locuteur illisible : « {valeur} »", fichier)
        if cle == "debit":
            try:
                if not 0.5 <= _nombre(valeur) <= 2:
                    raise ValueError
            except ValueError:
                raise ErreurScenario(ligne, f"débit de parole illisible ou hors de 0,5 à 2 : « {valeur} »",
                                     fichier) from None
        if cle == "pause-phrases":
            try:
                if not 0 <= _nombre(valeur) <= 2:
                    raise ValueError
            except ValueError:
                raise ErreurScenario(ligne, f"pause entre les phrases illisible ou hors de 0 à 2 s : « {valeur} »",
                                     fichier) from None
        if cle == "style" and valeur not in STYLES:
            raise ErreurScenario(ligne, f"style inconnu : « {valeur} » ({', '.join(STYLES)})", fichier)
        if cle == "langue" and valeur not in LANGUES:
            raise ErreurScenario(ligne, f"langue inconnue : « {valeur} » ({', '.join(LANGUES)})", fichier)
        sortie[cle] = valeur
    return sortie, i


def _arguments(verbe, m, ligne, fichier):
    args = {k: v for k, v in m.groupdict().items() if v is not None}
    if verbe == "menu":
        chemin = [c.strip() for c in re.split(r"\s*[›>]\s*", args.pop("chemin"))]
        libelles = [re.fullmatch(_lib("l"), c) for c in chemin]
        if len(chemin) < 2 or not all(libelles):
            raise ErreurScenario(ligne, "menu attendu sous la forme : cliquer menu « Outils » › « Générateurs »",
                                 fichier)
        args["chemin"] = [lib.group("l") for lib in libelles]
    elif verbe in ("onglet", "outil"):
        args = {"libelle": (args.get("libelle") or args.get("nom")).strip()}
    elif verbe == "touche":
        try:
            args = {"touches": noms_touches.analyser(args["touches"])}
        except noms_touches.ToucheInconnue as erreur:
            raise ErreurScenario(ligne, str(erreur), fichier) from None
    elif verbe in ("tracer", "cliquer_plateau", "survoler_plateau"):
        points = {}
        for nom in ("a", "b", "p"):
            if nom + "x" in args:
                points[nom] = (_nombre(args[nom + "x"]), _nombre(args[nom + "y"]))
        args = points
    elif verbe in ("pause", "accelerer"):
        cle = "duree" if verbe == "pause" else "facteur"
        args = {cle: _nombre(args[cle])}
        if verbe == "accelerer" and args[cle] <= 0:
            raise ErreurScenario(ligne, "facteur d'accélération nul", fichier)
    elif verbe == "bandeau":
        args["position"] = args["position"].lower()
    if any(isinstance(v, str) and v == "" for v in args.values()):
        raise ErreurScenario(ligne, "libellé vide", fichier)
    return args


def lire_action(texte, ligne=0, fichier=None, carte=False):
    """Une ligne d'action (sans le « - ») → Action. Lève ErreurScenario si elle n'est pas du vocabulaire (celui des
    cartes si `carte`)."""
    texte = texte.strip()
    for verbe, motif in _MOTIFS_CARTE if carte else _MOTIFS:
        m = motif.match(texte)
        if m:
            if carte:
                return Action(verbe, _arguments_carte(m), ligne, texte)
            return Action(verbe, _arguments(verbe, m, ligne, fichier), ligne, texte)
    quoi = "action de carte inconnue" if carte else "action inconnue"
    raise ErreurScenario(ligne, f"{quoi} : « {texte} » (vocabulaire dans videos/README.md)", fichier)


def _arguments_carte(m):
    args = {k: v for k, v in m.groupdict().items() if v is not None}
    if "chemin_nu" in args:
        args["chemin"] = args.pop("chemin_nu")
    if "duree" in args:
        args["duree"] = _nombre(args["duree"])
    if "cote" in args:
        args["cote"] = args["cote"].lower()
    return args


def _etape(titre, ligne):
    """Étape d'après son titre : carte (« ouverture : … », « chapitre 2 : … »…), étape numérotée (« 2. … ») ou
    séquence simple."""
    m = _CARTE.match(titre)
    if m:
        genre = m.group("genre").lower()
        genre = "avant-apres" if genre.startswith("avant") else genre
        return Etape((m.group("titre") or "").strip(), ligne, genre=genre, numero=m.group("numero") or "")
    m = _NUMERO.match(titre)
    if m:
        return Etape(m.group("titre").strip(), ligne, numero=m.group("numero"))
    return Etape(titre, ligne)


def marque_titre(meta):
    """Marque « titre » de la timeline : ce que le montage doit savoir de l'en-tête."""
    return {"texte": meta["titre"], "sous_titre": meta["sous-titre"], "langue": meta["langue"],
            "theme": meta["theme"], "style": meta["style"], "voix": meta["voix"],
            "locuteur": meta["locuteur"], "debit": meta["debit"], "pause_phrases": meta["pause-phrases"]}


def filme(scenario):
    """Vrai si le scénario a au moins une séquence du logiciel à filmer (sinon : des cartes seulement)."""
    return any(etape.genre == "logiciel" for etape in scenario.etapes)


def carte(etape, dossier=""):
    """Données d'une carte pour le montage (marque « carte » de la timeline) ; chemins rendus absolus d'après
    `dossier`, celui du scénario."""
    def chemin(c):
        return os.path.abspath(os.path.join(dossier, os.path.expanduser(c)))
    donnees = {"genre": etape.genre, "titre": etape.titre, "numero": etape.numero, "texte": etape.texte,
               "voix": etape.dit, "duree": CARTES[etape.genre], "image": None, "cote": "droite", "avant": None,
               "apres": None}
    for action in etape.actions:
        a = action.args
        if action.verbe == "image":
            donnees["image"] = chemin(a["chemin"])
        elif action.verbe == "cote":
            donnees["cote"] = a["cote"]
        elif action.verbe == "duree":
            donnees["duree"] = a["duree"]
        else:
            donnees[action.verbe] = {"legende": a["legende"], "image": chemin(a["chemin"])}
    return donnees


def lire(texte, fichier=None):
    """Texte Markdown d'un scénario → Scenario. Les lignes de prose et les commentaires HTML sont ignorés."""
    lignes = texte.splitlines()
    meta, fin_en_tete = _en_tete(lignes, fichier)
    etapes = []
    commentaire = False
    for i, brute in enumerate(lignes[fin_en_tete:], fin_en_tete + 1):
        ligne = brute.strip()
        if commentaire or ligne.startswith("<!--"):
            commentaire = "-->" not in ligne
            continue
        if ligne.startswith("## "):
            etapes.append(_etape(ligne[3:].strip(), i))
        elif _VOIX.match(ligne):
            if not etapes:
                raise ErreurScenario(i, "voix avant le premier titre d'étape « ## »", fichier)
            texte_voix = _VOIX.match(ligne).group("texte").strip()
            if not texte_voix:
                raise ErreurScenario(i, "ligne « voix: » vide", fichier)
            etapes[-1].voix.append(texte_voix)
        elif ligne.startswith((">", "- ")):
            if not etapes:
                raise ErreurScenario(i, "texte ou action avant le premier titre d'étape « ## »", fichier)
            if ligne.startswith(">"):
                etapes[-1].textes.append(ligne[1:].strip())
            else:
                etapes[-1].actions.append(lire_action(ligne[2:], i, fichier, etapes[-1].genre != "logiciel"))
    if not etapes:
        raise ErreurScenario(len(lignes), "aucune étape (titre « ## »)", fichier)
    for etape in etapes:
        verbes = [a.verbe for a in etape.actions]
        if etape.genre == "avant-apres" and not ("avant" in verbes and "apres" in verbes):
            raise ErreurScenario(etape.ligne, "une carte avant/après demande une ligne « avant » et une ligne "
                                 "« après »", fichier)
    return Scenario(meta, etapes)


def lire_fichier(chemin):
    with open(chemin, encoding="utf-8") as f:
        return lire(f.read(), chemin)
