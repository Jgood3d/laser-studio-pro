"""Découverte des Compagnons sur le réseau local (mDNS / DNS-SD, service « _laserstudio._tcp »).

La bibliothèque zeroconf est facultative : sans elle, available() est faux et l'utilisateur saisit l'adresse
du Compagnon à la main. Les informations annoncées sont publiques (identifiant, nom, version de l'API) : le
Compagnon est ensuite confirmé par son certificat et l'appairage.
"""
import time

SERVICE_TYPE = "_laserstudio._tcp.local."


def available():
    try:
        import zeroconf  # noqa: F401
    except ImportError:
        return False
    return True


def _decode(properties):
    return {(k.decode() if isinstance(k, bytes) else k): (v.decode() if isinstance(v, bytes) else v)
            for k, v in (properties or {}).items()}


def browse(timeout=3.0):
    """Compagnons annoncés pendant `timeout` secondes : [{id, name, host, port, api}], un par identifiant.
    [] si zeroconf est absent."""
    if not available():
        return []
    from zeroconf import ServiceBrowser, Zeroconf     # import local : bibliothèque facultative

    found = {}

    class Listener:
        def add_service(self, zc, type_, name):
            info = zc.get_service_info(type_, name, timeout=int(timeout * 1000))
            if info is None:
                return
            props = _decode(info.properties)
            addresses = info.parsed_addresses()
            if props.get("id") and addresses:
                found[props["id"]] = {"id": props["id"], "name": props.get("name") or name.split(".")[0],
                                      "host": addresses[0], "port": info.port, "api": props.get("api")}

        def update_service(self, zc, type_, name):
            self.add_service(zc, type_, name)

        def remove_service(self, zc, type_, name):
            pass

    zc = Zeroconf()
    try:
        ServiceBrowser(zc, SERVICE_TYPE, Listener())
        time.sleep(timeout)
    finally:
        zc.close()
    return sorted(found.values(), key=lambda c: c["name"].lower())
