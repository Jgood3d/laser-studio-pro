# Paquet Debian de Laser Studio Compagnon

`build-deb.sh` construit `laser-studio-compagnon_<version>_all.deb` : un seul paquet pour Raspberry Pi
(arm64) et PC (amd64), avec les bibliothèques Python de Debian (Flask, cryptography, zeroconf, Gunicorn…).
OpenCV (`python3-opencv`, caméras) est seulement recommandé : sans lui, le Compagnon fonctionne sans caméra.
APIFlask, absent de Debian, est embarqué dans `/usr/lib/laser-compagnon` : la roue de PyPI est téléchargée
à la construction et vérifiée par son empreinte SHA-256 (`APIFLASK_VERSION` / `APIFLASK_SHA256` dans le
script ; à mettre à jour ensemble).

**Systèmes pris en charge** : Debian 13 (trixie) et plus récentes, donc Raspberry Pi OS actuel (64 bits).

## Installer

```bash
sudo apt install ./laser-studio-compagnon_0.1.0_all.deb
```

L'installation :

- crée l'utilisateur système `laser-compagnon` (le service ne tourne jamais en root) ;
- crée `/var/lib/laser-compagnon` (données) et `/etc/laser-compagnon/tls` (certificat), en `700` ;
- génère le certificat HTTPS et affiche son empreinte ;
- active et démarre le service `laser-studio-compagnon` (port 8443), annoncé sur le réseau local (mDNS).

Ensuite, pour appairer Laser Studio : `sudo laser-compagnon pair --admin` (code à 6 chiffres, 5 minutes).
Lancée par root, la commande s'exécute sous l'utilisateur du service.

**Page web** : `https://<adresse du Compagnon>:8443/`, dans un navigateur (téléphone compris). Machines et
gravures en direct, fichiers, pilotage, caméras, administration. Connexion par le mot de passe administrateur
(`sudo laser-compagnon set-password` pour le définir), ou par un code de `laser-compagnon pair` (opérateur, ou
administrateur avec `--admin`). Le navigateur avertit du certificat auto-signé : comparer son empreinte à celle
affichée par `laser-compagnon fingerprint` avant de l'accepter.

| Contenu | Emplacement |
| --- | --- |
| Réglages | `/etc/laser-compagnon/config.toml` (puis `sudo systemctl restart laser-studio-compagnon`) |
| Certificat et clé | `/etc/laser-compagnon/tls/` |
| Données, clients appairés, machines | `/var/lib/laser-compagnon/` |
| Journal | `journalctl -u laser-studio-compagnon`, et `/var/lib/laser-compagnon/logs/compagnon.log` (3 × 1 Mo) |
| Macros | `/var/lib/laser-compagnon/macros.yaml` (modifiées par l'API, `PUT /api/1/macros`) |

La page web montre aussi les macros (confirmation demandée si une macro allume le laser) et, pour
l'administrateur, une console G-Code et l'état du système (disque libre, température). `GET /api/1/logs`
(administrateur) télécharge les journaux du service et des dernières gravures en ZIP, à joindre à un
signalement.

**Mise en veille** : pendant une gravure, le Compagnon bloque la mise en veille du PC, et l'effet de la
fermeture du capot d'un portable (`systemd-inhibit`, visible avec `systemd-inhibit --list`). Le paquet installe
pour cela une règle polkit (`/usr/share/polkit-1/rules.d/50-laser-studio-compagnon.rules`) qui le permet à
l'utilisateur `laser-compagnon`, et à lui seul ; `polkitd` doit être installé (recommandé par le paquet). Hors
gravure, la mise en veille reste permise : un Compagnon en veille ne répond plus, désactiver alors la veille
du PC s'il doit rester joignable.

**Arrêt et redémarrage à distance** : un administrateur de l'API éteint ou redémarre l'ordinateur du Compagnon
(`POST /api/1/system/power`, `{"action": "poweroff"}` ou `"reboot"` ; dans Laser Studio, boutons de
*Fichier › Paramètres › Laser Studio Compagnon*). Refusé pendant une gravure. La même règle polkit permet ces
deux actions à l'utilisateur `laser-compagnon`, même avec d'autres sessions ouvertes, mais jamais malgré le
blocage d'un autre programme (une mise à jour en cours, par exemple). Après une mise à jour depuis une version
sans cette règle, polkit refuse (`power_refused`) jusqu'à ce que le paquet soit à jour.

**Mise à jour pendant une gravure** : refusée (l'arrêt du service arrêterait la gravure). Attendre la fin, ou
annuler la gravure, puis relancer `apt upgrade` ; pour passer outre : `sudo LASER_COMPAGNON_FORCE=1 apt upgrade`.

Graveur simulé, pour essayer sans machine : `sudo systemctl edit laser-studio-compagnon`, ajouter
`[Service]` puis `Environment=LASER_STUDIO_SIMULATION=1`, et redémarrer le service.

`apt remove` garde les données ; `apt purge` efface les données et le certificat (les clients devront être
appairés de nouveau après une réinstallation).

## Construire

```bash
packaging/compagnon/build-deb.sh            # → dist/deb/laser-studio-compagnon_<version>_all.deb
packaging/compagnon/build-deb.sh --test     # puis installe, lance et interroge le service, et purge
```

- Sur Debian ou Ubuntu avec `dpkg-buildpackage`, la construction se fait sur place (installer d'abord
  `build-essential debhelper dh-python python3-all ca-certificates`) ; ailleurs, dans un conteneur
  `debian:trixie` (podman, sinon docker). Accès à PyPI nécessaire (APIFlask).
- **Version** : celle de `src/laser_compagnon/__init__.py` sur un tag (release de Laser Studio) ; sinon une
  version de développement `<version>~git<AAAAMMJJ>.<nombre de commits>.<commit>`.
- La CI de release (`.github/workflows/release.yml`, job `debian`) construit ce paquet avec celui de Laser
  Studio, vérifie que le service répond, et le joint à la release.
