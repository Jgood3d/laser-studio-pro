"""Montage d'une vidéo de présentation, à partir de la timeline du pilote (pilote.py) et du film brut.

    python tools/videos/montage.py DOSSIER_DU_TOURNAGE SORTIE.mp4 [--musique FICHIER] [--theme new_dusk]

DOSSIER_DU_TOURNAGE contient timeline.json et, s'il y a des séquences filmées, brut.mkv. Produit SORTIE.mp4
(H.264, 1920 × 1080, 30 i/s, AAC, pour YouTube), SORTIE.srt (mêmes textes) et SORTIE-description.txt (description
YouTube avec les chapitres minutés).

La vidéo est une suite de plans, montés un par un puis mis bout à bout :
- les cartes du scénario (ouverture, chapitre, avant/après, fin), sur fond sombre, photo animée d'un zoom lent ;
- les séquences filmées, entre deux cartes. Style « cadre » (par défaut) : capture réduite posée sur le fond, texte
  de l'étape dessous (numéro en couleur d'accent, titre en gras, précision en gris). Style « plein » : capture plein
  écran, texte dans un bandeau en bas (ou en haut avec « bandeau en haut »).
Dans les séquences : badge des raccourcis clavier à la manière de Blender, cercle au clic, cadre ambré
(« encadrer »), zooms animés (« zoomer sur », « dézoomer »), passages accélérés signalés par « ×N ».
Musique facultative mixée sous la vidéo ; voix off (lignes « voix: », synthèse Piper, voix.py) placée au début de
son étape ou de sa carte, le plan prolongé d'une image figée si elle est plus longue, la musique baissée dessous.
Police Rubik embarquée ; rien d'autre que ffmpeg et PyQt6 (et Piper pour la voix off).
"""
import argparse
import html
import json
import os
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
sys.path[:0] = [os.path.join(DEPOT, "src"), ICI]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QRectF, Qt                                          # noqa: E402
from PyQt6.QtGui import (QColor, QFont, QFontDatabase, QFontMetrics, QGuiApplication, QImage,  # noqa: E402
                         QPainter, QPen, QTextDocument)

import touches as noms_touches                                               # noqa: E402
import lecteur                                                               # noqa: E402
import voix                                                                  # noqa: E402

RESSOURCES = os.path.join(DEPOT, "src", "laser_studio", "resources")
W, H, FPS = 1920, 1080, 30
FONDU_S = 0.3                        # fade at the start and end of each shot
MARGE_BAS, HAUT_BANDEAU = 46, 100    # plein style: bottom of the banner at the bottom; top of the banner at the top
LARGEUR_MAX_BANDEAU = 1640
CAPTURE = (240, 36, 1440, 810)       # cadre style: place of the capture (x, y, width, height)
BADGE_S, BADGE_PILE = 1.5, 3         # duration of a shortcut badge, maximum number of stacked shortcuts
ZOOM_S, ZOOM_MAX = 0.8, 3.0          # duration of an animated zoom, maximum magnification
DEPOT_URL = "github.com/Jgood3d/laser-studio-pro"
# Palette of the "cadre" style (Julien's videos); the "plein" style takes the theme's colours.
CADRE = {"window": "#1e2228", "base": "#2a3039", "text": "#f2f4f7", "muted": "#9aa3b0", "accent": "#6cc5c0",
         "on_accent": "#10181c", "border": "#3b434e"}
AMBRE = "#f0b54a"
MOTS = {"fr": {"libre": "Gratuit et open source", "chapitres": "Chapitres :"},
        "en": {"libre": "Free and open source", "chapitres": "Chapters:"},
        "de": {"libre": "Kostenlos und Open Source", "chapitres": "Kapitel:"},
        "es": {"libre": "Gratuito y de código abierto", "chapitres": "Capítulos:"}}


class Couleurs:
    """Couleurs du montage : palette du style cadre, ou thème de l'application (ui/app/theme.py)."""

    def __init__(self, style, theme=None):
        if style == "cadre":
            c = CADRE
        else:
            # Import here: the theme loads PyQt6.QtWidgets, useless for the cadre style.
            from laser_studio.ui.app.theme import DEFAULT_THEME, THEMES
            c = THEMES.get(theme or DEFAULT_THEME, THEMES[DEFAULT_THEME])
        self.fond, self.base, self.texte = QColor(c["window"]), QColor(c["base"]), QColor(c["text"])
        self.muet, self.accent, self.sur_accent = QColor(c["muted"]), QColor(c["accent"]), QColor(c["on_accent"])
        self.bord, self.ambre = QColor(c["border"]), QColor(AMBRE)

    def voile(self, alpha=225):
        couleur = QColor(self.fond)
        couleur.setAlpha(alpha)
        return couleur

    def ffmpeg(self):
        return "0x" + self.fond.name()[1:]


# ---------------------------------------------------------------- drawing
def police(px, gras=False):
    f = QFont("Rubik")
    f.setPixelSize(px)
    f.setBold(gras)
    return f


def peintre(img):
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    return p


