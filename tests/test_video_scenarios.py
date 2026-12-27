"""Scénarios des vidéos de présentation (videos/scenarios/*.md) : lecteur Markdown et noms des touches de
tools/videos/, sans écran (ni Xvfb, ni ffmpeg, ni Qt)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools", "videos"))

import lecteur  # noqa: E402
import touches  # noqa: E402
import voix  # noqa: E402

try:
    import montage  # noqa: E402  (PyQt6: only its timing and shot computations are tested here)
    import gestes  # noqa: E402
except ImportError:
    montage = gestes = None

EN_TETE = "---\ntitre: Essai\n---\n"
SCENARIOS = os.path.join(REPO, "videos", "scenarios")


def scenarios_du_depot():
    """Paths of every scenario of the repository: French ones in videos/scenarios/, translations in a subfolder
    per language (videos/scenarios/en/)."""
    return sorted(os.path.join(racine, f) for racine, _d, fichiers in os.walk(SCENARIOS)
                  for f in fichiers if f.endswith(".md"))


def actions(*lignes):
    """Actions d'un scénario d'une étape fait des lignes données."""
    texte = EN_TETE + "## Étape\n> Texte\n" + "".join(f"- {ligne}\n" for ligne in lignes)
    return lecteur.lire(texte).etapes[0].actions


class LecteurTests(unittest.TestCase):
    def test_every_action_of_the_vocabulary(self):
        attendu = [
            ("cliquer « Dessiner texte et formes »", "cliquer", {"libelle": "Dessiner texte et formes"}),
            ("cliquer menu « Outils » › « Générateurs » › « Boîte »", "menu",
             {"chemin": ["Outils", "Générateurs", "Boîte"]}),
            ("cliquer au plateau 100,130 mm", "cliquer_plateau", {"p": (100.0, 130.0)}),
            ("onglet Configurer", "onglet", {"libelle": "Configurer"}),
            ("outil Rectangle", "outil", {"libelle": "Rectangle"}),
            ("tracer de 100,130 à 200.5,70 mm", "tracer", {"a": (100.0, 130.0), "b": (200.5, 70.0)}),
            ("taper « 100 »", "taper", {"texte": "100"}),
            ("touche Ctrl+Z", "touche", {"touches": ["Ctrl", "Z"]}),
            ("sélectionner le calque « Découpe »", "calque", {"libelle": "Découpe"}),
            ("survoler le plateau 180,80 mm", "survoler_plateau", {"p": (180.0, 80.0)}),
            ("survoler « Générer »", "survoler", {"libelle": "Générer"}),
            ("pause 1,5 s", "pause", {"duree": 1.5}),
            ("attendre « Connecté » visible", "attendre", {"libelle": "Connecté"}),
            ("accélérer ×4", "accelerer", {"facteur": 4.0}),
            ("vitesse normale", "vitesse_normale", {}),
            ("graver jusqu'à la fin", "graver", {}),
            ("graver jusqu’à la fin", "graver", {}),
            ("bandeau en haut", "bandeau", {"position": "haut"}),
            ("ouvrir le fichier « ../medias/photo.jpg »", "ouvrir", {"chemin": "../medias/photo.jpg"}),
            ("python gestes_maison:geste", "python", {"module": "gestes_maison", "fonction": "geste"}),
            ("zoomer sur « Découpe »", "zoomer", {"libelle": "Découpe"}),
            ("dézoomer", "dezoomer", {}),
            ("encadrer « Connecter »", "encadrer", {"libelle": "Connecter"}),
        ]
        lues = actions(*(ligne for ligne, _v, _a in attendu))
        self.assertEqual({v for v, _p in lecteur.ACTIONS}, {v for _l, v, _a in attendu})   # nothing forgotten
        for (ligne, verbe, args), action in zip(attendu, lues):
            with self.subTest(ligne):
                self.assertEqual((action.verbe, action.args), (verbe, args))

    def test_unknown_action_gives_its_line(self):
        texte = EN_TETE + "\n## Étape\n- pause 1 s\n- danser la gigue\n"
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(texte, "essai.md")
        self.assertEqual(erreur.exception.ligne, 7)
        self.assertIn("essai.md, ligne 7", str(erreur.exception))
        self.assertIn("danser la gigue", str(erreur.exception))

    def test_bad_key_and_bad_header_give_their_line(self):
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "## Étape\n- touche Ctrl+Bidule\n")
        self.assertEqual(erreur.exception.ligne, 5)
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire("---\ntitre: Essai\ncouleur: rouge\n---\n## Étape\n")
        self.assertEqual(erreur.exception.ligne, 3)
        with self.assertRaises(lecteur.ErreurScenario):
            lecteur.lire("---\nlangue: fr\n---\n## Étape\n")             # title mandatory
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "- pause 1 s\n## Étape\n")             # action before the first step
        self.assertEqual(erreur.exception.ligne, 4)

    def test_header_steps_and_texts(self):
        scenario = lecteur.lire("---\ntitre: \"Un titre\"\nlangue: en\nsimulation: 20\nmusique: musique.ogg\n---\n"
                                "# Titre du document\nDe la prose, ignorée.\n<!-- commentaire\n- pas une action\n-->\n"
                                "## Un\n> Première ligne\n> Seconde ligne\n- pause 1 s\n## Deux\n- pause 2 s\n")
        self.assertEqual(scenario.meta["titre"], "Un titre")
        self.assertEqual((scenario.meta["langue"], scenario.meta["simulation"]), ("en", 20.0))
        self.assertEqual(scenario.meta["musique"], "musique.ogg")
        self.assertIsNone(scenario.meta["theme"])
        self.assertEqual([e.titre for e in scenario.etapes], ["Un", "Deux"])
        self.assertEqual(scenario.etapes[0].texte, "Première ligne\nSeconde ligne")
        self.assertEqual(scenario.etapes[1].texte, "")

    def test_every_scenario_of_the_repository_reads(self):
        fichiers = scenarios_du_depot()
        self.assertTrue(fichiers)
        for chemin in fichiers:
            with self.subTest(os.path.relpath(chemin, SCENARIOS)):
                scenario = lecteur.lire_fichier(chemin)
                self.assertTrue(scenario.etapes)
                dossier = os.path.dirname(chemin)
                for action in (a for e in scenario.etapes for a in e.actions if a.verbe == "ouvrir"):
                    self.assertTrue(os.path.isfile(os.path.join(dossier, action.args["chemin"])), action.texte)
                for carte in (lecteur.carte(e, dossier) for e in scenario.etapes if e.genre != "logiciel"):
                    for image in [carte["image"]] + [(carte[k] or {}).get("image") for k in ("avant", "apres")]:
                        self.assertTrue(image is None or os.path.isfile(image), image)

    def test_output_folder_per_language(self):
        import tourner
        self.assertEqual(tourner.sortie_par_defaut("fr"), os.path.join(REPO, "build", "videos"))
        self.assertEqual(tourner.sortie_par_defaut("en"), os.path.join(REPO, "build", "videos", "en"))

    def test_translations_mirror_the_french_scenarios(self):
        for langue in (d for d in os.listdir(SCENARIOS) if os.path.isdir(os.path.join(SCENARIOS, d))):
            self.assertIn(langue, lecteur.LANGUES)
            for nom in (f for f in os.listdir(os.path.join(SCENARIOS, langue)) if f.endswith(".md")):
                with self.subTest(f"{langue}/{nom}"):
                    traduit = lecteur.lire_fichier(os.path.join(SCENARIOS, langue, nom))
                    francais = lecteur.lire_fichier(os.path.join(SCENARIOS, nom))
                    self.assertEqual(traduit.meta["langue"], langue)
                    # Same steps and same kinds of actions: only the texts and the labels change (a "python"
                    # gesture may stand for a click whose translated label is ambiguous).
                    def verbes(scenario):
                        return [(e.genre, [a.verbe.replace("python", "cliquer") for a in e.actions])
                                for e in scenario.etapes]
                    self.assertEqual(verbes(traduit), verbes(francais))


class CartesTests(unittest.TestCase):
    """Cartes du montage (ouverture, chapitre, avant/après, fin), étapes numérotées et style."""

    def test_card_headings_and_numbered_steps(self):
        scenario = lecteur.lire(
            "---\ntitre: Essai\nstyle: plein\n---\n"
            "## ouverture : Une image *en couleur*\n> Au laser\n- image photos/resultat.jpg\n- durée 5 s\n"
            "## chapitre 2 : Exporter\n> Un PNG et un PDF\n- image « photos/export.jpg »\n- image à gauche\n"
            "## 3. Charger l'image\n- pause 1 s\n"
            "## Fin de la gravure\n- pause 1 s\n"
            "## avant/après\n- avant « La gravure seule » a.jpg\n- après « Avec la couleur » b.jpg\n"
            "## fin\n")
        self.assertEqual(scenario.meta["style"], "plein")
        genres = [(e.genre, e.numero, e.titre) for e in scenario.etapes]
        self.assertEqual(genres, [("ouverture", "", "Une image *en couleur*"), ("chapitre", "2", "Exporter"),
                                  ("logiciel", "3", "Charger l'image"), ("logiciel", "", "Fin de la gravure"),
                                  ("avant-apres", "", ""), ("fin", "", "")])
        self.assertFalse(lecteur.filme(lecteur.lire(EN_TETE + "## fin\n")))
        self.assertTrue(lecteur.filme(scenario))

    def test_card_data_for_the_timeline(self):
        scenario = lecteur.lire(
            EN_TETE + "## chapitre 2 : Exporter\n> Un PNG\n- image photos/export.jpg\n- image à gauche\n"
            "- durée 4.5 s\n## avant/après\n- avant « Seule » a.jpg\n- après « Couleur » b.jpg\n")
        chapitre = lecteur.carte(scenario.etapes[0], "/scenarios")
        self.assertEqual((chapitre["genre"], chapitre["numero"], chapitre["titre"], chapitre["texte"]),
                         ("chapitre", "2", "Exporter", "Un PNG"))
        self.assertEqual((chapitre["image"], chapitre["cote"], chapitre["duree"]),
                         (os.path.abspath("/scenarios/photos/export.jpg"), "gauche", 4.5))
        avant_apres = lecteur.carte(scenario.etapes[1], "/scenarios")
        self.assertEqual(avant_apres["avant"], {"legende": "Seule", "image": os.path.abspath("/scenarios/a.jpg")})
        self.assertEqual(avant_apres["duree"], lecteur.CARTES["avant-apres"])

    def test_card_errors_give_their_line(self):
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "## fin\n- cliquer « OK »\n")          # action filmed in a card
        self.assertEqual(erreur.exception.ligne, 5)
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "## 1. Étape\n- image photo.jpg\n")    # card action outside a card
        self.assertEqual(erreur.exception.ligne, 5)
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "## avant/après\n- avant « Seule » a.jpg\n")
        self.assertEqual(erreur.exception.ligne, 4)
        with self.assertRaises(lecteur.ErreurScenario):
            lecteur.lire("---\ntitre: Essai\nstyle: joli\n---\n## fin\n")


@unittest.skipIf(montage is None, "PyQt6 non importable ici")
class MontageTests(unittest.TestCase):
    """Calculs du montage, sans ffmpeg : plans, temps accélérés, zooms, chapitres YouTube."""

    def test_cards_cut_the_film_into_plans(self):
        tl = [{"t": 1, "cle": "titre", "texte": "Essai"},
              {"t": 1, "cle": "carte", "genre": "ouverture", "titre": "Essai", "duree": 4},
              {"t": 1.5, "cle": "etape", "texte": "Un", "titre": "Un"},
              {"t": 5, "cle": "carte", "genre": "chapitre", "titre": "Deux", "duree": 3},
              {"t": 5.5, "cle": "etape", "texte": "Deux", "titre": "Deux"},
              {"t": 9, "cle": "carte", "genre": "fin", "duree": 4}, {"t": 9.2, "cle": "fin"}]
        _titre, plans = montage.plans_de(tl)
        self.assertEqual([p[0] if p[0] == "film" else p[1]["genre"] for p in plans],
                         ["ouverture", "film", "chapitre", "film", "fin"])
        self.assertEqual((plans[1][1], plans[1][2]), (1, 5))
        sans_ouverture = montage.plans_de([{"t": 0, "cle": "titre", "texte": "Essai"},
                                           {"t": 0, "cle": "etape", "texte": "Un"}, {"t": 3, "cle": "fin"}])[1]
        self.assertEqual(sans_ouverture[0][1]["genre"], "ouverture")    # that of the header

    def test_accelerated_time(self):
        tl = [{"t": 2, "cle": "accel", "facteur": 4}, {"t": 6, "cle": "normal"}]
        segments = montage.segments_de(tl, 0, 10)
        self.assertEqual(segments, [(0, 2, 1.0, 0), (2, 6, 4.0, 0), (6, 10, 1.0, 0)])
        self.assertAlmostEqual(montage.temps_local(segments, 10), 2 + 1 + 4)

    def test_frozen_frame_lengthens_the_plan_where_the_step_ends(self):
        segments = montage.geler(montage.segments_de([{"t": 2, "cle": "accel", "facteur": 4}], 0, 10), 6, 3)
        self.assertEqual(segments, [(0, 2, 1.0, 0), (2, 6, 4.0, 3), (6, 10, 4.0, 0)])
        self.assertAlmostEqual(montage.temps_local(segments, 5.9), 2 + 3.9 / 4)      # before the freeze
        self.assertAlmostEqual(montage.temps_local(segments, 6), 2 + 1 + 3)           # the next step, after
        self.assertAlmostEqual(montage.temps_local(segments, 10), 2 + 1 + 3 + 1)
        fin = montage.geler([(0, 10, 1.0, 0)], 10, 2)                                 # freeze at the end of the shot
        self.assertEqual(fin, [(0, 10, 1.0, 2)])
        self.assertAlmostEqual(montage.temps_local(fin, 10), 12)

    def test_voice_and_music_mix(self):
        ins, sortie = montage.audio(None, [], 10)
        self.assertIn("anullsrc=r=48000:cl=stereo", ins)                             # without voice: unchanged
        ins, sortie = montage.audio("musique.ogg", [(1.5, "a.wav"), (6, "b.wav")], 10)
        self.assertEqual(ins, ["-stream_loop", "-1", "-i", "musique.ogg", "-i", "a.wav", "-i", "b.wav"])
        graphe = sortie[sortie.index("-filter_complex") + 1]
        self.assertIn("[2:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=1500:all=1", graphe)
        self.assertIn("sidechaincompress", graphe)                                    # music lowered under the voice
        self.assertEqual(sortie[-2:], ["-map", "[a]"])


@unittest.skipIf(montage is None, "PyQt6 non importable ici")
class CouperTests(unittest.TestCase):
    """Texte sous la capture (style cadre) sur deux lignes au plus, mesuré dans la police Rubik du montage."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtGui import QGuiApplication
        cls.app = QGuiApplication.instance() or QGuiApplication(["essai"])
        montage.charger_polices()

    def test_long_text_wraps_on_two_lines_within_the_width(self):
        from PyQt6.QtGui import QFontMetrics
        texte = ("Au lancement, Laser Studio Pro s'ouvre sur l'onglet Préparer : le canevas vide propose par quoi "
                 "commencer")
        taille, lignes = montage.couper(texte, 30, False, 1200)
        self.assertEqual((taille, len(lignes)), (30, 2))
        self.assertEqual(" ".join(lignes), texte)                                    # cut at the word, nothing lost
        fm = QFontMetrics(montage.police(30))
        self.assertTrue(all(fm.horizontalAdvance(ligne) <= 1200 for ligne in lignes))
        self.assertEqual(montage.couper("Court", 30, False, 1200), (30, ["Court"]))

    def test_too_long_text_shrinks_then_is_cut(self):
        taille, lignes = montage.couper("mot " * 60, 30, False, 1200)
        self.assertLess(taille, 30)
        self.assertEqual(len(lignes), 2)
        self.assertTrue(lignes[-1].endswith("…"))

    def test_every_caption_of_the_repository_fits_without_shrinking(self):
        from PyQt6.QtGui import QFontMetrics
        for chemin in scenarios_du_depot():
            nom = os.path.relpath(chemin, SCENARIOS)
            scenario = lecteur.lire_fichier(chemin)
            if scenario.meta["style"] != "cadre":
                continue
            for etape in (e for e in scenario.etapes if e.genre == "logiciel"):
                place = montage.CAPTURE[2] - (QFontMetrics(montage.police(78, True)).horizontalAdvance(etape.numero)
                                              + 28 if etape.numero else 0)
                with self.subTest(f"{nom}, ligne {etape.ligne}"):
                    self.assertEqual(montage.couper(etape.titre, 44, True, place)[0], 44)
                    self.assertEqual(montage.couper(" ".join(etape.textes), 30, False, place)[0], 30)


