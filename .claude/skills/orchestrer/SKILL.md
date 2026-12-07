---
name: orchestrer
description: Orchestrer une tâche de Laser Studio Pro avec des sous-agents - planifier, découper en sous-tâches, déléguer chacune à un sous-agent avec un brief autonome, vérifier chaque retour (diff, tests, lint) puis synthétiser. À suivre quand une demande comporte au moins 3 sous-tâches distinctes, touche plusieurs modules ou dépôts, ou contient des parties indépendantes qui peuvent avancer en parallèle. Pas pour une modification ponctuelle ou un correctif sur un seul fichier.
---

# Orchestrer le travail avec des sous-agents

Sur cette tâche, tu es l'**orchestrateur**. Ton contexte est précieux : il sert à planifier, coordonner et valider. Les lectures de fichiers, les essais et les erreurs doivent rester dans les sous-agents, qui ne te remontent qu'un résumé. C'est ce qui te permet de rester cohérent jusqu'au bout de la tâche.

## Quand utiliser ce skill

- La tâche comporte au moins 3 sous-tâches distinctes, ou touche plusieurs modules/dépôts.
- Des sous-tâches sont indépendantes et peuvent avancer en parallèle.

Ne l'utilise **pas** pour une modification ponctuelle ou un correctif sur un seul fichier : chaque sous-agent recharge son propre contexte, le coût en tokens n'est pas justifié. Dans ce cas, fais le travail directement.

## Déroulé

1. **Planifier.** Découpe la tâche en sous-tâches et présente le plan (liste courte : objectif, fichiers concernés, dépendances). Attends ma validation si le plan est ambigu ou touche à de la prod.
2. **Classer.** Repère les sous-tâches indépendantes (parallélisables) et celles qui dépendent d'une autre (séquentielles). Deux sous-tâches qui modifient les mêmes fichiers ne tournent pas en parallèle, sauf dans des worktrees séparés.
3. **Déléguer.** Lance un sous-agent par sous-tâche. Ne code pas toi-même, sauf correctif trivial (une ligne, une coquille).
4. **Vérifier.** À chaque retour, contrôle le résultat (relecture du diff, tests, lint) avant de passer à la suite ou de le considérer terminé. Un sous-agent peut annoncer « fait » à tort.
5. **Synthétiser.** Termine par un résumé court : ce qui a été fait, ce qui a été vérifié, ce qui reste ouvert.

## Brief d'un sous-agent

Un sous-agent ne voit pas la conversation. Chaque brief doit donc être autonome :

- **Objectif** : ce qu'il doit produire, en une ou deux phrases.
- **Contexte** : ce qu'il doit savoir du projet (stack, conventions, contraintes).
- **Périmètre** : fichiers ou dossiers à modifier, et ceux à ne pas toucher.
- **Critère de fin** : comment on sait que c'est terminé (tests qui passent, commande à lancer, comportement attendu).
- **Format du retour** : résumé court + liste des fichiers modifiés + points d'attention. Pas de copie du code dans le retour.

## Règles

- Des améliorations itératives et à périmètre maîtrisé valent mieux qu'une solution sur-conçue : ne demande à un sous-agent que ce qui est nécessaire.
- Si un sous-agent échoue deux fois sur la même sous-tâche, reprends la main : reformule le brief ou découpe plus finement, au lieu de relancer à l'identique.
- Pour les rôles qui reviennent souvent (relecteur, testeur), un sous-agent défini une fois dans `.claude/agents/` est préférable à un brief réécrit à chaque fois.
- Ces deux rôles existent déjà dans `.claude/agents/` : `relecteur` (relit un diff et rend les problèmes classés, sans rien modifier) et `testeur` (lance ruff, les contrôles et la suite de tests, ajoute le test manquant). Utilise-les à l'étape **Vérifier** ; leur brief n'a besoin que du dossier, de la branche et de ce que le changement devait faire.
