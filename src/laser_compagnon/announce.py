"""Annonce du Compagnon sur le réseau local par mDNS / DNS-SD (Zeroconf) : Laser Studio écoute ces annonces
au lieu de balayer toutes les adresses (lent, souvent bloqué par les pare-feux).

Service « _laserstudio._tcp », port HTTPS, et seulement des informations publiques dans le TXT : identifiant,
nom, version de l'API et chemin de l'API. Le client confirme ensuite par GET /api/1/discover (empreinte du
certificat). Si deux Compagnons portent le même nom, le second est renommé (« Atelier (2) »).

Seules les fonctions de zeroconf 0.47 sont utilisées (version de Raspberry Pi OS « bookworm »).
"""
import ipaddress
import logging
import socket

from laser_compagnon import API_VERSION, __version__

log = logging.getLogger("laser_compagnon.announce")

SERVICE_TYPE = "_laserstudio._tcp.local."


def local_addresses():
    """Adresses IPv4 des interfaces réseau, sans la boucle locale (127.x)."""
    import ifaddr                                  # import local : dépendance de zeroconf, utile ici seulement
    found = []
    for adapter in ifaddr.get_adapters():
        for ip in adapter.ips:
            if isinstance(ip.ip, str) and not ipaddress.ip_address(ip.ip).is_loopback and ip.ip not in found:
                found.append(ip.ip)
    return found


def service_info(compagnon_id, name, port, addresses):
    """Description du service annoncé (zeroconf.ServiceInfo)."""
    from zeroconf import ServiceInfo
    host = socket.gethostname().split(".")[0]
    return ServiceInfo(
        SERVICE_TYPE, f"{name}.{SERVICE_TYPE}", port=port, parsed_addresses=addresses, server=f"{host}.local.",
        properties={"id": compagnon_id, "name": name, "api": str(API_VERSION), "path": f"/api/{API_VERSION}",
                    "version": __version__})


class Announcer:
    """Annonce démarrée par start(), retirée par stop() (le réseau apprend alors le départ du Compagnon).
    `zeroconf_factory` est remplaçable dans les tests."""

    def __init__(self, compagnon_id, name, port, zeroconf_factory=None, addresses=None):
        self.compagnon_id = compagnon_id
        self.name = name
        self.port = port
        self._factory = zeroconf_factory
        self._addresses = addresses
        self._zeroconf = None
        self._info = None

    def start(self):
        addresses = self._addresses if self._addresses is not None else local_addresses()
        if not addresses:
            log.warning("mDNS : aucune adresse réseau, Compagnon non annoncé (saisie manuelle de l'adresse)")
            return False
        if self._factory is None:
            from zeroconf import Zeroconf                    # import local : seulement quand on annonce
            self._factory = Zeroconf
        self._info = service_info(self.compagnon_id, self.name, self.port, addresses)
        self._zeroconf = self._factory()
        self._zeroconf.register_service(self._info, allow_name_change=True)
        log.info("mDNS : annoncé comme %s sur %s, port %d", self._info.name, ", ".join(addresses), self.port)
        return True

    @property
    def announced_name(self):
        """Nom réellement annoncé (peut différer du nom configuré en cas de doublon sur le réseau)."""
        return self._info.name if self._info else None

    def stop(self):
        if self._zeroconf is None:
            return
        log.info("mDNS : retrait de l'annonce %s", self._info.name)
        try:
            self._zeroconf.unregister_service(self._info)
        finally:
            self._zeroconf.close()
            self._zeroconf = None
