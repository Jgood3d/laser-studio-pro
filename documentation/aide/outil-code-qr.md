# Code QR

[‹ Retour aux outils](outils.md)

**Outils › Code QR…** Un lien, un texte ou les accès d'un réseau Wi-Fi
deviennent un code QR à graver : un seul objet vectoriel, dont les modules
voisins sont fusionnés en contours propres, prêt pour le remplissage de
gravure.

## Pas à pas

1. Dans **Contenu**, choisissez **Lien ou texte** et saisissez-le, ou
   **Réseau Wi-Fi** et indiquez le nom du réseau, son mot de passe et sa
   sécurité. Un lien court donne un code plus petit, aux modules plus gros.
2. Dans **Code**, réglez la taille (zone de silence comprise), la
   correction d'erreur et la zone de silence.
3. Vérifiez l'aperçu et la ligne sous l'aperçu (nombre et taille des
   modules), puis cliquez sur **Importer**. Le code est posé comme les
   autres outils ; **Annuler** (Ctrl+Z) le retire.

## Réglages

- **Taille du code (mm)** : côté du code, zone de silence comprise.
- **Correction d'erreur** : L (7 %), M (15 %), Q (25 %) ou H (30 %). Une
  correction plus forte se lit même si des modules sont abîmés, mais
  demande plus de modules, donc des modules plus petits à taille égale.
- **Zone de silence (modules)** : marge autour du code. La norme en
  demande 4. En dessous, un avertissement le rappelle : le code ne se lit
  que si la matière tout autour garde la teinte de son fond.
- **Inverser** : à cocher quand la gravure éclaircit la matière (ardoise,
  métal anodisé, bois foncé). Graver les modules donnerait alors un code en
  négatif ; avec **Inverser**, le fond et la zone de silence sont gravés,
  les modules restent sombres et le code se lit à l'endroit.
- **Calque de gravure** : le calque qui reçoit le code (un calque de
  gravure par défaut).

## Lisibilité

Un avertissement apparaît sous les réglages quand un module mesure moins de
0,8 mm : le faisceau déborde sur les modules clairs et le code risque de ne
pas se lire. Agrandissez le code, baissez la correction ou raccourcissez le
contenu. Le code généré est aussi relu, comme le ferait un téléphone, tel
qu'il apparaîtra une fois gravé (gravure qui fonce la matière, ou qui
l'éclaircit avec **Inverser**).

Faites toujours un essai : gravez le code sur une chute et lisez-le avec
votre téléphone avant de lancer la pièce.

Le mot de passe Wi-Fi est enregistré en clair dans le code : toute personne
qui le lit le voit. Il n'est pas gardé dans les réglages de l'outil.
