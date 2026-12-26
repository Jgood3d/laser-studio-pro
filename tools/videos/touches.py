"""Noms des touches des vidéos : lecture d'un raccourci écrit dans un scénario, affichage en « keycaps » dans la
langue de la vidéo, et traduction pour xdotool et pour Qt. Sans Qt, testable sans écran.

    touches = analyser("Ctrl+Maj+Z")          # ["Ctrl", "Shift", "Z"] (noms internes)
    afficher(touches, "fr")                   # "Ctrl + Maj + Z"
    keycaps(touches, "en")                    # ["Ctrl", "Shift", "Z"]
    pour_xdotool(touches)                     # "ctrl+shift+z"
    depuis_qt("Ctrl+Return")                  # ["Ctrl", "Enter"]
"""
import re

# Nom interne → (nom pour xdotool, nom dans la chaîne « portable » de QKeySequence).
SPECIALES = {
    "Ctrl": ("ctrl", "Ctrl"), "Shift": ("shift", "Shift"), "Alt": ("alt", "Alt"), "Meta": ("super", "Meta"),
    "Enter": ("Return", "Return"), "Esc": ("Escape", "Esc"), "Tab": ("Tab", "Tab"), "Space": ("space", "Space"),
    "Backspace": ("BackSpace", "Backspace"), "Delete": ("Delete", "Del"), "Insert": ("Insert", "Ins"),
    "Up": ("Up", "Up"), "Down": ("Down", "Down"), "Left": ("Left", "Left"), "Right": ("Right", "Right"),
    "Home": ("Home", "Home"), "End": ("End", "End"), "PageUp": ("Prior", "PgUp"), "PageDown": ("Next", "PgDown"),
    **{f"F{n}": (f"F{n}", f"F{n}") for n in range(1, 13)},
}
MODIFICATEURS = ("Ctrl", "Shift", "Alt", "Meta")

# Ce qu'on peut écrire dans un scénario (minuscules), dans toutes les langues des vidéos → nom interne.
SYNONYMES = {
    "ctrl": "Ctrl", "contrôle": "Ctrl", "control": "Ctrl", "strg": "Ctrl",
    "maj": "Shift", "shift": "Shift", "umschalt": "Shift", "mayús": "Shift", "mayus": "Shift",
    "alt": "Alt", "meta": "Meta", "super": "Meta", "cmd": "Meta",
    "entrée": "Enter", "entree": "Enter", "enter": "Enter", "return": "Enter", "eingabe": "Enter", "intro": "Enter",
    "échap": "Esc", "echap": "Esc", "esc": "Esc", "escape": "Esc",
    "tab": "Tab", "espace": "Space", "space": "Space", "leertaste": "Space", "espacio": "Space",
    "retour arrière": "Backspace", "backspace": "Backspace", "rücktaste": "Backspace", "retroceso": "Backspace",
    "suppr": "Delete", "supprimer": "Delete", "delete": "Delete", "del": "Delete", "entf": "Delete", "supr": "Delete",
    "inser": "Insert", "insert": "Insert", "ins": "Insert",
    "haut": "Up", "up": "Up", "bas": "Down", "down": "Down", "gauche": "Left", "left": "Left",
    "droite": "Right", "right": "Right", "début": "Home", "home": "Home", "origine": "Home", "fin": "End",
    "end": "End", "pgup": "PageUp", "pageup": "PageUp", "page préc": "PageUp", "pgdown": "PageDown",
    "pagedown": "PageDown", "page suiv": "PageDown",
    **{f"f{n}": f"F{n}" for n in range(1, 13)},
}
# Noms des touches spéciales à l'écran, par langue (les autres touches s'affichent telles quelles).
AFFICHAGE = {
    "fr": {"Shift": "Maj", "Enter": "Entrée", "Esc": "Échap", "Space": "Espace", "Backspace": "Retour arrière",
           "Delete": "Suppr", "Insert": "Inser", "Home": "Début", "End": "Fin", "PageUp": "Page préc.",
           "PageDown": "Page suiv."},
    "en": {"PageUp": "Page Up", "PageDown": "Page Down"},
    "de": {"Ctrl": "Strg", "Shift": "Umschalt", "Enter": "Eingabe", "Space": "Leertaste", "Backspace": "Rücktaste",
           "Delete": "Entf", "Insert": "Einfg", "Home": "Pos1", "End": "Ende", "PageUp": "Bild ↑",
           "PageDown": "Bild ↓"},
    "es": {"Shift": "Mayús", "Enter": "Intro", "Space": "Espacio", "Backspace": "Retroceso", "Delete": "Supr",
           "Insert": "Insert", "Home": "Inicio", "End": "Fin", "PageUp": "Re Pág", "PageDown": "Av Pág"},
}
FLECHES = {"Up": "↑", "Down": "↓", "Left": "←", "Right": "→"}
# Caractères seuls que xdotool ne connaît que par leur nom de touche X.
XDOTOOL_SIGNES = {"+": "plus", "-": "minus", "*": "asterisk", "/": "slash", "=": "equal", ".": "period",
                  ",": "comma", "(": "parenleft", ")": "parenright", "[": "bracketleft", "]": "bracketright"}


