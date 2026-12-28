"""Upload of the presentation videos to YouTube (tools/videos/upload.py), without network nor Google libraries."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime, UTC
from pathlib import Path
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools", "videos"))

import upload  # noqa: E402

TEXT = "La matrice de test\nTrouver ses réglages\n\nChapitres :\n0:00 Début\n"


class UploadTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def video(self, name, extensions=(".mp4", ".srt", "-description.txt")):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        for extension in extensions:
            path.with_name(path.name + extension).write_text(TEXT, encoding="utf-8")
        return path.with_name(path.name + ".mp4")

    def test_language_and_key_come_from_the_folder(self):
        for folder, key in (("scenarios", "fr/01-a"), ("videos", "fr/01-a"), ("en", "en/01-a"),
                            ("scenarios-en", "en/01-a")):
            self.assertEqual(upload.key_of(Path("/x") / folder / "01-a.mp4"), key)

    def test_title_names_the_application_once(self):
        def title(text):
            return upload.metadata(text, "fr", "private")["snippet"]["title"]
        self.assertEqual(title(TEXT), "La matrice de test | Laser Studio Pro")
        self.assertEqual(title("Prendre en main Laser Studio Pro\n"), "Prendre en main Laser Studio Pro")
        for refused in ("", "x" * 101, "Titre\na < b", "Titre\n" + "é" * 2500):
            with self.assertRaises(upload.UploadError):
                title(refused)

    def test_french_videos_are_not_under_creative_commons_attribution(self):
        def licence(language, *chosen):
            return upload.metadata(TEXT, language, "private", *chosen)["status"]["license"]
        self.assertEqual((licence("fr"), licence("en")), ("youtube", "creativeCommon"))
        self.assertEqual(licence("fr", "creativeCommon"), "creativeCommon")

    def test_scheduled_videos_follow_each_other_on_free_dates(self):
        def dates(start, days, uploads, count=3):
            bodies = [upload.metadata(TEXT, "fr", "private") for _ in range(count)]
            upload.schedule(bodies, start, days, uploads, now=datetime(2026, 12, 29, 12, tzinfo=UTC))
            self.assertEqual({b["status"]["privacyStatus"] for b in bodies}, {"private"})
            return [b["status"]["publishAt"] for b in bodies]

        def day(number):
            return upload.utc_text(datetime(2026, 12, number, 18))
        start = datetime(2026, 12, 28, 18)          # already past: the series starts the next day
        self.assertEqual(dates(start, 1, {"fr/a": {"publish_at": day(30)}, "fr/b": {}}, 2), [day(29), day(31)])
        self.assertEqual(dates(datetime(2026, 12, 30, 18), 0, {}), [day(30)] * 3)
        with self.assertRaises(upload.UploadError):
            dates(start, 0, {})

    def test_a_folder_gives_its_complete_videos(self):
        first, second = self.video("scenarios/01-a"), self.video("scenarios/02-b")
        self.video("scenarios/essai", (".mp4",))
        self.assertEqual(upload.find_videos([self.folder / "scenarios", first]), [first, second])
        with self.assertRaises(upload.UploadError):
            upload.find_videos([self.video("scenarios/03-c", (".mp4", "-description.txt"))])

    def test_videos_sent_by_hand_are_recognized(self):
        online = {"05 outil boule de noel": "A", "La matrice de test | Laser Studio Pro": "B"}

        def found(path, title):
            return upload.already_online(Path(path), title, online)
        self.assertEqual(found("/x/scenarios/05-outil-boule-de-noel.mp4", "Des boules de Noël au prénom"), "A")
        self.assertEqual(found("/x/scenarios/15-matrice-de-test.mp4", "La matrice de test | Laser Studio Pro"), "B")
        self.assertIsNone(found("/x/scenarios-en/05-outil-boule-de-noel.mp4", "Personalized Christmas baubles"))
        self.assertIsNone(found("/x/scenarios/06-outil-porte-cles.mp4", "Des porte-clés en série"))

    def test_only_the_channel_of_laser_studio_pro_is_accepted(self):
        youtube = mock.MagicMock()
        answer = youtube.channels().list().execute
        answer.return_value = {"items": [{"id": upload.CHANNEL, "snippet": {"title": "LSP"}}]}
        self.assertEqual(upload.open_channel(youtube)["id"], upload.CHANNEL)
        token = self.folder / "token.json"
        for channels in ({}, {"items": [{"id": "UCother", "snippet": {"title": "Perso"}}]}):
            answer.return_value = channels
            token.write_text("{}", encoding="utf-8")
            with mock.patch.object(upload, "TOKEN", token), self.assertRaises(upload.UploadError):
                upload.open_channel(youtube)
            self.assertFalse(token.exists())

    def test_a_new_run_sends_only_what_is_missing(self):
        video, uploads, body = self.video("scenarios/01-a"), {}, {"status": {"publishAt": "D"}}
        sent = {"id": "abc", "status": {"privacyStatus": "private"}}
        with mock.patch.object(upload, "UPLOADS", self.folder / "uploads.json"), \
                mock.patch.object(upload, "send_video", return_value=sent) as send_video, \
                mock.patch.object(upload, "send_subtitles", side_effect=[OSError, None]) as send_subtitles, \
                mock.patch.object(upload, "send_thumbnail") as send_thumbnail, \
                mock.patch.object(upload, "add_to_playlist") as add_to_playlist, \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(OSError):
                upload.upload(None, video, body, uploads, "Série", "P")
            upload.upload(None, video, body, uploads, "Série", "P")
            upload.upload(None, video, body, uploads, "Série", "P")
        self.assertEqual([m.call_count for m in (send_video, send_subtitles, send_thumbnail, add_to_playlist)],
                         [1, 2, 1, 1])
        self.assertEqual(uploads, {"fr/01-a": {"id": "abc", "subtitles": True, "publish_at": "D", "thumbnail": True,
                                               "playlists": ["Série"]}})


if __name__ == "__main__":
    unittest.main()
