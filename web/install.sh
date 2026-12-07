#!/bin/sh
# Maya installer for Linux (macOS: see the note near the OS check).
#
#   curl -fsSL https://<this-site>/install.sh | sh
#
# What it does, in order (nothing is hidden, each step prints what it is doing):
#   1. checks the system (OS, CPU, free disk, curl, tar);
#   2. installs uv (Python tool manager) if it is missing;
#   3. installs Ollama (runs the language model locally) if it is missing;
#   4. starts Ollama if it is not running;
#   5. downloads Maya and builds its model (Bielik 1.5B with a fixed chat template);
#   6. installs the `maya` command and checks that it starts.
# It is safe to run again: it updates Maya and skips what is already installed.
#
# Settings (environment variables, all optional):
#   MAYA_SOURCE_URL  archive with the Maya source (default: main branch of the GitHub repository)
#   MAYA_PYTHON      Python version for Maya (default: 3.14, the one Maya is tested on)
#   MAYA_MODEL       name of the model to create in Ollama (default: maya-bielik-1.5b)

set -eu

MAYA_SOURCE_URL="${MAYA_SOURCE_URL:-https://github.com/KacperTymkow/MAYA/archive/refs/heads/main.tar.gz}"  # sources + Modelfile
MAYA_PYTHON="${MAYA_PYTHON:-3.14}"  # uv downloads it if the system has none
MAYA_MODEL="${MAYA_MODEL:-maya-bielik-1.5b}"  # must match DEFAULT_MODEL in maya/config.py
MODELFILE="modelfiles/bielik-1.5b.Modelfile"  # path inside the source archive
MIN_FREE_MB=6000  # Ollama (~2 GB) + model (~2 GB) + Python and dependencies, with some margin
OLLAMA_URL="http://127.0.0.1:11434"  # default address of a local Ollama

if [ -t 1 ]; then BOLD="$(printf '\033[1m')"; RED="$(printf '\033[31m')"; OFF="$(printf '\033[0m')"; else BOLD=""; RED=""; OFF=""; fi

say()  { printf '%s==>%s %s\n' "$BOLD" "$OFF" "$*"; }
note() { printf '    %s\n' "$*"; }
die()  { printf '%sError:%s %s\n' "$RED" "$OFF" "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

ORIGINAL_PATH="$PATH"  # what a new terminal starts with; this script extends PATH only for itself
WORK="$(mktemp -d)"  # download and unpack here; removed on exit
trap 'rm -rf "$WORK"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# --- 1. system --------------------------------------------------------------------------------------------------------
check_system() {
  say "Checking your system"
  case "$(uname -s)" in
    Linux) ;;
    Darwin) die "macOS is not supported by this installer yet. Follow https://github.com/KacperTymkow/MAYA for the macOS version." ;;
    *) die "Unsupported system: $(uname -s). Maya installs on Linux (this script), macOS and Windows." ;;
  esac
  case "$(uname -m)" in
    x86_64|amd64|aarch64|arm64) ;;
    *) die "Unsupported processor: $(uname -m). Ollama runs on x86-64 and ARM64 only." ;;
  esac
  have curl || die "curl is missing. Install it with your package manager (for example: sudo apt install curl) and run this command again."
  have tar  || die "tar is missing. Install it with your package manager and run this command again."
  free_mb="$(df -Pk "$HOME" | awk 'NR==2 { printf "%d", $4 / 1024 }')"
  if [ "${free_mb:-0}" -lt "$MIN_FREE_MB" ]; then
    die "Not enough free disk space in your home folder: ${free_mb} MB free, about ${MIN_FREE_MB} MB needed (the language model is a few GB)."
  fi
  note "$(uname -s) $(uname -m), ${free_mb} MB free: OK"
}

# --- 2. uv ------------------------------------------------------------------------------------------------------------
install_uv() {
  PATH="${XDG_BIN_HOME:-$HOME/.local/bin}:$PATH"  # uv from an earlier run, before the shell re-read its profile
  export PATH
  if have uv; then say "uv is already installed ($(uv --version))"; return; fi
  say "Installing uv (Python tool manager, from astral.sh)"
  curl -fsSL https://astral.sh/uv/install.sh | sh
  # The uv installer puts the binary in ~/.local/bin (or $XDG_BIN_HOME) and edits the shell profile; this shell has not
  # re-read it yet, so add the folder here.
  PATH="${XDG_BIN_HOME:-$HOME/.local/bin}:$HOME/.cargo/bin:$PATH"
  export PATH
  have uv || die "uv was installed but is not on PATH. Open a new terminal and run this command again."
}

