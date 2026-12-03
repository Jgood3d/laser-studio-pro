#!/bin/bash
# Paquet Debian (.deb) de Laser Studio Compagnon, avec les bibliothèques Python de Debian.
#
#   packaging/compagnon/build-deb.sh [--image IMAGE] [--test [--test-image IMAGE]] [--no-build]
#
# Construit dist/deb/laser-studio-compagnon_<version>_all.deb (un seul paquet pour Raspberry Pi et PC).
# Sur Debian ou Ubuntu avec dpkg-buildpackage, sur place ; ailleurs, dans un conteneur IMAGE (podman, sinon
# docker ; debian:trixie par défaut, base de Raspberry Pi OS actuel).
# --test : installe ensuite le paquet dans un conteneur propre, crée le certificat, lance le service avec le
# graveur simulé, interroge l'API en HTTPS, puis purge le paquet. --no-build : teste le paquet déjà construit.
#
# APIFlask, absent de Debian, est téléchargé depuis PyPI et vérifié par son empreinte SHA-256 (construction
# arrêtée si elle diffère), puis embarqué dans /usr/lib/laser-compagnon.
#
# Version : celle de src/laser_compagnon/__init__.py sur un tag (release de Laser Studio v*, joint à la même
# release) ; ailleurs, une version de développement <version>~git<AAAAMMJJ>.<nombre de commits>.<commit>,
# classée avant la version publiée.
set -euo pipefail

TOP=$(cd "$(dirname "$0")/../.." && pwd)
OUT="$TOP/dist/deb"
IMAGE=docker.io/library/debian:trixie
TEST_IMAGE=
TEST=0
INSIDE=0
BUILD=1
APIFLASK_VERSION=3.1.3
APIFLASK_SHA256=3bb9beec17feefc2e4f8ac296fffd08612584a7709aafa831354bbdaed3202e0
while [ $# -gt 0 ]; do
    case "$1" in
        --image) IMAGE=$2; shift 2 ;;
        --test) TEST=1; shift ;;
        --test-image) TEST_IMAGE=$2; shift 2 ;;
        --no-build) BUILD=0; shift ;;
        --inside) INSIDE=1; shift ;;          # appel interne, dans le conteneur
        *) echo "option inconnue : $1" >&2; exit 2 ;;
    esac
done
TEST_IMAGE=${TEST_IMAGE:-$IMAGE}

engine() {
    if command -v podman >/dev/null; then echo podman
    elif command -v docker >/dev/null; then echo docker
    else echo "Ni podman ni docker : installez l'un des deux, ou lancez ce script sur Debian / Ubuntu." >&2; exit 1
    fi
}

deb_version() {
    local version git_version
    version=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$TOP/src/laser_compagnon/__init__.py")
    if git -C "$TOP" rev-parse --git-dir >/dev/null 2>&1 \
            && ! git -C "$TOP" describe --tags --exact-match >/dev/null 2>&1; then
        git_version="~git$(git -C "$TOP" log -1 --format=%cd --date=format:%Y%m%d)"
        git_version="$git_version.$(git -C "$TOP" rev-list --count HEAD).$(git -C "$TOP" rev-parse --short=7 HEAD)"
        if [ -n "$(git -C "$TOP" status --porcelain --untracked-files=no)" ]; then
            git_version="$git_version.modifie"      # arbre de travail modifié : version jamais publiée
        fi
        version="$version$git_version"
    fi
    echo "$version"
}

# Roue d'APIFlask : téléchargée, vérifiée, puis le paquet apiflask/ et sa notice extraits dans $1/vendor.
vendor_apiflask() {
    python3 - "$1/vendor" "$APIFLASK_VERSION" "$APIFLASK_SHA256" <<'EOF'
import hashlib, io, os, sys, urllib.request, zipfile
dest, version, expected = sys.argv[1:]
url = f"https://files.pythonhosted.org/packages/py3/a/apiflask/apiflask-{version}-py3-none-any.whl"
data = urllib.request.urlopen(url, timeout=60).read()
digest = hashlib.sha256(data).hexdigest()
if digest != expected:
    sys.exit(f"APIFlask {version} : empreinte inattendue {digest} (attendue {expected}) ; construction arrêtée")
wheel = zipfile.ZipFile(io.BytesIO(data))
for name in wheel.namelist():
    if name.startswith("apiflask/"):
        wheel.extract(name, dest)
os.makedirs(dest, exist_ok=True)
with open(os.path.join(dest, "apiflask-NOTICE"), "wb") as f:
    f.write(wheel.read(f"apiflask-{version}.dist-info/licenses/LICENSE") + b"\n"
            + wheel.read(f"apiflask-{version}.dist-info/licenses/NOTICE"))
print(f"APIFlask {version} vérifié ({digest[:16]}…)")
EOF
}

