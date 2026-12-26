"""Calibration image of dot gain for painted glass (Separation tab), without Qt: JobController.generate_gain_test
engraves it.
"""
import numpy as np
from PIL import Image, ImageDraw

from laser_studio.image import separation as separation_engine
from laser_studio.vector.font import VectorFont

GAIN_TEST_GAINS = (0, 5, 10, 15, 20)              # valeurs de « Engraissement du point » (en %)
GAIN_TEST_TONES = tuple(i / 10.0 for i in range(11))   # 0 % (verre intact) ... 100 % (verre dégagé)


def build_gain_test_array(lines_per_mm, mirror=False, patch_mm=8.0, gap_mm=1.5, label_mm=7.0,
                          gains=GAIN_TEST_GAINS, tones=GAIN_TEST_TONES):
    """Calibration image of dot gain for painted glass.

    Grid: one ROW per gain value (those of the slider of the Separation tab), one COLUMN per tone, from 0 % (paint
    intact) to 100 % (glass fully cleared). Each cell is dithered (Floyd-Steinberg) with the compensated coverage
    compenser_gain_point(tone, gain); the gain values are engraved to the left of each row. Return (uint8 array: 0
    = burnt, 255 = intact; width_mm; height_mm). mirror=True flips everything horizontally, for an engraving seen
    through the glass (the text then reads the right way on the other side).

    Args:
        lines_per_mm: engraving resolution.
        mirror: flip horizontally.
        patch_mm: side of a cell in mm.
        gap_mm: space between cells in mm.
        label_mm: width of the label column in mm.
        gains: gain values, one row each.
        tones: tones, one column each.

    Returns:
        (array, width_mm, height_mm).
    """
    lpm = float(lines_per_mm)

    def px(mm):
        return max(1, int(round(mm * lpm)))

    cell = px(patch_mm)
    gap = px(gap_mm)
    label_w = px(label_mm)
    n_t, n_g = len(tones), len(gains)
    width = label_w + n_t * cell + (n_t - 1) * gap
    height = n_g * cell + (n_g - 1) * gap
    arr = np.full((height, width), 255, np.uint8)

    for gi, g in enumerate(gains):
        y0 = gi * (cell + gap)
        for ti, tone in enumerate(tones):
            x0 = label_w + ti * (cell + gap)
            coverage = float(separation_engine.compenser_gain_point(np.float32(tone), g / 100.0))
            coverage = min(max(coverage, 0.0), 1.0)
            gray = np.full((cell, cell), int(round(255 * (1.0 - coverage))), np.uint8)
            bits = np.array(Image.fromarray(gray, "L").convert("1"))      # tramage Floyd-Steinberg
            arr[y0:y0 + cell, x0:x0 + cell] = np.where(bits, 255, 0).astype(np.uint8)

    # Valeurs du gain, à gauche de chaque ligne (police vectorielle 5x7, tracée avec PIL)
    canvas = Image.fromarray(arr, "L")
    draw = ImageDraw.Draw(canvas)
    text_h_px = min(cell, px(3.0))
    stroke = max(1, int(round(text_h_px / 7.0)))
    for gi, g in enumerate(gains):
        label = str(g)
        scale = text_h_px / 7.0
        y_mid = gi * (cell + gap) + cell / 2.0
        x_left = px(0.8)
        for i, char in enumerate(label):
            for x1, y1, x2, y2 in VectorFont.FONT_5X7.get(char, []):
                ox = x_left + i * (5 + 2) * scale
                draw.line([(ox + x1 * scale, y_mid + (3.5 - y1) * scale),
                           (ox + x2 * scale, y_mid + (3.5 - y2) * scale)], fill=0, width=stroke)
    arr = np.array(canvas)
    if mirror:
        arr = np.ascontiguousarray(arr[:, ::-1])
    return arr, width / lpm, height / lpm

