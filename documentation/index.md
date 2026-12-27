---
hide:
  - toc
---

# Laser Studio Pro

<div class="lsp-accroche" markdown>

**Le studio de création libre et gratuit pour votre graveur laser GRBL.**
Préparez une photo, dessinez ou importez vos formes, créez une boîte, un puzzle ou un porte-clés
en quelques réglages, puis pilotez votre graveur jusqu'à la pièce terminée : tout se fait dans
un seul logiciel, sous Windows, macOS et Linux.

[Télécharger Laser Studio Pro](#telecharger){ .md-button .md-button--primary }
[Premiers pas](guide/index.md){ .md-button }

</div>

![L'étape Préparer : une photo tramée sur le plateau, prête à graver](images/screenshots/04-onglet-preparer.png)

## Voir en vidéo

La prise en main de Laser Studio Pro en quelques minutes. D'autres vidéos sont sur la [chaîne YouTube Laser Studio Pro](https://www.youtube.com/@LaserStudioPro).

<div class="lsp-video">
<iframe src="https://www.youtube-nocookie.com/embed/aAe80fY_a7U?start=38" title="Prise en main de Laser Studio Pro" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
</div>

## Ce que vous pouvez faire

<div class="grid cards" markdown>

-   **Graver vos photos**

    ---

    Préréglages d'image, luminosité, contraste et netteté, plusieurs tramages : la photo se règle
    et se vérifie avant de chauffer la moindre planche.
    [Graver une photo](guide/graver-une-photo.md)

-   **Découper et graver en vectoriel**

    ---

    Un éditeur vectoriel complet : formes, texte, nœuds de Bézier, opérations booléennes,
    import SVG et DXF, vectorisation d'images, imbrication automatique des pièces.
    [L'éditeur vectoriel](aide/graver-decouper-vectoriel.md)

-   **Créer sans dessiner**

    ---

    Des outils fabriquent la pièce pour vous : boîte à encoches, puzzle, boule de Noël,
    porte-clés, dessous de verre, guirlande de prénoms, et une bibliothèque de modèles.
    [Les outils](aide/outils.md)

-   **Trouver les bons réglages**

    ---

    Calques et matériaux mémorisés par machine, matrice de test pour trouver vitesse et
    puissance, catalogue des machines du marché.
    [Calques et matériaux](guide/calques-et-materiaux.md)

-   **Graver en confiance**

    ---

    Aperçu du trajet du laser aux couleurs du matériau, cadrage, pause et reprise,
    bouton d'arrêt d'urgence toujours visible.
    [Pendant la gravure](guide/pendant-la-gravure.md)

-   **Aller plus loin**

    ---

    Gravure en relief, séparation couleur / verre pour les caissons lumineux, Stencil Studio
    pour les pochoirs, et le [Compagnon](compagnon.md) pour graver à distance.
    Voir aussi [La gravure en relief](reference/gravure-en-relief.md) et
    [La séparation couleur / verre](reference/separation-couleur-verre.md).
    [Aide détaillée](aide/index.md)

</div>

## En images

<div class="grid" markdown>

![L'étape Graver : l'aperçu du trajet du laser et le lancement](images/screenshots/06-onglet-graver.png)

![La simulation du parcours du laser](images/shot-path-simulation.png)

![Le générateur de porte-clés](images/shot-keychain-generator.png)

![Le générateur de boules de Noël](images/shot-christmas-bauble.png)

</div>

Et le résultat, sur du verre peint : le calque noir gravé, le calque couleur imprimé, puis les deux
assemblés avec une lumière derrière.

<div class="grid" markdown>

![Le calque noir gravé sur le verre peint](images/result-black-layer.jpg)

![Le résultat, rétroéclairé](images/result-backlit.jpg)

</div>

## Télécharger { #telecharger }

Laser Studio Pro est gratuit, sans compte ni publicité. La dernière version se trouve sur la
[page des versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest) du projet.

| Votre système | Fichier à prendre | |
|---|---|---|
| **Windows** 10 et 11 | `LaserStudioPro_Setup-<version>-Windows.exe` | [Télécharger](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Apple Silicon (M1, M2…) | `LaserStudioPro_<version>_macos_arm64.dmg` | [Télécharger](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Intel | `LaserStudioPro_<version>_macos_x86_64.dmg` | [Télécharger](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Fedora** 43 à 45, **RHEL / Rocky / Alma** 10 | dépôt Copr, mises à jour avec le système | [Installer](installation.md#fedora){ .md-button } |
| **Debian** 13, **Ubuntu** 25.04 et plus récentes | `laser-studio-pro_<version>_all.deb` | [Télécharger](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Autres Linux** (Ubuntu 22.04 et 24.04, Debian 12, RHEL 9…) | `LaserStudioPro-<version>-x86_64.AppImage` | [Télécharger](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |

Chaque système a ses petites particularités au premier lancement (avertissement de Windows,
application non signée sous macOS, droits sur le port USB sous Linux) : la page
[Installation](installation.md) les explique pas à pas.

## Votre graveur est-il compatible ?

Laser Studio Pro pilote les graveurs et découpeuses laser à **firmware GRBL** branchés en **USB** :
c'est le cas de la plupart des graveurs à diode du marché, ceux qui fonctionnent avec LaserGRBL ou
avec LightBurn en mode GRBL. Le catalogue intégré connaît déjà, entre autres, des modèles Atomstack,
Creality, Elegoo, Longer, Ortur, Sculpfun et xTool : la machine se choisit au premier démarrage, et
ses dimensions se règlent toutes seules. Les graveurs de référence de l'équipe sont l'Elegoo Phecda
10 W et 20 W.

Les machines qui ne parlent pas GRBL (contrôleurs Ruida des lasers CO2, lasers galvo, xTool récents
comme les S1 ou F1) ne sont pas prises en charge. Tout est expliqué dans
[Graveurs compatibles](materiel/graveurs-compatibles.md), avec les graveurs déjà essayés.

## Premiers pas

1. **[Installez](installation.md)** Laser Studio Pro et lisez les [règles de sécurité](guide/securite.md).
2. Au premier démarrage, la fenêtre **Premiers pas** vous guide : choisir votre machine, vous
   connecter, faire un homing, essayer un cadrage ([Premier démarrage](guide/premier-demarrage.md)).
3. Trouvez les bons réglages pour votre matière avec une [matrice de test](guide/trouver-les-reglages.md).
4. Réalisez votre première pièce : [une photo](guide/graver-une-photo.md),
   [une médaille](guide/creer-une-medaille.md) ou [un porte-clés avec un prénom](guide/porte-cles-prenom.md).

Un souci ? Les [questions fréquentes](faq.md) et la page [Ça ne marche pas, que faire](guide/depannage.md)
répondent aux questions les plus courantes. Dans le logiciel, la touche **F1** ouvre cette documentation.

## Pourquoi Laser Studio Pro est-il gratuit, et le restera-t-il ? { #gratuit }

--8<-- "README_FR.md:gratuit"

## Licence

Laser Studio Pro est un logiciel libre, sous [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html)
version 3 ou (au choix) toute version ultérieure (GPL-3.0-or-later). Le texte complet est dans le fichier
[LICENSE](https://github.com/Jgood3d/laser-studio-pro/blob/main/LICENSE) du dépôt.
