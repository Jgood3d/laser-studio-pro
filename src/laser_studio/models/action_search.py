"""Recherche d'une action par son nom (F3) : correspondance du texte tapé, sans Qt, testable seule.

    entries = [Entry("Cadrer", "Job", shortcut="F6", run=...), ...]
    search(entries, "cadr", synonyms)        # les entrées qui conviennent, les meilleures d'abord

Ni les accents ni les majuscules ne comptent. Chaque mot tapé doit se retrouver dans le nom de l'action, dans
l'endroit où elle se trouve, ou dans un mot de sens voisin (`synonyms`, texte traduit « search.synonyms »).
"""
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

ACTION = "action"
SETTING = "setting"
LIGATURES = str.maketrans({"œ": "oe", "æ": "ae"})
# Un mot tapé plus court ne se cherche qu'au début des mots : « g » trouverait tout.
MIN_INSIDE = 3


def _possible():
    return ""


@dataclass
class Entry:
    """Une ligne de la recherche. `place` : où se trouve l'action ; `why()` : pourquoi elle est impossible en ce
    moment ("" : possible), relu au moment de la lancer ; `run()` : la lance ; `shows` : `run` ne fait que montrer
    le bouton ou le réglage, sans l'actionner ; `checked` : option cochée ; `source` : l'action ou le widget
    d'origine."""
    label: str
    place: str
    run: Callable[[], object]
    shortcut: str = ""
    why: Callable[[], str] = _possible
    kind: str = ACTION
    shows: bool = False
    checked: bool = False
    source: object = None
    reason: str = ""                  # why() relevé à l'ouverture, pour l'affichage


def words(text):
    """Mots de `text`, en minuscules et sans accents : « Édition des nœuds » -> ["edition", "des", "noeuds"]."""
    text = unicodedata.normalize("NFD", text.casefold().translate(LIGATURES))
    return re.findall(r"[^\W_]+", "".join(ch for ch in text if not unicodedata.combining(ch)))


def _starts(candidates, token):
    return any(word.startswith(token) for word in candidates)


def _score(token, label, place, synonyms):
    """0 (un mot du nom) à 4 (un mot de sens voisin) : le plus petit est le meilleur ; None, rien de commun."""
    if token in label:
        return 0
    if _starts(label, token):
        return 1
    if len(token) >= MIN_INSIDE:
        if any(token in word for word in label):
            return 2
        if any(_starts(label, near) for group in synonyms if _starts(group, token) for near in group):
            return 4
    return 3 if _starts(place, token) else None


def search(entries, query, synonyms=""):
    """Entrées qui conviennent à `query`, les meilleures d'abord (toutes, dans leur ordre, si rien n'est tapé).
    `synonyms` : groupes de mots voisins, « lancer graver envoyer | couper decouper »."""
    tokens = words(query)
    if not tokens:
        return list(entries)
    groups = [words(group) for group in synonyms.split("|")]
    found = []
    for rank, entry in enumerate(entries):
        label, place = words(entry.label), words(entry.place)
        scores = [_score(token, label, place, groups) for token in tokens]
        if None not in scores:
            found.append((sum(scores), label[:len(tokens)] != tokens, rank, entry))
    return [entry for *_key, entry in sorted(found, key=lambda row: row[:3])]
