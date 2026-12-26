"""Scénarios des vidéos de présentation (videos/scenarios/*.md) : lecteur Markdown et noms des touches de
tools/videos/, sans écran (ni Xvfb, ni ffmpeg, ni Qt)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools", "videos"))

import lecteur  # noqa: E402
import touches  # noqa: E402

try:
    import montage  # noqa: E402  (PyQt6 : seulement ses calculs de temps et de plans sont testés ici)
    import gestes  # noqa: E402
except ImportError:
    montage = gestes = None

EN_TETE = "---\ntitre: Essai\n---\n"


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
        self.assertEqual({v for v, _p in lecteur.ACTIONS}, {v for _l, v, _a in attendu})   # rien d'oublié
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
            lecteur.lire("---\nlangue: fr\n---\n## Étape\n")             # titre obligatoire
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "- pause 1 s\n## Étape\n")             # action avant la première étape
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
        dossier = os.path.join(REPO, "videos", "scenarios")
        fichiers = [f for f in os.listdir(dossier) if f.endswith(".md")]
        self.assertTrue(fichiers)
        for nom in fichiers:
            with self.subTest(nom):
                scenario = lecteur.lire_fichier(os.path.join(dossier, nom))
                self.assertTrue(scenario.etapes)
                for action in (a for e in scenario.etapes for a in e.actions if a.verbe == "ouvrir"):
                    self.assertTrue(os.path.isfile(os.path.join(dossier, action.args["chemin"])), action.texte)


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
            lecteur.lire(EN_TETE + "## fin\n- cliquer « OK »\n")          # action filmée dans une carte
        self.assertEqual(erreur.exception.ligne, 5)
        with self.assertRaises(lecteur.ErreurScenario) as erreur:
            lecteur.lire(EN_TETE + "## 1. Étape\n- image photo.jpg\n")    # action de carte hors carte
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
        self.assertEqual(sans_ouverture[0][1]["genre"], "ouverture")    # celle de l'en-tête

    def test_accelerated_time(self):
        tl = [{"t": 2, "cle": "accel", "facteur": 4}, {"t": 6, "cle": "normal"}]
        segments = montage.segments_de(tl, 0, 10)
        self.assertEqual(segments, [(0, 2, 1.0), (2, 6, 4.0), (6, 10, 1.0)])
        self.assertAlmostEqual(montage.temps_local(segments, 10), 2 + 1 + 4)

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
            for libelle, cle in (("Connexion", "groupe"), ("Personnalisé", "liste"), ("Un prénom par ligne", "champ"),
                                 ("Importer", "importer"), ("X+", "x"), ("X+ Y+", "xy")):
                with self.subTest(libelle):
                    self.assertIs(g.chercher(libelle).widget, widgets[cle])
            self.assertIsNone(g.chercher("Import"))            # pas au milieu d'un mot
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
