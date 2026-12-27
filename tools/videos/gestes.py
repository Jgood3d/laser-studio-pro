"""Gestes du pilote vidéo : retrouver un élément de l'interface par son libellé, y glisser le vrai pointeur et
cliquer avec xdotool, envoyer des touches, et jouer les actions d'un scénario (lecteur.py).

Chaque geste est un générateur qui rend des durées d'attente en millisecondes : le moteur du pilote (pilote.py) les
enchaîne avec QTimer, sans jamais bloquer la boucle de Qt (menus, dialogues et gravure continuent de vivre).
Les moments utiles au montage sont notés par `marque` (voir montage.py) :

    titre, etape (texte, titre, numéro, position du bandeau), carte (données de lecteur.carte), clic (x, y),
    touche (touches, nom), accel (facteur), normal, zoom (x, y, w, h), dezoom, cadre (x, y, w, h), fin
"""
import importlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtGui import QAction, QCursor, QKeyEvent, QKeySequence
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (QAbstractButton, QAbstractItemView, QComboBox, QDialog, QFileDialog, QLabel, QLineEdit,
                             QMenu, QMenuBar, QScrollArea, QTabBar, QTableWidget, QToolButton, QWidget)

import lecteur
import touches as noms_touches

APRES_CLIC = 1.0             # s left on screen after a click (menu opening, page changing)
ENTRE_ACTIONS = 300          # ms between two actions
DELAI_ATTENTE = 60           # s at most for "attendre … visible"
# Burnt-in texts of "graver jusqu'à la fin", per button of the Launch block, in the video's language.
TEXTES_GRAVURE = {
    "fr": {"connect": "Connecter : le port « SIMULATION » est déjà choisi en bas",
           "home": "Origine : le graveur revient à son point zéro (homing)",
           "frame": "Cadrer : le laser fait le tour de la zone à graver, à très faible puissance",
           "launch": "Lancer : confirmation de sécurité, puis compte à rebours",
           "running": "Gravure en cours : le trait gravé apparaît en direct",
           "done": "Gravure terminée !"},
    "en": {"connect": "Connect: the “SIMULATION” port is already selected below",
           "home": "Home: the engraver goes back to its zero point (homing)",
           "frame": "Frame: the laser outlines the area to engrave, at very low power",
           "launch": "Start: safety confirmation, then countdown",
           "running": "Engraving: the burnt line appears live",
           "done": "Engraving finished!"},
}
# Neutral folder of the files opened during a recording (the pilot moves there: "Open" dialogs included).
DOSSIER_NEUTRE = os.path.join(tempfile.gettempdir(), "lsp-videos")
OUI = ("Yes", "Oui", "Ja", "Sí", "&Yes", "&Oui")
FERMER = ("OK", "Ok", "Fermer", "Close", "Schließen", "Cerrar")


def propre(texte):
    """Libellé tel qu'on le lit à l'écran : sans « & » de raccourci, sans tabulation de menu, espaces simplifiés."""
    return " ".join((texte or "").replace("&&", "\0").replace("&", "").replace("\0", "&").split("\t")[0].split())


def texte(w):
    """Texte affiché par un widget (bouton, onglet, champ, fenêtre), ou ""."""
    if isinstance(w, QToolButton) and not w.text() and w.defaultAction() is not None:
        return propre(w.defaultAction().text())
    if isinstance(w, QComboBox):                     # drop-down list: the displayed value
        return propre(w.currentText())
    for attr in ("text", "title", "windowTitle"):
        f = getattr(w, attr, None)
        if callable(f):
            try:
                t = f()
            except TypeError:
                continue
            if t:
                return propre(t)
    return ""


def sans_raccourci(libelle):
    """« Annuler (Ctrl+Z) » → « Annuler » : le badge montre déjà les touches."""
    return re.sub(r"\s*\([^()]*\)\s*$", "", propre(libelle)).rstrip("…").rstrip(".")


class Cible:
    """Élément retrouvé : son rectangle à l'écran (global), le widget et l'action Qt éventuelle (menu)."""

    def __init__(self, widget, rect=None, action=None):
        self.widget, self.action = widget, action
        self.rect = rect if rect is not None else QRect(widget.mapToGlobal(QPoint(0, 0)), widget.size())
        self.point = self.rect.center()


def global_rect(widget, rect):
    """Rectangle `rect` du widget, en coordonnées de l'écran."""
    return QRect(widget.mapToGlobal(rect.topLeft()), rect.size())