class ToucheInconnue(ValueError):
    """Nom de touche que le scénario ne peut pas envoyer."""


def _une(nom):
    cle = nom.strip()
    if not cle:
        raise ToucheInconnue("touche vide")
    interne = SYNONYMES.get(cle.lower())
    if interne:
        return interne
    if len(cle) == 1:
        return cle.upper()
    raise ToucheInconnue(f"touche inconnue : « {cle} »")


def analyser(texte):
    """« Ctrl+Z », « Maj + F6 », « Entrée », « Ctrl++ » → liste de noms internes, modificateurs d'abord.
    Lève ToucheInconnue pour un nom qu'on ne sait pas envoyer."""
    texte = texte.strip()
    plus_final = texte.endswith("++") or texte == "+"
    if plus_final:
        texte = texte[:-1].rstrip("+ ").strip()
    morceaux = [m for m in re.split(r"\s*\+\s*", texte) if m] if texte else []
    touches = [_une(m) for m in morceaux] + (["+"] if plus_final else [])
    if not touches:
        raise ToucheInconnue("touche vide")
    if any(t not in MODIFICATEURS for t in touches[:-1]) or touches[-1] in MODIFICATEURS and len(touches) > 1:
        raise ToucheInconnue(f"raccourci mal formé : « {texte} » (modificateurs d'abord, puis une seule touche)")
    return touches


def keycaps(touches, langue="fr"):
    """Libellés des touches à l'écran, dans la langue de la vidéo (anglais pour une langue inconnue)."""
    noms = AFFICHAGE.get(langue, AFFICHAGE["en"])
    return [FLECHES.get(t) or noms.get(t, t) for t in touches]


def afficher(touches, langue="fr"):
    """« Ctrl + Z » : les keycaps reliés par « + »."""
    return " + ".join(keycaps(touches, langue))


def pour_xdotool(touches):
    """Argument de « xdotool key » (ctrl+z, shift+F6, Return…)."""
    return "+".join(SPECIALES[t][0] if t in SPECIALES else XDOTOOL_SIGNES.get(t, t.lower()) for t in touches)


def pour_qt(touches):
    """Chaîne « portable » de QKeySequence (Ctrl+Z, Return, Del…), pour retrouver l'action qui a ce raccourci."""
    return "+".join(SPECIALES[t][1] if t in SPECIALES else t for t in touches)


def depuis_qt(portable):
    """Inverse de pour_qt, pour le raccourci d'une QAction : « Ctrl+Return » → ["Ctrl", "Enter"]."""
    qt = {v[1].lower(): k for k, v in SPECIALES.items()}
    qt.update({"enter": "Enter", "escape": "Esc", "pgdown": "PageDown", "pgup": "PageUp"})
    morceaux = analyser_brut(portable)
    return [qt.get(m.lower(), SYNONYMES.get(m.lower(), m.upper() if len(m) == 1 else m)) for m in morceaux]


def analyser_brut(texte):
    """Morceaux d'un raccourci séparés par « + » (« Ctrl++ » donne ["Ctrl", "+"])."""
    if texte.endswith("++"):
        return [m for m in texte[:-2].split("+") if m] + ["+"]
    return [m for m in texte.split("+") if m]
