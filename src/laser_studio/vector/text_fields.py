"""Texte variable, sans Qt : des champs entre accolades remplacés au dessin et à la gravure.

    expand("Lot {n:03} du {date}", number=7)      # « Lot 007 du 12/12/2026 »

Champs : {date} (JJ/MM/AAAA), {heure} (HH:MM), {annee}, {n} (numéro de l'exemplaire, 1 hors duplication en série ;
{n:03} sur trois chiffres). Un champ inconnu ou mal écrit reste tel quel : le texte d'un client peut contenir des
accolades.
"""
import datetime
import re

_FIELD = re.compile(r"\{(date|heure|annee|n)(?::(0\d))?\}")


def has_number(text):
    """Vrai si `text` contient le champ {n} : la duplication en série numérote alors ses exemplaires."""
    return any(m.group(1) == "n" for m in _FIELD.finditer(str(text or "")))


def expand(text, number=1, now=None):
    """`text` avec ses champs remplacés ; `now` (datetime) : l'heure à écrire, maintenant par défaut."""
    text = str(text or "")
    if "{" not in text:
        return text
    now = now or datetime.datetime.now()

    def value(match):
        name, width = match.groups()
        if name == "n":
            return str(number).zfill(int(width)) if width else str(number)
        return {"date": now.strftime("%d/%m/%Y"), "heure": now.strftime("%H:%M"), "annee": str(now.year)}[name]

    return _FIELD.sub(value, text)
