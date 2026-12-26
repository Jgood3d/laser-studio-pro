"""Paths of the application: folder of the executable, folder of the user data, resource files (images, icon)."""
import sys
import os

# Racine du projet (sans PyInstaller) : le dossier parent de core/.
_PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_app_dir():
    """Folder where the executable (or the script) actually is, to locate neighbouring files (icon, banner...). Needed
    because in a PyInstaller --onefile .exe, __file__ points to the temporary extraction folder (sys._MEIPASS), not
    to the folder of the real .exe.

    Returns:
        The absolute path of the folder.
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return _PROJECT_DIR


def get_bundle_dir():
    """Temporary folder into which PyInstaller extracts the files embedded with --add-data (only useful in compiled
    --onefile mode; otherwise identical to get_app_dir()).

    Returns:
        The absolute path of the folder.
    """
    if getattr(sys, 'frozen', False):
        return getattr(sys, '_MEIPASS', get_app_dir())
    return get_app_dir()


def get_autosave_dir():
    """Folder for the data files of the application (automatic project save, job queue...): a user location ALWAYS
    writable, unlike get_app_dir() which may be read only once the app is installed (e.g. Program Files on Windows
    without administrator rights). Created automatically if it does not exist yet. With a separate settings folder
    (--config-dir), its data/ subfolder.

    Returns:
        The path of the folder.
    """
    # Import ici : core/paths.py reste sans Qt pour qui n'a pas besoin des données de l'utilisateur.
    from laser_studio.core.preferences import config_dir
    folder = config_dir()
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    path = os.path.join(folder, "data") if folder else os.path.join(base, "LaserStudioPro")
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        return get_app_dir()
    return path


# Dossier des ressources (images, icône), à la racine du projet et dans
# le bundle PyInstaller (--add-data "resources;resources").
RESOURCES_DIRNAME = "resources"


def resource_candidates(filename):
    """Possible locations of a resource file (icon, banner...), in the order find_resource tries them:
    1. next to the executable, in resources/ then directly beside it (old location) — handy to replace/add an image
       afterwards, without recompiling;
    2. in the PyInstaller bundle, if the file was embedded at build time with --add-data.
    Without PyInstaller, both folders are the project root.

    Args:
        filename: name of the resource file.

    Returns:
        The paths to try, without duplicates.
    """
    candidates = []
    for folder in (get_app_dir(), get_bundle_dir()):
        for path in (os.path.join(folder, RESOURCES_DIRNAME, filename),
                     os.path.join(folder, filename)):
            if path not in candidates:
                candidates.append(path)
    return candidates


def find_resource(filename):
    """First existing location of the resource file `filename` (see resource_candidates), or None if it cannot be
    found.

    Args:
        filename: name of the resource file.

    Returns:
        The path, or None.
    """
    for candidate in resource_candidates(filename):
        if os.path.exists(candidate):
            return candidate
    return None
