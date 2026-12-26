"""Variable text, without Qt: fields in braces replaced at drawing and engraving.

    expand("Batch {n:03} of {date}", number=7)      # "Batch 007 of 12/12/2026"

Fields: {date} (DD/MM/YYYY), {heure} (HH:MM), {annee}, {n} (number of the copy, 1 outside series duplication;
{n:03} on three digits). An unknown or misspelled field stays as is: the text of a customer may contain braces.
"""
import datetime
import re

_FIELD = re.compile(r"\{(date|heure|annee|n)(?::(0\d))?\}")


def has_number(text):
    """True if `text` contains the {n} field: series duplication then numbers its copies.

    Args:
        text: text, None accepted.

    Returns:
        True with {n}.
    """
    return any(m.group(1) == "n" for m in _FIELD.finditer(str(text or "")))


def expand(text, number=1, now=None):
    """`text` with its fields replaced; `now` (datetime): the time to write, now by default.

    Args:
        text: text with fields.
        number: value of {n}.
        now: `datetime` to write, None for now.

    Returns:
        The expanded text.
    """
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
