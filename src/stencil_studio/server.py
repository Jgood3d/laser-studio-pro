"""Local server of Stencil Studio: serves the page (`ui/studio.html`) and its API, on 127.0.0.1 only.

The API is `controllers/api.py`.

    python -m stencil_studio                  -> opens http://127.0.0.1:8765
    python -m stencil_studio --port 9000 --no-browser
    srv, port = start_server(8765)            # inside another application (Qt window)

Nothing is sent over the Internet. A single server per process: the working session (image, marks, cache) is
shared by its requests.
"""
import argparse
import json
import os
import re
import secrets
import socket
import sys
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from . import core
from .controllers.api import StudioApi
from .i18n import available_languages, detect_language, load_catalog
from .models.presets import PresetsStore
from .models.session import StudioSession

HERE = os.path.dirname(os.path.abspath(__file__))
UI_FILE = os.path.join(HERE, "ui", "studio.html")
# Token drawn at each launch, slipped into the served page and required on the /api/ routes (see Handler._refused).
TOKEN = secrets.token_urlsafe(24)
DEFAULT_PORT = 8765

API = StudioApi(StudioSession())
PRESETS = PresetsStore()


def check_versions():
    """Print the versions of the files and report a mix (old `core` package, for example).

    Returns:
        The list of warnings, empty if the versions match.
    """
    ui_ver = "?"
    if os.path.isfile(UI_FILE):
        with open(UI_FILE, encoding="utf-8") as f:
            m = re.search(r'UI_VERSION = "([^"]+)"', f.read())
        ui_ver = m.group(1) if m else "ancienne version / old version"
    print(f"Versions : core {core.VERSION} | studio.html {ui_ver}")
    if ui_ver != core.VERSION:
        return [f"Fichiers de versions différentes / mixed versions : core={core.VERSION}, studio.html={ui_ver}."]
    return []


class Handler(BaseHTTPRequestHandler):
    """Requests of the Studio page and its `/api/` routes."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *a):  # silence
        """Silence the request log.

        Args:
            *a: Ignored.
        """
        pass

    # -- helpers
    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionError, OSError):
            pass  # the browser cancelled the request (stale preview)

    def _body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def _refused(self, u):
        """Tell whether a request does not come from the Studio page, and then answer 403.

        Refused: a host name other than 127.0.0.1 / localhost (a site pointing its name to 127.0.0.1), or an `/api/`
        route without the token of the page (header `X-Stencil-Token`, or parameter `t` for an image).
        """
        port = self.server.server_address[1]
        host_ok = self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")
        token = self.headers.get("X-Stencil-Token") or parse_qs(u.query).get("t", [""])[0]
        if host_ok and (not u.path.startswith("/api/") or secrets.compare_digest(token, TOKEN)):
            return False
        self._send(403, {"error": "forbidden"})
        return True

    # -- routes
    def do_GET(self):
        """Serve the page, the languages, the catalogue, the saved settings and the image."""
        u = urlparse(self.path)
        session = API.session
        if self._refused(u):
            return
        try:
            if u.path in ("/", "/index.html", "/studio.html"):
                if not os.path.isfile(UI_FILE):
                    self._send(404, "studio.html introuvable / not found", "text/plain; charset=utf-8")
                else:
                    with open(UI_FILE, encoding="utf-8") as f:
                        page = f.read().replace("__STENCIL_TOKEN__", TOKEN)
                    self._send(200, page, "text/html; charset=utf-8")
            elif u.path == "/api/langs":
                self._send(200, {"langs": available_languages() or ["en"], "default": detect_language()})
            elif u.path == "/api/catalog":
                lang = parse_qs(u.query).get("lang", ["en"])[0]
                self._send(200, load_catalog(lang))
            elif u.path == "/api/presets":
                self._send(200, PRESETS.load())
            elif u.path == "/api/image":
                if not session.has_image():
                    self._send(404, {"error": "no image"})
                else:
                    self._send(200, session.disp_jpeg, "image/jpeg")
            else:
                self._send(404, {"error": "not found"})
        except Exception as e:  # pragma: no cover
            traceback.print_exc()
            self._send(500, {"error": str(e)})

    def do_POST(self):
        """Receive the image and marks, save the settings, compute previews, faces and exports."""
        u = urlparse(self.path)
        session = API.session
        if self._refused(u):
            return
        try:
            data = self._body()
            if u.path == "/api/upload":
                name = unquote(self.headers.get("X-Filename", "image"))
                with API.lock:
                    API.load_image(data, name)
                W, H = session.img.size
                self._send(200, {"width": W, "height": H, "v": session.img_id})
            elif u.path == "/api/hints":
                if not session.has_image():
                    self._send(400, {"error": "no image"})
                else:
                    with API.lock:
                        API.set_hints(data)
                    self._send(200, {"ok": True})
            elif u.path == "/api/presets":
                obj = json.loads(data.decode("utf-8"))
                if not isinstance(obj, dict):
                    self._send(400, {"error": "bad presets"})
                else:
                    PRESETS.save(obj)
                    self._send(200, {"ok": True})
            elif u.path == "/api/face":
                self._send(200, API.face() if session.has_image() else {"error": "no image"})
            elif u.path in ("/api/preview", "/api/export"):
                if not session.has_image():
                    self._send(400, {"error": "no image"})
                else:
                    req = json.loads(data.decode("utf-8"))
                    self._send(200, API.preview(req) if u.path == "/api/preview" else API.export(req))
            else:
                self._send(404, {"error": "not found"})
        except Exception as e:
            traceback.print_exc()
            self._send(500, {"error": str(e)})


def free_port(preferred):
    """Find a free port on 127.0.0.1.

    Args:
        preferred: Port tried first.

    Returns:
        `preferred` if free, else a port chosen by the system.
    """
    for port in (preferred, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    return preferred


def start_server(port=0):
    """Start the server in a thread, without browser, to embed it in another application (Qt window).

    Stop it with `server.shutdown(); server.server_close()`.

    Args:
        port: Wanted port, 0 for any.

    Returns:
        The pair (server, port used).
    """
    port = free_port(port)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, name="stencil-studio", daemon=True).start()
    return srv, port


def main(argv=None):
    """Run the server from the command line until Ctrl+C.

    Args:
        argv: Arguments, or None for those of the process.

    Returns:
        The exit code: 0, or 1 if `studio.html` is missing.
    """
    ap = argparse.ArgumentParser(prog="python -m stencil_studio")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    problems = check_versions()
    if not os.path.isfile(UI_FILE):
        problems.append(f"Fichier manquant / missing file : {UI_FILE}")
    if problems:
        print("\n".join(["ATTENTION :"] + ["  - " + m for m in problems]))
        if not os.path.isfile(UI_FILE):
            return 1
    port = free_port(args.port)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.daemon_threads = True
    url = f"http://127.0.0.1:{port}/"
    print(f"Laser Stencil Studio : {url}   (Ctrl+C pour quitter / to quit)")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
