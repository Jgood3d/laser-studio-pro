"""QR code engraved or cut: content, matrix, masks, reading check.

Part of the Stencil Studio computation (see `core/__init__.py`).
"""

import cv2
import numpy as np


def qr_payload(p):
    """Text encoded in the QR code: link or free text, or Wi-Fi in the standard format.

    Args:
        p: Settings (`Params`), uses the `qr_*` fields.

    Returns:
        The text to encode, possibly empty.
    """
    if p.qr_kind == "wifi":
        esc = lambda s: "".join("\\" + ch if ch in '\\;,:"' else ch for ch in str(s or ""))
        sec = p.qr_sec if p.qr_sec in ("WPA", "WEP", "nopass") else "WPA"
        pw = "" if sec == "nopass" else f"P:{esc(p.qr_pass)};"
        return f"WIFI:T:{sec};S:{esc(p.qr_ssid)};{pw};"
    return str(p.qr_text or "")


def qr_matrix(text, ec="Q"):
    """Encode a text with the QR encoder of OpenCV.

    Args:
        text: Text to encode.
        ec: Error correction level "L", "M", "Q" or "H"; another value gives "Q".

    Returns:
        A square boolean array (True = dark module), without margin.

    Raises:
        ValueError: The text is empty or too long, the encoding fails, or OpenCV is too old.
    """
    if not text:
        raise ValueError("empty")
    if not hasattr(cv2, "QRCodeEncoder"):
        raise ValueError("OpenCV too old (QRCodeEncoder)")
    lv = {"L": "CORRECT_LEVEL_L", "M": "CORRECT_LEVEL_M", "Q": "CORRECT_LEVEL_Q", "H": "CORRECT_LEVEL_H"}[ec if ec in "LMQH" else "Q"]
    prm = cv2.QRCodeEncoder_Params()
    prm.correction_level = getattr(cv2, "QRCodeEncoder_" + lv)
    try:
        im = cv2.QRCodeEncoder.create(prm).encode(text)
    except cv2.error as e:
        raise ValueError("text too long for a QR code") from e
    if im is None or im.ndim != 2 or im.shape[0] < 25:
        raise ValueError("encoding failed")
    ys, xs = np.nonzero(im == 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return im[y0:y1, x0:x1] == 0


def qr_masks(h, w, p, ppm):
    """Masks of a QR code centred in the image.

    In "engrave" mode the plate is plain and the modules are engraved; in "cut" mode the modules are openwork
    (material = dark modules, with a light openwork margin).

    Args:
        h: Height of the image in px.
        w: Width of the image in px.
        p: Settings (`Params`), uses the `qr_*` fields; the code is shrunk if it does not fit.
        ppm: Scale in px per mm.

    Returns:
        The tuple (raw, marks, info, geo): material to cut; engraved areas or None in "cut" mode; statistics
        (`qr_modules`, `qr_module_mm`, `qr_clamped`, `qr_small`); geometry of the code for `qr_scan_check`.

    Raises:
        ValueError: The content cannot be encoded (see `qr_matrix`).
    """
    info = {}
    M = qr_matrix(qr_payload(p), p.qr_ec)
    n = M.shape[0]
    side = float(p.qr_side_mm) * ppm
    qzm = 2.0                                           # marge ajourée du mode « cut » (en modules)
    need = side * (n + 2 * qzm) / n
    lim = 0.96 * min(h, w)
    if need > lim:
        side *= lim / need
        info["qr_clamped"] = True
    S = max(n, int(round(side)))
    cell = S / n
    x0, y0 = (w - S) // 2, (h - S) // 2
    big = cv2.resize(M.astype(np.uint8), (S, S), interpolation=cv2.INTER_NEAREST)
    Dm = np.zeros((h, w), np.uint8)
    Dm[y0:y0 + S, x0:x0 + S] = big
    R = np.zeros((h, w), np.uint8)
    R[y0:y0 + S, x0:x0 + S] = 1
    q = int(round(qzm * cell))
    Q = np.zeros((h, w), np.uint8)
    Q[max(0, y0 - q):y0 + S + q, max(0, x0 - q):x0 + S + q] = 1
    inv = bool(p.qr_invert)
    if p.qr_mode == "cut":
        holes = Dm if inv else (Q & (1 - Dm))
        raw, marks = (1 - holes).astype(np.uint8), None
    else:
        marks = (R & (1 - Dm)) if inv else Dm
        raw = np.ones((h, w), np.uint8)
    mod_mm = cell / ppm
    info.update(qr_modules=int(n), qr_module_mm=round(mod_mm, 2))
    lo = 1.5 if p.qr_mode == "cut" else 0.8
    if mod_mm < lo:
        info["qr_small"] = True
    return raw, marks, info, dict(x0=x0, y0=y0, S=S, q=q, n=n, text=qr_payload(p))


def qr_scan_check(img_black, geo):
    """Read the rendered QR code back, as a phone would.

    Args:
        img_black: Rendered image as a mask (1 = black).
        geo: Geometry returned by `qr_masks`.

    Returns:
        "ok", "inverted" (readable only in negative) or "fail".
    """
    h, w = img_black.shape
    x0, y0, S, n = geo["x0"], geo["y0"], geo["S"], geo["n"]
    cell = S / n
    crop = img_black[y0:y0 + S, x0:x0 + S]           # seulement les modules : les ponts de la marge ne comptent pas
    f = max(1, int(np.ceil(10.0 / max(cell, 1e-6))))
    pic = np.where(crop > 0, 0, 255).astype(np.uint8)
    pic = cv2.copyMakeBorder(pic, int(4 * cell), int(4 * cell), int(4 * cell), int(4 * cell), cv2.BORDER_CONSTANT, value=255)
    if f > 1:
        pic = cv2.resize(pic, None, fx=f, fy=f, interpolation=cv2.INTER_NEAREST)
    det = cv2.QRCodeDetector()
    try:
        if det.detectAndDecode(pic)[0] == geo["text"]:
            return "ok"
        if det.detectAndDecode(255 - pic)[0] == geo["text"]:
            return "inverted"
    except cv2.error:
        pass
    return "fail"
