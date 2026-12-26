"""Image de travail de Stencil Studio : photo chargée, version réduite pour
l'affichage, repères peints par l'utilisateur (sujet / fond).

    session = StudioSession()
    session.load_image(open("photo.jpg", "rb").read(), "photo.jpg")
    session.set_hints(png_bytes)            # repères peints dans la page

Les numéros `img_id` et `hints_ver` changent à chaque nouvelle image ou
nouveaux repères : le contrôleur (controllers/api.py) s'en sert pour savoir
si un résultat en cache est encore valable.
"""
import io

import numpy as np
from PIL import Image

from .. import core

# Taille maxi (px) de l'image affichée et des repères peints.
DISPLAY_MAX = 1600
# Copie de travail (px, grand côté) d'une grande photo, faite une fois à l'ouverture : recadrer une photo de
# 6 000 px coûtait 0,45 s à chaque aperçu. Un cadre serré, où la copie manquerait de pixels, lit l'original.
WORK_MAX = 2400


class StudioSession:
    def __init__(self):
        self.img = None              # photo d'origine (PIL, RGB)
        self.name = "image"          # nom du fichier, pour les exports
        self.work = None             # copie réduite (PIL) d'une grande photo, sinon None
        self._disp = None            # version réduite (PIL), recodée en JPEG pour la page à la demande
        self._disp_jpeg = None
        self.disp_size = (1, 1)
        self.disp_rgb = None         # version réduite (numpy) : détourage, visage
        self.hints = None            # repères peints (codes, à la taille affichée)
        self.hints_ver = 0
        self.img_id = 0

    def has_image(self):
        return self.img is not None

    def load_image(self, data, name):
        """Nouvelle photo (octets du fichier) : version d'affichage, repères effacés."""
        img = core.to_rgb(Image.open(io.BytesIO(data)))
        img.load()
        work = None
        if max(img.size) > WORK_MAX:
            work = img.copy()
            work.thumbnail((WORK_MAX, WORK_MAX), Image.LANCZOS)
        disp = (work or img).copy()
        disp.thumbnail((DISPLAY_MAX, DISPLAY_MAX), Image.LANCZOS)
        self.img, self.name, self.work = img, name, work
        self._disp, self._disp_jpeg, self.disp_size = disp, None, disp.size
        self.disp_rgb = np.array(disp)
        self.hints = np.zeros((disp.height, disp.width), np.uint8)
        self.hints_ver += 1
        self.img_id += 1

    @property
    def disp_jpeg(self):
        """Version réduite en JPEG, pour la page web seulement (la fenêtre Qt n'en a pas besoin)."""
        if self._disp_jpeg is None and self._disp is not None:
            buf = io.BytesIO()
            self._disp.save(buf, "JPEG", quality=90)
            self._disp_jpeg = buf.getvalue()
        return self._disp_jpeg or b""

    def crop(self, box, work, rot=0.0):
        """Contenu du cadre `box` (pixels de la photo d'origine), grand côté `work` px (core.crop_resize), lu dans
        la copie de travail quand elle a assez de pixels pour ce cadre."""
        if self.work is not None:
            k = self.work.width / self.img.width
            if max(box[2] - box[0], box[3] - box[1]) * k >= work:
                return core.crop_resize(self.work, tuple(int(round(v * k)) for v in box), work, rot)
        return core.crop_resize(self.img, box, work, rot)

    def set_hints(self, png_bytes):
        """Repères peints dans la page (PNG à la taille d'affichage)."""
        im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        dw, dh = self.disp_size
        if im.size != (dw, dh):
            im = im.resize((dw, dh), Image.NEAREST)
        arr = np.array(im)
        self.hints = core.codes_from_rgb(arr[..., :3], arr[..., 3])
        self.hints_ver += 1

    def has_hints(self):
        return self.hints is not None and bool(self.hints.any())