class VoixTests(unittest.TestCase):
    """Voix off : lignes « voix: », réglages de Piper, cache de la synthèse, prolongement, sans Piper ni ffmpeg."""

    def test_voice_lines_of_steps_and_cards(self):
        scenario = lecteur.lire("---\ntitre: Essai\nvoix: fr_FR-upmc-medium\n---\n"
                                "## ouverture : Essai\nvoix: Bonjour.\n"
                                "## 1. Étape\n> Texte affiché\nvoix : Première phrase.\nVoix: Seconde phrase.\n"
                                "- pause 1 s\n## 2. Muette\n- pause 1 s\n")
        ouverture, etape, muette = scenario.etapes
        self.assertEqual(etape.dit, "Première phrase. Seconde phrase.")
        self.assertEqual(etape.texte, "Texte affiché")
        self.assertEqual(muette.dit, "")
        self.assertEqual(lecteur.carte(ouverture)["voix"], "Bonjour.")
        self.assertEqual(lecteur.marque_titre(scenario.meta)["voix"], "fr_FR-upmc-medium")
        with self.assertRaises(lecteur.ErreurScenario):
            lecteur.lire("---\ntitre: Essai\nlocuteur: dix\n---\n## Étape\n")
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "## Étape\nvoix:\n")
        self.assertEqual(erreur.exception.ligne, 5)
        with self.assertRaises(lecteur.ErreurScenario):
            lecteur.lire(EN_TETE + "voix: trop tôt\n## Étape\n")

    def test_model_and_executable_settings(self):
        ancien = {k: os.environ.pop(k, None) for k in ("LSP_PIPER", "LSP_PIPER_VOIX", "LSP_PIPER_LOCUTEUR")}
        try:
            self.assertEqual(voix.modele(), os.path.join(voix.VOIX_DOSSIER, "fr_FR-upmc-medium.onnx"))
            self.assertEqual(voix.locuteur(), 1)                                     # "pierre"
            os.environ["LSP_PIPER_LOCUTEUR"] = "12"
            self.assertEqual((voix.locuteur(), voix.locuteur("3")), (12, 3))         # the header takes precedence
            self.assertTrue(voix.executable().endswith("/piper-venv/bin/piper"))   # never "piper" from the PATH
            os.environ.update(LSP_PIPER="/opt/piper/piper", LSP_PIPER_VOIX="fr_FR-tom-medium")
            self.assertEqual(voix.modele(), os.path.join(voix.VOIX_DOSSIER, "fr_FR-tom-medium.onnx"))
            self.assertEqual(voix.modele("/voix/autre.onnx"), "/voix/autre.onnx")   # the header takes precedence
            self.assertEqual(voix.executable(), "/opt/piper/piper")
        finally:
            for k, v in ancien.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v

    def test_missing_piper_gives_a_clear_message(self):
        with self.assertRaises(voix.VoixIndisponible) as erreur:
            voix.verifier("/nulle/part/fr_FR-siwis-medium.onnx", piper="/nulle/part/piper")
        message = str(erreur.exception)
        self.assertIn("Piper introuvable : /nulle/part/piper", message)
        self.assertIn("/nulle/part/fr_FR-siwis-medium.onnx", message)
        self.assertIn("« Voix off » de videos/README.md", message)

    def test_synthesis_is_cached_and_plans_are_lengthened(self):
        import tempfile
        import wave
        appels = []

        def faux_piper(commande, input, **_kw):
            appels.append((commande, input.decode()))
            with wave.open(commande[commande.index("--output_file") + 1], "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(22050)
                w.writeframes(b"\0\0" * 22050 * 2)                                   # 2 s
        with tempfile.TemporaryDirectory() as cache:
            synthese = voix.Synthese("/voix/fr.onnx", piper="/bin/piper", cache=cache, lancer=faux_piper)
            chemin, duree = synthese("Bonjour.")
            self.assertAlmostEqual(duree, 2.0)
            self.assertEqual(synthese("Bonjour."), (chemin, duree))                   # from the cache
            synthese("Au revoir.")
        self.assertEqual([texte for _c, texte in appels], ["Bonjour.", "Au revoir."])
        self.assertEqual(appels[0][0][3:], ["/bin/piper", "--model", "/voix/fr.onnx", "--speaker", "0",
                                            "--output_file", appels[0][0][-1]])
        with tempfile.TemporaryDirectory() as dossier:
            modele = os.path.join(dossier, "fr_FR-mls-medium.onnx")
            with open(modele + ".json", "w", encoding="utf-8") as f:
                f.write('{"dataset": "mls", "num_speakers": 125}')
            ligne = voix.credit(modele, 7)
        self.assertIn("fr_FR-mls-medium, locuteur 7", ligne)
        self.assertIn("CC BY 4.0", ligne)
        with tempfile.TemporaryDirectory() as dossier:
            modele = os.path.join(dossier, "fr_FR-siwis-medium.onnx")
            with open(modele + ".json", "w", encoding="utf-8") as f:
                f.write('{"dataset": "siwis", "num_speakers": 1}')
            self.assertIn("SIWIS", voix.credit(modele))
            self.assertNotIn("BY-SA", voix.credit(modele))
        with tempfile.TemporaryDirectory() as dossier:
            modele = os.path.join(dossier, "fr_FR-upmc-medium.onnx")
            with open(modele + ".json", "w", encoding="utf-8") as f:
                f.write('{"dataset": "upmc", "num_speakers": 2}')
            donnees, licence = voix.credit(modele, 1).split("\n")
        self.assertIn("fr_FR-upmc-medium, locuteur 1", donnees)
        self.assertIn("UPMC", donnees)
        self.assertIn("licence CC BY-SA 4.0", donnees)                  # attribution of the voice
        self.assertIn("Cette vidéo", licence)                           # share-alike: the video too
        self.assertIn("CC BY-SA 4.0", licence)
        with tempfile.TemporaryDirectory() as dossier:
            modele = os.path.join(dossier, "en_US-mike-medium.onnx")
            with open(modele + ".json", "w", encoding="utf-8") as f:
                f.write('{"dataset": "mike", "num_speakers": 1}')
            ligne = voix.credit(modele, 0, "en")
        self.assertEqual(ligne, "Synthetic voice: Piper (github.com/OHF-Voice/piper1-gpl), voice en_US-mike-medium; "
                                "data: OHF-Voice voice-datasets (github.com/OHF-Voice/voice-datasets), license CC0")
        self.assertAlmostEqual(voix.prolongement(10, 2), 0)
        self.assertAlmostEqual(voix.prolongement(2, 2), voix.DEBUT_S + voix.FIN_S)

    def test_speech_rate(self):
        self.assertEqual(lecteur.lire("---\ntitre: Essai\ndebit: 1.2\n---\n## Étape\n").meta["debit"], "1.2")
        for faux in ("3", "vite"):
            with self.assertRaises(lecteur.ErreurScenario):
                lecteur.lire(f"---\ntitre: Essai\ndebit: {faux}\n---\n## Étape\n")
        ancien = os.environ.pop("LSP_PIPER_DEBIT", None)
        try:
            self.assertEqual(voix.debit(), 1.1)
            os.environ["LSP_PIPER_DEBIT"] = "1,1"
            self.assertEqual((voix.debit(), voix.debit("1.25")), (1.1, 1.25))       # the header wins
        finally:
            os.environ.pop("LSP_PIPER_DEBIT", None)
            if ancien is not None:
                os.environ["LSP_PIPER_DEBIT"] = ancien
        import tempfile
        commandes = []
        with tempfile.TemporaryDirectory() as cache:
            synthese = voix.Synthese("/voix/fr.onnx", piper="/bin/piper", cache=cache, debit=1.25,
                                     lancer=lambda commande, **_kw: commandes.append(commande))
            with self.assertRaises(OSError):                                        # no WAV: fake Piper
                synthese("Bonjour.")
        self.assertIn("--length-scale", commandes[0])
        self.assertEqual(commandes[0][commandes[0].index("--length-scale") + 1], "0.800")   # 25% faster

    def test_sentence_pause_and_spoken_text(self):
        self.assertEqual(lecteur.lire("---\ntitre: Essai\npause-phrases: 0,3\n---\n## Étape\n").meta["pause-phrases"],
                         "0,3")
        for faux in ("3", "longue"):
            with self.assertRaises(lecteur.ErreurScenario):
                lecteur.lire(f"---\ntitre: Essai\npause-phrases: {faux}\n---\n## Étape\n")
        self.assertEqual((voix.pause_phrases(), voix.pause_phrases("0,3"), voix.pause_phrases("0")), (0.3, 0.3, 0))
        with self.assertRaises(voix.VoixIndisponible):
            voix.pause_phrases("-1")
        self.assertEqual(voix.a_dire("Bienvenue dans *Laser Studio Pro* et `G-code`."),
                         "Bienvenue dans Laser Studio Pro et G-code.")
        import tempfile
        appels = []
        with tempfile.TemporaryDirectory() as cache:
            synthese = voix.Synthese("/voix/fr.onnx", piper="/bin/piper", cache=cache, pause=0.3,
                                     lancer=lambda commande, input, **_kw: appels.append((commande, input)))
            with self.assertRaises(OSError):                                        # no WAV: fake Piper
                synthese("Le *canevas*.")
        commande, texte = appels[0]
        self.assertEqual(commande[commande.index("--sentence-silence") + 1], "0.3")
        self.assertEqual(texte, b"Le canevas.")

    @unittest.skipIf(montage is None, "PyQt6 non importable ici")
    def test_remount_rereads_the_texts_of_the_scenario(self):
        import tempfile
        avant = lecteur.lire("---\ntitre: Essai\n---\n## ouverture : Essai\nvoix: Bonjour.\n"
                             "## 1. Étape\n> Ancien texte\nvoix: Ancienne phrase.\n- pause 1 s\n")
        tl = [dict(t=0, cle="titre", **lecteur.marque_titre(avant.meta)),
              dict(t=0, cle="carte", **lecteur.carte(avant.etapes[0])),
              dict(t=1, cle="etape", texte="Ancien texte", titre="Étape", numero="1", position="bas",
                   voix="Ancienne phrase."),
              {"t": 5, "cle": "etape", "texte": "Légende de la gravure", "position": "bas"},    # not a step
              {"t": 9, "cle": "fin"}]
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "essai.md")
            with open(chemin, "w", encoding="utf-8") as f:
                f.write("---\ntitre: Essai\nlocuteur: 40\ndebit: 1.1\n---\n## ouverture : Essai\nvoix: Salut.\n"
                        "## 1. Étape\n> Nouveau texte\nvoix: Nouvelle phrase.\n- pause 1 s\n")
            montage.rafraichir(tl, chemin)
            self.assertEqual((tl[0]["locuteur"], tl[0]["debit"]), ("40", "1.1"))
            self.assertEqual((tl[1]["voix"], tl[1]["t"], tl[1]["cle"]), ("Salut.", 0, "carte"))
            self.assertEqual((tl[2]["texte"], tl[2]["voix"], tl[2]["position"]),
                             ("Nouveau texte", "Nouvelle phrase.", "bas"))
            with open(chemin, "a", encoding="utf-8") as f:
                f.write("## 2. Ajoutée\n- pause 1 s\n")
            with self.assertRaises(ValueError):                                     # one more step: reshoot
                montage.rafraichir(tl, chemin)
        # The voice model named in the header is not a text to say.
        self.assertEqual(montage.voix_du_film([{"t": 0, "cle": "titre", "voix": "fr_FR-siwis-medium"}], {}),
                         ({}, None))

    def test_zoom_view_stays_on_screen(self):
        z, cx, cy = montage.vue_zoom({"x": 1800, "y": 20, "w": 100, "h": 30})
        self.assertEqual(z, montage.ZOOM_MAX)
        self.assertLessEqual(cx + montage.W / 2 / z, montage.W)
        self.assertGreaterEqual(cy - montage.H / 2 / z, 0)
        expr = montage.expression_zoom([(0, (1, 960, 540)), (2, (z, cx, cy))], 0)
        self.assertTrue(expr.startswith("if(lt(t,2.000),1.0000"))

    def test_youtube_chapters(self):
        self.assertEqual(montage.chapitres([(3, "Ouverture"), (5, "1. Un"), (16, "2. Deux"), (20, "3. Trois")]),
                         [(0, "Ouverture"), (16, "2. Deux")])
        self.assertEqual(montage.minute(75.4), "1:15")


