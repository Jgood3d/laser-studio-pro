"""Contrat des plugins de Laser Studio Pro : ce qu'un plugin déclare pour que l'application l'affiche, sans que
l'application le cite par son nom.

Un seul type pour l'instant : l'outil de l'éditeur vectoriel (boîte, puzzle, boules de Noël…), décrit par
ToolPlugin. L'application en tire sa page dans la fenêtre des générateurs, son entrée du menu Outils et son
bouton proposé dans la barre d'outils. Les outils sont dans laser_studio_plugins/tools/ (un dossier chacun),
trouvés au démarrage par plugin_loader.py.

Un plugin n'importe de l'application que ce module : il y trouve le contrat et les helpers communs.

Sans Qt : la fenêtre n'est construite (et son module importé) qu'à la première ouverture de l'outil.
"""
from collections.abc import Callable
from dataclasses import dataclass
from types import SimpleNamespace


@dataclass(frozen=True)
class ToolPlugin:
    """Un outil de l'éditeur vectoriel.

    - `key` : identifiant stable (commande « box », bouton « generator_box » de la barre enregistrée) ;
    - `title` : clé de traduction du nom dans la fenêtre des générateurs ;
    - `menu_title` : clé de traduction de l'entrée du menu Outils (et du bouton de la barre) ;
    - `icon` : nom de l'icône Breeze embarquée ;
    - `dialog(parent, *request)` : fenêtre de réglages, à partir des arguments que prépare GeneratorsController ;
    - `choice(fenêtre)` : ce que la fenêtre validée renvoie au contrôleur ;
    - `order` : place dans la fenêtre des générateurs et le menu Outils (du plus petit au plus grand) ;
    - `toolbar` : proposé dans la liste des boutons de la barre d'outils.
    """
    key: str
    title: str
    menu_title: str
    icon: str
    dialog: Callable
    choice: Callable
    order: int = 100
    toolbar: bool = True

    @property
    def toolbar_id(self):
        """Identifiant du bouton dans la barre d'outils, enregistré dans les préférences : ne pas le changer."""
        return f"generator_{self.key}"


# -- helpers communs aux outils


def font_choice(dialog):
    """Choix d'une fenêtre avec texte : réglages, police et calques (porte-clés, dessous de verre, guirlande)."""
    return SimpleNamespace(params=dialog.params(), font=dialog.font_options(), cut_layer=dialog.cut_layer_id(),
                           engrave_layer=dialog.engrave_layer_id(), settings=dialog.settings())


def sheet_choice(dialog):
    """Comme font_choice, plus la position du job et la planche (porte-clés, dessous de verre)."""
    choice = font_choice(dialog)
    choice.job_offset, choice.sheet_entries, choice.gap = (dialog.job_offset(), dialog.sheet_entries(),
                                                           dialog.sheet_gap())
    return choice
