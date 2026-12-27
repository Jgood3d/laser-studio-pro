"""Filtre des fichiers inutiles de l'exécutable (packaging/pyinstaller/bundle_filter.py)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "packaging", "pyinstaller"))
from bundle_filter import app_modules, check_modules, is_unused, prune  # noqa: E402


class BundleFilterTests(unittest.TestCase):
    def test_unused_qt_modules_are_removed_on_every_platform(self):
        for path in ("PyQt6/Qt6/lib/libQt6Quick3DPhysics.so.6",          # Linux
                     "PyQt6\\Qt6\\bin\\Qt6QuickControls2Material.dll",    # Windows
                     "PyQt6/Qt6/lib/QtShaderTools.framework/Versions/A/QtShaderTools",  # macOS
                     "libQt6WebEngineQuick.so.6",                         # link at the root of the bundle
                     "PyQt6/Qt6/qml/QtQuick/Controls/qmldir",
                     # QtWebEngine and what only it needed (Stencil Studio is now made of Qt widgets)
                     "PyQt6/Qt6/lib/libQt6WebEngineCore.so.6", "PyQt6\\Qt6\\bin\\Qt6WebEngineWidgets.dll",
                     "PyQt6/Qt6/libexec/QtWebEngineProcess", "PyQt6/Qt6/bin/Qt6WebChannel.dll",
                     "PyQt6/Qt6/lib/libQt6Positioning.so.6", "PyQt6/Qt6/lib/libQt6Quick.so.6",
                     "PyQt6/Qt6/lib/libQt6QuickWidgets.so.6", "PyQt6/Qt6/lib/libQt6Qml.so.6",
                     "PyQt6/QtQuick.abi3.so", "PyQt6/QtWebEngineWidgets.abi3.so"):
            self.assertTrue(is_unused(path), path)

    def test_what_the_application_needs_is_kept(self):
        for path in ("PyQt6/Qt6/lib/libQt6Core.so.6", "PyQt6/Qt6/lib/libQt6Widgets.so.6",
                     "PyQt6/Qt6/bin/Qt6Svg.dll", "PyQt6/Qt6/lib/libQt6Test.so.6", "PyQt6/QtWidgets.abi3.so",
                     "PyQt6/Qt6/lib/libQt6OpenGLWidgets.so.6",
                     "resources/icons/breeze/22x22/actions/edit-undo.svg", "stencil_studio/locales/fr.json"):
            self.assertFalse(is_unused(path), path)

    def test_only_our_four_languages_are_kept(self):
        kept = [p for p in ("PyQt6/Qt6/translations/qtbase_fr.qm", "PyQt6/Qt6/translations/qt_help_de.qm",
                            "PyQt6/Qt6/translations/qtbase_es.qm", "PyQt6/Qt6/translations/qt_en.qm")
                if not is_unused(p)]
        self.assertEqual(len(kept), 4)
        for path in ("PyQt6/Qt6/translations/qtbase_ja.qm", "PyQt6/Qt6/translations/qtbase_zh_CN.qm"):
            self.assertTrue(is_unused(path), path)

    def test_prune_keeps_the_toc_format(self):
        toc = [("PyQt6/Qt6/lib/libQt6Core.so.6", "/src/a", "BINARY"),
               ("PyQt6/Qt6/lib/libQt6Quick3D.so.6", "/src/b", "BINARY")]
        self.assertEqual(prune(toc), toc[:1])

    def test_build_scripts_use_the_shared_spec(self):
        def read(*parts):
            with open(os.path.join(REPO, *parts), encoding="utf-8") as f:
                return f.read()
        self.assertIn("packaging/pyinstaller/LaserStudioPro.spec", read("packaging", "linux", "build-linux.sh"))
        self.assertIn("packaging\\pyinstaller\\LaserStudioPro.spec", read("packaging", "windows", "build.bat"))
        self.assertIn("from bundle_filter import check_modules, prune",
                      read("packaging", "macos", "LaserStudioPro.spec"))
        for name in ("requirements-linux.txt", "requirements-windows.txt"):
            self.assertIn("opencv-contrib-python-headless", read(name), name)

    def test_plugins_are_found_by_the_shared_spec(self):
        """collect_submodules ne trouve les plugins que si src/ est dans sys.path AVANT l'appel : sinon il ne
        renvoie rien, sans erreur, et l'exécutable plante au démarrage (No module named 'laser_studio_plugins')."""
        with open(os.path.join(REPO, "packaging", "pyinstaller", "LaserStudioPro.spec"), encoding="utf-8") as f:
            spec = f.read()
        src = spec.find('sys.path.insert(0, os.path.join(REPO_ROOT, "src"))')
        self.assertNotEqual(src, -1)
        self.assertLess(src, spec.index('hiddenimports += collect_submodules("laser_studio_plugins")'))

    def test_every_application_module_is_declared_in_both_specs(self):
        """Les modules prêtés aux plugins (plugin_api.LENT_MODULES) sont importés par leur nom : sans
        collect_submodules, porte-clés et dessous de verre ne s'ouvraient pas dans l'exécutable 3.0.8."""
        for folder in ("pyinstaller", "macos"):
            with open(os.path.join(REPO, "packaging", folder, "LaserStudioPro.spec"), encoding="utf-8") as f:
                spec = f.read().replace("'", '"')
            with self.subTest(spec=folder):
                self.assertIn('hiddenimports += collect_submodules("laser_studio")', spec)
                self.assertIn('check_modules(a.pure, os.path.join(REPO_ROOT, "src"))', spec)

    def test_a_missing_application_module_stops_the_build(self):
        src = os.path.join(REPO, "src")
        names = app_modules(src)
        self.assertIn("laser_studio.vector.plate_texture", names)
        self.assertIn("laser_studio_plugins.tools.keychain", names)
        self.assertNotIn("laser_studio.__main__", names)
        pure = [(name, "", "PYMODULE") for name in names]
        check_modules(pure, src)
        with self.assertRaisesRegex(SystemExit, "laser_studio.vector.plate_texture"):
            check_modules([entry for entry in pure if entry[0] != "laser_studio.vector.plate_texture"], src)


if __name__ == "__main__":
    unittest.main()
