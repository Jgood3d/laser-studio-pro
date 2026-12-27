#!/usr/bin/env python3
"""Captures d'écran de tous les onglets, pages de réglages et boîtes.

    python tools/screenshots.py               # sur l'écran (rendu exact)
    python tools/screenshots.py --offscreen   # sans écran (CI, SSH...)
    python tools/screenshots.py --theme new_dawn   # autre thème (défaut : new_dusk, « Sombre »)
    python tools/screenshots.py --language en      # interface en anglais (fr, en, de, es)

Lance la vraie fenêtre (1600 x 980), charge des images d'exemple de docs/
(gravure, vectorisation, séparation), génère le G-Code, puis enregistre
une image par onglet, par page du menu Paramètres et par boîte de
dialogue dans docs/screenshots/. Les fenêtres s'ouvrent quelques secondes
à l'écran : ne pas y toucher pendant la capture.

Les réglages de l'application (thème, langue, profils...) ne sont pas
ceux de l'utilisateur : la capture travaille dans un dossier de
configuration temporaire, avec les valeurs par défaut.

Sans écran (--offscreen), les emojis et les icônes du thème du système
peuvent manquer.
"""

import argparse
import os
import re
import sys
import tempfile
import time
import unicodedata

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
OUTPUT = os.path.join(REPO, "docs", "screenshots")
SAMPLE_IMAGE = os.path.join(REPO, "docs", "gravure-test-original.jpg")
SEPARATION_IMAGE = os.path.join(REPO, "docs", "result-color-layer.jpg")
WINDOW_SIZE = (1600, 980)
# Pages of the Settings menu (keys of WindowController.show_settings_window); the first four are the
# categories of the "Settings" window, the test matrix has its own window.
SETTINGS_PAGES = ("machine_params", "grbl", "macros", "appearance", "test_matrix")


def slug(text):
    """« Visualisation 2D G-Code » -> "visualisation-2d-g-code"."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--offscreen", action="store_true", help="capture sans écran"
    )
    parser.add_argument(
        "--output", default=OUTPUT, help="dossier (défaut : %(default)s)"
    )
    parser.add_argument(
        "--theme", default="new_dusk", help="thème des captures (défaut : %(default)s)"
    )
    parser.add_argument(
        "--language", default="fr", help="langue de l'interface (défaut : %(default)s)"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    config = tempfile.mkdtemp(prefix="lsp-screenshots-")
    os.environ.update(XDG_CONFIG_HOME=config, XDG_DATA_HOME=config)
    # Qt warnings of no consequence under Wayland (field focus).
    os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.wayland.textinput=false")
    if args.offscreen:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    sys.path.insert(0, os.path.dirname(ROOT))
    os.makedirs(args.output, exist_ok=True)

    from unittest import mock

    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication, QMessageBox

    app = QApplication([])
    from laser_studio.core.paths import find_resource
    from laser_studio.core.preferences import ui_preferences
    from laser_studio.ui.app.theme import apply_saved_theme, install_breeze_icon_theme

    install_breeze_icon_theme()
    ui_preferences().set("app_theme", args.theme)     # temporary configuration: theme and language of the screenshot
    ui_preferences().set("language", args.language)
    apply_saved_theme(app)
    app.setWindowIcon(QIcon(find_resource("laser_studio_pro_512.png")))
    from laser_studio.ui.app import main_window

    window = main_window.FullLaserStudio()
    apply_saved_theme(app)
    window.resize(*WINDOW_SIZE)
    window.show()

    def pump(seconds=0.3):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(0.02)

    def shot(widget, name):
        pump(0.4)
        widget.grab().save(os.path.join(args.output, name + ".png"))
        print("  ", name)

    # The message boxes (confirmations, alerts) answer "Yes"
    # by themselves: the capture must never wait for a click.
    for name in ("information", "warning", "question", "critical"):
        mock.patch.object(
            QMessageBox, name, return_value=QMessageBox.StandardButton.Yes
        ).start()

    pump(0.5)
    print("Préparation : image d'exemple, G-Code, vectorisation, séparation")
    # Separation first: it sends its tone to the canvas, which the sample image then replaces.
    window.separation.load_path(SEPARATION_IMAGE)
    pump(1.5)
    window.vector_document.load(None)
    window.vector_editor.importer.import_file(SAMPLE_IMAGE)
    pump(1.5)
    window.tab_png2svg.converter._load_image_path(SAMPLE_IMAGE)
    pump(1.5)
    # G-Code last: generated earlier, it would be flagged "to regenerate" as soon as the image changes.
    generated = []
    window.job.generated.connect(lambda *_result: generated.append(True))
    window.job.generate()
    end = time.time() + 120
    while not generated and time.time() < end:          # the generation runs in a thread
        pump(0.2)
    pump(1.0)

    print("Onglets")
    tabs = window.main_tabs_view
    for index in range(tabs.count()):
        tabs.setTabVisible(index, True)
    for index in range(tabs.count()):
        tabs.setCurrentIndex(index)
        name = f"{index + 1:02d}-onglet-{slug(tabs.tabText(index))}"
        shot(window, name)

    print("Pages de réglages")
    from laser_studio.controllers.window import SETTINGS_CATEGORIES
    from laser_studio.i18n import tr
    controller = window.window_controller
    for number, kind in enumerate(SETTINGS_PAGES, start=10):
        controller.show_settings_window(kind)
        settings = controller.forms._settings_windows["settings" if kind in SETTINGS_CATEGORIES else kind]
        shot(settings, f"{number}-page-{slug(tr(controller.settings_pages[kind][1]))}")
        settings.close()

    print("Boîtes de dialogue")
    from laser_studio.ui.about import AboutDialog
    from laser_studio_plugins.tools.box.dialog import BoxGeneratorDialog
    from laser_studio.ui.dialogs.first_steps import FirstStepsDialog
    from laser_studio.ui.dialogs.nesting import NestingDialog

    bed = (window.machine.bed_w, window.machine.bed_h)
    dialogs = (
        AboutDialog(window),
        BoxGeneratorDialog(window, window.layer_manager.layers, *bed, None),
        NestingDialog(window, *bed, 0, 0),
        FirstStepsDialog(True, window),
    )
    for number, dialog in enumerate(dialogs, start=20):
        dialog.show()
        shot(dialog, f"{number}-boite-{slug(dialog.windowTitle())}")
        dialog.close()

    print(f"Terminé : {args.output}")
    # Direct exit: no "Save before quitting?" question.
    os._exit(0)


if __name__ == "__main__":
    main()
