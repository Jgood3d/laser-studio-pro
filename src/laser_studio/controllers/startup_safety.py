"""When to show the safety warning at startup.

Like the "tips of the day" of some applications, the warning has a "Ne plus afficher à chaque démarrage" (do not
show at each startup) box. Ticked, it only comes back as a reminder, every REMINDER_EVERY startups. The
environment variable NOWARNING (any value but empty or "0") disables it completely, for tests.

    policy = StartupSafetyPolicy(ui_preferences())
    if policy.should_show_at_launch():
        accepted, hide = confirm_startup_safety(None, policy.hidden())
        if accepted:
            policy.record(hide)

`settings`: Preferences (core/preferences.py); in tests, Preferences(MemoryStore()).
"""

import os

# Reminder when the "Ne plus afficher" (do not show again) box is checked: one startup in 30.
REMINDER_EVERY = 30
# Environment variable that disables the warning (tests).
DISABLE_ENV = "NOWARNING"

HIDDEN_KEY = "startup_safety/hidden"
COUNT_KEY = "startup_safety/launches_since_shown"


def _as_bool(value):
    """QSettings sometimes returns booleans as text."""
    return value in (True, "true", "True", "1", 1)


class StartupSafetyPolicy:
    """Display rule of the safety warning at startup."""

    def __init__(self, settings, environ=None):
        self._settings = settings
        self._environ = os.environ if environ is None else environ

    def disabled(self):
        """True if NOWARNING disables the warning.

        Returns:
            True if the environment variable is set.
        """
        return self._environ.get(DISABLE_ENV, "") not in ("", "0")

    def hidden(self):
        """True if the user ticked "Ne plus afficher" (do not show again).

        Returns:
            The state of the box.
        """
        return _as_bool(self._settings.get(HIDDEN_KEY, False))

    def should_show_at_launch(self):
        """To call once per startup: must the warning be shown?

        Always, unless the box is ticked: then only one startup out of REMINDER_EVERY (this startup counts).
        Never with NOWARNING.

        Returns:
            True if the warning must be shown.
        """
        if self.disabled():
            return False
        if not self.hidden():
            return True
        try:
            count = int(self._settings.get(COUNT_KEY, 0)) + 1
        except (TypeError, ValueError):
            count = 1
        if count >= REMINDER_EVERY:
            self._settings.set(COUNT_KEY, 0)
            return True
        self._settings.set(COUNT_KEY, count)
        return False

    def record(self, hide):
        """The user validated the warning, "Ne plus afficher" box ticked (`hide`) or not. The count of startups
        starts again from zero.

        Args:
            hide: state of the box.
        """
        self._settings.set(HIDDEN_KEY, bool(hide))
        self._settings.set(COUNT_KEY, 0)
