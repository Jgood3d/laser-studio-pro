"""Announcement of the Compagnon on the local network through mDNS / DNS-SD (Zeroconf): Laser Studio listens to
these announcements instead of scanning all addresses (slow, often blocked by firewalls).

Service "_laserstudio._tcp", HTTPS port, and only public information in the TXT: identifier, name, API version
and API path. The client then confirms with GET /api/1/discover (certificate fingerprint). If two Compagnons bear
the same name, the second is renamed ("Atelier (2)").

Only the functions of zeroconf 0.47 are used (version of Raspberry Pi OS "bookworm").
"""
import ipaddress
import logging
import socket

from laser_compagnon import API_VERSION, __version__

log = logging.getLogger("laser_compagnon.announce")

SERVICE_TYPE = "_laserstudio._tcp.local."


def local_addresses():
    """IPv4 addresses of the network interfaces, without the loopback (127.x).

    Returns:
        The list of IPv4 addresses as strings, possibly empty.
    """
    import ifaddr                                  # import local : dépendance de zeroconf, utile ici seulement
    found = []
    for adapter in ifaddr.get_adapters():
        for ip in adapter.ips:
            if isinstance(ip.ip, str) and not ipaddress.ip_address(ip.ip).is_loopback and ip.ip not in found:
                found.append(ip.ip)
    return found


def service_info(compagnon_id, name, port, addresses):
    """Description of the announced service (zeroconf.ServiceInfo).

    Args:
        compagnon_id: unique identifier of the Compagnon.
        name: displayed name.
        port: HTTPS port.
        addresses: IPv4 addresses to announce.

    Returns:
        The `zeroconf.ServiceInfo`.
    """
    from zeroconf import ServiceInfo
    host = socket.gethostname().split(".")[0]
    return ServiceInfo(
        SERVICE_TYPE, f"{name}.{SERVICE_TYPE}", port=port, parsed_addresses=addresses, server=f"{host}.local.",
        properties={"id": compagnon_id, "name": name, "api": str(API_VERSION), "path": f"/api/{API_VERSION}",
                    "version": __version__})


class Announcer:
    """Announcement started by start(), withdrawn by stop() (the network then learns that the Compagnon leaves).
    `zeroconf_factory` can be replaced in the tests.
    """

    def __init__(self, compagnon_id, name, port, zeroconf_factory=None, addresses=None):
        self.compagnon_id = compagnon_id
        self.name = name
        self.port = port
        self._factory = zeroconf_factory
        self._addresses = addresses
        self._zeroconf = None
        self._info = None

    def start(self):
        """Announce the service; False without network address.

        Returns:
            True if the service is announced, False without network address.
        """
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
        """Name really announced (may differ from the configured name in case of duplicate on the network)."""
        return self._info.name if self._info else None

    def stop(self):
        """Withdraw the announcement."""
        if self._zeroconf is None:
            return
        log.info("mDNS : retrait de l'annonce %s", self._info.name)
        try:
            self._zeroconf.unregister_service(self._info)
        finally:
            self._zeroconf.close()
            self._zeroconf = None
