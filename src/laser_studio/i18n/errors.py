"""Message traduit d'une erreur de générateur (boîte, puzzle, boule de Noël, porte-clés, gabarit).

Chaque générateur lève une exception qui porte un `code` et un dictionnaire `info` ; le texte est la clé
`<préfixe>.err.<code>` remplie avec `info`. Clé inconnue : `generic_key` si elle est donnée, sinon
`<préfixe>.error` suivi du code entre parenthèses. Les nombres décimaux prennent la virgule, sauf en anglais."""
from laser_studio.i18n import get_current_language, tr


class _CommaNumber(float):
    """Nombre écrit avec une virgule décimale par `format` (« 2,0 mm » et non « 2.0 mm »)."""

    def __format__(self, spec):
        return float.__format__(self, spec).replace(".", ",")


def generator_error_text(prefix, error, generic_key=None):
    key = f"{prefix}.err.{error.code}"
    text = tr(key)
    if text == key:
        if generic_key is None:
            return tr(f"{prefix}.error") + f" ({error.code})"
        text = tr(generic_key)
    return format_numbers(text, **(error.info or {}))


def format_numbers(text, **values):
    """`text.format(**values)`, les nombres décimaux avec une virgule sauf en anglais ; le texte tel quel si la
    traduction n'a pas les bons champs."""
    if get_current_language() != "en":
        values = {k: _CommaNumber(v) if isinstance(v, float) else v for k, v in values.items()}
    try:
        return text.format(**values)
    except (KeyError, IndexError, ValueError):     # traduction sans les bons champs
        return text
