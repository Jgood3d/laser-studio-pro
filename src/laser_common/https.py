"""Opening of HTTPS addresses, without Qt: shared by the update of the design library and the search for new versions.

Every address is HTTPS, redirects included (GitHub sends to its file server).
"""
import os
import ssl
import sys
import urllib.request
from urllib.parse import urlsplit

TIMEOUT_S = 20                      # without any data received
# Certificate authorities of the system. The Python of an installed version (AppImage, macOS) looks for them where
# they were on the machine which built it: this place may not exist on that of the user.
CA_BUNDLES = (
    "/etc/ssl/cert.pem",                                        # macOS, Alpine
    "/etc/ssl/certs/ca-certificates.crt",                       # Debian, Ubuntu, Arch
    "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem",        # Fedora, RHEL
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/ca-bundle.pem",                                   # openSUSE
)


class InsecureAddress(Exception):
    """Address, or redirect, which is not HTTPS: not opened."""


def require_https(url):
    """Refuse an address which is not HTTPS.

    Args:
        url: address.

    Raises:
        InsecureAddress: not HTTPS.
    """
    if urlsplit(url).scheme.lower() != "https":
        raise InsecureAddress(url)


class HttpsRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only towards another HTTPS address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Check the new address, then do as usual.

        Args:
            req: current request.
            fp: response.
            code: HTTP status.
            msg: HTTP message.
            headers: headers of the response.
            newurl: address to follow.

        Returns:
            The next request.
        """
        require_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def ssl_context():
    """Usual verification of the certificates, with the authorities of the system (CA_BUNDLES) when those
    expected by Python do not exist. Windows: its own store, read by Python.

    Returns:
        The `SSLContext`.
    """
    context = ssl.create_default_context()
    if sys.platform != "win32" and ssl.get_default_verify_paths().cafile is None:
        bundle = next((path for path in CA_BUNDLES if os.path.isfile(path)), None)
        if bundle:
            context.load_verify_locations(cafile=bundle)
    return context


def open_url(url, timeout=TIMEOUT_S):
    """Open an HTTPS address. Nothing about the user is sent, not even the version of the application.

    Args:
        url: address.
        timeout: seconds without any data before giving up.

    Returns:
        The response, to be read then closed.
    """
    require_https(url)
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context()), HttpsRedirects())
    request = urllib.request.Request(url, headers={"User-Agent": "LaserStudioPro", "Cache-Control": "no-cache"})
    return opener.open(request, timeout=timeout)
