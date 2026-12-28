"""Envoie sur la chaîne YouTube de Laser Studio Pro les vidéos produites par montage.py, avec leur description,
leurs sous-titres et leur vignette (videos/README.md, « Envoyer sur YouTube »).

The Google libraries live in their own virtual environment and are imported where they are used, so that the tests
run without them.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime, timedelta, UTC
from pathlib import Path

CHANNEL = "UCJ1eSCzXihyfdVHIwFpluuw"                # https://www.youtube.com/@LaserStudioPro
CONFIG = Path.home() / ".config" / "lsp-videos"
SECRET = CONFIG / "client_secret.json"              # downloaded from the Google Cloud console
TOKEN = CONFIG / "token.json"                       # created by the first login
UPLOADS = CONFIG / "uploads.json"                   # what this script sent, so that a new run completes it
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]  # videos, subtitles and playlists
BRAND = "Laser Studio Pro"
EDUCATION = "27"
THUMBNAIL_S = 2                                     # the title of the opening card fades in during the first second
LANGUAGES = {"fr": "Français", "en": "English", "de": "Deutsch", "es": "Español"}
PRIVACY = {"private": "privée", "unlisted": "non répertoriée", "public": "publique"}
LICENCES = {"creativeCommon": "Creative Commons - Attribution", "youtube": "Licence YouTube standard"}


class UploadError(Exception):
    """A problem to show without a traceback."""


def language_of(video):
    """Language of a video, from its folder: `en` (build/videos/en) or `scenarios-en`; French otherwise."""
    suffix = video.parent.name.rpartition("-")[2]
    return suffix if suffix in LANGUAGES else "fr"


def key_of(video):
    """Name of a video in uploads.json; it does not depend on where the file is stored."""
    return f"{language_of(video)}/{video.stem}"


def description_of(video):
    """Path of the description written by montage.py next to the video."""
    return video.with_name(f"{video.stem}-description.txt")


def metadata(text, language, privacy, licence=None):
    """Fields of the YouTube video, from its description, whose first line is the title.

    The French voice is under CC BY-SA, which forbids the CC BY licence of YouTube: standard licence by default for
    these videos, whose description gives the exact one. The English voice is under CC0.
    """
    licence = licence or ("youtube" if language == "fr" else "creativeCommon")
    name = text.partition("\n")[0].strip()
    title = name if BRAND in name else f"{name} | {BRAND}"
    if not name or len(title) > 100 or len(text.encode()) > 5000 or set("<>") & set(text):
        raise UploadError(f"« {title} » : YouTube accepte un titre de 100 caractères, une description de 5000 octets, "
                          "et ni < ni >")
    return {
        "snippet": {"title": title, "description": text, "categoryId": EDUCATION,
                    "defaultLanguage": language, "defaultAudioLanguage": language},
        # The voice is synthetic but imitates nobody, and no image is realistic: nothing to declare as altered content.
        "status": {"privacyStatus": privacy, "license": licence,
                   "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False},
        "paidProductPlacementDetails": {"hasPaidProductPlacement": False},
    }


def schedule(bodies, start, days, uploads, now=None):
    """Give each video its publication date: `start` (local time), then one video every `days` days (0: all together).

    Dates in the past or taken by a video already sent are skipped, so that a new run continues the series. YouTube
    wants a scheduled video to be private; it makes it public by itself.
    """
    now = now or datetime.now(UTC)
    taken = {done.get("publish_at") for done in uploads.values()}
    if not days and start.astimezone(UTC) <= now:
        raise UploadError(f"{start:%d/%m/%Y %H:%M} : cette date est passée")
    date = start
    for body in bodies:
        while days and (date.astimezone(UTC) <= now or utc_text(date) in taken):
            date += timedelta(days=days)            # local time: the hour stays the same when the clocks change
        body["status"].update(privacyStatus="private", publishAt=utc_text(date))
        date += timedelta(days=days)


def utc_text(date):
    """Date in the format of YouTube."""
    return date.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def summary(video, body):
    """One line on what will be sent."""
    status = body["status"]
    when = PRIVACY[status["privacyStatus"]]
    if "publishAt" in status:
        when = f"publique le {datetime.fromisoformat(status['publishAt']).astimezone():%d/%m/%Y à %H:%M}"
    return f"{key_of(video)} : {body['snippet']['title']} ({when}, {LICENCES[status['license']]})"


def find_videos(paths):
    """The given videos, and the complete ones of the given folders (the trial videos have no description)."""
    videos = []
    for path in paths:
        path = path.resolve()
        found = sorted(v for v in path.glob("*.mp4") if description_of(v).is_file()) if path.is_dir() else [path]
        if not found:
            raise UploadError(f"{path} : aucune vidéo avec sa description")
        videos += found
    for video in videos:
        if video.suffix != ".mp4":
            raise UploadError(f"{video} : ce n'est pas une vidéo .mp4")
        for file in (video, description_of(video), video.with_suffix(".srt")):
            if not file.is_file():
                raise UploadError(f"{file} : fichier introuvable")
    return list(dict.fromkeys(videos))


def normalized(text):
    """Text without accents, case or punctuation, to compare titles."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", ascii_text.lower()))