def transparente(largeur, hauteur):
    img = QImage(int(largeur), int(hauteur), QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    return img


def _document(texte, largeur, px, gras, couleur="#ffffff", accent=None, centre=False):
    """Texte à la ligne dans `largeur` ; avec `accent`, les mots entre *étoiles* prennent cette couleur."""
    doc = QTextDocument()
    doc.setDefaultFont(police(px, gras))
    doc.setDocumentMargin(0)
    doc.setTextWidth(largeur)
    morceaux = texte.split("*")
    contenu = "".join(f'<span style="color:{accent}">{html.escape(m)}</span>' if i % 2 and accent else html.escape(m)
                      for i, m in enumerate(morceaux))
    doc.setHtml(f'<div style="color:{couleur}" align="{"center" if centre else "left"}">{contenu}</div>')
    return doc


def texte_riche(c, p, texte, x, y, largeur, px, gras=True, couleur=None, centre=False):
    """Dessine un texte à la ligne (mots *accent*) ; renvoie sa hauteur."""
    doc = _document(texte, largeur, px, gras, (couleur or c.texte).name(), c.accent.name(), centre)
    p.save()
    p.translate(x, y)
    doc.drawContents(p)
    p.restore()
    return doc.size().height()


def photo(chemin, largeur, hauteur):
    """Image `chemin` recadrée pour remplir largeur × hauteur, ou None si elle manque (carte sans image)."""
    if not chemin or not os.path.exists(chemin):
        if chemin:
            print(f"Image absente, carte sans image : {chemin}")
        return None
    img = QImage(chemin)
    if img.isNull():
        return None
    img = img.scaled(int(largeur), int(hauteur), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                     Qt.TransformationMode.SmoothTransformation)
    return img.copy(int((img.width() - largeur) / 2), int((img.height() - hauteur) / 2), int(largeur), int(hauteur))


# ---------------------------------------------------------------- cards
def bloc_texte(c, p, carte, x, largeur, centre=False):
    """Numéro (grand, accent), titre en gras (mots *accent*), précision en gris : centrés en hauteur (et en largeur
    avec `centre`, pour une carte sans image)."""
    numero, titre, precision = carte.get("numero", ""), carte.get("titre", ""), carte.get("texte", "")
    px_titre = 84 if carte["genre"] == "ouverture" else 66
    hauteurs = [130 if numero else 0, _document(titre, largeur, px_titre, True).size().height(),
                _document(precision, largeur, 32, False).size().height() + 28 if precision else 0]
    y = (H - sum(hauteurs)) / 2
    if numero:
        p.setPen(c.accent)
        p.setFont(police(120, True))
        cote = Qt.AlignmentFlag.AlignHCenter if centre else Qt.AlignmentFlag.AlignLeft
        p.drawText(QRectF(x, y, largeur, 130), cote | Qt.AlignmentFlag.AlignVCenter, numero)
        y += hauteurs[0]
    y += texte_riche(c, p, titre, x, y, largeur, px_titre, centre=centre)
    if precision:
        texte_riche(c, p, precision, x, y + 28, largeur, 32, gras=False, couleur=c.muet, centre=centre)


def images_carte(c, carte, dossier, nom):
    """Images d'une carte : [(fond.png, (photo.png, x, y, l, h) ou None)], une par vue (deux pour avant/après)."""
    vues = []
    etats = [carte["avant"], carte["apres"]] if carte["genre"] == "avant-apres" else [
        {"legende": None, "image": carte.get("image")}]
    for i, etat in enumerate(etats):
        fond = QImage(W, H, QImage.Format.Format_RGB32)
        fond.fill(c.fond)
        p = peintre(fond)
        anime = None
        if carte["genre"] == "fin":
            banniere = QImage(os.path.join(RESSOURCES, "laser_studio_pro_banner.png"))
            y = 300
            if not banniere.isNull():
                b = banniere.scaledToWidth(900, Qt.TransformationMode.SmoothTransformation)
                p.drawImage((W - b.width()) // 2, 260, b)
                y = 260 + b.height() + 60
            mots = MOTS.get(carte.get("langue", "fr"), MOTS["fr"])
            p.setPen(c.texte)
            p.setFont(police(58, True))
            p.drawText(QRectF(0, y, W, 80), Qt.AlignmentFlag.AlignCenter, carte.get("titre") or mots["libre"])
            p.setPen(c.accent)
            p.setFont(police(38))
            p.drawText(QRectF(0, y + 90, W, 60), Qt.AlignmentFlag.AlignCenter, carte.get("texte") or DEPOT_URL)
        else:
            image = photo(etat["image"], W / 2, H)
            gauche = carte.get("cote") == "gauche"
            if image is None:
                x_texte, largeur = 260, W - 520                 # card without image: the text in the middle
            else:
                x_texte, largeur = (W / 2 + 110 if gauche else 110), W / 2 - 220
            if etat["legende"] is not None:                     # avant/après: the second caption in accent
                texte_carte = {"genre": "chapitre", "titre": f"*{etat['legende']}*" if i else etat["legende"]}
            else:
                texte_carte = carte
            bloc_texte(c, p, texte_carte, x_texte, largeur, centre=image is None)
            if image is not None:
                # Photo twice as large as its place: the slow zoom stays sharp.
                chemin = os.path.join(dossier, f"{nom}-photo-{i}.png")
                photo(etat["image"], W, 2 * H).save(chemin)
                anime = (chemin, 0 if gauche else W // 2, 0, W // 2, H)
        p.end()
        chemin_fond = os.path.join(dossier, f"{nom}-fond-{i}.png")
        fond.save(chemin_fond)
        vues.append((chemin_fond, anime))
    return vues


def encoder(ins, graphe, sortie, duree):
    """Encode un plan (vidéo seule, réglages communs pour le collage final sans réencodage)."""
    fichier = os.path.splitext(sortie)[0] + "-graphe.txt"
    with open(fichier, "w", encoding="utf-8") as f:
        f.write(";\n".join(graphe))
    subprocess.run(["nice", "-n", "19", "ffmpeg", "-v", "error", "-y", *ins, "-filter_complex_script", fichier,
                    "-map", "[v]", "-t", f"{duree:.3f}", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-r", str(FPS), "-video_track_timescale", "15360", sortie], check=True)


def plan_carte(c, carte, dossier, nom):
    """Plan d'une carte : fond, photo qui zoome lentement, fondus ; avant/après : rideau qui glisse."""
    duree = float(carte["duree"])
    images = int(duree * FPS) + 1
    ins, graphe, sorties = [], [], []
    for i, (fond, anime) in enumerate(images_carte(c, carte, dossier, nom)):
        idx = ins.count("-i")
        ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{duree:.3f}", "-i", fond]
        courant = f"[{idx}:v]"
        if anime:
            ins += ["-i", anime[0]]
            graphe.append(f"[{idx + 1}:v]zoompan=z='1+0.07*on/{images}':d={images}:s={anime[3]}x{anime[4]}"
                          f":fps={FPS}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'[z{i}]")
            graphe.append(f"{courant}[z{i}]overlay=x={anime[1]}:y={anime[2]}:shortest=1[o{i}]")
            courant = f"[o{i}]"
        graphe.append(f"{courant}format=yuv420p,fps={FPS},settb=1/{FPS}[vue{i}]")
        sorties.append(f"[vue{i}]")
    courant = sorties[0]
    if len(sorties) == 2:                               # avant/après: a third, the curtain, the rest
        graphe.append(f"{sorties[0]}{sorties[1]}xfade=transition=wipeleft:duration={duree / 3:.3f}"
                      f":offset={duree / 3:.3f}[mix]")
        courant = "[mix]"
    graphe.append(f"{courant}fade=t=in:st=0:d={FONDU_S}:color={c.ffmpeg()},"
                  f"fade=t=out:st={duree - FONDU_S:.3f}:d={FONDU_S}:color={c.ffmpeg()}[v]")
    sortie = os.path.join(dossier, f"{nom}.mp4")
    encoder(ins, graphe, sortie, duree)
    return sortie, duree


# ---------------------------------------------------------------- overlays of the sequences
def taille_bandeau(texte):
    fm = QFontMetrics(police(38))
    largeur = min(max(fm.horizontalAdvance(ligne) for ligne in texte.split("\n")), LARGEUR_MAX_BANDEAU - 108)
    rect = fm.boundingRect(0, 0, largeur, 2000, Qt.TextFlag.TextWordWrap, texte)
    return largeur + 108, max(84, rect.height() + 36)


def image_bandeau(c, texte, chemin):
    """Style plein : bandeau semi-transparent, barre d'accent à gauche."""
    largeur, hauteur = taille_bandeau(texte)
    img = transparente(largeur, hauteur)
    p = peintre(img)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c.voile())
    p.drawRoundedRect(QRectF(0, 0, largeur, hauteur), 14, 14)
    p.setBrush(c.accent)
    p.drawRoundedRect(QRectF(0, 0, 10, hauteur), 5, 5)
    p.setPen(c.texte)
    p.setFont(police(38))
    p.drawText(QRectF(54, 0, largeur - 98, hauteur),
               Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap, texte)
    p.end()
    img.save(chemin)
    return largeur, hauteur


def couper(texte, px, gras, largeur, maxi=2):
    """Texte coupé au mot en `maxi` lignes de `largeur` px au plus, mesurées dans la police Rubik du montage.
    Renvoie (taille de police, lignes) : si `maxi` lignes ne suffisent pas, la police réduit (jusqu'à 70 %), puis la
    dernière ligne finit par « … »."""
    mots = texte.split()
    for taille in range(px, int(px * 0.7) - 1, -2):
        fm = QFontMetrics(police(taille, gras))
        lignes = []
        for mot in mots:
            if lignes and fm.horizontalAdvance(f"{lignes[-1]} {mot}") <= largeur:
                lignes[-1] += f" {mot}"
            else:
                lignes.append(mot)
        if len(lignes) <= maxi and all(fm.horizontalAdvance(ligne) <= largeur for ligne in lignes):
            return taille, lignes
    reste = " ".join(lignes[maxi - 1:])
    print(f"Texte trop long, coupé : « {texte} »")
    return taille, lignes[:maxi - 1] + [fm.elidedText(reste, Qt.TextElideMode.ElideRight, int(largeur))]


def image_legende(c, numero, titre, precision, chemin):
    """Style cadre : texte sous la capture (numéro accent, titre gras, précision grise), sur le fond ; titre et
    précision sur deux lignes chacun au plus (couper)."""
    x0, largeur = CAPTURE[0], CAPTURE[2]
    img = QImage(W, H - CAPTURE[1] - CAPTURE[3], QImage.Format.Format_RGB32)
    img.fill(c.fond)
    p = peintre(img)
    x = x0
    if numero:
        p.setPen(c.accent)
        p.setFont(police(78, True))
        p.drawText(QRectF(x, 14, 200, 100), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, numero)
        x += QFontMetrics(police(78, True)).horizontalAdvance(numero) + 28
    gauche = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    y, place = 18, x0 + largeur - x
    for texte, px, gras, couleur, pas, avant in ((titre, 44, True, c.texte, 54, 0),
                                                 (" ".join(precision.split("\n")), 30, False, c.muet, 40, 4)):
        if not texte:
            continue
        taille, lignes = couper(texte, px, gras, place)
        p.setPen(couleur)
        p.setFont(police(taille, gras))
        y += avant
        for ligne in lignes:
            p.drawText(QRectF(x, y, place, pas), gauche, ligne)
            y += pas
    p.end()                                  # at most 18 + 2 × 54 + 4 + 2 × 40 = 210 px, out of 234
    img.save(chemin)


def _ligne_badge(c, p, x, y, caps, nom, compte, opacite, mesurer=False):
    """Une ligne du badge : keycaps reliés par « + », puis « · nom » et « ×N ». Renvoie sa largeur."""
    f_cap, f_nom = police(30, True), police(30)
    fm_cap, fm_nom = QFontMetrics(f_cap), QFontMetrics(f_nom)
    h_cap = 50
    depart = x
    p.setOpacity(opacite)
    for i, cap in enumerate(caps):
        if i:
            if not mesurer:
                p.setPen(c.muet)
                p.setFont(f_nom)
                p.drawText(QRectF(x, y, 34, h_cap), Qt.AlignmentFlag.AlignCenter, "+")
            x += 34
        largeur = max(h_cap, fm_cap.horizontalAdvance(cap) + 32)
        if not mesurer:
            p.setPen(QPen(c.bord, 2))
            p.setBrush(c.base)
            p.drawRoundedRect(QRectF(x, y, largeur, h_cap), 9, 9)
            p.setPen(Qt.PenStyle.NoPen)                     # accent edge at the bottom, like a pressed key
            p.setBrush(c.accent)
            p.drawRoundedRect(QRectF(x + 6, y + h_cap - 6, largeur - 12, 3), 1.5, 1.5)
            p.setPen(c.texte)
            p.setFont(f_cap)
            p.drawText(QRectF(x, y, largeur, h_cap - 3), Qt.AlignmentFlag.AlignCenter, cap)
        x += largeur
    suite = (f"  ·  {nom}" if nom else "") + (f"  ×{compte}" if compte > 1 else "")
    if suite:
        if not mesurer:
            p.setPen(c.texte)
            p.setFont(f_nom)
            p.drawText(QRectF(x, y, fm_nom.horizontalAdvance(suite) + 4, h_cap), Qt.AlignmentFlag.AlignVCenter,
                       suite)
        x += fm_nom.horizontalAdvance(suite) + 4
    p.setOpacity(1)
    return x - depart


def image_badge(c, pile, langue, chemin):
    """Badge des raccourcis : `pile` = [(touches, nom, compte)], le plus récent en dernier (en bas, net ; les
    précédents au-dessus, estompés). Renvoie (largeur, hauteur)."""
    rangs = [(noms_touches.keycaps(t, langue), nom, n) for t, nom, n in pile]
    mesure = QImage(1, 1, QImage.Format.Format_ARGB32)
    pm = QPainter(mesure)
    largeurs = [_ligne_badge(c, pm, 0, 0, caps, nom, n, 1, mesurer=True) for caps, nom, n in rangs]
    pm.end()
    pas, marge = 62, 16
    largeur, hauteur = int(max(largeurs)) + 2 * marge + 4, pas * len(rangs) - 12 + 2 * marge
    img = transparente(largeur, hauteur)
    p = peintre(img)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c.voile(215))
    p.drawRoundedRect(QRectF(0, 0, largeur, hauteur), 14, 14)
    for i, ((caps, nom, n), lg) in enumerate(zip(rangs, largeurs)):
        _ligne_badge(c, p, (largeur - lg) / 2, marge + i * pas, caps, nom, n, 1.0 if i == len(rangs) - 1 else 0.5)
    p.end()
    img.save(chemin)
    return largeur, hauteur


def image_vitesse(c, facteur, chemin):
    img = transparente(150, 84)
    p = peintre(img)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c.accent)
    p.drawRoundedRect(QRectF(0, 0, 150, 84), 14, 14)
    p.setPen(c.sur_accent)
    p.setFont(police(44, True))
    p.drawText(QRectF(0, 0, 150, 84), Qt.AlignmentFlag.AlignCenter, f"×{facteur:g}")
    p.end()
    img.save(chemin)


def image_cercle(c, chemin, d=70):
    img = transparente(d, d)
    p = peintre(img)
    p.setPen(QPen(c.accent, 5))
    remplissage = QColor(c.accent)
    remplissage.setAlpha(60)
    p.setBrush(remplissage)
    p.drawEllipse(QRectF(4, 4, d - 8, d - 8))
    p.end()
    img.save(chemin)
    return d


def image_cadre(c, largeur, hauteur, chemin, marge=8):
    """Cadre ambré arrondi autour d'un élément de largeur × hauteur ; renvoie la marge autour de l'élément."""
    img = transparente(largeur + 2 * marge, hauteur + 2 * marge)
    p = peintre(img)
    p.setPen(QPen(c.ambre, 4))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(3, 3, largeur + 2 * marge - 6, hauteur + 2 * marge - 6), 10, 10)
    p.end()
    img.save(chemin)
    return marge


# ---------------------------------------------------------------- times and shots (no drawing, tested)
def segments_de(tl, debut, fin):
    """Morceaux du film brut (début, fin, facteur d'accélération) entre debut et fin, d'après accel / normal."""
    f = 1.0
    for e in tl:                                      # current factor at the start of the piece
        if e["t"] > debut:
            break
        if e["cle"] in ("accel", "normal"):
            f = float(e.get("facteur", 1)) if e["cle"] == "accel" else 1.0
    segments, t = [], debut
    for e in tl:
        if e["cle"] in ("accel", "normal") and debut < e["t"] < fin:
            nf = float(e.get("facteur", 1)) if e["cle"] == "accel" else 1.0
            if nf != f:
                if e["t"] > t:
                    segments.append((t, e["t"], f))
                t, f = e["t"], nf
    segments.append((t, fin, f))
    return [(a, b, k, 0.0) for a, b, k in segments]


def geler(segments, t, duree):
    """Image figée de `duree` s au temps brut `t` (fin d'une étape dont la voix est plus longue) : le segment qui
    contient `t` est coupé là, et sa première moitié se prolonge de `duree` (4e valeur des segments)."""
    sortie = []
    for a, b, k, gel in segments:
        if a < t < b:
            sortie += [(a, t, k, duree), (t, b, k, gel)]
        else:
            sortie.append((a, b, k, gel + duree if b == t else gel))
    return sortie


def temps_local(segments, tb):
    """Temps du film brut → temps dans le plan (accélérations et images figées comprises ; à la fin d'un segment
    figé, le temps compte le gel : ce qui commence là commence après lui)."""
    out = 0.0
    for a, b, k, gel in segments:
        if tb <= a:
            break
        out += (min(tb, b) - a) / k + (gel if tb >= b else 0)
    return out


def piles_de_badges(evenements):
    """Badges à la manière de Blender : `evenements` = [(t, touches, nom)]. Chaque raccourci montre aussi ceux encore
    visibles juste avant (BADGE_PILE au plus, une même touche répétée devient « ×N »). Renvoie
    [(début, fin, pile, fondu_entree, fondu_sortie)]."""
    sortie = []
    for i, (t, _touches, _nom) in enumerate(evenements):
        suivant = evenements[i + 1][0] if i + 1 < len(evenements) else None
        fin = min(t + BADGE_S, suivant) if suivant is not None else t + BADGE_S
        vivants = [e for e in evenements[:i + 1] if e[0] > t - BADGE_S]
        pile = []
        for _t, tt, nn in vivants:
            if pile and pile[-1][0] == tt and pile[-1][1] == nn:
                pile[-1] = (tt, nn, pile[-1][2] + 1)
            else:
                pile.append((tt, nn, 1))
        sortie.append((t, fin, pile[-BADGE_PILE:], len(vivants) == 1, suivant is None or suivant > t + BADGE_S))
    return sortie


def vue_zoom(rect):
    """(grossissement, centre x, centre y) qui montre `rect` (dict x, y, w, h de l'écran) avec de la marge."""
    # A bit of margin on the sides, and at least six times the height of the element: we see what surrounds it.
    largeur = max(rect["w"] * 1.3, rect["h"] * 6 * W / H, W / ZOOM_MAX)
    z = min(ZOOM_MAX, max(1.0, W / largeur))
    demi_l, demi_h = W / 2 / z, H / 2 / z
    cx = min(max(rect["x"] + rect["w"] / 2, demi_l), W - demi_l)
    cy = min(max(rect["y"] + rect["h"] / 2, demi_h), H - demi_h)
    return z, cx, cy


def expression_zoom(etats, composante):
    """Expression ffmpeg (variable t) d'une composante (0 : grossissement, 1 : centre x, 2 : centre y), d'après
    `etats` = [(t, (z, cx, cy))] : passage en douceur (ZOOM_S) d'un état au suivant."""
    expr = f"{etats[-1][1][composante]:.4f}"
    for k in range(len(etats) - 1, 0, -1):
        tk, avant, apres = etats[k][0], etats[k - 1][1][composante], etats[k][1][composante]
        u = f"((t-{tk:.3f})/{ZOOM_S})"
        lisse = f"{avant:.4f}+({apres - avant:.4f})*{u}*{u}*(3-2*{u})"
        expr = f"if(lt(t,{tk:.3f}),{avant:.4f},if(lt(t,{tk + ZOOM_S:.3f}),{lisse},{expr}))"
    return expr


def chapitres(reperes):
    """Chapitres YouTube : le premier à 0:00, au moins 10 s entre deux (règle de YouTube)."""
    garde = []
    for t, texte in reperes:
        if not garde:
            garde.append((0, texte))
        elif t - garde[-1][0] >= 10:
            garde.append((t, texte))
    return garde


def plans_de(tl):
    """Plans dans l'ordre : ("carte", données) ou ("film", début, fin, marques), d'après la timeline. Sans
    ouverture dans le scénario, celle de l'en-tête (sans image) est ajoutée en tête."""
    titre = next(e for e in tl if e["cle"] == "titre")
    fin = next(e["t"] for e in tl if e["cle"] == "fin")
    langue = titre.get("langue", "fr")
    plans, debut, courantes = [], titre["t"], []

    def couper(t):
        if t - debut > 0.3 and courantes:
            plans.append(("film", debut, t, list(courantes)))

    for e in tl:
        if e["t"] < titre["t"] or e["cle"] in ("titre", "debut", "fin"):
            continue
        if e["cle"] == "carte":
            couper(e["t"])
            plans.append(("carte", dict(e, langue=langue)))
            debut, courantes = e["t"], []
        else:
            courantes.append(e)
    couper(fin)
    if not plans or plans[0][0] != "carte" or plans[0][1]["genre"] != "ouverture":
        plans.insert(0, ("carte", {"genre": "ouverture", "titre": titre["texte"], "texte": titre.get("sous_titre", ""),
                                   "numero": "", "duree": 3.5, "image": None, "langue": langue}))
    return titre, plans


def srt_t(s):
    ms = round(s * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def minute(s):
    s = int(s)
    return f"{s // 60}:{s % 60:02}"


# ---------------------------------------------------------------- filmed sequence
class Graphe:
    """Entrées et graphe de filtres ffmpeg d'un plan, avec des calques ajoutés l'un après l'autre."""

    def __init__(self, duree):
        self.ins, self.fc, self.duree, self.courant, self.n = [], [], duree, None, 0

    def entree(self, *args):
        self.ins.extend(args)
        self.n += 1
        return self.n - 1

    def calque(self, chemin, x, y, a, b, entree=0.25, sortie=0.25):
        """Superpose une image de a à b (s), avec fondus d'entrée et de sortie (0 : sans fondu)."""
        idx = self.entree("-loop", "1", "-framerate", str(FPS), "-t", f"{self.duree:.3f}", "-i", chemin)
        fondus = ["format=rgba"]
        if entree:
            fondus.append(f"fade=t=in:st={a:.3f}:d={entree}:alpha=1")
        if sortie:
            fondus.append(f"fade=t=out:st={max(a, b - sortie):.3f}:d={sortie}:alpha=1")
        self.fc.append(f"[{idx}:v]{','.join(fondus)}[i{idx}]")
        self.fc.append(f"[{self.courant}][i{idx}]overlay=x={x:.0f}:y={y:.0f}:enable='between(t,{a:.3f},{b:.3f})'"
                       f":eof_action=pass[o{idx}]")
        self.courant = f"o{idx}"

    def filtre(self, filtres, nom):
        self.fc.append(f"[{self.courant}]{filtres}[{nom}]")
        self.courant = nom


def plan_film(c, film, evenements, a, b, style, langue, dossier, nom, contexte, voix_de=None):
    """Plan d'une séquence filmée, du temps brut a à b. `evenements` : marques de la timeline dans [a, b].
    `contexte` : étape et zoom en cours, d'un plan au suivant. `voix_de` : texte de voix off → (wav, durée).
    Renvoie (chemin, durée, textes [(début, fin, texte)] pour le .srt, débuts des étapes [(t, numéro, titre)] pour
    les chapitres, voix [(t, texte)] à placer)."""
    voix_de = voix_de or {}
    segments = segments_de(evenements, a, b)
    # Voice longer than its step: image frozen at the end of the step, before the next one (never cut).
    vraies = [e for e in evenements if e["cle"] in ("etape", "sans_texte") and "titre" in e]
    for i, e in enumerate(vraies):
        if e.get("voix") in voix_de:
            fin_e = vraies[i + 1]["t"] if i + 1 < len(vraies) else b
            gel = voix.prolongement(temps_local(segments, fin_e) - temps_local(segments, e["t"]),
                                    voix_de[e["voix"]][1])
            if gel:
                segments = geler(segments, fin_e, gel)

    def m(tb):
        return temps_local(segments, min(max(tb, a), b))

    duree = m(b)
    g = Graphe(duree)
    g.entree("-ss", f"{a:.3f}", "-i", film)
    n = len(segments)
    g.fc.append(f"[0:v]split={n}" + "".join(f"[s{i}]" for i in range(n)))
    for i, (sa, sb, k, gel) in enumerate(segments):
        fige = f",tpad=stop_mode=clone:stop_duration={gel:.3f}" if gel else ""
        g.fc.append(f"[s{i}]trim=start={sa - a:.3f}:end={sb - a:.3f},setpts=(PTS-STARTPTS)/{k},fps={FPS}{fige}"
                    f"[t{i}]")
    g.fc.append("".join(f"[t{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=rgba,settb=1/{FPS}[film]")
    g.courant = "film"
    limites = [e["t"] for e in evenements if e["cle"] in ("etape", "sans_texte")] + [b]

    # In the filmed image (zoomed with it): amber frames until the next step, click circles.
    cercle = os.path.join(dossier, f"{nom}-cercle.png")
    d_cercle = image_cercle(c, cercle)
    for i, e in enumerate(x for x in evenements if x["cle"] == "cadre"):
        chemin = os.path.join(dossier, f"{nom}-cadre-{i}.png")
        marge = image_cadre(c, e["w"], e["h"], chemin)
        g.calque(chemin, e["x"] - marge, e["y"] - marge, m(e["t"]), m(min(t for t in limites if t > e["t"])) - 0.05)
    for e in evenements:
        if e["cle"] == "clic":
            g.calque(cercle, e["x"] - d_cercle // 2, e["y"] - d_cercle // 2, m(e["t"]), m(e["t"]) + 0.45,
                     entree=0.1, sortie=0.1)

    # Animated zooms: enlarge, then crop back to the screen size.
    etats = [(0.0, contexte.get("zoom", (1.0, W / 2, H / 2)))]
    for e in evenements:
        if e["cle"] in ("zoom", "dezoom"):
            vue = vue_zoom(e) if e["cle"] == "zoom" else (1.0, W / 2, H / 2)
            etats.append((max(m(e["t"]), etats[-1][0] + ZOOM_S), vue))
    contexte["zoom"] = etats[-1][1]
    if len(etats) > 1 or etats[0][1][0] != 1.0:
        z, cx, cy = (expression_zoom(etats, k) for k in range(3))
        g.filtre(f"scale=w='trunc({W}*({z})/2)*2':h='trunc({H}*({z})/2)*2':eval=frame:flags=bicubic,"
                 f"crop={W}:{H}:x='({cx})*iw/{W}-{W // 2}':y='({cy})*ih/{H}-{H // 2}'", "zoome")

    # Layout: reduced capture on the background (cadre) or full screen (plein).
    if style == "cadre":
        x0, y0, lc, hc = CAPTURE
        g.fc.append(f"color=c={c.ffmpeg()}:s={W}x{H}:r={FPS}:d={duree:.3f},format=rgba[fond]")
        g.filtre(f"scale={lc}:{hc}:flags=lanczos", "reduit")
        g.fc.append(f"[fond][reduit]overlay=x={x0}:y={y0}:shortest=1[page]")
        g.courant = "page"
    else:
        x0, y0, lc, hc = 0, 0, W, H

    # Step texts; a caption of "graver jusqu'à la fin" keeps the title of its step.
    etapes = [e for e in evenements if e["cle"] in ("etape", "sans_texte")]
    if not etapes or etapes[0]["t"] > a + 0.05:
        etapes = [dict(contexte.get("etape", {"cle": "sans_texte"}), t=a, suite=True)] + etapes
    textes, debuts, places = [], [], []
    for i, e in enumerate(etapes):
        if "titre" not in e and contexte.get("etape"):
            e = dict(e, titre=contexte["etape"].get("titre", ""), numero=contexte["etape"].get("numero", ""),
                     suite=True)
        contexte["etape"] = e
        debut, fin = m(e["t"]), m(etapes[i + 1]["t"] if i + 1 < len(etapes) else b)
        if not e.get("suite") and e.get("titre"):
            debuts.append((debut, e.get("numero", ""), e["titre"]))
        texte = e.get("texte", "")
        if fin - debut < 0.1:
            continue
        if style == "cadre" and (e.get("titre") or texte):
            chemin = os.path.join(dossier, f"{nom}-legende-{i}.png")
            image_legende(c, e.get("numero", ""), e.get("titre", ""), texte, chemin)
            g.calque(chemin, 0, y0 + hc, debut, fin - 0.02, entree=0.2, sortie=0.2)
            textes.append((debut, fin, (not e.get("suite") and e.get("voix"))
                           or " — ".join(x for x in (e.get("titre", ""), texte) if x)))
        elif style != "cadre" and texte:
            chemin = os.path.join(dossier, f"{nom}-bandeau-{i}.png")
            lg, ht = image_bandeau(c, texte, chemin)
            y = HAUT_BANDEAU if e.get("position") == "haut" else H - MARGE_BAS - ht
            g.calque(chemin, (W - lg) / 2, y, debut, fin - 0.05)
            places.append((debut, fin, e.get("position", "bas"), ht))
            textes.append((debut, fin, (not e.get("suite") and e.get("voix")) or texte))

    # Shortcut badges: at the bottom of the capture, above the banner in plein style.
    touches = [(m(e["t"]), e["touches"], e.get("nom", "")) for e in evenements if e["cle"] == "touche"]
    for i, (ta, tb, pile, entree, sortie) in enumerate(piles_de_badges(touches)):
        chemin = os.path.join(dossier, f"{nom}-badge-{i}.png")
        lg, ht = image_badge(c, pile, langue, chemin)
        if style == "cadre":
            bas = y0 + hc - 20
        else:
            bandeau = next((p for p in places if p[0] <= ta <= p[1] and p[2] == "bas"), None)
            bas = H - MARGE_BAS - (bandeau[3] + 16 if bandeau else 0)
        g.calque(chemin, x0 + (lc - lg) / 2, bas - ht, ta, tb, entree=0.2 if entree else 0,
                 sortie=0.3 if sortie else 0)

    # Sped-up passages.
    for i, (sa, sb, k, _gel) in enumerate(s for s in segments if s[2] != 1):
        chemin = os.path.join(dossier, f"{nom}-vitesse-{i}.png")
        image_vitesse(c, k, chemin)
        x, y = (x0 + lc - 150 - 20, y0 + 20) if style == "cadre" else (W - 150 - 40, H - MARGE_BAS - 84)
        g.calque(chemin, x, y, m(sa), m(sb), entree=0.15, sortie=0.15)
    g.filtre(f"fade=t=in:st=0:d={FONDU_S}:color={c.ffmpeg()},fade=t=out:st={duree - FONDU_S:.3f}:d={FONDU_S}"
             f":color={c.ffmpeg()},format=yuv420p", "v")
    sortie = os.path.join(dossier, f"{nom}.mp4")
    encoder(g.ins, g.fc, sortie, duree)
    return sortie, duree, textes, debuts, [(m(e["t"]) + voix.DEBUT_S, e["voix"]) for e in vraies
                                           if e.get("voix") in voix_de]


def charger_polices():
    for f in ("Rubik-Regular.ttf", "Rubik-Bold.ttf"):
        QFontDatabase.addApplicationFont(os.path.join(RESSOURCES, "fonts", f))


def voix_du_film(tl, titre):
    """Synthèse des voix off de la timeline : ({texte: (wav, durée)}, ligne de crédit), ({}, None) sans voix.
    Quitte avec un message clair si Piper ou la voix manquent."""
    textes = sorted({e["voix"] for e in tl if e.get("voix") and e["cle"] != "titre"})   # titre: voice model
    if not textes:
        return {}, None
    modele = voix.modele(titre.get("voix"))
    try:
        voix.verifier(modele)
        numero = voix.locuteur(titre.get("locuteur"))
        debit = voix.debit(titre.get("debit"))
        pause = voix.pause_phrases(titre.get("pause_phrases"))
    except voix.VoixIndisponible as erreur:
        sys.exit(str(erreur))
    synthese = voix.Synthese(modele, numero, debit=debit, pause=pause)
    print(f"Voix off : {len(textes)} textes ({os.path.basename(modele)}, locuteur {numero}, débit {debit:g})")
    return {t: synthese(t) for t in textes}, voix.credit(modele, numero, titre.get("langue", "fr"))


def audio(musique, places, total):
    """Entrées et filtres de la piste son : musique (baissée sous la voix), voix off placées [(t, wav)], ou
    silence."""
    if not places:
        if musique:
            return ["-stream_loop", "-1", "-i", musique], ["-map", "1:a", "-af", (
                f"aformat=sample_rates=48000:channel_layouts=stereo,volume=0.35,afade=t=in:d=1,"
                f"afade=t=out:st={max(0, total - 2.5):.3f}:d=2.5")]
        return ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"], ["-map", "1:a"]
    ins, fc, n = [], [], 1
    if musique:
        ins += ["-stream_loop", "-1", "-i", musique]
        fc.append(f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.35,afade=t=in:d=1,"
                  f"afade=t=out:st={max(0, total - 2.5):.3f}:d=2.5[mus]")
        n += 1
    for i, (t, wav) in enumerate(places):
        ins += ["-i", wav]
        fc.append(f"[{n + i}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={round(t * 1000)}:all=1"
                  f"[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(len(places)))
              + f"amix=inputs={len(places)}:normalize=0:duration=longest,apad[voix]")
    if musique:
        fc += ["[voix]asplit[voix1][voix2]",
               "[mus][voix1]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=600[sous]",
               "[sous][voix2]amix=inputs=2:normalize=0:duration=first[a]"]
    else:
        fc.append("[voix]anull[a]")
    return ins, ["-filter_complex", ";".join(fc), "-map", "[a]"]


# ---------------------------------------------------------------- full editing
def rafraichir(tl, chemin_scenario):
    """Timeline `tl` mise à jour d'après le scénario, sans refilmer : en-tête (titre, voix, locuteur, débit…),
    textes affichés et dits des étapes, cartes entières. Les étapes se suivent dans le même ordre que les marques
    du tournage ; un scénario dont les étapes ont été ajoutées, retirées ou changées de nature lève ValueError
    (il faut retourner)."""
    scenario = lecteur.lire_fichier(chemin_scenario)
    dossier = os.path.dirname(os.path.abspath(chemin_scenario))
    # One mark per step or card of the scenario; captions added during engraving ("graver jusqu'à la fin")
    # are also "etape" marks, but without a number: they do not count.
    marques = [e for e in tl if e["cle"] in ("carte", "sans_texte") or (e["cle"] == "etape" and "numero" in e)]
    if len(marques) != len(scenario.etapes):
        raise ValueError(f"le scénario a {len(scenario.etapes)} étapes ou cartes, le tournage {len(marques)} : "
                         "des étapes ont été ajoutées ou retirées, il faut retourner la vidéo")
    for e, etape in zip(marques, scenario.etapes):
        if (e["cle"] == "carte") != (etape.genre != "logiciel"):
            raise ValueError(f"ligne {etape.ligne} : « {etape.titre} » n'est plus de la même nature (carte ou "
                             "étape filmée) qu'au tournage : il faut retourner la vidéo")
        if e["cle"] == "carte":
            garde = {k: e[k] for k in ("t", "cle")}
            e.clear()
            e.update(garde, **lecteur.carte(etape, dossier))
        else:
            e.update(titre=etape.titre, numero=etape.numero, voix=etape.dit)
            if e["cle"] == "etape":
                e["texte"] = etape.texte
    next(e for e in tl if e["cle"] == "titre").update(lecteur.marque_titre(scenario.meta))
    return tl


def monter(film_dir, sortie, musique=None, theme=None, scenario=None):
    qapp = QGuiApplication.instance() or QGuiApplication([])          # noqa: F841 (keeps the application alive)
    charger_polices()
    dossier = os.path.join(film_dir, "montage")
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(film_dir, "timeline.json"), encoding="utf-8") as f:
        tl = json.load(f)
    if scenario:
        try:
            tl = rafraichir(tl, scenario)
        except (ValueError, lecteur.ErreurScenario) as erreur:
            sys.exit(f"--scenario : {erreur}")
    titre, plans = plans_de(tl)
    voix_de, credit = voix_du_film(tl, titre)
    places = []                                                       # voice-over [(t, wav)] in the video
    style, langue = titre.get("style", "plein"), titre.get("langue", "fr")
    c = Couleurs(style, theme or titre.get("theme"))
    film = os.path.join(film_dir, "brut.mkv")
    clips, debut, srt, reperes_cartes, reperes_etapes, contexte = [], 0.0, [], [], [], {}
    for i, plan in enumerate(plans):
        nom = f"plan-{i:02}"
        if plan[0] == "carte":
            carte = plan[1]
            dit = carte.get("voix")
            if dit in voix_de:                                        # card lengthened so the voice fits in it
                carte = dict(carte, duree=float(carte["duree"]) + voix.prolongement(float(carte["duree"]),
                                                                                    voix_de[dit][1]))
                places.append((debut + voix.DEBUT_S, voix_de[dit][0]))
            chemin, duree = plan_carte(c, carte, dossier, nom)
            libelle = " ".join(x for x in (carte.get("numero", ""), carte.get("titre", "").replace("*", "")) if x)
            if carte["genre"] in ("ouverture", "chapitre"):
                reperes_cartes.append((debut, libelle or titre["texte"]))
            if dit or libelle:
                srt.append((debut, debut + duree - 0.1, dit or libelle))
        else:
            chemin, duree, textes, debuts, dits = plan_film(c, film, plan[3], plan[1], plan[2], style, langue,
                                                            dossier, nom, contexte, voix_de)
            places += [(debut + t, voix_de[texte][0]) for t, texte in dits]
            srt += [(debut + a, debut + b, t) for a, b, t in textes]
            reperes_etapes += [(debut + t, f"{n}. {ti}" if n else ti) for t, n, ti in debuts]
        clips.append(chemin)
        debut += duree
    total = debut

    with open(os.path.splitext(sortie)[0] + ".srt", "w", encoding="utf-8") as f:
        for i, (a, b, txt) in enumerate(srt, 1):
            f.write(f"{i}\n{srt_t(a)} --> {srt_t(b)}\n{txt}\n\n")
    # Chapters: the chapter cards if there are enough, otherwise the filmed steps.
    reperes = reperes_cartes if len(reperes_cartes) >= 3 else sorted(reperes_cartes[:1] + reperes_etapes)
    mots = MOTS.get(langue, MOTS["fr"])
    with open(os.path.splitext(sortie)[0] + "-description.txt", "w", encoding="utf-8") as f:
        f.write(f"{titre['texte'].replace('*', '')}\n")
        if titre.get("sous_titre"):
            f.write(f"{titre['sous_titre']}\n")
        f.write(f"\n{mots['chapitres']}\n")
        f.writelines(f"{minute(t)} {texte}\n" for t, texte in chapitres(reperes))
        deux_points = " :" if langue == "fr" else ":"
        f.write(f"\nLaser Studio Pro — {mots['libre'].lower()}{deux_points} https://{DEPOT_URL}\n")
        if credit:
            f.write(f"{credit}\n")

    liste = os.path.join(dossier, "plans.txt")
    with open(liste, "w", encoding="utf-8") as f:
        f.writelines(f"file '{chemin}'\n" for chemin in clips)
    ins_audio, filtre = audio(musique, places, total)
    print(f"durée {total:.1f} s, {len(plans)} plans, {len(places)} voix")
    subprocess.run(["nice", "-n", "19", "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", liste,
                    *ins_audio, "-map", "0:v", *filtre, "-t", f"{total:.3f}", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", sortie], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("film", help="dossier du tournage (timeline.json, brut.mkv)")
    parser.add_argument("sortie", help="vidéo .mp4 à produire")
    parser.add_argument("--musique", help="fichier audio mixé sous la vidéo (facultatif)")
    parser.add_argument("--theme", help="thème des couleurs du style plein (par défaut celui du scénario)")
    parser.add_argument("--scenario", help="relire dans ce scénario l'en-tête (voix, locuteur, débit…) et les "
                                           "textes, sans refilmer (mêmes étapes qu'au tournage)")
    args = parser.parse_args()
    monter(os.path.abspath(args.film), os.path.abspath(args.sortie), args.musique, args.theme,
           args.scenario and os.path.abspath(args.scenario))
