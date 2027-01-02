"""Fixed values of the application: links and addresses used by the interface.

Changing them here changes them everywhere they are used.
"""

# Support page (support button and "À propos et soutien" (about and support) window).
KOFI_URL = "https://ko-fi.com/jb3dlaser"

# Online documentation (Zensical site of documentation/, published on GitHub Pages) and its help
# home page (F1, Aide › Documentation (Help)). Pages are written relative to DOC_URL:
# documentation/aide/outil-boite.md is served at DOC_URL + "aide/outil-boite/".
DOC_URL = "https://jgood3d.github.io/laser-studio-pro/"
HELP_HOME = "aide/"
INSTALL_PAGE = "installation/"
# Translated languages of the site: each served in its folder (DOC_URL + "en/aide/…"); French at the root.
DOC_LANGUAGES = ("en", "de", "es")

# YouTube channel of the project: presentation videos (Aide › Vidéos).
YOUTUBE_URL = "https://www.youtube.com/@LaserStudioPro"

# Online test generator by Kpc29Laser (Test matrix window): its LaserGRBL output is a G-Code file to import.
TEST_GENERATOR_URL = "https://kpc29laser.fr/MGL/MGL.html"
# Its next version, still a beta: can make its file for Laser Studio Pro.
TEST_GENERATOR_BETA_URL = "https://kpc29laser.fr/beta/mgl/index.html"

# Support address ("À propos et soutien" (about and support) window).
SUPPORT_EMAIL = "laserstudiopro.support@proton.me"

# WhatsApp community: invitation link and its QR code (same link), in resources/.
COMMUNITY_URL = "https://chat.whatsapp.com/K18EOe4eTd3C312VQeDhnN"
COMMUNITY_QR_IMAGE = "whatsapp_community_qr.png"

# Application banner (splash screen, "À propos" (about) box),
# looked up next to the executable then in the PyInstaller bundle.
BANNER_FILENAME = "laser_studio_pro_banner.png"

# Splash screen: banner width, in pixels.
SPLASH_SCREEN_WIDTH = 600

# Status bar: display duration of an information message, in
# milliseconds.
STATUS_BAR_MESSAGE_DURATION = 8000

# Splash screen: minimum display duration, in seconds.
SPLASH_SCREEN_DURATION = 2.0

# Splash screen: pause between two checks of its display, in
# seconds. It avoids keeping the processor busy during the wait, without
# visible delay.
SPLASH_SCREEN_SLEEP_INTERVAL = 0.02

# Control panel (jog): steps offered by the "Pas" (step) slider, in mm,
# and step selected at startup.
JOG_STEPS_MM = (0.1, 1.0, 5.0, 10.0, 20.0, 50.0, 100.0)
JOG_DEFAULT_STEP_MM = 10.0

# Control panel: minimum speed of the "Vitesse" (speed) slider and speed
# at startup, in mm/min. The maximum is the engraver's max speed.
JOG_SPEED_MIN = 100
JOG_DEFAULT_SPEED = 3000

# Machine panels: side of the square icon buttons, in pixels.
JOG_BUTTON_SIZE = 34

# Origin of the job frame (the "Position du job" (job position) box): language-independent
# codes, passed to generation (params["origin_pos"]) and saved in
# machine profiles and projects.
ORIGIN_BOTTOM_LEFT = "bottom_left"
ORIGIN_CENTER = "center"
