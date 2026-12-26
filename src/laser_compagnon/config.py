"""Configuration of the Compagnon (config.toml) and unique identifier.

    name = "Atelier"                        # name displayed in Laser Studio (default: machine name)
    port = 8443                             # HTTPS port
    data_dir = "/var/lib/laser-compagnon"   # files, history, tokens, identifier
    tls_dir = "/etc/laser-compagnon/tls"    # HTTPS certificate (cert.pem) and its key (key.pem), created at
    first start
    max_file_mb = 200                       # maximum size of an uploaded G-Code file
    max_storage_mb = 2000                   # total room of the saved files

An unknown key or a value of the wrong type is refused at startup (ConfigError): a typo must not go unnoticed on
a device which drives a laser.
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
    """Unreadable or invalid configuration (message for the administrator)."""


def load_config(path=None):
    """Complete configuration: default values, replaced by those of the file `path` if it exists.

    Args:
        path: TOML file, None or missing file for the default values.

    Returns:
        The complete validated configuration.

    Raises:
        ConfigError: unreadable file, unknown key or invalid value.
    """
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
    """Check the types and bounds; returns the configuration with the default name filled.

    Args:
        config: configuration to check, completed in place.

    Returns:
        The same dictionary.

    Raises:
        ConfigError: wrong type or value out of bounds.
    """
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
    """Unique and stable identifier of the Compagnon: created at the first start in `data_dir`, then read again.
    Laser Studio finds a Compagnon again by this identifier, even if its IP address changes.

    Args:
        data_dir: data directory, created if needed.

    Returns:
        The UUID as a string.

    Raises:
        ConfigError: the identifier file is unreadable.
    """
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