build_here() {
    local version=$1 work src
    work=$(mktemp -d)
    src="$work/laser-studio-compagnon-$version"
    mkdir -p "$src"
    # Seulement ce que le paquet installe : laser_common, laser_compagnon et les fichiers du paquet.
    (cd "$TOP" && { git ls-files -co --exclude-standard src/laser_common src/laser_compagnon packaging/compagnon \
        2>/dev/null || find src/laser_common src/laser_compagnon packaging/compagnon -type f; } \
        | grep -v '^packaging/compagnon/debian/' | grep -v __pycache__ | tar -cf - -T -) | tar -xf - -C "$src"
    cp -r "$TOP/packaging/compagnon/debian" "$src/debian"
    vendor_apiflask "$src"
    cat > "$src/debian/changelog" <<EOF
laser-studio-compagnon ($version) unstable; urgency=medium

  * Paquet construit depuis le dépôt (packaging/compagnon/build-deb.sh).

 -- $(sed -n 's/^Maintainer: //p' "$src/debian/control")  $(date -R)
EOF
    (cd "$src" && dpkg-buildpackage -us -uc -b)
    mkdir -p "$OUT"
    cp "$work"/laser-studio-compagnon_"$version"_all.deb "$OUT"/
    rm -rf "$work"
    echo "Paquet : $OUT/laser-studio-compagnon_${version}_all.deb"
}

BUILD_DEPS="build-essential debhelper dh-python python3-all ca-certificates git"

version=${DEB_VERSION:-$(deb_version)}

if [ "$BUILD" = 0 ]; then
    :
elif [ "$INSIDE" = 1 ] || command -v dpkg-buildpackage >/dev/null; then
    build_here "$version"
else
    "$(engine)" run --rm -e DEB_VERSION="$version" -v "$TOP":/src:Z -w /src "$IMAGE" bash -c "
        set -e
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq && apt-get install -y -qq --no-install-recommends $BUILD_DEPS >/dev/null
        git config --global --add safe.directory /src
        packaging/compagnon/build-deb.sh --inside"
fi

if [ "$TEST" = 1 ]; then
    deb="dist/deb/laser-studio-compagnon_${version}_all.deb"
    # Sans systemd dans le conteneur : le service est lancé à la main, sous son utilisateur, comme le ferait
    # l'unité systemd (graveur simulé).
    "$(engine)" run --rm -v "$TOP":/src:ro,Z "$TEST_IMAGE" bash -c "
        set -e
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq && apt-get install -y -qq /src/$deb curl >/dev/null
        test -f /usr/lib/systemd/system/laser-studio-compagnon.service
        stat -c '%U %a %n' /var/lib/laser-compagnon /etc/laser-compagnon/tls /etc/laser-compagnon/tls/key.pem
        runuser -u laser-compagnon -- env LASER_STUDIO_SIMULATION=1 laser-compagnon serve >/tmp/service.log 2>&1 &
        for i in \$(seq 30); do curl -sk https://127.0.0.1:8443/api/1/health >/dev/null && break; sleep 1; done
        echo \"discover : \$(curl -sk https://127.0.0.1:8443/api/1/discover)\"
        code=\$(laser-compagnon pair --admin | sed -n 's/^Code d.appairage : //p')
        token=\$(curl -sk -X POST https://127.0.0.1:8443/api/1/pair -H 'Content-Type: application/json' \
            -d \"{\\\"code\\\":\\\"\$code\\\",\\\"client_name\\\":\\\"essai\\\"}\" | sed 's/.*\"token\":\"\\([^\"]*\\)\".*/\\1/')
        echo \"ports : \$(curl -sk https://127.0.0.1:8443/api/1/ports -H \"Authorization: Bearer \$token\")\"
        curl -sk -o /dev/null -w 'sans token : %{http_code}\n' https://127.0.0.1:8443/api/1/machines
        curl -sk -o /dev/null -w 'page web : %{http_code}\n' https://127.0.0.1:8443/
        kill %1; wait || true
        apt-get purge -y -qq laser-studio-compagnon >/dev/null
        test ! -e /var/lib/laser-compagnon && test ! -e /etc/laser-compagnon/tls && echo 'Purge : données effacées'
        echo 'Essai du paquet : OK'"
fi
