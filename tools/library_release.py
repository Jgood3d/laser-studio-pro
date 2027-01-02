#!/usr/bin/env python3
"""Publie la bibliothèque de modèles sur GitHub, sans nouvelle version du logiciel (bouton « Mettre à jour… » de la
bibliothèque). Lancé par .github/workflows/library.yml :

    python tools/library_release.py build --channel dev --out dist/library     # sans réseau
    python tools/library_release.py publish --channel dev --from dist/library --repo <propriétaire>/<dépôt>

`build` écrit le zip (même contenu = même empreinte, où qu'il soit construit), SHA256SUMS et le manifeste
(`dev.json` ou `stable.json`), après les mêmes contrôles que le logiciel à la réception ; un modèle dont le
drawing.json est faux, ou dont le SVG n'est plus à jour, arrête la publication.

`publish` les envoie sur la release permanente du canal (créée la première fois, jamais « Latest ») avec la commande
`gh`. Contenu déjà en ligne : rien n'est publié. Ordre : zip, SHA256SUMS, retrait des anciens zips, texte de la
release, et le manifeste EN DERNIER. Un échec à n'importe quelle étape laisse donc en ligne l'ancien manifeste et le
zip qu'il désigne.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

LIBRARY = os.path.join(REPO, "src", "laser_studio", "resources", "library")
EXCLUDED = ("README.md",)          # at the root of the library: for those who draw the models
SUMS_FILE = "SHA256SUMS"
KEPT_ARCHIVES = 3
KEPT_NEWS = 10                     # updates listed in the text of the release
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
NEWS_HEADING = "\n### "
TITLES = {"stable": "Bibliothèque (stable)", "dev": "Bibliothèque (dev)"}
INTRO = {
    "stable": "Les modèles terminés de la bibliothèque, pour les recevoir sans changer de version du logiciel.",
    "dev": "Les modèles **en préparation** : ils peuvent encore changer, ou demander une version plus récente du "
           "logiciel.",
}
BODY = """{intro}

Rien à télécharger ici : dans Laser Studio Pro, **Outils › Bibliothèque… › Mettre à jour…**.

Publié automatiquement. Pour vérifier les fichiers à la main : `sha256sum -c SHA256SUMS`.

## Nouveautés
"""


def package():
    """Module partagé avec le logiciel. Importé ici : il charge PyQt6, absent du job de publication."""
    from laser_studio_plugins.tools.library import package as module
    return module


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# -- build, without network


def library_files(root):
    """Chemins à publier, relatifs à `root`, triés. Un fichier inattendu arrête tout (SystemExit) : mieux vaut ne rien
    publier qu'un modèle auquel il manque un fichier, ou un fichier qui n'a rien à faire là."""
    found, problems = [], []
    for base, folders, files in os.walk(root):
        folders[:] = sorted(name for name in folders if not name.startswith("."))
        for name in files + folders:
            path = os.path.join(base, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            if os.path.islink(path):
                problems.append(f"{relative} : lien symbolique")
            elif name in files and not name.startswith(".") and relative not in EXCLUDED:
                problem = package().name_problem(relative)
                if problem:
                    problems.append(f"{relative} : refusé ({problem})")
                found.append(relative)
    if problems:
        raise SystemExit("Bibliothèque non publiable :\n  " + "\n  ".join(sorted(problems)))
    return sorted(found)


def build_zip(root):
    """Le zip, en octets. Ordre, dates et droits fixés, sans compression : zlib ne donne pas les mêmes octets
    d'une version à l'autre, et le même contenu passerait alors pour une nouveauté."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name in library_files(root):
            entry = zipfile.ZipInfo(name, ZIP_DATE)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            with open(os.path.join(root, *name.split("/")), "rb") as f:
                archive.writestr(entry, f.read())
    return buffer.getvalue()


def sums_text(sums):
    """Contenu de SHA256SUMS, lu par `sha256sum -c`. `sums` : {nom du fichier: empreinte}."""
    return "".join(f"{sums[name]}  {name}\n" for name in sorted(sums))


def build(channel, out, root=LIBRARY, now=None, version=None):
    """Écrit dans `out` le zip, SHA256SUMS et le manifeste ; renvoie le manifeste."""
    from laser_studio.core.version import APP_VERSION
    from laser_studio_plugins.tools.library.catalog import load_catalog
    from laser_studio_plugins.tools.library.parametric import check_described
    lib = package()
    now = now or datetime.datetime.now(datetime.timezone.utc)   # noqa: UP017 (Python 3.10)
    data = build_zip(root)
    digest = sha256(data)
    name = f"{lib.release_tag(channel)}-{now:%Y-%m-%d}-{digest[:8]}.zip"
    with tempfile.TemporaryDirectory() as tmp:          # received as the application will receive it
        path, folder = os.path.join(tmp, name), os.path.join(tmp, "library")
        with open(path, "wb") as f:
            f.write(data)
        lib.extract_archive(path, folder)
        items = [item for category in load_catalog([folder]) for item in category.items]
        problems = [problem for item in items for problem in check_described(item)]
        if problems:
            raise SystemExit("Modèles décrits par un fichier à corriger :\n  " + "\n  ".join(problems))
        models = len(items)
    manifest = lib.Manifest(channel, f"{now:%Y-%m-%dT%H:%M:%SZ}", version or APP_VERSION, name, len(data), digest,
                            models)
    lib.parse_manifest(manifest.as_dict(), channel)
    os.makedirs(out, exist_ok=True)
    for file_name, content in ((name, data), (SUMS_FILE, sums_text({name: digest}).encode()),
                               (lib.manifest_name(channel),
                                (json.dumps(manifest.as_dict(), indent=2) + "\n").encode())):
        with open(os.path.join(out, file_name), "wb") as f:
            f.write(content)
    return manifest


