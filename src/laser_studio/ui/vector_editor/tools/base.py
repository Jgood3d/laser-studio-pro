"""Contrat commun des outils de la souris : le canevas leur parle tous de la même façon, sans connaître l'outil.

- Échap : `cancel()` annule le geste en cours (l'outil reste actif) ; rien en cours, le canevas revient à la
  sélection ;
- Entrée : `commit()` valide le geste en cours (tracé terminé, cotes appliquées) ;
- Retour arrière, Ctrl+Z pendant un geste : `undo_step()` retire le dernier point ou chiffre ;
- clic droit pendant un geste : `commit()` si l'outil sait terminer (`FINISH_ON_RIGHT_CLICK`), sinon `cancel()` ;
- `hint()` : l'indice affiché sous le canevas (que faire maintenant, quelles touches).

Un outil sans geste en cours répond False à in_progress(), et le canevas gère seul les touches."""


class CanvasTool:
    """Outil de la souris. `canvas` : VectorCanvasView."""

    FINISH_ON_RIGHT_CLICK = False

    def __init__(self, canvas):
        self.canvas = canvas

    def in_progress(self):
        """Vrai si un geste est commencé (Échap l'annule au lieu de quitter l'outil)."""
        return False

    def cancel(self):
        """Abandonne le geste en cours."""

    def commit(self):
        """Valide le geste en cours ; False s'il n'y a rien à valider."""
        return False

    def undo_step(self):
        """Retire le dernier point (ou chiffre tapé) du geste en cours ; plus rien, le geste est abandonné."""
        self.cancel()

    def key(self, event):
        """Touche tapée pendant le geste (cotes : chiffres, Tab) ; True si elle est prise."""
        return False

    def hint(self):
        """Indice de l'outil, d'après l'étape du geste ("" : aucun)."""
        return ""
