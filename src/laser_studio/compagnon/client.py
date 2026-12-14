"""Client de l'API de Laser Studio Compagnon (/api/1/), sans Qt, avec la seule bibliothèque standard.

Le certificat du Compagnon est auto-signé : aucune autorité n'est consultée. À l'appairage, l'utilisateur
compare l'empreinte SHA-256 du certificat (fetch_fingerprint) à celle affichée par le Compagnon ; elle est
ensuite mémorisée, et chaque connexion vérifie que le Compagnon présente toujours le même certificat
(CertificateMismatch sinon : un autre appareil se fait peut-être passer pour lui).

    client = CompagnonClient("192.168.1.20", 8443, fingerprint, token)
    client.machines()                     # [{"id": ..., "state": "Idle", ...}]
    record = client.upload(gcode_bytes, name="Carré")
    client.start_job("simulation", record["id"])
    for event_type, data in client.events():   # flux SSE, bloquant
        ...

Les erreurs de l'API deviennent CompagnonError, avec le `code` stable de l'API (machine_busy, out_of_bounds…).
"""
import hashlib
import http.client
import json
import socket
import ssl
import uuid

API_PREFIX = "/api/1"
DEFAULT_PORT = 8443
TIMEOUT = 10.0


class CompagnonError(Exception):
    """Erreur de l'API (`code`, `status` HTTP, `details`) ou du réseau (code « network »)."""

    def __init__(self, code, message, status=None, details=None):
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = details or {}


class CertificateMismatch(CompagnonError):
    def __init__(self, expected, found):
        super().__init__("certificate_mismatch",
                         f"le Compagnon présente un autre certificat ({found}, attendu {expected})")
        self.expected = expected
        self.found = found


def format_fingerprint(der):
    """Empreinte SHA-256 d'un certificat (DER), « AB:CD:… », comme l'affiche le Compagnon."""
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