@unittest.skipIf(gestes is None, "PyQt6 non importable ici")
class ChercherTests(unittest.TestCase):
    """Un libellé retrouvé à l'écran (gestes.Gestes.chercher), avec une fenêtre Qt hors écran, sans pilote."""

    def test_label_by_text_tooltip_placeholder_or_button_start(self):
        from PyQt6.QtWidgets import (QApplication, QComboBox, QGroupBox, QPlainTextEdit, QPushButton, QToolButton,
                                     QVBoxLayout, QWidget)
        app = QApplication.instance() or QApplication(["essai"])
        fenetre = QWidget()
        boites = QVBoxLayout(fenetre)
        widgets = {"groupe": QGroupBox("Connexion"), "liste": QComboBox(), "champ": QPlainTextEdit(),
                   "importer": QPushButton("Importer 6 pièces"), "xy": QToolButton(), "x": QToolButton()}
        widgets["liste"].addItems(["Personnalisé", "MDF 4mm"])
        widgets["champ"].setPlaceholderText("Un prénom par ligne : une boule par prénom")
        widgets["xy"].setToolTip("X+ Y+")
        widgets["x"].setToolTip("X+")
        for w in widgets.values():
            boites.addWidget(w)
        fenetre.show()
        try:
            g = gestes.Gestes(app, fenetre, lambda *a, **k: None, lecteur.lire(EN_TETE + "## a\n"), "essai.md")
            g.fenetres = lambda: [fenetre]     # not the windows left visible by other tests of the process
            for libelle, cle in (("Connexion", "groupe"), ("Personnalisé", "liste"), ("Un prénom par ligne", "champ"),
                                 ("Importer", "importer"), ("X+", "x"), ("X+ Y+", "xy")):
                with self.subTest(libelle):
                    self.assertIs(g.chercher(libelle).widget, widgets[cle])
            self.assertIsNone(g.chercher("Import"))            # not in the middle of a word
        finally:
            fenetre.close()