def already_online(video, title, online):
    """Identifier of this video on the channel if it was sent by hand, else None. `online`: identifiers by title.

    YouTube names a video sent by hand after its file. The translations have the same file names as the French
    videos, which were sent first: such a title means the French one.
    """
    names = {normalized(title), normalized(title.removesuffix(f" | {BRAND}"))}
    if language_of(video) == "fr":
        names.add(normalized(video.stem))
    return next((identifier for name, identifier in online.items() if normalized(name) in names), None)


def login():
    """YouTube client of the user; asks to log in from a browser the first time."""
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as error:
        raise UploadError(f"{error.name} : module absent, voir la fin de videos/README.md") from error

    credentials = Credentials.from_authorized_user_file(TOKEN, SCOPES) if TOKEN.exists() else None
    if credentials and not credentials.valid:
        try:
            credentials.refresh(Request())
        except RefreshError:                        # after 7 days while the Google application is in "Testing" mode
            credentials = None
    if not credentials:
        if not SECRET.exists():
            raise UploadError(f"{SECRET} : fichier introuvable, à télécharger depuis la console Google Cloud")
        # The browser is not opened: it would reuse the session of the user, who may only manage the channel.
        flow = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES)
        credentials = flow.run_local_server(
            port=0, open_browser=False, prompt="select_account consent",
            authorization_prompt_message="Sur ce PC, ouvrez cette adresse dans une fenêtre de navigation PRIVÉE, et "
                                         "connectez-vous avec le compte propriétaire de la chaîne :\n\n{url}\n")
    TOKEN.write_text(credentials.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=credentials)


def open_channel(youtube):
    """The channel of Laser Studio Pro; refuses any other one, such as the personal channel of the account."""
    channels = youtube.channels().list(part="snippet,contentDetails", mine=True).execute().get("items", [])
    for channel in channels:
        if channel["id"] == CHANNEL:
            return channel
    names = ", ".join(f"{channel['snippet']['title']}, https://www.youtube.com/channel/{channel['id']}"
                      for channel in channels) or "aucune"
    TOKEN.unlink(missing_ok=True)                   # so that the next run asks for the account again
    raise UploadError(f"ce compte n'a pas ouvert la chaîne Laser Studio Pro (chaîne ouverte : {names}). "
                      "Relancez, et choisissez le bon compte et la bonne chaîne dans le navigateur. Si elle n'est pas "
                      "proposée, il faut le compte Google de son propriétaire : un accès donné dans YouTube Studio "
                      "ne suffit pas")


def pages(resource, **query):
    """Every item of a paginated list."""
    request = resource.list(part="snippet", maxResults=50, **query)
    while request:
        response = request.execute(num_retries=5)
        yield from response["items"]
        request = resource.list_next(request, response)


def send_video(youtube, video, body):
    """Send the file, showing the progress; returns the answer of YouTube."""
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part=",".join(body), body=body, media_body=media)
    response = None
    while response is None:
        progress, response = request.next_chunk(num_retries=5)
        if progress:
            print(f"    {progress.progress():.0%}", flush=True)
    return response


def send_subtitles(youtube, video, identifier):
    """Send the .srt file of the video."""
    from googleapiclient.http import MediaFileUpload

    language = language_of(video)
    media = MediaFileUpload(str(video.with_suffix(".srt")), mimetype="application/octet-stream")
    body = {"snippet": {"videoId": identifier, "language": language, "name": LANGUAGES[language]}}
    youtube.captions().insert(part="snippet", body=body, media_body=media).execute(num_retries=5)


