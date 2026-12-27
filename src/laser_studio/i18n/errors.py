"""Translated message of a generator error (box, puzzle, Christmas ornament, keychain, jig).

Each generator raises an exception carrying a `code` and an `info` dictionary; the text is the
`<prefix>.err.<code>` key filled with `info`. Unknown key: `generic_key` if given, otherwise `<prefix>.error`
followed by the code in parentheses. Decimal numbers take a comma, except in English.
"""
from laser_studio.i18n import get_current_language, tr


class _CommaNumber(float):
    """Number written with a decimal comma by `format` ("2,0 mm" and not "2.0 mm")."""

    def __format__(self, spec):
        return float.__format__(self, spec).replace(".", ",")


def generator_error_text(prefix, error, generic_key=None):
    """Translated message of the generator error `error`, whose translation keys start with `prefix` (see the module
    docstring).

    Args:
        prefix: start of the translation keys of the generator.
        error: generator error with its `code` and `info`.
        generic_key: key used when the code has no translation, None for the generic text with the code.

    Returns:
        The message.
    """
    key = f"{prefix}.err.{error.code}"
    text = tr(key)
    if text == key:
        if generic_key is None:
            return tr(f"{prefix}.error") + f" ({error.code})"
        text = tr(generic_key)
    return format_numbers(text, **(error.info or {}))


def format_numbers(text, **values):
    """`text.format(**values)`, decimal numbers with a comma except in English; the text as is if the translation does
    not have the right fields.

    Args:
        text: format string.
        values: values of its fields.

    Returns:
        The formatted text.
    """
    if get_current_language() != "en":
        values = {k: _CommaNumber(v) if isinstance(v, float) else v for k, v in values.items()}
    try:
        return text.format(**values)
    except (KeyError, IndexError, ValueError):     # translation without the right fields
        return text
