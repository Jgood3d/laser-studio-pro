# Les macros

Une macro envoie quelques lignes de G-code d'un clic : décaler la tête de
20 mm, revenir à l'origine machine, allumer un pointeur à faible
puissance… Ses boutons apparaissent sous les actions de job (cadrage, origine,
répéter), dans le cadre **Jobs** du panneau **Graveur**, à côté du jog.
Elles se préparent aussi graveur débranché.

**Fichier › Paramètres…**, page *Macros*, ou le bouton à droite des actions de job,
ouvre l'éditeur (**Enregistrer** applique la liste, **Annuler les modifications**
revient à la liste enregistrée) :

- **Ajouter**, **Dupliquer**, **Supprimer**, **Monter**, **Descendre** :
  la liste des macros, dans l'ordre des boutons ;
- **Nom** (le texte du bouton) et **Infobulle** ;
- **Demander confirmation avant l'envoi** ;
- **Profils machine** : les machines où la macro apparaît. Aucune case
  cochée : toutes les machines ;
- **G-code** : une commande par ligne. Les commentaires après « ; » sont
  retirés.

Une macro part seulement si le graveur est connecté, et jamais pendant
l'envoi d'un job. Si elle **allume le laser** (M3 ou M4 avec une puissance
S supérieure à 0), elle est marquée d'un ⚠ et une confirmation est toujours
demandée, avec **Non** par défaut.

Les macros sont enregistrées dans le fichier `macros.yaml`, dans le dossier
des données de Laser Studio Pro. **Exporter…** et **Importer…** permettent
de les partager. Le fichier se lit et se modifie aussi à la main :

```yaml
macros:
  - name: Décaler +20 X +10 Y
    tooltip: Déplace la tête, laser éteint
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Pointeur 1 %
    confirm: true
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

Chaque macro a un `name` (obligatoire) et un `gcode` (au moins une ligne).
Les autres champs sont facultatifs :

| Champ | Rôle |
|-------|------|
| `tooltip` | le texte de l'infobulle du bouton |
| `confirm` | `true` : demander confirmation avant l'envoi |
| `machines` | les profils machine où la macro apparaît (toutes si absent) |

Le `gcode` s'écrit en bloc (`|`, une commande par ligne) ou en liste. Le
dossier des données est indiqué à la ligne « Données » du
[journal de diagnostic](journal-de-diagnostic.md).

Si le fichier est mal écrit (YAML invalide, macro sans nom ou sans G-code),
l'éditeur le signale en s'ouvrant, avec le numéro de la macro ou de la
ligne en cause. Le fichier n'est remplacé que si vous enregistrez de
nouvelles macros : corrigez-le à la main d'abord si vous voulez le garder.

> **Attention** : en G91 (déplacements relatifs), pensez à revenir en G90
> à la fin de la macro, sinon le job suivant partirait de travers.

Avec un graveur branché à un **Laser Studio Compagnon**, les macros passent
par le Compagnon et demandent un poste appairé en administrateur : voir
[Les outils](outils.md#console-réglages-grbl-et-macros).
