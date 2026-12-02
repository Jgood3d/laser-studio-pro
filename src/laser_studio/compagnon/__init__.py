"""Laser Studio Compagnon vu de Laser Studio, sans Qt : client HTTPS de l'API (client.py), découverte sur le
réseau local (discovery.py), Compagnons appairés mémorisés (known.py), caméra d'un Compagnon vue comme une
webcam (camera.py)."""
import datetime


def default_file_name(now=None):
    """Nom proposé pour un G-Code envoyé au Compagnon : « Laser Studio 2026-12-01 21:05 », reconnaissable dans
    la liste de ses fichiers."""
    return f"Laser Studio {(now or datetime.datetime.now()):%Y-%m-%d %H:%M}"
