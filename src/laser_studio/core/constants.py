"""Valeurs fixes de l'application : liens et adresses utilisés par l'interface.

Les modifier ici les change partout où elles sont utilisées.
"""

# Page de soutien (bouton de soutien et fenêtre « À propos et soutien »).
KOFI_URL = "https://ko-fi.com/jb3dlaser"

# Documentation en ligne (site Zensical de documentation/, publié sur GitHub Pages) et sa page
# d'accueil de l'aide (F1, Aide › Documentation). Les pages s'écrivent relativement à DOC_URL :
# documentation/aide/outil-boite.md est servie à DOC_URL + "aide/outil-boite/".
DOC_URL = "https://jgood3d.github.io/laser-studio-pro/"
HELP_HOME = "aide/"
# Langues traduites du site : chacune servie dans son dossier (DOC_URL + "en/aide/…") ; le français à la racine.
DOC_LANGUAGES = ("en", "de", "es")

# Adresse du support (fenêtre « À propos et soutien »).
SUPPORT_EMAIL = "laserstudiopro.support@proton.me"

# Communauté WhatsApp : lien d'invitation et son QR code (même lien), dans resources/.
COMMUNITY_URL = "https://chat.whatsapp.com/K18EOe4eTd3C312VQeDhnN"
COMMUNITY_QR_IMAGE = "whatsapp_community_qr.png"

# Bannière de l'application (écran de démarrage, boîte « À propos »),
# cherchée à côté de l'exécutable puis dans le bundle PyInstaller.
BANNER_FILENAME = "laser_studio_pro_banner.png"

# Écran de démarrage : largeur de la bannière, en pixels.
SPLASH_SCREEN_WIDTH = 600

# Barre d'état : durée d'affichage d'un message d'information, en
# millisecondes.
STATUS_BAR_MESSAGE_DURATION = 8000

# Écran de démarrage : durée minimale d'affichage, en secondes.
SPLASH_SCREEN_DURATION = 2.0

# Écran de démarrage : pause entre deux vérifications de son affichage, en
# secondes. Elle évite d'occuper le processeur pendant l'attente, sans
# retard visible.
SPLASH_SCREEN_SLEEP_INTERVAL = 0.02

# Panneau de pilotage (jog) : pas proposés par le curseur « Pas », en mm,
# et pas sélectionné au démarrage.
JOG_STEPS_MM = (0.1, 1.0, 5.0, 10.0, 20.0, 50.0, 100.0)
JOG_DEFAULT_STEP_MM = 10.0

# Panneau de pilotage : vitesse minimale du curseur « Vitesse » et vitesse
# au démarrage, en mm/min. Le maximum est la vitesse max du graveur.
JOG_SPEED_MIN = 100
JOG_DEFAULT_SPEED = 3000

# Panneaux de la machine : côté des boutons carrés à icône, en pixels.
JOG_BUTTON_SIZE = 34

# Origine du repère du job (cadre « Position du job ») : codes indépendants de
# la langue, passés à la génération (params["origin_pos"]) et enregistrés dans
# les profils machine et les projets.
ORIGIN_BOTTOM_LEFT = "bottom_left"
ORIGIN_CENTER = "center"
