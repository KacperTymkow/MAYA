#!/bin/sh
# Maya z kodu roboczego (bieżąca gałąź) na danych deweloperskich, odcięta od osobistej Mayi i prawdziwych dokumentów.
#
# Osobista Maya (polecenie `maya`, instalowane przez scripts/aktualizuj.sh) czyta ~/.config/maya/ (tam /path wskazuje
# prawdziwe archiwum) i ~/.local/share/maya/index.sqlite. Ten skrypt podmienia wszystkie trzy źródła:
#   konfiguracja  -> .dev/config/maya/    (profil /me, /path, własne typy i tagi tylko do testów)
#   archiwum      -> dev-archiwum/         (zmyślone dokumenty)
#   indeks        -> dev-index.sqlite
# Dzięki temu `uv run maya` w trakcie pracy nad poprawką nigdy nie dotknie prawdziwych papierów.
#
# Użycie: scripts/dev.sh [argumenty maya]   np. scripts/dev.sh   albo   scripts/dev.sh --help
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/.dev/config"
export XDG_CONFIG_HOME="$ROOT/.dev/config"
export ARCHIWUM_ROOT="$ROOT/dev-archiwum"
export MAYA_INDEX_DB="$ROOT/dev-index.sqlite"
exec uv run --project "$ROOT" maya "$@"
