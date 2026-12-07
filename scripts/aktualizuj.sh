#!/bin/sh
# Osobista Maya = to, co jest w `main` na GitHubie. Instaluje polecenie `maya` z origin/main tą samą drogą co
# użytkownicy (web/install.sh z main, źródło jako archiwum git), więc przy okazji sprawdza instalator.
#
# Instalacja nie jest `--editable`: gałąź, na której akurat leży kod roboczy, nie zmienia osobistej Mayi.
# Twoje dane zostają na miejscu: ~/.config/maya/ (profil, /path), ~/.local/share/maya/index.sqlite, archiwum.
# Pracę nad poprawką sprawdzaj przez scripts/dev.sh, nie przez `maya`.
#
# Użycie: scripts/aktualizuj.sh   (po scaleniu PR-a na GitHubie)
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
git -C "$ROOT" fetch --quiet origin main
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT INT TERM
git -C "$ROOT" archive --prefix=MAYA-main/ -o "$WORK/maya.tar.gz" origin/main
git -C "$ROOT" show origin/main:web/install.sh > "$WORK/install.sh"
MAYA_SOURCE_URL="file://$WORK/maya.tar.gz" sh "$WORK/install.sh"
echo "Osobista Maya = main $(git -C "$ROOT" log -1 --format='%h %s' origin/main)"