def send_thumbnail(youtube, video, identifier):
    """Use the opening card of the video, which shows its title, as its thumbnail."""
    from googleapiclient.http import MediaFileUpload

    with tempfile.TemporaryDirectory() as folder:
        image = Path(folder) / "vignette.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(THUMBNAIL_S), "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=1280:720", "-q:v", "2", str(image)], check=True)
        media = MediaFileUpload(str(image), mimetype="image/jpeg")
        youtube.thumbnails().set(videoId=identifier, media_body=media).execute(num_retries=5)


def open_playlist(youtube, title, language, privacy):
    """Identifier of the playlist of the channel with exactly this title, created if missing."""
    for playlist in pages(youtube.playlists(), mine=True):
        if playlist["snippet"]["title"] == title:
            return playlist["id"]
    body = {"snippet": {"title": title, "defaultLanguage": language}, "status": {"privacyStatus": privacy}}
    return youtube.playlists().insert(part="snippet,status", body=body).execute()["id"]


def add_to_playlist(youtube, playlist, identifier):
    """Add a video at the end of a playlist."""
    body = {"snippet": {"playlistId": playlist, "resourceId": {"kind": "youtube#video", "videoId": identifier}}}
    youtube.playlistItems().insert(part="snippet", body=body).execute()


def complete(done, playlist):
    """Is there nothing left to send for this entry of `uploads`?"""
    return bool(done and done["subtitles"] and done.get("thumbnail")
                and (not playlist or playlist in done.get("playlists", [])))


def upload(youtube, video, body, uploads, playlist=None, playlist_id=None):
    """Send what is missing; `uploads` is saved after each step, so that a new run never sends a video twice."""
    key = key_of(video)
    if key not in uploads:
        response = send_video(youtube, video, body)
        uploads[key] = {"id": response["id"], "subtitles": False, "publish_at": body["status"].get("publishAt")}
        save(uploads)
        print(f"    https://youtu.be/{response['id']} ({PRIVACY[response['status']['privacyStatus']]})", flush=True)
    if not uploads[key]["subtitles"]:
        send_subtitles(youtube, video, uploads[key]["id"])
        uploads[key]["subtitles"] = True
        save(uploads)
        print("    sous-titres envoyés", flush=True)
    if not uploads[key].get("thumbnail"):
        send_thumbnail(youtube, video, uploads[key]["id"])
        uploads[key]["thumbnail"] = True
        save(uploads)
        print("    vignette envoyée", flush=True)
    if not complete(uploads[key], playlist):
        add_to_playlist(youtube, playlist_id, uploads[key]["id"])
        uploads[key].setdefault("playlists", []).append(playlist)
        save(uploads)
        print(f"    ajoutée à la playlist « {playlist} »", flush=True)


def save(uploads):
    """Write uploads.json."""
    UPLOADS.write_text(json.dumps(uploads, indent=2) + "\n", encoding="utf-8")


def refusal(error):
    """What to tell the user when YouTube answers with an error."""
    if "uploadLimitExceeded" in error:
        return ("Erreur : YouTube n'accepte plus de vidéo sur cette chaîne pour l'instant (limite par jour).\n"
                "Relancez la même commande dans 24 heures : elle n'envoie que ce qui manque.\n"
                "Vérifier le numéro de téléphone de la chaîne peut relever la limite : https://www.youtube.com/verify")
    if "thumbnails/set" in error and "403" in error:
        return ("Erreur : YouTube refuse la vignette. Le numéro de téléphone de la chaîne doit être vérifié : "
                "https://www.youtube.com/verify\nRelancez ensuite la même commande")
    return f"YouTube a refusé la demande : {error}\nRelancez la même commande plus tard pour envoyer ce qui manque"