def _tls_context():
    # Pas de vérification par une autorité : le certificat est auto-signé, son empreinte est vérifiée à part.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def fetch_fingerprint(host, port=DEFAULT_PORT, timeout=TIMEOUT):
    """Empreinte du certificat que présente le Compagnon, à faire comparer par l'utilisateur avant l'appairage."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with _tls_context().wrap_socket(raw) as tls:
                return format_fingerprint(tls.getpeercert(binary_form=True))
    except (OSError, ssl.SSLError) as e:
        raise CompagnonError("network", f"Compagnon injoignable ({host}:{port}) : {e}") from e


def _multipart(fields, files):
    """Corps multipart/form-data : `fields` {nom: texte}, `files` {nom: (nom de fichier, octets, type)}."""
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'
                     .encode())
    for name, (filename, data, mimetype) in files.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                     f"Content-Type: {mimetype}\r\n\r\n".encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("ascii"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class CompagnonClient:
    def __init__(self, host, port, fingerprint, token=None, timeout=TIMEOUT):
        self.host = host
        self.port = port
        self.fingerprint = fingerprint
        self.token = token
        self.timeout = timeout
        self._events_connection = None              # connexion du flux d'événements en cours (close_events)

    # --- transport

    def _connect(self, timeout=None):
        """Connexion HTTPS dont le certificat a l'empreinte attendue."""
        connection = http.client.HTTPSConnection(self.host, self.port, context=_tls_context(),
                                                 timeout=self.timeout if timeout is None else timeout)
        try:
            connection.connect()
        except (OSError, ssl.SSLError) as e:
            connection.close()
            raise CompagnonError("network", f"Compagnon injoignable ({self.host}:{self.port}) : {e}") from e
        found = format_fingerprint(connection.sock.getpeercert(binary_form=True))
        if found != self.fingerprint:
            connection.close()
            raise CertificateMismatch(self.fingerprint, found)
        return connection

    def _headers(self, extra=None):
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        headers.update(extra or {})
        return headers

    def request(self, method, path, payload=None, fields=None, files=None, raw=False):
        """Appel de l'API ; renvoie le JSON décodé (ou les octets si `raw`, None pour une réponse vide)."""
        body, headers = None, {}
        if files is not None:
            body, content_type = _multipart(fields or {}, files)
            headers["Content-Type"] = content_type
        elif payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        connection = self._connect()
        try:
            connection.request(method, API_PREFIX + path, body=body, headers=self._headers(headers))
            response = connection.getresponse()
            data = response.read()
        except (OSError, http.client.HTTPException) as e:
            raise CompagnonError("network", f"échange interrompu avec le Compagnon : {e}") from e
        finally:
            connection.close()
        if response.status >= 400:
            try:
                error = json.loads(data)
            except ValueError:
                error = {}
            raise CompagnonError(error.get("code", "http_error"), error.get("message", f"HTTP {response.status}"),
                                 response.status, error.get("details"))
        if raw:
            return data
        return json.loads(data) if data else None

    # --- informations et appairage

    def discover(self):
        return self.request("GET", "/discover")

    def pair(self, code, client_name):
        """Échange le code d'appairage contre un token, gardé dans ce client ; renvoie la réponse."""
        answer = self.request("POST", "/pair", {"code": code, "client_name": client_name})
        self.token = answer["token"]
        return answer

    def power(self, action):
        """Éteint (« poweroff ») ou redémarre (« reboot ») l'ordinateur du Compagnon (administrateur)."""
        return self.request("POST", "/system/power", {"action": action})

    # --- machines et pilotage

    def machines(self):
        return self.request("GET", "/machines")["machines"]

    def machine(self, machine_id):
        return self.request("GET", f"/machines/{machine_id}")

    def machine_settings(self, machine_id):
        """Réglages GRBL lus par le Compagnon à la connexion : {"$22": "1", …}."""
        return self.request("GET", f"/machines/{machine_id}/settings")["settings"]

    def cameras(self):
        """Caméras du Compagnon ([] s'il n'en a pas, ou pas d'OpenCV)."""
        try:
            return self.request("GET", "/cameras")["cameras"]
        except CompagnonError as e:
            if e.code == "camera_unavailable":
                return []
            raise

    def camera_snapshot(self, camera_id):
        """Photo JPEG prise après la demande (octets)."""
        return self.request("GET", f"/cameras/{camera_id}/snapshot", raw=True)

    def ports(self):
        return self.request("GET", "/ports")["ports"]

    def add_machine(self, port, name, baudrate=115200):
        return self.request("POST", "/machines", {"port": port, "name": name, "baudrate": baudrate})

    def connect_machine(self, machine_id):
        return self.request("POST", f"/machines/{machine_id}/connect")

    def disconnect_machine(self, machine_id):
        return self.request("POST", f"/machines/{machine_id}/disconnect")

    def command(self, machine_id, action, payload=None):
        """Pilotage : action = home, unlock, jog, jog/cancel, frame, zero, goto-zero, reset."""
        return self.request("POST", f"/machines/{machine_id}/{action}", payload)

    # --- fichiers et gravures

    def upload(self, gcode, name=None, thumbnail=None, **info):
        """Envoie un G-Code (octets) ; `info` : estimated_seconds, material, mode, machine. L'empreinte SHA-256
        est jointe : le Compagnon vérifie que le fichier est arrivé intact."""
        fields = {"sha256": hashlib.sha256(gcode).hexdigest()}
        if name:
            fields["name"] = name
        fields.update({k: str(v) for k, v in info.items() if v is not None})
        files = {"file": (f"{name or 'gravure'}.gcode", gcode, "text/plain")}
        if thumbnail is not None:
            files["thumbnail"] = ("miniature.png", thumbnail, "image/png")
        return self.request("POST", "/files", fields=fields, files=files)

    def files(self):
        return self.request("GET", "/files")["files"]

    def rename_file(self, file_id, name):
        return self.request("PATCH", f"/files/{file_id}", {"name": name})

    def delete_file(self, file_id):
        self.request("DELETE", f"/files/{file_id}")

    def thumbnail(self, file_id):
        return self.request("GET", f"/files/{file_id}/thumbnail", raw=True)

    def file_content(self, file_id):
        """G-Code d'un fichier du Compagnon (texte)."""
        return self.request("GET", f"/files/{file_id}/content", raw=True).decode("utf-8", "replace")

    def start_job(self, machine_id, file_id):
        return self.request("POST", f"/machines/{machine_id}/jobs", {"file_id": file_id})

    def current_job(self, machine_id):
        return self.request("GET", f"/machines/{machine_id}/jobs/current")

    def job_action(self, machine_id, action):
        """Gravure en cours : action = pause, resume, cancel."""
        return self.request("POST", f"/machines/{machine_id}/jobs/current/{action}")

    def resume_from(self, machine_id, job_id):
        return self.request("POST", f"/machines/{machine_id}/jobs/{job_id}/resume-from")

    def emergency_stop(self, machine_id):
        return self.request("POST", f"/machines/{machine_id}/stop")

    def jobs(self, machine_id=None):
        return self.request("GET", "/jobs" + (f"?machine={machine_id}" if machine_id else ""))["jobs"]

    # --- événements

    def events(self, read_timeout=30.0):
        """Flux d'événements (SSE) : génère (type, données) sans fin ; le premier est « snapshot » (état
        complet). Le Compagnon envoie une ligne de maintien toutes les 15 s : sans rien pendant `read_timeout`
        secondes, la liaison est tenue pour perdue (CompagnonError « network »). À relancer après une coupure."""
        connection = self._connect(timeout=read_timeout)
        self._events_connection = connection
        try:
            connection.request("GET", API_PREFIX + "/events",
                               headers=self._headers({"Accept": "text/event-stream"}))
            response = connection.getresponse()
            if response.status >= 400:
                error = json.loads(response.read() or b"{}")
                raise CompagnonError(error.get("code", "http_error"), error.get("message", ""), response.status)
            event_type, data = None, []
            while True:
                line = response.readline()
                if not line:
                    raise CompagnonError("network", "flux d'événements fermé par le Compagnon")
                line = line.decode("utf-8").rstrip("\r\n")
                if not line:                                   # fin d'un message
                    if event_type and data:
                        yield event_type, json.loads("\n".join(data))
                    event_type, data = None, []
                elif line.startswith("event: "):
                    event_type = line[7:]
                elif line.startswith("data: "):
                    data.append(line[6:])
        except (OSError, http.client.HTTPException) as e:
            raise CompagnonError("network", f"flux d'événements interrompu : {e}") from e
        finally:
            self._events_connection = None
            connection.close()

    def close_events(self):
        """Ferme le flux d'événements en cours depuis un autre thread : la lecture bloquée s'arrête tout de suite
        (sinon, jusqu'à la prochaine ligne de maintien du Compagnon, 15 s)."""
        connection = self._events_connection
        if connection is not None and connection.sock is not None:
            try:
                connection.sock.shutdown(socket.SHUT_RDWR)
            except OSError:                              # déjà fermée : rien à faire
                pass
