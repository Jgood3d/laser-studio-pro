"""Duration shown to the user, the same everywhere (generated G-Code, test matrix, back and forth pattern, quick
estimate): "46 s", "3 min 12 s", "2 h 05 min", translated units.

    duration_text(192)      # "3 min 12 s"
"""
from laser_studio.gcode.common import duration_parts
from laser_studio.i18n import tr


def duration_text(seconds):
    """Translated text of a duration in seconds.

    Args:
        seconds: duration in seconds.

    Returns:
        The text, in hours and minutes, minutes and seconds, or seconds.
    """
    hours, minutes, secs = duration_parts(seconds)
    if hours:
        return tr("time.hours").format(h=hours, m=minutes)
    if minutes:
        return tr("time.minutes").format(m=minutes, s=secs)
    return tr("time.seconds").format(s=secs)
