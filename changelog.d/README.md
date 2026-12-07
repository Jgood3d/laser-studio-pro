# Changements pas encore publiés

Chaque changement visible par l'utilisateur ajoute ici **son propre fichier**,
au lieu d'écrire dans `CHANGELOG.md` : deux branches n'écrivent jamais au même
endroit, donc pas de conflit de fusion.

## Nom du fichier

`<sujet>.<rubrique>.md`, par exemple `vecteur-taille-objet.ajoute.md` :

- le sujet est libre (souvent le nom de la branche), en minuscules et tirets ;
- la rubrique est `ajoute` (nouveauté), `modifie` (changement de
  comportement) ou `corrige` (correction).

Un changement qui relève de deux rubriques fait deux fichiers.

## Contenu

Le paragraphe qu'on écrivait dans le CHANGELOG, écrit pour l'utilisateur, et
qui commence par un titre en gras :

```markdown
**Largeur et hauteur de n'importe quelle sélection dans l'éditeur vectoriel.** Le panneau des propriétés…
Code : `controllers/vector_editor.py`. Tests : `test_vector_groups.py`.
```

Le titre en gras sert aussi de brouillon aux notes de version.

## À la publication

`python tools/release.py X.Y.Z` range ces fichiers dans `CHANGELOG.md`, sous
`## [X.Y.Z] — date`, puis les supprime (voir `BUILD.md`).
`python tools/release.py --apercu` montre la prochaine section sans rien
écrire.
