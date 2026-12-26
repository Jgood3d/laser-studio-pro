"""Moving the selection with the keyboard arrows (without Qt): step according to the keys held."""
NUDGE_STEP_MM = 1.0          # arrow alone
NUDGE_COARSE_MM = 10.0       # with Shift
NUDGE_FINE_MM = 0.1          # with Alt (takes priority if Shift is also pressed)
NUDGE_UNDO_WINDOW_S = 0.8    # presses closer than this: a single "Annuler" (undo) for the series


def nudge_step(shift=False, alt=False):
    """Arrow move step (mm): normal, large with Shift, fine with Alt.

    Args:
        shift: Shift pressed.
        alt: Alt pressed.

    Returns:
        The step in mm.
    """
    if alt:
        return NUDGE_FINE_MM
    return NUDGE_COARSE_MM if shift else NUDGE_STEP_MM
