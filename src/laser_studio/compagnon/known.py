"""Paired Compagnons, stored in the preferences of Laser Studio (a JSON list).

Each Compagnon: identifier (that of /discover, stable even if its address changes), name, address, port,
certificate fingerprint (checked at each connection) and token.

shortcut: the token is kept in the preferences, in clear like the rest of the user profile; move to the system
keyring if the need appears.
"""
import json

PREFERENCES_KEY = "compagnons"
FIELDS = ("id", "name", "host", "port", "fingerprint", "token")


def load(preferences):
    """Stored Compagnons ([] if none or unreadable).

    Args:
        preferences: preferences holding the list.

    Returns:
        One dictionary per Compagnon.
    """
    try:
        items = json.loads(preferences.get(PREFERENCES_KEY, "[]") or "[]")
    except (TypeError, ValueError):
        return []
    return [{k: item.get(k) for k in FIELDS} for item in items if isinstance(item, dict) and item.get("id")]


def save(preferences, compagnons):
    """Store the list of Compagnons.

    Args:
        preferences: preferences holding the list.
        compagnons: Compagnons to store, only the known fields are kept.
    """
    preferences.set(PREFERENCES_KEY, json.dumps([{k: c.get(k) for k in FIELDS} for c in compagnons]))


def remember(preferences, compagnon):
    """Add or update (same identifier) a paired Compagnon; returns the list.

    Args:
        preferences: preferences holding the list.
        compagnon: paired Compagnon.

    Returns:
        The stored list.
    """
    compagnons = [c for c in load(preferences) if c["id"] != compagnon["id"]] + [compagnon]
    save(preferences, compagnons)
    return compagnons


def forget(preferences, compagnon_id):
    """Remove a paired Compagnon.

    Args:
        preferences: preferences holding the list.
        compagnon_id: identifier of the Compagnon to remove.
    """
    save(preferences, [c for c in load(preferences) if c["id"] != compagnon_id])


def update_address(preferences, compagnon_id, host, port):
    """The Compagnon changed address (seen by mDNS under the same identifier): its pairing is kept.

    Args:
        preferences: preferences holding the list.
        compagnon_id: identifier of the Compagnon.
        host: new address.
        port: new port.
    """
    compagnons = load(preferences)
    for compagnon in compagnons:
        if compagnon["id"] == compagnon_id:
            compagnon.update(host=host, port=port)
    save(preferences, compagnons)
