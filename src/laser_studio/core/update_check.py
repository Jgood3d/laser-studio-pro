"""Search for new versions (application, design library): when to ask GitHub, and what was answered. No network and no
window here: controllers/app_update.py and the library page do the rest.

- Only the application started by main.py asks (`activate`): a test or a tool never goes online.
- "Warn me when a new version is available" (Settings) turns everything off.
- At most one successful question a day per subject ("app", "library"); in between, the last answer is used again, so
  that the message does not vanish at the next opening. A failure (no connection) is not remembered.
- A message closed by the user does not come back for the same version.
"""
import json
import time

ENABLED_KEY = "updates/check"
DAY_S = 24 * 3600
APP, LIBRARY = "app", "library"

_active = False


def activate():
    """The real application is running: questions are allowed."""
    global _active
    _active = True


def _preferences():
    from laser_studio.core.preferences import ui_preferences   # Qt: loaded on first use
    return ui_preferences()


def enabled():
    """Choice of the user.

    Returns:
        True unless unticked in the settings.
    """
    return _preferences().get_bool(ENABLED_KEY, True)


def set_enabled(value):
    """Keep the choice of the user.

    Args:
        value: True to be warned of the new versions.
    """
    _preferences().set(ENABLED_KEY, bool(value))


def allowed():
    """May the application look for new versions, and tell about them?

    Returns:
        True in the real application, unless turned off.
    """
    return _active and enabled()


def due(subject, now=None):
    """Must GitHub be asked again?

    Args:
        subject: APP or LIBRARY.
        now: time in seconds, for tests.

    Returns:
        True if the last answer is more than a day old (or dated in the future: clock put right since).
    """
    elapsed = (time.time() if now is None else now) - _preferences().get_float(f"updates/{subject}_time", 0.0)
    return not 0 <= elapsed < DAY_S


def remember(subject, answer, now=None):
    """Keep an answer.

    Args:
        subject: APP or LIBRARY.
        answer: value writable as JSON; None: nothing is published.
        now: time in seconds, for tests.
    """
    preferences = _preferences()
    preferences.set(f"updates/{subject}_answer", json.dumps(answer))
    preferences.set(f"updates/{subject}_time", time.time() if now is None else now)


def last_answer(subject):
    """Last answer kept.

    Args:
        subject: APP or LIBRARY.

    Returns:
        The value given to `remember`, or None.
    """
    try:
        return json.loads(_preferences().get(f"updates/{subject}_answer") or "null")
    except (TypeError, ValueError):
        return None


def dismiss(subject, version):
    """The user closed the message about this version.

    Args:
        subject: APP or LIBRARY.
        version: text which identifies it.
    """
    _preferences().set(f"updates/{subject}_dismissed", version)


def dismissed(subject, version):
    """Did the user close the message about this version?

    Args:
        subject: APP or LIBRARY.
        version: text which identifies it.

    Returns:
        True if it must not be shown again.
    """
    return _preferences().get(f"updates/{subject}_dismissed", "") == version
