# Code signing policy

*[Version française plus bas](#politique-de-signature-du-code)*

**The Windows files of Laser Studio Pro are not signed for now.** Our application to the [SignPath Foundation](https://signpath.org/), which signs free software projects at no cost, was declined in December 2026: the project is not well known enough yet. We will apply again later. Until then, Windows SmartScreen shows a warning at installation: the [installation page](https://jgood3d.github.io/laser-studio-pro/installation/#windows) explains how to go past it.

This page describes the rules that will apply once the files are signed.

## What will be signed

The Windows release files of Laser Studio Pro: the program `LaserStudioPro.exe` and the installer `LaserStudioPro_Setup-<version>-Windows.exe`. They are built by the [Release workflow](https://github.com/Jgood3d/laser-studio-pro/blob/main/.github/workflows/release.yml) on GitHub Actions, from the source code of this repository only, for a version tag (`v<version>`). Nothing built on a personal computer is signed.

Each signed file carries the product name "Laser Studio Pro" and the version of the release (`APP_VERSION` in `src/laser_studio/core/version.py`, the same as the tag).

## Team roles

| Role | Members |
| --- | --- |
| Committers and reviewers | [Jgood3d](https://github.com/Jgood3d), [alemorvan](https://github.com/alemorvan) |
| Approvers | [Jgood3d](https://github.com/Jgood3d) |

Every change reaches the `Dev` branch through a pull request. Every signing request is approved by hand by an approver, for releases only.

## Privacy

Laser Studio Pro does not collect or send any personal data, and has no telemetry.

The program only connects to the internet in three cases, all optional. Stencil Studio's subject detection downloads its AI model (`u2netp.onnx`, from GitHub) when it is not already installed. The design library is updated from the GitHub releases of this project, only when the user clicks "Download" in its update window; it contains drawings, texts and photos, no program. In both cases, the fingerprint of the file is checked before using it. Finally, at most once a day, the program asks GitHub whether a new version of the software (at startup) or of the design library (when it is opened) exists, and shows a message: it sends nothing about the user, downloads and installs nothing, and this can be turned off in the settings ("Tell me when a new version is available"). The links to the donation page and to the support e-mail open only when the user clicks them.

---

# Politique de signature du code

**Les fichiers Windows de Laser Studio Pro ne sont pas signés pour l'instant.** Notre candidature auprès de la [SignPath Foundation](https://signpath.org/), qui signe gratuitement les logiciels libres, a été refusée en décembre 2026 : le projet n'est pas encore assez connu. Nous la renouvellerons plus tard. D'ici là, Windows SmartScreen affiche un avertissement à l'installation : la [page Installation](https://jgood3d.github.io/laser-studio-pro/installation/#windows) explique comment le passer.

Cette page décrit les règles qui s'appliqueront une fois les fichiers signés.

## Ce qui sera signé

Les fichiers Windows publiés de Laser Studio Pro : le programme `LaserStudioPro.exe` et l'installeur `LaserStudioPro_Setup-<version>-Windows.exe`. Ils sont compilés par le [workflow Release](https://github.com/Jgood3d/laser-studio-pro/blob/main/.github/workflows/release.yml) sur GitHub Actions, uniquement à partir du code source de ce dépôt, pour un tag de version (`v<version>`). Rien de ce qui est compilé sur un ordinateur personnel n'est signé.

Chaque fichier signé porte le nom de produit « Laser Studio Pro » et la version publiée (`APP_VERSION` dans `src/laser_studio/core/version.py`, identique au tag).

## Rôles dans l'équipe

| Rôle | Membres |
| --- | --- |
| Auteurs et relecteurs | [Jgood3d](https://github.com/Jgood3d), [alemorvan](https://github.com/alemorvan) |
| Approbateurs | [Jgood3d](https://github.com/Jgood3d) |

Toute modification arrive dans la branche `Dev` par une pull request. Chaque demande de signature est approuvée à la main par un approbateur, pour les versions publiées uniquement.

## Vie privée

Laser Studio Pro ne collecte ni n'envoie aucune donnée personnelle, et n'a aucune télémétrie.

Le programme ne se connecte à internet que dans trois cas, tous facultatifs. La détection du sujet de Stencil Studio télécharge son modèle d'IA (`u2netp.onnx`, depuis GitHub) s'il n'est pas déjà installé. La bibliothèque de modèles se met à jour depuis les releases GitHub de ce projet, seulement quand l'utilisateur clique sur « Télécharger » dans sa fenêtre de mise à jour ; elle contient des dessins, des textes et des photos, aucun programme. Dans ces deux cas, l'empreinte du fichier est vérifiée avant de l'utiliser. Enfin, une fois par jour au plus, le programme demande à GitHub s'il existe une nouvelle version du logiciel (au démarrage) ou de la bibliothèque (à son ouverture), et affiche un message : il n'envoie rien sur l'utilisateur, ne télécharge et n'installe rien, et cela se coupe dans les paramètres (« Prévenir quand une nouvelle version est disponible »). Les liens vers la page de dons et vers l'e-mail de support ne s'ouvrent que sur un clic de l'utilisateur.
