"""Search for an action by its name (F3): matching of the typed text, without Qt, testable alone.

    entries = [Entry("Cadrer", "Job", shortcut="F6", run=...), ...]
    search(entries, "cadr", synonyms)        # the matching entries, the best first

Neither accents nor capitals count. Each typed word must be found in the name of the action, in the place where
it is, or in a word of close meaning (`synonyms`, translated text "search.synonyms").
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
    """A line of the search. `place`: where the action is; `why()`: why it is impossible right now ("": possible),
    reread when launching it; `run()`: launches it; `shows`: `run` only shows the button or setting, without
    activating it; `checked`: option ticked; `source`: the original action or widget.
    """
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
    """Words of `text`, lowercase and without accents: "Édition des nœuds" -> ["edition", "des", "noeuds"].

    Args:
        text: any text.

    Returns:
        The list of words.
    """
    text = unicodedata.normalize("NFD", text.casefold().translate(LIGATURES))
    return re.findall(r"[^\W_]+", "".join(ch for ch in text if not unicodedata.combining(ch)))


def _starts(candidates, token):
    return any(word.startswith(token) for word in candidates)


def _score(token, label, place, synonyms):
    """0 (a word of the name) to 4 (a word of close meaning): the smallest is the best; None, nothing in common."""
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
    """Entries matching `query`, the best first (all, in their order, if nothing is typed). `synonyms`: groups of
    close words, "lancer graver envoyer | couper decouper".

    Args:
        entries: entries with `label` and `place`.
        query: typed text.
        synonyms: groups of close words, separated by vertical bars.

    Returns:
        The matching entries, best first.
    """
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
