"""Instalator `web/install.sh` (Linux): składnia, spójność z kodem Mayi i to, z kim się łączy. Pełny przebieg w czystym
systemie sprawdza się ręcznie (kontener), bo pobiera kilka GB (Ollama i model)."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from maya.config import DEFAULT_MODEL

ROOT = Path(__file__).resolve().parents[1]  # Korzeń repozytorium.
SCRIPT = ROOT / "web" / "install.sh"  # Instalator serwowany ze strony (Vercel widzi tylko `web/`).
ALLOWED_HOSTS = {  # Jedyne serwery, z którymi instalator może rozmawiać: źródło Mayi, uv, Ollama (+ lokalna Ollama).
    "github.com", "astral.sh", "ollama.com", "127.0.0.1",
}
# Testy uruchamiające skrypt: na Windowsie instaluje install.ps1, a `bash` to tam zwykle WSL bez dystrybucji.
needs_posix_sh = pytest.mark.skipif(os.name == "nt", reason="install.sh jest dla Linuksa i macOS")


@pytest.fixture(scope="module")
def script():
    """Treść `web/install.sh`."""
    return SCRIPT.read_text(encoding="utf-8")


@needs_posix_sh
def test_script_has_valid_posix_syntax():
    """Polecenie na stronie to `curl … | sh`, więc skrypt musi się parsować w `sh` (na Debianie to dash, nie bash)."""
    for shell in ("sh", "dash", "bash"):
        if shutil.which(shell):
            result = subprocess.run([shell, "-n", str(SCRIPT)], capture_output=True, text=True)
            assert result.returncode == 0, f"{shell}: {result.stderr}"


def test_script_has_no_bashisms(script):
    """Brak konstrukcji tylko dla basha (`[[`, tablice, `local`, `source`), bo `sh` ich nie zna."""
    code = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
    assert "[[" not in code and not re.search(r"^\s*(source|local)\s", code, re.M)
    assert not re.search(r"\w+=\(", code)  # tablica


def test_model_name_and_modelfile_match_the_code(script):
    """Nazwa modelu w instalatorze to ta, której Maya szuka (`DEFAULT_MODEL`), a Modelfile istnieje w repo i buduje ten model."""
    assert f'MAYA_MODEL="${{MAYA_MODEL:-{DEFAULT_MODEL}}}"' in script
    modelfile = re.search(r'^MODELFILE="([^"]+)"', script, re.M).group(1)
    path = ROOT / modelfile
    assert path.is_file()
    assert f"ollama create {DEFAULT_MODEL} -f" in path.read_text(encoding="utf-8")  # komentarz w Modelfile z poleceniem budowy


def test_script_talks_only_to_known_hosts(script):
    """Instalator łączy się tylko z GitHubem (źródło), astral.sh (uv), ollama.com (Ollama) i lokalną Ollamą."""
    hosts = set(re.findall(r"https?://([\w.-]+)", script))
    assert hosts <= ALLOWED_HOSTS, hosts - ALLOWED_HOSTS


def test_script_runs_main_only_at_the_end(script):
    """Przy `curl | sh` ucięte pobieranie nie może wykonać połowy instalacji: całe działanie to funkcje, a `main` jest
    wywołany jako ostatnia linia."""
    assert script.rstrip().splitlines()[-1] == 'main "$@"'


def test_script_stops_on_errors(script):
    """`set -eu`: pierwszy błąd przerywa instalację zamiast ciągnąć ją dalej na zepsutym stanie."""
    assert re.search(r"^set -eu$", script, re.M)


@needs_posix_sh
def test_script_refuses_unsupported_system_with_a_message():
    """Na nieobsługiwanym systemie (tu: podmieniony `uname`) instalator kończy się błędem z wyjaśnieniem, niczego nie instalując."""
    fake = "uname() { echo FreeBSD; }\n"
    body = SCRIPT.read_text(encoding="utf-8").rsplit('main "$@"', 1)[0]
    result = subprocess.run(["sh", "-c", f"{body}\n{fake}\ncheck_system"], capture_output=True, text=True)
    assert result.returncode == 1 and "Unsupported system: FreeBSD" in result.stderr


def test_wheel_ships_skille_so_a_plain_install_works():
    """Zwykła instalacja (jak z instalatora, bez --editable) musi mieć `skille/` (mapa typów, słownik tagów): bez tego
    `maya` nie startuje (błąd z pierwszego testu w czystym kontenerze). Koło dołącza je jako `maya/skille/`."""
    import tomllib
    wheel = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["force-include"] == {"skille": "maya/skille"}
    from maya.skills import SKILLS_DIR
    assert (SKILLS_DIR / "typy-dokumentow.yaml").is_file()


@needs_posix_sh
def test_update_shell_sees_the_users_path_not_the_installers(tmp_path):
    """`uv tool update-shell` dostaje PATH użytkownika. Z rozszerzonym przez skrypt uznaje, że katalog już w nim jest,
    nie dopisuje go do profilu i w nowym terminalu nie ma `maya` (regresja z PR #7, gdy uv jest z paczki systemowej)."""
    system, tools = tmp_path / "system", tmp_path / "home" / ".local" / "bin"
    system.mkdir()
    tools.mkdir(parents=True)
    seen = tmp_path / "seen"
    (system / "uv").write_text(
        f'''#!/bin/sh
case "$*" in
  "tool update-shell") echo "$PATH" > "{seen}" ;;
  "tool dir --bin") echo "{tools}" ;;
esac
''', encoding="utf-8")
    (tools / "maya").write_text("#!/bin/sh\n", encoding="utf-8")
    for stub in (system / "uv", tools / "maya"):
        stub.chmod(0o755)
    user_path = f"{system}:/usr/bin:/bin"
    env = {"HOME": str(tmp_path / "home"), "PATH": user_path}
    body = SCRIPT.read_text(encoding="utf-8").rsplit('main "$@"', 1)[0]
    result = subprocess.run(["sh", "-c", f"{body}\ninstall_uv\ninstall_maya"], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert seen.read_text(encoding="utf-8").strip() == user_path