# --- 3. Ollama --------------------------------------------------------------------------------------------------------
install_ollama() {
  if have ollama; then say "Ollama is already installed"; return; fi
  # Ollama's installer unpacks a .zst archive and stops without zstd; better to say so before downloading anything.
  have zstd || die "zstd is missing (Ollama needs it to unpack itself). Install it and run this command again:
    Debian/Ubuntu: sudo apt install zstd    Fedora: sudo dnf install zstd    Arch: sudo pacman -S zstd"
  say "Installing Ollama (runs the language model on your computer, from ollama.com)"
  note "Ollama's own installer may ask for your password (sudo) to install system files."
  curl -fsSL https://ollama.com/install.sh | sh
  have ollama || die "Ollama was installed but is not on PATH. Open a new terminal and run this command again."
}

ollama_up() { curl -fsS "$OLLAMA_URL/api/version" >/dev/null 2>&1; }

# --- 4. Ollama server -------------------------------------------------------------------------------------------------
start_ollama() {
  if ollama_up; then say "Ollama is running"; return; fi
  say "Starting Ollama"
  log_dir="${XDG_DATA_HOME:-$HOME/.local/share}/maya"
  mkdir -p "$log_dir"
  if have setsid; then
    setsid nohup ollama serve >"$log_dir/ollama.log" 2>&1 </dev/null &
  else
    nohup ollama serve >"$log_dir/ollama.log" 2>&1 </dev/null &
  fi
  i=0
  while ! ollama_up; do
    i=$((i + 1))
    [ "$i" -le 30 ] || die "Ollama did not start within 30 seconds. See $log_dir/ollama.log"
    sleep 1
  done
  note "Ollama started (log: $log_dir/ollama.log)"
}

# --- 5. source and model ----------------------------------------------------------------------------------------------
fetch_source() {
  say "Downloading Maya"
  curl -fL --progress-bar "$MAYA_SOURCE_URL" -o "$WORK/maya.tar.gz" \
    || die "Could not download $MAYA_SOURCE_URL. Check your internet connection and run this command again."
  mkdir "$WORK/src"
  tar -xzf "$WORK/maya.tar.gz" -C "$WORK/src" --strip-components=1
  [ -f "$WORK/src/pyproject.toml" ] || die "The downloaded archive does not look like Maya (no pyproject.toml)."
}

create_model() {
  if ollama list 2>/dev/null | awk 'NR > 1 { print $1 }' | grep -q "^${MAYA_MODEL}\(:latest\)\?$"; then
    say "Model $MAYA_MODEL already exists"; return
  fi
  say "Building the language model $MAYA_MODEL (downloads about 2 GB, once)"
  [ -f "$WORK/src/$MODELFILE" ] || die "$MODELFILE is missing in the downloaded source."
  ollama create "$MAYA_MODEL" -f "$WORK/src/$MODELFILE"
}

# --- 6. the maya command ----------------------------------------------------------------------------------------------
install_maya() {
  say "Installing the maya command"
  # Without the constraints uv would pick the newest dependencies, which nobody tested or audited.
  uv export --quiet --frozen --no-dev --no-emit-project --no-hashes --project "$WORK/src" \
    --output-file "$WORK/constraints.txt" || die "Could not read the tested dependency versions (uv.lock)."
  # --force replaces an earlier version, so running this script again is an update.
  uv tool install --force --python "$MAYA_PYTHON" --constraints "$WORK/constraints.txt" "$WORK/src"
  # update-shell edits the shell profile only if the folder is missing from PATH, so it has to see the user's PATH,
  # not the one this script extended (otherwise a new terminal has no maya command).
  uv_bin="$(command -v uv)"
  PATH_SAVED=yes
  (PATH="$ORIGINAL_PATH"; export PATH; "$uv_bin" tool update-shell) >/dev/null 2>&1 || PATH_SAVED=no
  tool_bin="$(uv tool dir --bin 2>/dev/null || echo "$HOME/.local/bin")"
  PATH="$tool_bin:$PATH"
  export PATH
  maya --help >/dev/null 2>&1 || die "The maya command was installed but does not start. Run 'maya --help' to see the error."
}

main() {
  check_system
  install_uv
  install_ollama
  start_ollama
  fetch_source
  create_model
  install_maya
  say "Maya is installed."
  if [ "$PATH_SAVED" = yes ]; then
    note "Open a new terminal (so the PATH is refreshed) and type:  maya"
  else
    note "Your shell profile could not be updated. Add $tool_bin to PATH, or start Maya with:  $tool_bin/maya"
  fi
  note "On first start Maya asks where to create your archive and what your name is in documents; everything stays on this computer."
  note "To update later, run the same installer command again."
}

main "$@"
