#!/usr/bin/env bash
# Construit l'image Fedora des tests et lance la suite dedans, sur le dossier courant du dépôt.
#
#   tools/test_in_container.sh            construit (cache réutilisé) puis lance la suite complète
#   tools/test_in_container.sh --shell    ouvre un shell dans le conteneur, dépôt monté sur /src
#   tools/test_in_container.sh --no-build lance sans reconstruire l'image
#
# Le dépôt est monté en lecture seule : les tests écrivent dans /tmp et le HOME du conteneur, jetés à la fin.
# Rien n'est monté depuis le HOME du poste : ~/.config/LaserStudioPro n'est jamais touché.
# podman de préférence, docker sinon. Image : laser-studio-pro-tests:fedora (variable IMAGE pour une autre).
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=${IMAGE:-laser-studio-pro-tests:fedora}
ENGINE=$(command -v podman || command -v docker || true)
if [ -z "$ENGINE" ]; then
    echo "Ni podman ni docker : installez podman (sudo dnf install podman)." >&2
    exit 1
fi

build=1
cmd=(python tools/run_tests.py --strict)
tty=()
for arg in "$@"; do
    case "$arg" in
        --shell) cmd=(bash); tty=(-it) ;;
        --no-build) build=0 ;;
        -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
        *) echo "Option inconnue : $arg" >&2; exit 2 ;;
    esac
done

if [ "$build" = 1 ]; then
    nice -n 19 "$ENGINE" build -f "$ROOT/packaging/containers/fedora-tests/Containerfile" -t "$IMAGE" "$ROOT"
fi

opts=(--rm "${tty[@]}" -v "$ROOT:/src:ro,z")
# podman sans root : l'uid du poste devient celui de l'utilisateur de l'image (1000), le dépôt reste lisible.
[[ "$ENGINE" == *podman ]] && opts+=(--userns=keep-id)

if [ "${cmd[0]}" = bash ]; then
    exec "$ENGINE" run "${opts[@]}" "$IMAGE" "${cmd[@]}"
fi
log=$(mktemp --tmpdir laser-studio-tests.XXXXXX.log)
status=0
nice -n 19 "$ENGINE" run "${opts[@]}" "$IMAGE" "${cmd[@]}" 2>&1 | tee "$log" || status=$?
echo "Sortie complète des tests : $log"
exit "$status"
