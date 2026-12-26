"""HTTPS certificate of the Compagnon: generated at the first start (ECDSA P-256 key, self signed, 10 years), then
reused. The clients do not trust an authority: they check the SHA-256 fingerprint of the certificate at pairing,
then store it (pinning). A certificate which changes therefore blocks the connection.

Only the functions of cryptography 38 are used (version of Raspberry Pi OS "bookworm").
"""
import datetime
import hashlib
import os
import socket
import ssl

CERT_FILE = "cert.pem"
KEY_FILE = "key.pem"
VALIDITY_DAYS = 3650


class TlsError(RuntimeError):
    """Certificate or key missing, unreadable or incomplete (message for the administrator)."""


def default_paths(tls_dir):
    """(certificate path, key path) in `tls_dir`.

    Args:
        tls_dir: directory of the certificate.

    Returns:
        The pair (certificate path, key path).
    """
    return os.path.join(tls_dir, CERT_FILE), os.path.join(tls_dir, KEY_FILE)


def ensure_certificate(cert_path, key_path):
    """Create the certificate and its key if neither exists; returns True if they have just been created. One
    without the other is an error: recreating one would change the fingerprint known to the clients.

    Args:
        cert_path: path of the certificate.
        key_path: path of the private key.

    Returns:
        True if both were just created.

    Raises:
        TlsError: only one of the two files exists.
    """
    has_cert, has_key = os.path.exists(cert_path), os.path.exists(key_path)
    if has_cert and has_key:
        return False
    if has_cert or has_key:
        missing = key_path if has_cert else cert_path
        raise TlsError(f"fichier manquant : {missing} (supprimer l'autre pour régénérer le certificat ; "
                       "les clients devront être appairés de nouveau)")
    cert_pem, key_pem = generate_certificate(socket.gethostname())
    for path in (cert_path, key_path):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    _write(key_path, key_pem, 0o600)          # private key readable by the service only
    _write(cert_path, cert_pem, 0o644)
    return True


def _write(path, data, mode):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def generate_certificate(hostname):
    """(PEM certificate, PEM key) self signed for `hostname` (and hostname.local, mDNS name).

    Args:
        hostname: host name of the machine.

    Returns:
        The pair (certificate, key) as PEM bytes.
    """
    from cryptography import x509                        # local import: only this case needs it
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Laser Studio Compagnon")])
    now = datetime.datetime.now(datetime.UTC)
    alt_names = [x509.DNSName(hostname), x509.DNSName(f"{hostname}.local"), x509.DNSName("localhost")]
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5))
            .not_valid_after(now + datetime.timedelta(days=VALIDITY_DAYS))
            .add_extension(x509.SubjectAlternativeName(alt_names), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    key_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
    return cert.public_bytes(serialization.Encoding.PEM), key_pem


def fingerprint(cert_path):
    """SHA-256 fingerprint of the certificate, "AB:CD:…" (the one browsers show).

    Args:
        cert_path: path of the PEM certificate.

    Returns:
        The SHA-256 fingerprint "AB:CD:…".

    Raises:
        TlsError: unreadable certificate.
    """
    try:
        with open(cert_path, encoding="ascii") as f:
            der = ssl.PEM_cert_to_DER_cert(f.read())
    except (OSError, ValueError) as e:
        raise TlsError(f"{cert_path} : certificat illisible ({e})") from e
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


def server_context(cert_path, key_path):
    """TLS context of the server: TLS 1.2 and 1.3 only.

    Args:
        cert_path: path of the certificate.
        key_path: path of the private key.

    Returns:
        The `ssl.SSLContext`.

    Raises:
        TlsError: unreadable certificate or key.
    """
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        context.load_cert_chain(cert_path, key_path)
    except (OSError, ssl.SSLError) as e:
        raise TlsError(f"certificat ou clé illisible : {e}") from e
    return context
