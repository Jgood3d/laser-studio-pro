"""Computation of Stencil Studio, shared by both interfaces: the web API and the Qt window.

The web API is `controllers/api.py`, the Qt window `ui/qt/`. Requests are dictionaries (settings, frame,
subject…) and the results are raw: preview image as an RGB array, files as text or bytes.

    service = StudioService(StudioSession())
    service.load_image(data, "photo.jpg")
    service.preview_result({"params": {...}, "frame": {...}, "seq": 1, "view": "result"})   # image: ndarray
    service.export_result({"params": {...}, "frame": {...}})                               # svg, dxf, png…
"""
import json
import os
import threading
import types

import cv2
import numpy as np

from .. import core, lightbox, subject_ai
from ..core import quality
from ..models.presets import SETTINGS_FORMAT

GRAB_SIZE = 700  # résolution interne de GrabCut (px, grand côté)


def parse_sbox(raw):
    """Validate the rectangle of the subject.

    Args:
        raw: Dictionary `{x, y, w, h}` in fractions of the image, or None.

    Returns:
        The tuple (x, y, w, h) clipped to the image, or None if invalid or under 2 % of a side.
    """
    try:
        x, y, w, h = (float(raw[k]) for k in ("x", "y", "w", "h"))
    except (TypeError, KeyError, ValueError):
        return None
    x, y = max(0.0, min(1.0, x)), max(0.0, min(1.0, y))
    w, h = min(w, 1.0 - x), min(h, 1.0 - y)
    if w < 0.02 or h < 0.02:
        return None
    return (round(x, 4), round(y, 4), round(w, 4), round(h, 4))


class SettingsFileError(ValueError):
    """Not a settings file of Stencil Studio; the message is the English text of the Stencil catalogue."""


def write_settings_file(path, state, frame, box, lang):
    """Write the settings, frame and subject box of a plate in the format of the web page (`saveSettings`).

    The file is read back by both versions.

    Args:
        path: File to write.
        state: Settings of the page.
        frame: Frame `{cx, cy, w}`.
        box: Subject box `{x, y, w, h}`, or None.
        lang: Language of the interface.

    Raises:
        OSError: The file cannot be written.
    """
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"format": SETTINGS_FORMAT, "S": state, "F": frame, "B": box, "lang": lang}, f,
                  ensure_ascii=False, indent=2)


def read_settings_file(path):
    """Read a settings file with `parse_settings`.

    Args:
        path: JSON file.

    Returns:
        The result of `parse_settings`.

    Raises:
        OSError: The file cannot be read.
        ValueError: Unreadable JSON, or `SettingsFileError` for another kind of file.
    """
    with open(path, encoding="utf-8") as f:
        return parse_settings(json.load(f))


def parse_settings(data):
    """Check the content of a settings file of the web page or of the Qt page (`applySettings`).

    Args:
        data: Decoded JSON.

    Returns:
        A dictionary: `S`, the settings (keys still to check); `F`, the frame `{cx, cy, w}` or None; `B`, the
        subject box or None, only if the key is in the file and valid.

    Raises:
        SettingsFileError: `data` is not such a file (exported saved settings, for example).
    """
    if (not isinstance(data, dict) or not isinstance(data.get("S"), dict)
            or data.get("format", SETTINGS_FORMAT) != SETTINGS_FORMAT):
        raise SettingsFileError("This file is not a settings file of Stencil Studio.")
    out = {"S": data["S"], "F": None}
    frame = data.get("F")
    if isinstance(frame, dict):
        try:
            out["F"] = {"cx": float(frame.get("cx") or 0.5), "cy": float(frame.get("cy") or 0.5),
                        "w": float(frame.get("w") or 1)}
        except (TypeError, ValueError):      # cadre illisible : celui de l'image reste
            pass
    box = data.get("B")
    if "B" in data and (box is None or parse_sbox(box)):
        out["B"] = box
    return out


def parse_manual(raw):
    """Validate the hand placed bridges.

    Args:
        raw: List of [x1, y1, x2, y2] in fractions 0..1 of the result, or None.

    Returns:
        At most 400 valid segments, clipped to 0..1.
    """
    out = []
    for seg in (raw or [])[:400]:
        try:
            v = [min(1.0, max(0.0, float(t))) for t in seg[:4]]
        except (TypeError, ValueError):
            continue
        if len(v) == 4:
            out.append([round(t, 4) for t in v])
    return out


