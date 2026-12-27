# Le journal de diagnostic

Quand quelque chose ne marche pas (le graveur ne se connecte pas, une
gravure s'arrête, le logiciel se lance mal), le **journal de diagnostic**
montre ce qui s'est passé. Joint à une demande d'aide, il fait gagner
beaucoup de temps.

## L'ouvrir et l'envoyer

1. Ouvrez **Aide › Journal de diagnostic…**, si possible juste après le
   problème, sans fermer Laser Studio Pro entre deux.
2. Cliquez sur **Copier** : « Journal copié : collez-le dans votre
   message. » s'affiche en bas.
3. Collez le texte dans votre message au support (voir
   [Obtenir de l'aide](../obtenir-de-l-aide.md)).

**Actualiser** relit le journal (après un nouvel essai de connexion, par
exemple), **Fermer** referme la fenêtre. Le journal s'ouvre sur ses
dernières lignes.

## Ce qu'il contient

En tête, votre installation :

- la version de Laser Studio Pro ;
- le système, la version de Python, de Qt et de PyQt ;
- le type d'installation (exécutable autonome, ou sources et paquet Python) ;
- le dossier du programme (ligne « Programme ») et le **dossier des
  données** (ligne « Données ») : c'est là que sont gardés la sauvegarde
  automatique, la file d'attente, l'historique des gravures et les
  [macros](macros.md) ;
- la langue du système et les options de lancement actives.

Puis les derniers messages de la séance (les 3 000 dernières lignes au
plus) : le lancement du logiciel, les essais de connexion au graveur et
ses réponses, la file d'attente, l'envoi du G-Code, les coupures du port
série.

Il ne contient ni vos dessins ni vos fichiers. Les données personnelles que
certains graveurs envoient à la connexion (mot de passe et nom du Wi-Fi,
adresses IP et MAC) et votre nom d'utilisateur dans les chemins de
fichiers y sont remplacés par des étoiles.

Le journal reste en mémoire : il repart de zéro à chaque lancement de
Laser Studio Pro. Copiez-le donc **avant** de quitter le logiciel.

## Après une erreur ou un plantage

Si une erreur inattendue survient, Laser Studio Pro continue de
fonctionner et affiche une fenêtre **Erreur inattendue**, sans bloquer
votre travail : enregistrez votre projet par précaution, puis cliquez sur
**Copier le rapport** et collez-le dans votre message au support. Le
bouton **Journal de diagnostic…** ouvre le journal complet. Si plusieurs
erreurs se suivent, une seule fenêtre s'affiche.

Si Laser Studio Pro s'est fermé brutalement, une fenêtre le signale au
lancement suivant, avec le même bouton **Copier le rapport**.

Même sans le journal détaillé, deux fichiers restent dans le **dossier
des données** (ligne « Données » du journal), d'un lancement à l'autre :

- `errors.log` : les avertissements et les erreurs, sans données
  personnelles ; il ne dépasse pas 1 Mo et les trois précédents sont gardés
  (`errors.log.1` à `errors.log.3`) ;
- `crash_trace.previous.log` : ce qui a été enregistré lors du dernier
  plantage, votre nom d'utilisateur masqué (`crash_trace.log` pour la
  séance en cours).

Si le support vous les demande, joignez-les à votre message.

## Le journal détaillé

Pour un problème difficile, le support peut vous demander le journal
détaillé. Lancez Laser Studio Pro avec la variable d'environnement
`LASER_STUDIO_DEBUG=1`, par exemple depuis un terminal sous Linux :

```bash
LASER_STUDIO_DEBUG=1 laser-studio-pro
```

Les messages s'affichent alors aussi dans le terminal, et un fichier
`gravure_debug.log`, dans le dossier des données, garde en plus chaque
ligne envoyée au graveur et chacune de ses réponses. Ce fichier est
réécrit à chaque lancement. La ligne « Options » du journal de diagnostic
indique `LASER_STUDIO_DEBUG` quand ce mode est actif.

Ce fichier peut être long : envoyez-le en pièce jointe plutôt que de le
coller dans le message, et relisez-le avant de le partager.
