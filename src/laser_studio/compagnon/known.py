"""Compagnons appairés, mémorisés dans les préférences de Laser Studio (une liste JSON).

Chaque Compagnon : identifiant (celui de /discover, stable même si son adresse change), nom, adresse, port,
empreinte du certificat (vérifiée à chaque connexion) et token.

shortcut: le token est rangé dans les préférences, en clair comme le reste du profil de l'utilisateur ; passer
au trousseau du système (keyring) si le besoin apparaît.
"""
import json

PREFERENCES_KEY = "compagnons"
FIELDS = ("id", "name", "host", "port", "fingerprint", "token")


def load(preferences):
    """Compagnons mémorisés ([] si aucun ou illisible)."""
    try:
        items = json.loads(preferences.get(PREFERENCES_KEY, "[]") or "[]")
    except (TypeError, ValueError):
        return []
    return [{k: item.get(k) for k in FIELDS} for item in items if isinstance(item, dict) and item.get("id")]


def save(preferences, compagnons):
    preferences.set(PREFERENCES_KEY, json.dumps([{k: c.get(k) for k in FIELDS} for c in compagnons]))


def remember(preferences, compagnon):
    """Ajoute ou met à jour (même identifiant) un Compagnon appairé ; renvoie la liste."""
    compagnons = [c for c in load(preferences) if c["id"] != compagnon["id"]] + [compagnon]
    save(preferences, compagnons)
    return compagnons


def forget(preferences, compagnon_id):
    save(preferences, [c for c in load(preferences) if c["id"] != compagnon_id])


def update_address(preferences, compagnon_id, host, port):
    """Le Compagnon a changé d'adresse (vu par mDNS sous le même identifiant) : on garde son appairage."""
    compagnons = load(preferences)
    for compagnon in compagnons:
        if compagnon["id"] == compagnon_id:
            compagnon.update(host=host, port=port)
    save(preferences, compagnons)
