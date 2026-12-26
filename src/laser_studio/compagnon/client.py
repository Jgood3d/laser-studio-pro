"""Client of the API of Laser Studio Compagnon (/api/1/), without Qt, with the standard library only.

The certificate of the Compagnon is self signed: no authority is consulted. At pairing, the user compares the
SHA-256 fingerprint of the certificate (fetch_fingerprint) with the one shown by the Compagnon; it is then
stored, and each connection checks that the Compagnon still presents the same certificate (CertificateMismatch
otherwise: another device may be posing as it).

    client = CompagnonClient("192.168.1.20", 8443, fingerprint, token)
    client.machines()                     # [{"id": ..., "state": "Idle", ...}]
    record = client.upload(gcode_bytes, name="Carré")
    client.start_job("simulation", record["id"])
    for event_type, data in client.events():   # SSE stream, blocking
        ...

The errors of the API become CompagnonError, with the stable `code` of the API (machine_busy, out_of_bounds…).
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
    """Error of the API (`code`, HTTP `status`, `details`) or of the network (code "network")."""

    def __init__(self, code, message, status=None, details=None):
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = details or {}


class CertificateMismatch(CompagnonError):
    """The Compagnon presents another certificate than the stored one."""

    def __init__(self, expected, found):
        super().__init__("certificate_mismatch",
                         f"le Compagnon présente un autre certificat ({found}, attendu {expected})")
        self.expected = expected
        self.found = found


def format_fingerprint(der):
    """SHA-256 fingerprint of a certificate (DER), "AB:CD:…", as the Compagnon shows it.

    Args:
        der: certificate in DER form.

    Returns:
        The fingerprint, pairs of hexadecimal digits separated by colons.
    """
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
    """Fingerprint of the certificate the Compagnon presents, to be compared by the user before pairing.

    Args:
        host: address of the Compagnon.
        port: HTTPS port.
        timeout: in seconds.

    Returns:
        The fingerprint.

    Raises:
        CompagnonError: the Compagnon cannot be reached.
    """
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with _tls_context().wrap_socket(raw) as tls:
                return format_fingerprint(tls.getpeercert(binary_form=True))
    except (OSError, ssl.SSLError) as e:
        raise CompagnonError("network", f"Compagnon injoignable ({host}:{port}) : {e}") from e


def _multipart(fields, files):
    """multipart/form-data body: `fields` {name: text}, `files` {name: (file name, bytes, type)}."""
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
    """Client of one Compagnon."""

    def __init__(self, host, port, fingerprint, token=None, timeout=TIMEOUT):
        self.host = host
        self.port = port
        self.fingerprint = fingerprint
        self.token = token
        self.timeout = timeout
        self._events_connection = None              # connexion du flux d'événements en cours (close_events)

    # --- transport

    def _connect(self, timeout=None):
        """HTTPS connection whose certificate has the expected fingerprint."""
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
        """API call; returns the decoded JSON (or the bytes if `raw`, None for an empty answer).

        Args:
            method: HTTP method.
            path: path below the API prefix.
            payload: object sent as JSON.
            fields: form fields sent with `files`.
            files: files sent as multipart, (name, content, type) by field.
            raw: True to get the bytes of the answer.

        Returns:
            The decoded answer.

        Raises:
            CompagnonError: network failure, or the Compagnon refused the request.
        """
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
        """Public information of the Compagnon.

        Returns:
            The decoded answer.
        """
        return self.request("GET", "/discover")

    def pair(self, code, client_name):
        """Exchange the pairing code for a token, kept in this client; returns the answer.

        Args:
            code: pairing code shown by the Compagnon.
            client_name: name under which it remembers this computer.

        Returns:
            The answer, with the `token`.
        """
        answer = self.request("POST", "/pair", {"code": code, "client_name": client_name})
        self.token = answer["token"]
        return answer

    def power(self, action):
        """Shut down ("poweroff") or restart ("reboot") the computer of the Compagnon (administrator).

        Args:
            action: "poweroff" or "reboot".

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", "/system/power", {"action": action})

    # --- machines et pilotage

    def machines(self):
        """Machines of the Compagnon.

        Returns:
            The list of machines.
        """
        return self.request("GET", "/machines")["machines"]

    def machine(self, machine_id):
        """State of a machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The state of the machine.
        """
        return self.request("GET", f"/machines/{machine_id}")

    def machine_settings(self, machine_id):
        """GRBL settings read by the Compagnon at connection: {"$22": "1", …}.

        Args:
            machine_id: identifier of the machine.

        Returns:
            Values by GRBL setting name.
        """
        return self.request("GET", f"/machines/{machine_id}/settings")["settings"]

    def cameras(self):
        """Cameras of the Compagnon ([] if it has none, or no OpenCV).

        Returns:
            The list of cameras.
        """
        try:
            return self.request("GET", "/cameras")["cameras"]
        except CompagnonError as e:
            if e.code == "camera_unavailable":
                return []
            raise

    def camera_snapshot(self, camera_id):
        """JPEG photo taken after the request (bytes).

        Args:
            camera_id: identifier of the camera.

        Returns:
            The JPEG data.
        """
        return self.request("GET", f"/cameras/{camera_id}/snapshot", raw=True)

    def ports(self):
        """Serial ports of the Compagnon.

        Returns:
            The list of serial ports.
        """
        return self.request("GET", "/ports")["ports"]

    def add_machine(self, port, name, baudrate=115200):
        """Validate a port as a machine.

        Args:
            port: serial port.
            name: name of the machine.
            baudrate: serial speed.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", "/machines", {"port": port, "name": name, "baudrate": baudrate})

    def connect_machine(self, machine_id):
        """Connect a machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/connect")

    def disconnect_machine(self, machine_id):
        """Disconnect a machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/disconnect")

    def command(self, machine_id, action, payload=None):
        """Control: action = home, unlock, jog, jog/cancel, frame, zero, goto-zero, reset.

        Args:
            machine_id: identifier of the machine.
            action: name of the control.
            payload: parameters of the action, None if it has none.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/{action}", payload)

    # --- fichiers et gravures

    def upload(self, gcode, name=None, thumbnail=None, **info):
        """Send a G-Code (bytes); `info`: estimated_seconds, material, mode, machine. The SHA-256 digest is
        attached: the Compagnon checks that the file arrived intact.

        Args:
            gcode: content of the file.
            name: name of the file, None to let the Compagnon choose.
            thumbnail: PNG data, or None.
            info: extra form fields, those set to None are left out.

        Returns:
            The answer of the Compagnon.
        """
        fields = {"sha256": hashlib.sha256(gcode).hexdigest()}
        if name:
            fields["name"] = name
        fields.update({k: str(v) for k, v in info.items() if v is not None})
        files = {"file": (f"{name or 'gravure'}.gcode", gcode, "text/plain")}
        if thumbnail is not None:
            files["thumbnail"] = ("miniature.png", thumbnail, "image/png")
        return self.request("POST", "/files", fields=fields, files=files)

    def files(self):
        """Files of the Compagnon.

        Returns:
            The list of files.
        """
        return self.request("GET", "/files")["files"]

    def rename_file(self, file_id, name):
        """Rename a file.

        Args:
            file_id: identifier of the file.
            name: new name.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("PATCH", f"/files/{file_id}", {"name": name})

    def delete_file(self, file_id):
        """Delete a file.

        Args:
            file_id: identifier of the file.
        """
        self.request("DELETE", f"/files/{file_id}")

    def thumbnail(self, file_id):
        """PNG thumbnail of a file (bytes).

        Args:
            file_id: identifier of the file.

        Returns:
            The PNG data.
        """
        return self.request("GET", f"/files/{file_id}/thumbnail", raw=True)

    def file_content(self, file_id):
        """G-Code of a file of the Compagnon (text).

        Args:
            file_id: identifier of the file.

        Returns:
            The text of the G-Code.
        """
        return self.request("GET", f"/files/{file_id}/content", raw=True).decode("utf-8", "replace")

    def start_job(self, machine_id, file_id):
        """Engrave a file on a machine.

        Args:
            machine_id: identifier of the machine.
            file_id: identifier of the file.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/jobs", {"file_id": file_id})

    def current_job(self, machine_id):
        """Running engraving of a machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("GET", f"/machines/{machine_id}/jobs/current")

    def job_action(self, machine_id, action):
        """Running engraving: action = pause, resume, cancel.

        Args:
            machine_id: identifier of the machine.
            action: "pause", "resume" or "cancel".

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/jobs/current/{action}")

    def resume_from(self, machine_id, job_id):
        """Resume an interrupted engraving.

        Args:
            machine_id: identifier of the machine.
            job_id: identifier of the interrupted engraving.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/jobs/{job_id}/resume-from")

    def emergency_stop(self, machine_id):
        """Emergency stop of a machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The answer of the Compagnon.
        """
        return self.request("POST", f"/machines/{machine_id}/stop")

    def jobs(self, machine_id=None):
        """History of the engravings, possibly of one machine.

        Args:
            machine_id: identifier of a machine, None for all.

        Returns:
            The list of engravings.
        """
        return self.request("GET", "/jobs" + (f"?machine={machine_id}" if machine_id else ""))["jobs"]

    # --- événements

    def events(self, read_timeout=30.0):
        """Event stream (SSE): generates (type, data) endlessly; the first is "snapshot" (complete state). The
        Compagnon sends a keepalive line every 15 s: with nothing during `read_timeout` seconds, the link is
        considered lost (CompagnonError "network"). To start again after a cut.

        Args:
            read_timeout: silence in seconds after which the link is lost.

        Yields:
            Pairs (type, data).

        Raises:
            CompagnonError: refused by the Compagnon, or the stream is closed or interrupted.
        """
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
        """Close the running event stream from another thread: the blocked read stops at once (otherwise, at the
        next keepalive line of the Compagnon, 15 s).
        """
        connection = self._events_connection
        if connection is not None and connection.sock is not None:
            try:
                connection.sock.shutdown(socket.SHUT_RDWR)
            except OSError:                              # déjà fermée : rien à faire
                pass