def parse_guides(raw):
    """Validate the guides of the low poly mesh.

    Args:
        raw: Dictionary `{pts: [[x, y]], edges: [[x1, y1, x2, y2]]}` in fractions 0..1.

    Returns:
        The dictionary of the valid guides, or None if there is none.
    """
    if not isinstance(raw, dict):
        return None

    def clean(lst, n):
        out = []
        for q in (lst or [])[:300]:
            try:
                v = [round(min(1.0, max(0.0, float(t))), 4) for t in q[:n]]
            except (TypeError, ValueError):
                continue
            if len(v) == n:
                out.append(v)
        return out
    pts, edges = clean(raw.get("pts"), 2), clean(raw.get("edges"), 4)
    return {"pts": pts, "edges": edges} if (pts or edges) else None


def version_info(req):
    """Version information sent back to the interface (detects files of mixed versions).

    Args:
        req: Request of the interface.

    Returns:
        A dictionary: `version` of the computation and `ignored`, the settings it does not know.
    """
    return {"version": core.VERSION, "ignored": core.Params.unknown_keys(req.get("params"))}


class StudioService:
    """Computation of Stencil Studio on the image of the session, without interface.

    Called by the web API (`controllers/api.py`, which formats the results for the page) and by the Qt window.
    One computation at a time (lock); a preview overtaken by a newer request is not computed ("stale"); the last
    result stays cached as long as the request does not change.
    """

    def __init__(self, session):
        self.session = session
        self.cache = types.SimpleNamespace(sig=None, result=None, subj_key=None, subject=None, subj_full=False,
                                           ai_used=False)
        self.lock = threading.Lock()      # un seul calcul à la fois
        self._meta = threading.Lock()
        self._latest = 0                  # dernier numéro de requête d'aperçu reçu

    # -- image et repères (appelés sous self.lock par le serveur)

    def load_image(self, data, name):
        """Load a new photo and forget the cached result.

        Args:
            data: Content of the image file.
            name: Name of the file.
        """
        self.session.load_image(data, name)
        self.cache.sig = self.cache.subj_key = None

    def set_hints(self, png_bytes):
        """Replace the painted marks (subject / background).

        Args:
            png_bytes: PNG of the marks painted over the displayed image.
        """
        self.session.set_hints(png_bytes)

    # -- calcul

    def subject_mask(self, box, margin, shape_hw, moving, sbox=None, rot=0.0, ai=False):
        """Mask (0/1) of the subject for the frame `box`.

        With painted marks or a subject rectangle it is computed once on the whole photo (the frame can move without
        computing again); otherwise it is computed on the frame (search rectangle = frame minus the margin).

        Args:
            box: Frame (left, top, right, bottom) in px of the photo.
            margin: Margin of the search rectangle, as a fraction of the frame, clamped to 0..0.4.
            shape_hw: (height, width) of the framed image.
            moving: True while the frame is being dragged: no slow computation.
            sbox: Rectangle of the subject in fractions of the photo (see `parse_sbox`), or None.
            rot: Rotation of the frame in degrees.
            ai: True to try the neural network when nothing was drawn.

        Returns:
            The uint8 mask of size `shape_hw`, or None if it would be slow and `moving` is True.
        """
        s, cache = self.session, self.cache
        m = max(0.0, min(0.4, margin))
        has_hints = s.has_hints()
        use_full = has_hints or sbox is not None
        rect = sbox if sbox is not None else (m, m, 1 - 2 * m, 1 - 2 * m)
        if use_full:
            key = (s.img_id, round(m, 3), s.hints_ver if has_hints else 0, sbox)
        else:
            key = (s.img_id, round(m, 3), box, rot)
        key = key + (bool(ai) and not use_full,)
        if cache.subj_key != key:
            if moving and not use_full:
                return None  # pendant le glissement : pas de calcul lent
            got = None
            if ai and not use_full:          # IA : seulement quand l'utilisateur n'a rien dessiné
                got = core.ai_mask(s.crop(box, 500, rot))
            cache.ai_used = got is not None
            if got is not None:
                cache.subject = got
            elif use_full:
                cache.subject = core.remove_background(s.disp_rgb, rect, s.hints, size=GRAB_SIZE)
            else:
                small = s.crop(box, 500, rot)
                cache.subject = core.remove_background(small, rect, None, size=500)
            cache.subj_key, cache.subj_full = key, use_full
        mask = cache.subject
        if cache.subj_full and rot and float(rot) % 360 != 0:      # cadre tourné : on échantillonne le masque de la photo
            W, H = s.img.size
            dw, dh = s.disp_size
            mx, my = core.rot_maps(box, shape_hw, float(rot))
            up = cv2.remap(mask.astype(np.uint8) * 255, mx * dw / W, my * dh / H, cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            return (up > 127).astype(np.uint8)
        if cache.subj_full:
            W, H = s.img.size
            dw, dh = s.disp_size
            l, t, r, b = box
            h, w = shape_hw
            if l < 0 or t < 0 or r > W or b > H:   # cadre qui déborde de la photo : hors photo = pas de sujet
                M = np.array([[(r - l) / w * dw / W, 0, l * dw / W], [0, (b - t) / h * dh / H, t * dh / H]], np.float64)
                up = cv2.warpAffine(mask.astype(np.uint8) * 255, M, (w, h),
                                    flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
                return (up > 127).astype(np.uint8)
            dl, dt = int(l * dw / W), int(t * dh / H)
            dr, db = max(dl + 1, int(round(r * dw / W))), max(dt + 1, int(round(b * dh / H)))
            mask = mask[dt:db, dl:dr]
        h, w = shape_hw
        up = cv2.resize(mask.astype(np.uint8) * 255, (w, h), interpolation=cv2.INTER_LINEAR)
        return (up > 127).astype(np.uint8)

    def compute(self, req, work):
        """Result of a request, from the cache if unchanged.

        Args:
            req: Request: `params`, `frame`, `isolate`, `margin`, `moving`, `box`, `mbr`, `lpg`.
            work: Long side in px of the computed image.

        Returns:
            The `core.Result`.
        """
        s, cache = self.session, self.cache
        p = core.Params.from_dict(req.get("params"))
        fr = req.get("frame", {})
        isolate = bool(req.get("isolate"))
        margin = float(req.get("margin", 0.03))
        moving = bool(req.get("moving"))
        sbox = parse_sbox(req.get("box")) if isolate else None
        W, H = s.img.size
        box = core.frame_box(W, H, fr)
        rot = 0.0 if fr.get("full") else float(fr.get("rot", 0) or 0) % 360
        pd = {k: v for k, v in p.to_dict().items()
              if not k.startswith("box_")}   # le caisson ne change pas le résultat
        mbr = parse_manual(req.get("mbr"))
        lpg = parse_guides(req.get("lpg")) if p.output == "lowpoly" else None
        sig = json.dumps([s.img_id, box, rot, work, pd, isolate, round(margin, 3),
                          s.hints_ver if isolate else 0, moving and isolate, sbox, mbr, lpg], sort_keys=True)
        if cache.sig == sig:
            return cache.result
        rgb = s.crop(box, work, rot)
        subject = self.subject_mask(box, margin, rgb.shape[:2], moving, sbox, rot, bool(p.ai_subject)) if isolate else None
        failed = False
        if subject is not None and subject.mean() < 0.01:
            subject, failed = None, True  # détection ratée (sujet quasi vide) : on n'applique pas le masque
        res = core.process(rgb, p, subject, core.valid_mask(box, W, H, rgb.shape[:2], rot), manual=mbr, guides=lpg)
        if isolate:
            res.stats["subject_pct"] = None if subject is None else round(100.0 * float(subject.mean()), 1)
            res.stats["subject_failed"] = failed
            res.stats["ai_used"] = bool(cache.ai_used)
            if p.ai_subject and not cache.ai_used and sbox is None and not s.has_hints():
                res.stats["ai_missing"] = (subject_ai.last_error()
                                           or ("onnxruntime" if not subject_ai.has_runtime() else "")) or None
                res.stats["ai_install"] = subject_ai.install_command()
        cache.sig, cache.result = sig, res
        return res

    # -- demandes de l'interface

    def preview_result(self, req):
        """Preview of a request.

        With `quality`, the manufacturing summary is in `stats["quality"]` and, on the "result" view, the removed
        details and fragile links are coloured.

        Args:
            req: Request of `compute`, plus `seq` (increasing number), `work`, `view`, `style` and `quality`.

        Returns:
            `{"seq", "image" (RGB array), "stats", "version", "ignored"}`, or `{"stale": True}` if a newer request
            arrived meanwhile.
        """
        seq = int(req.get("seq", 0))
        with self._meta:
            self._latest = max(self._latest, seq)
        with self.lock:
            if seq < self._latest:
                return {"stale": True}
            res = self.compute(req, int(req.get("work", 640)))
            view = req.get("view", "result")
            style = dict(req.get("style") or {})
            stats = dict(res.stats)
            if view in ("box", "assembled") and res.layers is None:
                p = core.Params.from_dict(req.get("params"))
                style["params"] = p
                stats["box"] = lightbox.summary(lightbox.make_box(res, p))
            image = core.render_view(res, view, style)
            if req.get("quality"):          # version Qt : détails retirés et attaches fragiles (core/quality.py)
                p = core.Params.from_dict(req.get("params"))
                stats["quality"] = quality.report(res, p)
                if view == "result":
                    image = quality.paint(image, res, p)
            return {"seq": seq, "image": image, "stats": stats, **version_info(req)}

    def face(self):
        """Look for the main face of the photo.

        Returns:
            `{"face": [x, y, w, h]}` in fractions of the image, `{"face": None}` if none, or `{"error": "no image"}`.
        """
        with self.lock:
            if self.session.disp_rgb is None:
                return {"error": "no image"}
            f = core.detect_face(self.session.disp_rgb)
            return {"face": list(f) if f else None}

    def export_result(self, req):
        """Raw files of a request.

        Args:
            req: Request of `compute`, plus `work`, `what` ("box", "flextest" or nothing) and `lang`.

        Returns:
            A dictionary: `svg` and `dxf` (text), `stats`, `name`; `png` (bytes) and `svg_image` for an engraving;
            `flex_*` for "flextest"; `box_*`, `diffuser_svg` and `diffuser_pdf` (bytes) for "box".
        """
        with self.lock:
            res = self.compute(req, int(req.get("work", 1200)))
            params = core.Params.from_dict(req.get("params"))
            fr = core.polys_bbox(res.polys_mm) if params.export_frame else None
            out = {"svg": core.svg_string(res.polys_mm, res.w_mm, res.h_mm, fr, res.marks_polys, res.layer_polys,
                                          res.layer_colors),
                   "dxf": core.dxf_string(res.polys_mm, res.h_mm, frame=fr, marks=res.marks_polys, layers=res.layer_polys),
                   "stats": res.stats,
                   "name": os.path.splitext(self.session.name)[0]}
            if res.engrave is not None:   # gravure : image tramée à la bonne résolution + SVG avec image
                out["png"] = core.engrave_png_bytes(res)
                out["svg_image"] = core.svg_engrave_string(res)
            if req.get("what") == "flextest":
                fb = lightbox.make_flex_test(params)
                out["flex_svg"], out["flex_dxf"] = lightbox.flex_test_svg(fb), lightbox.flex_test_dxf(fb)
                out["flex_info"] = [round(fb["sheet"][0], 1), round(fb["sheet"][1], 1), len(fb["layout"])]
            if req.get("what") == "box":
                box = lightbox.make_box(res, params)
                ef = params.export_frame
                out["box_svg"], out["box_dxf"] = lightbox.box_svg_string(box, ef), lightbox.box_dxf_string(box, ef)
                out["box_summary"] = lightbox.summary(box)
                out["diffuser_svg"] = lightbox.diffuser_svg_string(box)
                pdf = lightbox.diffuser_pdf_bytes(box, req.get("lang") or "fr")
                if pdf:
                    out["diffuser_pdf"] = pdf
            return out