class Gestes:
    """Les gestes, pour une application lancée (`app`, fenêtre principale `fenetre`)."""

    def __init__(self, app, fenetre, marque, scenario, fichier):
        self.app, self.fenetre, self.marque = app, fenetre, marque
        self.scenario, self.fichier = scenario, fichier
        self.langue = scenario.meta["langue"]
        self.ligne = 0                     # line of the scenario in progress (error messages)
        self.position = "bas"              # place of the text banner: "bas" (bottom) or "haut" (top)

    # -------------------------------------------------------------- search
    def erreur(self, message):
        return lecteur.ErreurScenario(self.ligne, message, self.fichier)

    def fenetres(self):
        """Fenêtres visibles, la plus récente (menu, dialogue) d'abord."""
        tops = [w for w in self.app.topLevelWidgets() if w.isVisible()]
        devant = [w for w in (self.app.activePopupWidget(), self.app.activeModalWidget()) if w is not None]
        return devant + [w for w in tops if isinstance(w, QDialog) and w not in devant] + \
            [w for w in tops if w not in devant and not isinstance(w, QDialog)]

    def visibles(self, classe=QWidget):
        out = []
        for top in self.fenetres():
            for w in [top] + top.findChildren(classe):
                if isinstance(w, classe) and w.isVisible() and w not in out:
                    out.append(w)
        return out

    def chercher(self, libelle):
        """Cible du libellé `libelle` (menu ouvert, bouton, onglet, élément de liste, menu de la barre, texte),
        ou None."""
        voulu = propre(libelle)
        for menu in self.visibles(QMenu):
            for action in menu.actions():
                if action.isVisible() and propre(action.text()) == voulu:
                    return Cible(menu, global_rect(menu, menu.actionGeometry(action)), action)
        for w in self.visibles(QAbstractButton):
            if texte(w) == voulu:
                return Cible(w, action=getattr(w, "defaultAction", lambda: None)())
        for bar in self.visibles(QTabBar):
            for i in range(bar.count()):
                if propre(bar.tabText(i)) == voulu:
                    return Cible(bar, global_rect(bar, bar.tabRect(i)))
        for vue in self.visibles(QAbstractItemView):
            cible = self._dans_la_vue(vue, voulu)
            if cible:
                return cible
        for bar in self.visibles(QMenuBar):
            for action in bar.actions():
                if propre(action.text()) == voulu:
                    return Cible(bar, global_rect(bar, bar.actionGeometry(action)), action)
        for w in self.visibles(QLabel):
            if texte(w) == voulu:
                return Cible(w)
        # Then any other widget by its text (group frame, drop-down list, field), finally by the start, up to
        # a whole word, of its tooltip (icon-only button "Homing ($H)": "Homing"), of the placeholder
        # of a field ("One first name per line: …") or of the text of a button.
        tous = self.visibles()
        for w in tous:
            if texte(w) == voulu:
                return Cible(w)
        indices = [(w, propre(indice)) for w in tous
                   for indice in (w.toolTip(), getattr(w, "placeholderText", str)(),
                                  texte(w) if isinstance(w, QAbstractButton) else "")]
        for w, indice in indices:                  # exact "X+" before "X+ Y+"
            if indice == voulu:
                return Cible(w)
        for w, indice in indices:
            if indice.startswith(voulu) and not indice[len(voulu):len(voulu) + 1].isalnum():
                return Cible(w)
        return None

    def _dans_la_vue(self, vue, voulu):
        """Élément d'une liste, d'un arbre ou d'un tableau dont le texte (ou le champ posé dans la cellule) est
        `voulu`."""
        modele = vue.model()
        if modele is None:
            return None
        try:
            colonnes = modele.columnCount()
        except TypeError:                  # QAbstractListModel (QListWidget): private method in PyQt6, one column
            colonnes = 1
        a_voir = [modele.index(r, c) for r in range(modele.rowCount()) for c in range(colonnes)]
        for index in a_voir:
            champ = vue.indexWidget(index)
            champs = [champ] + (champ.findChildren(QWidget) if champ is not None else [])
            if propre(str(index.data() or "")) == voulu or any(w is not None and texte(w) == voulu for w in champs):
                vue.scrollTo(index)          # drop-down list reopened, scrolled to its current value
                rect = vue.visualRect(index)
                if rect.isValid() and vue.viewport().rect().intersects(rect):
                    return Cible(vue, global_rect(vue.viewport(), rect))
        return None

    def trouver(self, libelle):
        cible = self.chercher(libelle)
        if cible is None:
            raise self.erreur(f"libellé introuvable à l'écran : « {libelle} »")
        # Widget out of sight in a scroll area (button at the bottom of a long panel): the area scrolls first.
        zone = cible.widget.parentWidget()
        while zone is not None and not isinstance(zone, QScrollArea):
            zone = zone.parentWidget()
        if zone is not None and cible.rect == Cible(cible.widget).rect:     # the widget itself, not a row
            zone.ensureWidgetVisible(cible.widget)
            cible = Cible(cible.widget, action=cible.action)
        return cible

    def raccourci(self, cible):
        """Raccourci clavier de l'élément cliqué (action Qt, bouton, ou « (R) » dans son infobulle, comme
        « Rectangle (R) — … ») : liste de noms de touches, ou []."""
        sequence = cible.action.shortcut() if cible.action is not None else QKeySequence()
        if sequence.isEmpty() and isinstance(cible.widget, QAbstractButton):
            sequence = cible.widget.shortcut()
        portable = sequence.toString(QKeySequence.SequenceFormat.PortableText)
        if portable and "," not in portable:
            return noms_touches.depuis_qt(portable)
        infobulle = cible.widget.toolTip() if isinstance(cible.widget, QAbstractButton) else ""
        for entre_parentheses in re.findall(r"\(([^()]{1,20})\)", infobulle or ""):
            try:
                return noms_touches.analyser(entre_parentheses)
            except noms_touches.ToucheInconnue:
                continue
        return []

    def nom_du_raccourci(self, touches):
        """Nom de ce que fait le raccourci : texte de l'action de la fenêtre qui l'a, ou commande de l'éditeur
        vectoriel (Ctrl+Z : « Annuler »), ou ""."""
        sequence = QKeySequence.fromString(noms_touches.pour_qt(touches), QKeySequence.SequenceFormat.PortableText)
        if sequence.isEmpty():
            return ""
        for action in self.fenetre.findChildren(QAction):
            if action.text() and any(s.matches(sequence) == QKeySequence.SequenceMatch.ExactMatch
                                     for s in action.shortcuts()):
                return sans_raccourci(action.text())
        # Import here: the vector editor is only loaded once the application is launched.
        from laser_studio.ui.vector_editor import command_catalog
        from laser_studio.ui.vector_editor.shortcuts import key_command
        combinaison = sequence[0]
        evenement = QKeyEvent(QKeyEvent.Type.KeyPress, combinaison.key(), combinaison.keyboardModifiers())
        commande = key_command(evenement)
        if commande in command_catalog.COMMANDS:
            return sans_raccourci(command_catalog.label(commande))
        return ""

    # -------------------------------------------------------------- pointer and keyboard
    @staticmethod
    def xdo(*args):
        subprocess.run(["xdotool", *map(str, args)], check=False)

    def deplace(self, cible, duree=0.6):
        """Glisse le pointeur jusqu'à `cible` (QPoint global, widget ou Cible) en ~duree s, courbe douce."""
        if isinstance(cible, Cible):
            cible = cible.point
        elif isinstance(cible, QWidget):
            cible = cible.mapToGlobal(cible.rect().center())
        depart = QCursor.pos()
        n = max(8, int(duree * 60))
        for i in range(1, n + 1):
            k = i / n
            k = k * k * (3 - 2 * k)
            QCursor.setPos(round(depart.x() + (cible.x() - depart.x()) * k),
                           round(depart.y() + (cible.y() - depart.y()) * k))
            yield duree * 1000 / n

    def clique(self, cible, duree=0.7, apres=APRES_CLIC):
        """Glisse puis clique (vrai clic X : menus et dialogues réagissent comme pour un humain)."""
        yield from self.deplace(cible, duree)
        yield 150
        pos = QCursor.pos()
        self.marque("clic", x=pos.x(), y=pos.y())
        self.xdo("click", 1)
        yield apres * 1000

    def montre_raccourci(self, cible, libelle):
        """Badge du raccourci de l'élément cliqué, s'il en a un : on apprend le raccourci en regardant."""
        touches = self.raccourci(cible)
        if touches:
            self.marque("touche", touches=touches, nom=sans_raccourci(libelle), clic=True)

    def attend(self, predicat, delai=DELAI_ATTENTE, pas=100, quoi=""):
        fin = time.time() + delai
        while True:
            try:
                valeur = predicat()
            except RuntimeError:            # widget destroyed during the wait
                valeur = None
            if valeur:
                return valeur
            if time.time() > fin:
                raise self.erreur(f"toujours pas visible après {delai} s : {quoi}")
            yield pas

    def point_mm(self, x_mm, y_mm):
        """Position à l'écran d'un point du plateau (mm), dans l'éditeur vectoriel."""
        from laser_studio.ui.vector_editor.canvas import VectorCanvasView   # loaded with the application
        vues = [v for v in self.fenetre.findChildren(VectorCanvasView) if v.isVisible()]
        if not vues:
            raise self.erreur("le plateau de l'éditeur vectoriel n'est pas affiché")
        vue = vues[0]
        return vue.viewport().mapToGlobal(vue.mapFromScene(vue.mm_to_scene(x_mm, y_mm)))

    # -------------------------------------------------------------- scenario
    def jouer(self):
        meta = self.scenario.meta
        self.marque("titre", **lecteur.marque_titre(meta))
        dossier = os.path.dirname(os.path.abspath(self.fichier))
        for etape in self.scenario.etapes:
            self.ligne = etape.ligne
            if etape.genre != "logiciel":                 # card: placed at editing, nothing to film
                self.marque("carte", **lecteur.carte(etape, dossier))
                continue
            # "bandeau en haut" applies to the text of its step: read before showing it.
            for action in etape.actions:
                if action.verbe == "bandeau":
                    self.position = action.args["position"]
            if etape.texte:
                self.marque("etape", texte=etape.texte, titre=etape.titre, numero=etape.numero,
                            position=self.position, voix=etape.dit)
            else:
                self.marque("sans_texte", titre=etape.titre, numero=etape.numero, voix=etape.dit)
            yield 600
            for action in etape.actions:
                self.ligne = action.ligne
                yield from getattr(self, "a_" + action.verbe)(**action.args)
                yield ENTRE_ACTIONS
        yield 1500

    # One method per verb of the reader (lecteur.ACTIONS).
    def a_cliquer(self, libelle):
        cible = self.trouver(libelle)
        self.montre_raccourci(cible, libelle)
        yield from self.clique(cible)

    def a_menu(self, chemin):
        for i, libelle in enumerate(chemin):
            if i == 0:
                cible = None
                for bar in self.fenetre.findChildren(QMenuBar):
                    for action in bar.actions():
                        if propre(action.text()) == propre(libelle):
                            cible = Cible(bar, global_rect(bar, bar.actionGeometry(action)), action)
                if cible is None:
                    raise self.erreur(f"menu introuvable dans la barre de menus : « {libelle} »")
            else:
                cible = yield from self.attend(lambda lib=libelle: self._dans_un_menu(lib), delai=5,
                                               quoi=f"entrée de menu « {libelle} »")
            # No diagonal, which would hover another title of the bar or another entry (the open menu
            # would change): first downwards in the unfolded menu, rightwards in a submenu.
            if i == 1:
                yield from self.deplace(QPoint(QCursor.pos().x(), cible.point.y()), 0.4)
            elif i > 1:
                yield from self.deplace(QPoint(cible.rect.left() + 12, QCursor.pos().y()), 0.4)
            if i == len(chemin) - 1:
                self.montre_raccourci(cible, libelle)
            yield from self.clique(cible, apres=0.5 if i < len(chemin) - 1 else APRES_CLIC)

    def _dans_un_menu(self, libelle):
        for menu in self.visibles(QMenu):
            for action in menu.actions():
                if action.isVisible() and propre(action.text()) == propre(libelle):
                    return Cible(menu, global_rect(menu, menu.actionGeometry(action)), action)
        return None

    def a_onglet(self, libelle):
        voulu = propre(libelle)
        etapes = [w for w in self.visibles(QAbstractButton) if w.objectName() == "step_button" and texte(w) == voulu]
        cible = Cible(etapes[0]) if etapes else None
        yield from self.clique(cible or self.trouver(libelle))

    def a_outil(self, libelle):
        voulu = propre(libelle)
        for w in self.visibles(QToolButton):
            infobulle = propre(w.toolTip())
            if texte(w) == voulu or infobulle == voulu or infobulle.startswith(voulu + " ("):
                cible = Cible(w, action=w.defaultAction())
                self.montre_raccourci(cible, libelle)
                yield from self.clique(cible, apres=0.8)
                return
        raise self.erreur(f"outil introuvable : « {libelle} »")

    def a_tracer(self, a, b):
        yield from self.deplace(self.point_mm(*a), 0.8)
        yield 300
        pos = QCursor.pos()
        self.marque("clic", x=pos.x(), y=pos.y())
        self.xdo("mousedown", 1)
        yield from self.deplace(self.point_mm(*b), 1.4)
        yield 300
        self.xdo("mouseup", 1)
        yield 1200

    def a_cliquer_plateau(self, p):
        yield from self.clique(self.point_mm(*p), duree=0.8, apres=0.6)

    def a_survoler_plateau(self, p):
        yield from self.deplace(self.point_mm(*p), 1.0)
        yield 500

    def a_taper(self, texte):
        self.marque("touche", touches=[texte], nom="")          # the typed text is shown in the badge, in one block
        self.xdo("type", "--delay", 180, texte)
        yield 400 + 180 * len(texte)

    def a_touche(self, touches):
        self.marque("touche", touches=touches, nom=self.nom_du_raccourci(touches))
        yield 250
        if any(re.fullmatch(r"F\d+", t) for t in touches):
            # xdotool sends F1-F12 with Alt held on Xvfb (their keys are of type CTRL+ALT): Qt key event instead.
            combinaison = QKeySequence(noms_touches.pour_qt(touches))[0]
            if self.app.activeWindow() is None:          # nothing clicked yet: no window has the keyboard
                self.fenetre.activateWindow()
                yield 200
            QTest.keyClick(self.app.focusWidget() or self.fenetre, combinaison.key(),
                           combinaison.keyboardModifiers())
            # Without a window manager, a window opened by the key (search F3) does not get the keyboard.
            devant = self.fenetres()[0]
            if devant is not self.app.activeWindow():
                devant.activateWindow()
        else:
            self.xdo("key", noms_touches.pour_xdotool(touches))
        yield 900

    def a_calque(self, libelle):
        """Ligne du calque dans le tableau de Configurer : clic dans son nom, la ligne devient le calque choisi."""
        voulu = propre(libelle)
        for tableau in self.visibles(QTableWidget):
            for ligne in range(tableau.rowCount()):
                for colonne in range(tableau.columnCount()):
                    champ = tableau.cellWidget(ligne, colonne)
                    item = tableau.item(ligne, colonne)
                    if isinstance(champ, QLineEdit) and propre(champ.text()) == voulu or \
                            item is not None and propre(item.text()) == voulu:
                        rect = tableau.visualRect(tableau.model().index(ligne, colonne))
                        yield from self.clique(tableau.viewport().mapToGlobal(rect.center()))
                        return
        raise self.erreur(f"calque introuvable dans un tableau visible : « {libelle} »")

    def a_survoler(self, libelle):
        yield from self.deplace(self.trouver(libelle), 0.8)
        yield 800

    def a_pause(self, duree):
        yield duree * 1000

    def a_attendre(self, libelle):
        yield from self.attend(lambda: self.chercher(libelle), quoi=f"« {libelle} »")

    def a_accelerer(self, facteur):
        self.marque("accel", facteur=facteur)
        yield 1

    def a_vitesse_normale(self):
        self.marque("normal")
        yield 1

    def rect_de(self, libelle):
        r = self.trouver(libelle).rect
        return {"x": r.x(), "y": r.y(), "w": r.width(), "h": r.height()}

    def a_zoomer(self, libelle):
        self.marque("zoom", **self.rect_de(libelle))
        yield 1200                         # the duration of the animated zoom (montage.ZOOM_S)

    def a_dezoomer(self):
        self.marque("dezoom")
        yield 1200

    def a_encadrer(self, libelle):
        self.marque("cadre", **self.rect_de(libelle))
        yield 600

    def a_bandeau(self, position):
        yield 1                            # read at the start of the step (jouer)

    def a_ouvrir(self, chemin):
        """Dans la boîte « Ouvrir » déjà affichée : le fichier (chemin relatif au scénario) est copié dans un dossier
        neutre, où la boîte est placée (rien de l'arborescence de la personne qui tourne à l'écran), puis son nom
        est tapé et validé."""
        source = os.path.join(os.path.dirname(os.path.abspath(self.fichier)), chemin)
        if not os.path.isfile(source):
            raise self.erreur(f"fichier introuvable : {source}")
        boite = yield from self.attend(
            lambda: next((w for w in self.app.topLevelWidgets() if isinstance(w, QFileDialog) and w.isVisible()),
                         None), delai=10, quoi="boîte d'ouverture de fichier")
        os.makedirs(DOSSIER_NEUTRE, exist_ok=True)
        shutil.copy(source, DOSSIER_NEUTRE)
        boite.setDirectory(DOSSIER_NEUTRE)
        yield 800
        champ = boite.findChild(QLineEdit, "fileNameEdit")
        if champ is None:
            raise self.erreur("champ du nom de fichier introuvable dans la boîte d'ouverture")
        yield from self.clique(champ, apres=0.3)
        yield from self.a_taper(os.path.basename(source))
        yield from self.a_touche(noms_touches.analyser("Entrée"))

    def a_python(self, module, fonction):
        """Échappatoire : `fonction(gestes)` d'un module voisin du scénario ; un générateur est joué comme un geste."""
        dossier = os.path.dirname(os.path.abspath(self.fichier))
        if dossier not in sys.path:
            sys.path.insert(0, dossier)
        resultat = getattr(importlib.import_module(module), fonction)(self)
        if resultat is not None and hasattr(resultat, "__next__"):
            yield from resultat
        yield 1

    # -------------------------------------------------------------- engraving
    def boite(self):
        for w in self.app.topLevelWidgets():
            if isinstance(w, QDialog) and w.isVisible():
                return w
        return None

    @staticmethod
    def bouton(dialogue, textes):
        for b in dialogue.findChildren(QAbstractButton):
            if b.isVisible() and b.text() in textes:
                return b
        return None

    def legende(self, cle):
        textes = TEXTES_GRAVURE.get(self.langue)
        if textes:
            self.marque("etape", texte=textes[cle], position=self.position)

    def a_graver(self):
        """Suit le gros bouton du bloc Lancement (Connecter, Origine, Cadrer, Lancer), la confirmation, le compte à
        rebours et la gravure, jusqu'à la boîte de fin, fermée par OK."""
        from laser_studio.ui.tabs.preview_2d.launch_box import LaunchBox     # loaded with the application
        box = self.fenetre.findChild(LaunchBox)
        if box is None:
            raise self.erreur("bloc Lancement introuvable : l'étape doit être sur l'onglet Graver")
        deja, en_cours = set(), 0                      # en_cours: moments spent engraving without an end box
        etat, depuis = None, time.time()
        while True:
            if (box.step, self.boite()) != etat:
                etat, depuis = (box.step, self.boite()), time.time()
            elif time.time() - depuis > DELAI_ATTENTE:
                raise self.erreur(f"la gravure n'avance plus depuis {DELAI_ATTENTE} s (bouton : "
                                  f"« {propre(box.button.text())} »)")
            d = self.boite()
            if d is not None:
                ok = self.bouton(d, OUI)
                if ok is not None:                     # launch confirmation
                    yield 2500
                    yield from self.clique(ok, apres=0.3)
                    continue
                if type(d).__name__ == "CountdownDialog":   # countdown: it closes by itself
                    self.marque("accel", facteur=2)
                    yield from self.deplace(QPoint(1500, 620), 0.6)
                    yield from self.attend(lambda: not d.isVisible(), delai=20, quoi="fin du compte à rebours")
                    self.marque("normal")
                    self.legende("running")
                    continue
                self.marque("normal")                  # end box, or unexpected one: shown, then closed
                print("Boîte :", type(d).__name__, d.windowTitle(), flush=True)
                self.legende("done")
                yield 3000
                b = self.bouton(d, FERMER) or [x for x in d.findChildren(QAbstractButton) if x.isVisible()][0]
                yield from self.clique(b, apres=2.5)
                return
            step = box.step
            if step == "pause":
                en_cours = 1
            elif en_cours and step not in ("resume", "busy"):
                en_cours += 1
                if en_cours > 40:                      # end without a box: 8 s after the end of the job
                    self.marque("normal")
                    self.legende("done")
                    yield 2500
                    return
                yield 200
                continue
            if step in ("connect", "home", "frame", "launch") and step not in deja and box.button.isEnabled():
                deja.add(step)
                self.legende(step)
                yield 1300
                yield from self.clique(box.button, duree=0.8, apres=1.2)
            else:
                yield 200
