"""Certificat HTTPS du Compagnon : généré au premier lancement (clé ECDSA P-256, auto-signé, 10 ans), puis
réutilisé. Les clients ne font pas confiance à une autorité : ils vérifient l'empreinte SHA-256 du certificat
à l'appairage, puis la mémorisent (épinglage). Un certificat qui change bloque donc la connexion.

Seules les fonctions de cryptography 38 sont utilisées (version de Raspberry Pi OS « bookworm »)."""
import datetime
import hashlib
import os
import socket
import ssl

CERT_FILE = "cert.pem"
KEY_FILE = "key.pem"
VALIDITY_DAYS = 3650


class TlsError(RuntimeError):
    """Certificat ou clé manquant, illisible ou incomplet (message destiné à l'administrateur)."""


def default_paths(tls_dir):
    return os.path.join(tls_dir, CERT_FILE), os.path.join(tls_dir, KEY_FILE)


def ensure_certificate(cert_path, key_path):
    """Crée le certificat et sa clé s'ils n'existent ni l'un ni l'autre ; renvoie True s'ils viennent d'être
    créés. L'un sans l'autre est une erreur : en recréer un changerait l'empreinte connue des clients."""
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
    _write(key_path, key_pem, 0o600)          # clé privée lisible par le service seul
    _write(cert_path, cert_pem, 0o644)
    return True


def _write(path, data, mode):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def generate_certificate(hostname):
    """(certificat PEM, clé PEM) auto-signés pour `hostname` (et hostname.local, nom mDNS)."""
    from cryptography import x509                        # import local : seul ce cas en a besoin
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Laser Studio Compagnon")])
    now = datetime.datetime.now(datetime.timezone.utc)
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
    """Empreinte SHA-256 du certificat, « AB:CD:… » (celle que les navigateurs affichent)."""
    try:
        with open(cert_path, encoding="ascii") as f:
            der = ssl.PEM_cert_to_DER_cert(f.read())
    except (OSError, ValueError) as e:
        raise TlsError(f"{cert_path} : certificat illisible ({e})") from e
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


def server_context(cert_path, key_path):
    """Contexte TLS du serveur : TLS 1.2 et 1.3 seulement."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        context.load_cert_chain(cert_path, key_path)
    except (OSError, ssl.SSLError) as e:
        raise TlsError(f"certificat ou clé illisible : {e}") from e
    return context