def main():
    """Command line."""
    parser = argparse.ArgumentParser(description=__doc__.partition("\n\n")[0])
    parser.add_argument("videos", type=Path, nargs="+", help="vidéos .mp4, ou dossiers de vidéos")
    visibility = parser.add_mutually_exclusive_group()
    visibility.add_argument("--visibilite", choices=PRIVACY, default="private",
                            help="qui peut voir les vidéos : private (par défaut), unlisted ou public")
    visibility.add_argument("--publier-le", metavar="DATE", type=datetime.fromisoformat,
                            help="rendre la première vidéo publique à cette date, heure locale : « 2026-12-29 18:00 »")
    parser.add_argument("--intervalle", metavar="JOURS", type=int, default=1,
                        help="avec --publier-le, jours entre deux vidéos (1 par défaut, 0 : toutes à la même date)")
    parser.add_argument("--licence", choices=LICENCES,
                        help="youtube (standard, par défaut en français) ou creativeCommon (Attribution, par défaut "
                             "dans les autres langues)")
    parser.add_argument("--playlist", metavar="TITRE", help="ajouter les vidéos à cette playlist, créée si besoin")
    parser.add_argument("--essai", action="store_true", help="montrer ce qui serait envoyé, sans se connecter")
    arguments = parser.parse_args()
    playlist = arguments.playlist
    if arguments.intervalle < 0:
        raise UploadError("--intervalle : 0 ou plus")

    uploads = json.loads(UPLOADS.read_text(encoding="utf-8")) if UPLOADS.exists() else {}
    todo = []
    for video in find_videos(arguments.videos):
        done = uploads.get(key_of(video))
        if complete(done, playlist):
            print(f"Déjà envoyée : {key_of(video)} https://youtu.be/{done['id']}")
            continue
        text = description_of(video).read_text(encoding="utf-8")
        todo.append((video, metadata(text, language_of(video), arguments.visibilite, arguments.licence)))
    languages = {language_of(video) for video, _ in todo}
    if playlist and len(languages) > 1:
        raise UploadError("une playlist par langue : lancez la commande une fois pour chaque langue")
    if arguments.essai:
        todo = [(video, body) for video, body in todo if key_of(video) not in uploads]
        if arguments.publier_le:
            schedule([body for _, body in todo], arguments.publier_le, arguments.intervalle, uploads)
        for video, body in todo:
            print(summary(video, body))
        print("Essai : rien n'est envoyé, et les vidéos déjà mises à la main sur la chaîne ne sont pas repérées")
        return
    if not todo:
        return

    os.umask(0o077)                                 # the token gives access to the channel
    CONFIG.mkdir(parents=True, exist_ok=True)
    youtube = login()
    channel = open_channel(youtube)
    sent = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    online = {item["snippet"]["title"]: item["snippet"]["resourceId"]["videoId"]
              for item in pages(youtube.playlistItems(), playlistId=sent)}
    remaining = []
    for video, body in todo:
        identifier = None if key_of(video) in uploads else already_online(video, body["snippet"]["title"], online)
        if identifier:
            print(f"Déjà sur la chaîne, laissée telle quelle : {key_of(video)} https://youtu.be/{identifier}")
        else:
            remaining.append((video, body))
    if not remaining:
        return
    new = [(video, body) for video, body in remaining if key_of(video) not in uploads]
    if arguments.publier_le:
        schedule([body for _, body in new], arguments.publier_le, arguments.intervalle, uploads)
    for video, body in remaining:
        done = uploads.get(key_of(video))
        print(f"À compléter : {key_of(video)} https://youtu.be/{done['id']}" if done
              else f"À envoyer : {summary(video, body)}")
    question = (f"Envoyer {len(new)} vidéo(s) et en compléter {len(remaining) - len(new)} sur la chaîne "
                f"« {channel['snippet']['title']} » ? [o/N] ")
    if input(question).strip().lower() not in ("o", "oui"):
        raise UploadError("rien n'a été envoyé")
    playlist_privacy = "public" if arguments.publier_le else arguments.visibilite
    playlist_id = open_playlist(youtube, playlist, languages.pop(), playlist_privacy) if playlist else None
    for video, body in remaining:
        print(f"==> {key_of(video)}", flush=True)
        upload(youtube, video, body, uploads, playlist, playlist_id)


if __name__ == "__main__":
    try:
        main()
    except UploadError as error:
        sys.exit(f"Erreur : {error}")
    except KeyboardInterrupt:
        sys.exit("\nInterrompu : relancez la même commande pour envoyer ce qui manque")
    except Exception as error:                      # HttpError, without importing the Google libraries for the tests
        if "HttpError" not in [kind.__name__ for kind in type(error).__mro__]:
            raise
        sys.exit(refusal(str(error)))