# -- news


def models_of(data):
    """{clé du modèle: (titre, empreinte de ses fichiers)} d'un zip de la bibliothèque."""
    digests, titles = {}, {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in sorted(archive.namelist()):
            parts = name.split("/")
            if len(parts) != 3:
                continue
            key, content = "/".join(parts[:2]), archive.read(name)
            digests.setdefault(key, hashlib.sha256()).update(f"{parts[2]}\0{sha256(content)}\n".encode())
            if parts[2] == "info.json":
                title = json.loads(content.decode("utf-8")).get("title")
                titles[key] = title.get("fr") if isinstance(title, dict) else title
    return {key: (titles.get(key) or parts_title(key), digest.hexdigest()) for key, digest in digests.items()}


def parts_title(key):
    return key.split("/")[1].replace("-", " ")


def news(manifest, new, old):
    """Nouveautés d'une mise à jour, en Markdown. `new`, `old` : résultats de models_of (`old` None : première
    publication)."""
    date = datetime.date.fromisoformat(manifest["date"][:10]).strftime("%d/%m/%Y")
    lines = [f"{NEWS_HEADING}{date} (Laser Studio Pro {manifest['app_version']}, {manifest['models']} modèles)", ""]
    if old is None:
        return "\n".join([*lines, "- Première publication.", ""])
    groups = (("Nouveau", [new[key][0] for key in new if key not in old]),
              ("Modifié", [new[key][0] for key in new if key in old and new[key][1] != old[key][1]]),
              ("Retiré", [old[key][0] for key in old if key not in new]))
    changes = [f"- {label} : {title}" for label, titles in groups for title in sorted(titles)]
    return "\n".join([*lines, *(changes or ["- Textes communs ou catégories mis à jour."]), ""])


def release_body(channel, latest, previous=""):
    """Texte de la release : les nouveautés de la mise à jour, puis celles des précédentes, reprises de l'ancien
    texte."""
    older = previous.replace("\r\n", "\n").split(NEWS_HEADING)[1:KEPT_NEWS]
    return BODY.format(intro=INTRO[channel]) + latest + "".join(NEWS_HEADING + text for text in older)


# -- publish


class GitHub:
    """La release permanente `tag` du dépôt `repo`, par la commande `gh`."""

    def __init__(self, repo, tag):
        self.repo, self.tag = repo, tag

    @staticmethod
    def _gh(*args):
        result = subprocess.run(["gh", *args], capture_output=True)
        if result.returncode:
            raise GitHubError(result.stderr.decode(errors="replace").strip())
        return result.stdout

    def _api(self, *args):
        return json.loads(self._gh("api", *args) or b"null")

    def release(self):
        """La release et ses fichiers, ou None si elle n'existe pas encore. Une panne n'est pas une absence."""
        try:
            return self._api(f"repos/{self.repo}/releases/tags/{self.tag}")
        except GitHubError as e:
            if "HTTP 404" in str(e):
                return None
            raise

    def create(self, title, prerelease):
        # No target commit: the tag is put on the default branch. It only carries the release, and GitHub may refuse
        # an action a tag on a commit whose workflows differ from those of the default branch.
        return self._api("-X", "POST", f"repos/{self.repo}/releases", "-f", f"tag_name={self.tag}",
                         "-f", f"name={title}", "-F", f"prerelease={str(prerelease).lower()}", "-f",
                         "make_latest=false")

    def describe(self, release_id, title, body, prerelease):
        self._api("-X", "PATCH", f"repos/{self.repo}/releases/{release_id}", "-f", f"name={title}",
                  "-f", f"body={body}", "-F", f"prerelease={str(prerelease).lower()}", "-f", "make_latest=false")

    def download(self, asset_id):
        return self._gh("api", "-H", "Accept: application/octet-stream",
                        f"repos/{self.repo}/releases/assets/{asset_id}")

    def upload(self, name, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, name)
            with open(path, "wb") as f:
                f.write(data)
            self._gh("release", "upload", self.tag, path, "--repo", self.repo)

    def delete(self, asset_id):
        self._gh("api", "-X", "DELETE", f"repos/{self.repo}/releases/assets/{asset_id}")

    def rename(self, asset_id, name):
        self._api("-X", "PATCH", f"repos/{self.repo}/releases/assets/{asset_id}", "-f", f"name={name}")


class GitHubError(Exception):
    """La commande `gh` a échoué."""


def _assets(github):
    return {asset["name"]: asset for asset in github.release()["assets"]}


def _upload_checked(github, name, data):
    """Envoie un fichier et relit ce que GitHub a reçu."""
    github.upload(name, data)
    asset = _assets(github)[name]
    if sha256(github.download(asset["id"])) != sha256(data):
        raise SystemExit(f"{name} : le fichier en ligne diffère de celui envoyé, publication arrêtée")
    return asset


def replace_file(github, name, data):
    """Remplace un fichier de la release : le nouveau est envoyé à côté, puis prend le nom de l'ancien. Un envoi
    interrompu laisse l'ancien ; il ne manque que le temps de deux requêtes (`gh release upload --clobber` le
    supprimerait avant l'envoi)."""
    partial = name + ".new"
    assets = _assets(github)
    if partial in assets:                       # left by an interrupted publication
        github.delete(assets[partial]["id"])
    asset = _upload_checked(github, partial, data)
    if name in assets:
        github.delete(assets[name]["id"])
    github.rename(asset["id"], name)


def _online_manifest(github, assets, name):
    """Le manifeste en ligne, ou None s'il manque, s'il est illisible ou si son zip a disparu : on republie."""
    if name not in assets:
        return None
    try:
        manifest = json.loads(github.download(assets[name]["id"]).decode("utf-8"))
        return manifest if manifest["file"] in assets and manifest["sha256"] else None
    except (ValueError, KeyError, TypeError):
        return None


def publish(channel, folder, github):
    """Publie le contenu de `folder` (écrit par `build`) ; renvoie False s'il est déjà en ligne."""
    manifest_file = f"{channel}.json"
    with open(os.path.join(folder, manifest_file), "rb") as f:
        manifest_data = f.read()
    manifest = json.loads(manifest_data)
    with open(os.path.join(folder, manifest["file"]), "rb") as f:
        data = f.read()
    if manifest["channel"] != channel or sha256(data) != manifest["sha256"] or len(data) != manifest["size"]:
        raise SystemExit("Le manifeste ne correspond pas au zip construit")

    prerelease = channel != "stable"
    release = github.release()
    if release is None:
        release = github.create(TITLES[channel], prerelease)
    assets = {asset["name"]: asset for asset in release["assets"]}
    online = _online_manifest(github, assets, manifest_file)
    if online and online["sha256"] == manifest["sha256"] and online.get("format") == manifest["format"]:
        print("Contenu déjà en ligne : rien à publier.")
        return False

    # 1. The archive. One of the same name was left by an interrupted publication, or had the same content earlier the
    # same day: kept if it is whole.
    same = assets.get(manifest["file"])
    if same and sha256(github.download(same["id"])) != manifest["sha256"]:
        github.delete(same["id"])
        same = None
    if not same:
        _upload_checked(github, manifest["file"], data)

    # 2. The fingerprints of the archives which stay: the new one, the one online (being downloaded, maybe), the last.
    online_file = online["file"] if online else None
    others = sorted((name for name in assets if re.fullmatch(r"bibliotheque-.*\.zip", name)
                     and name != manifest["file"]),
                    key=lambda name: (name == online_file, assets[name]["created_at"]), reverse=True)
    kept = {name: github.download(assets[name]["id"]) for name in others[:KEPT_ARCHIVES - 1]}
    sums = {manifest["file"]: manifest["sha256"], **{name: sha256(content) for name, content in kept.items()}}
    replace_file(github, SUMS_FILE, sums_text(sums).encode())
    for name in others[KEPT_ARCHIVES - 1:]:
        github.delete(assets[name]["id"])

    # 3. The news, then the manifest: only now does the application see the new library.
    before = {**kept, manifest["file"]: data}.get(online_file)
    latest = news(manifest, models_of(data), models_of(before) if before else None)
    github.describe(release["id"], TITLES[channel], release_body(channel, latest, release.get("body") or ""),
                    prerelease)
    replace_file(github, manifest_file, manifest_data)
    print(f"Publié : {manifest['file']} ({manifest['models']} modèles){latest}")
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("build", help="construit les fichiers, sans réseau")
    command.add_argument("--channel", choices=sorted(TITLES), required=True)
    command.add_argument("--out", required=True, help="dossier à remplir")
    command = commands.add_parser("publish", help="les publie sur GitHub (commande gh)")
    command.add_argument("--channel", choices=sorted(TITLES), required=True)
    command.add_argument("--from", dest="folder", required=True, help="dossier rempli par build")
    command.add_argument("--repo", required=True, help="propriétaire/dépôt")
    args = parser.parse_args(argv)
    if args.command == "build":
        manifest = build(args.channel, args.out)
        print(f"{manifest.file} : {manifest.models} modèles, {manifest.size} octets, sha256 {manifest.sha256}")
    else:
        publish(args.channel, args.folder, GitHub(args.repo, f"bibliotheque-{args.channel}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
