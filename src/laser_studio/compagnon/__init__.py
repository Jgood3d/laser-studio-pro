"""Laser Studio Compagnon seen from Laser Studio, without Qt: HTTPS client of the API (client.py), discovery on the
local network (discovery.py), stored paired Compagnons (known.py), camera of a Compagnon seen as a webcam
(camera.py).
"""
import datetime


def default_file_name(now=None):
    """Name proposed for a G-Code sent to the Compagnon: "Laser Studio 2026-12-01 21:05", recognisable in the list
    of its files.

    Args:
        now: datetime to use, None for the current time.

    Returns:
        The name.
    """
    return f"Laser Studio {(now or datetime.datetime.now()):%Y-%m-%d %H:%M}"
