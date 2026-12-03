"""Configuration du Compagnon (config.toml) et identifiant unique.

    name = "Atelier"                        # nom affiché dans Laser Studio (par défaut : nom de la machine)
    port = 8443                             # port HTTPS
    data_dir = "/var/lib/laser-compagnon"   # fichiers, historique, tokens, identifiant
    tls_dir = "/etc/laser-compagnon/tls"    # certificat HTTPS (cert.pem) et sa clé (key.pem), créés au premier
    lancement
    max_file_mb = 200                       # taille maximale d'un fichier G-Code envoyé
    max_storage_mb = 2000                   # place totale des fichiers enregistrés

Une clé inconnue ou une valeur du mauvais type est refusée au démarrage (ConfigError) : une faute de
frappe ne doit pas passer inaperçue sur un appareil qui pilote un laser.
"""
import os
import socket
import tomllib
import uuid

from laser_common.files import atomic_write_text

DEFAULT_CONFIG_PATH = "/etc/laser-compagnon/config.toml"
DEFAULTS = {
    "name": None,          # None : nom de la machine (socket.gethostname)
    "port": 8443,
    "data_dir": "/var/lib/laser-compagnon",
    "tls_dir": "/etc/laser-compagnon/tls",
    "max_file_mb": 200,
    "max_storage_mb": 2000,
}
ID_FILE = "compagnon_id"


class ConfigError(ValueError):
    """Configuration illisible ou invalide (message destiné à l'administrateur)."""


def load_config(path=None):
    """Configuration complète : valeurs par défaut, remplacées par celles du fichier `path` s'il existe."""
    config = dict(DEFAULTS)
    if path and os.path.exists(path):
        try:
            with open(path, "rb") as f:
                values = tomllib.load(f)
        except (OSError, tomllib.TOMLDecodeError) as e:
            raise ConfigError(f"{path} : {e}") from e
        unknown = sorted(set(values) - set(DEFAULTS))
        if unknown:
            raise ConfigError(f"{path} : clé(s) inconnue(s) : {', '.join(unknown)}")
        config.update(values)
    return validate(config)


def validate(config):
    """Vérifie les types et les bornes ; renvoie la configuration avec le nom par défaut rempli."""
    if config["name"] is None:
        config["name"] = socket.gethostname()
    if not isinstance(config["name"], str) or not config["name"].strip():
        raise ConfigError("name : texte non vide attendu")
    port = config["port"]
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ConfigError(f"port : entier de 1 à 65535 attendu, pas {port!r}")
    for key in ("data_dir", "tls_dir"):
        if not isinstance(config[key], str) or not config[key]:
            raise ConfigError(f"{key} : chemin attendu")
    for key in ("max_file_mb", "max_storage_mb"):
        value = config[key]
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ConfigError(f"{key} : entier positif attendu, pas {value!r}")
    if config["max_file_mb"] > config["max_storage_mb"]:
        raise ConfigError("max_file_mb ne peut pas dépasser max_storage_mb")
    return config


def compagnon_id(data_dir):
    """Identifiant unique et stable du Compagnon : créé au premier lancement dans `data_dir`, puis relu.
    Laser Studio retrouve un Compagnon par cet identifiant, même s'il change d'adresse IP."""
    path = os.path.join(data_dir, ID_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            value = f.read().strip()
        return str(uuid.UUID(value))
    except FileNotFoundError:
        pass
    except ValueError as e:
        # Fichier abîmé : ne pas le remplacer en silence, Laser Studio verrait un autre Compagnon.
        raise ConfigError(f"{path} : identifiant illisible ({e})") from e
    os.makedirs(data_dir, mode=0o700, exist_ok=True)
    value = str(uuid.uuid4())
    atomic_write_text(path, value + "\n")
    return value