class TouchesTests(unittest.TestCase):
    def test_keys_are_shown_in_the_video_language(self):
        self.assertEqual(touches.afficher(touches.analyser("Ctrl+Z"), "fr"), "Ctrl + Z")
        self.assertEqual(touches.afficher(touches.analyser("Maj+F6"), "fr"), "Maj + F6")
        self.assertEqual(touches.afficher(touches.analyser("Shift+F6"), "fr"), "Maj + F6")
        self.assertEqual(touches.afficher(touches.analyser("Entrée"), "fr"), "Entrée")
        self.assertEqual(touches.afficher(touches.analyser("Échap"), "en"), "Esc")
        self.assertEqual(touches.afficher(touches.analyser("Ctrl+Maj+Z"), "en"), "Ctrl + Shift + Z")
        self.assertEqual(touches.afficher(touches.analyser("ctrl + entrée"), "en"), "Ctrl + Enter")
        self.assertEqual(touches.afficher(touches.analyser("Ctrl++"), "fr"), "Ctrl + +")

    def test_keys_for_xdotool_and_qt(self):
        self.assertEqual(touches.pour_xdotool(touches.analyser("Ctrl+Maj+Z")), "ctrl+shift+z")
        self.assertEqual(touches.pour_xdotool(touches.analyser("Entrée")), "Return")
        self.assertEqual(touches.pour_qt(touches.analyser("Ctrl+Entrée")), "Ctrl+Return")
        self.assertEqual(touches.depuis_qt("Ctrl+Return"), ["Ctrl", "Enter"])
        self.assertEqual(touches.depuis_qt("Shift+F6"), ["Shift", "F6"])
        self.assertEqual(touches.depuis_qt("Del"), ["Delete"])

    def test_unknown_or_badly_formed_keys(self):
        for texte in ("Ctrl+Bidule", "", "Z+Ctrl", "Ctrl+A+B"):
            with self.subTest(texte), self.assertRaises(touches.ToucheInconnue):
                touches.analyser(texte)


if __name__ == "__main__":
    unittest.main()
