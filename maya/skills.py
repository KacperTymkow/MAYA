"""Biblioteka instrukcji Mayi (`skille/`): wczytywanie, wybór dla zadania i wstrzykiwanie do promptów.

Instrukcja to plik Markdown z nagłówkiem YAML (`name`, `opis`, `uzywany_w`) i sekcjami:
`## Dla modelu` (krótki tekst, który trafia do promptu, gdy zadanie pasuje; twardy limit znaków, bo
długie prompty psują mały model) oraz pozostałe sekcje z pełną procedurą krok po kroku dla człowieka.
Własne instrukcje: `~/.config/maya/skille/` (nazwa jak w repo zastępuje wersję z repo).
Wyłączenie wstrzykiwania (pomiary): zmienna `MAYA_SKILLE=0`. Format i dodawanie: `skille/README.md`.
"""

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from maya.config import user_config_path
from maya.text import clean

_PKG = Path(__file__).resolve().parent  # Katalog pakietu `maya/`.
# Instrukcje i słownik tagów: w repozytorium (`skille/` obok pakietu: klon, --editable) albo, w zwykłej instalacji,
# dołączone do pakietu jako `maya/skille/` (zob. `force-include` w pyproject.toml).
SKILLS_DIR = _PKG.parent / "skille" if (_PKG.parent / "skille").is_dir() else _PKG / "skille"
TASK_CLASSIFY = "klasyfikacja"  # Zadanie: rozpoznanie typu dokumentu przez model.
TASK_ANSWER = "odpowiedzi"  # Zadanie: odpowiedź na pytanie z danych z archiwum.
TASKS = (TASK_CLASSIFY, TASK_ANSWER)  # Zadania, do których można podpiąć instrukcję (`uzywany_w`).
MODEL_SECTION = "## Dla modelu"  # Nagłówek sekcji trafiającej do promptu.
MAX_MODEL_CHARS = 700  # Limit długości sekcji "Dla modelu" (dłuższe prompty psują Bielika 1.5B, decyzja D-05).
NOT_SKILLS = ("README.md",)  # Pliki .md w katalogu instrukcji, które nie są instrukcjami.


@dataclass(frozen=True)
class Skill:
    """Wczytana instrukcja. `problem` niepusty = instrukcja jest błędna i nie trafia do promptów."""

    name: str  # nazwa (zgodna z nazwą pliku bez .md)
    description: str  # jednozdaniowy opis (`opis` w nagłówku)
    used_in: tuple[str, ...]  # zadania, do których trafia sekcja dla modelu (puste = tylko procedura dla człowieka)
    model_text: str  # sekcja "Dla modelu" (bez nagłówka)
    body: str  # pełna treść pliku po nagłówku YAML (do wyświetlenia przez /skille NAZWA)
    path: Path  # plik źródłowy
    source: str  # "repo" albo "użytkownik"
    problem: str = ""  # opis błędu instrukcji (pusty = poprawna)


def user_skills_dir() -> Path:
    """Własne instrukcje użytkownika: `skille/` obok pliku konfiguracji (`~/.config/maya/skille/`)."""
    return user_config_path().with_name("skille")


def skills_enabled() -> bool:
    """Czy instrukcje trafiają do promptów (`MAYA_SKILLE=0` wyłącza; domyślnie włączone)."""
    return os.environ.get("MAYA_SKILLE", "1").strip() not in ("0", "nie", "false")


def _section(body: str, heading: str) -> str:
    """Treść sekcji `## …` do następnego nagłówka tego poziomu (pusta, gdy sekcji brak)."""
    lines, out, inside = body.splitlines(), [], False
    for line in lines:
        if line.startswith("## "):
            inside = line.strip() == heading
            continue
        if inside:
            out.append(line)
    return "\n".join(out).strip()


def parse_skill(text: str, path: Path, source: str = "repo") -> Skill:
    """Instrukcja z tekstu pliku. Błędy formatu nie rzucają wyjątku: trafiają do `Skill.problem`."""
    name = path.stem
    if not text.startswith("---") or text.count("---") < 2:
        return Skill(name, "", (), "", text, path, source, "brak nagłówka YAML")
    _, head, body = text.split("---", 2)
    try:
        meta = yaml.safe_load(head) or {}
    except yaml.YAMLError as e:
        return Skill(name, "", (), "", body, path, source, f"zły YAML: {e}")
    used = tuple(str(t) for t in (meta.get("uzywany_w") or ()))
    model_text = clean(_section(body, MODEL_SECTION))
    problem = ""
    if meta.get("name") != name:
        problem = f"`name: {meta.get('name')}` różni się od nazwy pliku '{name}'"
    elif not meta.get("opis"):
        problem = "brak pola `opis`"
    elif set(used) - set(TASKS):
        problem = f"nieznane zadanie w `uzywany_w`: {sorted(set(used) - set(TASKS))} (dozwolone: {list(TASKS)})"
    elif used and not model_text:
        problem = f"`uzywany_w` ustawione, ale brak sekcji '{MODEL_SECTION}'"
    elif len(model_text) > MAX_MODEL_CHARS:
        problem = f"sekcja dla modelu ma {len(model_text)} znaków (limit {MAX_MODEL_CHARS})"
    return Skill(name, str(meta.get("opis") or ""), used, model_text, body.strip(), path, source, problem)


def _read_dir(directory: Path, source: str) -> dict[str, Skill]:
    """Instrukcje z jednego katalogu (brak katalogu = pusty wynik)."""
    out = {}
    if not directory.is_dir():
        return out
    for path in sorted(directory.glob("*.md")):
        if path.name in NOT_SKILLS:
            continue
        try:
            out[path.stem] = parse_skill(path.read_text(encoding="utf-8"), path, source)
        except (OSError, UnicodeDecodeError) as e:
            out[path.stem] = Skill(path.stem, "", (), "", "", path, source, f"nie można odczytać: {e}")
    return out


def load_skills(user_dir: Path | None = None, repo_dir: Path | None = None) -> dict[str, Skill]:
    """Wszystkie instrukcje: z repo, zastępowane po nazwie instrukcjami użytkownika. Czytane na bieżąco."""
    skills = _read_dir(repo_dir or SKILLS_DIR, "repo")
    skills.update(_read_dir(user_dir or user_skills_dir(), "użytkownik"))
    return skills


def model_instructions(task: str, skills: dict[str, Skill] | None = None) -> str:
    """Sklejone sekcje "Dla modelu" poprawnych instrukcji podpiętych do zadania (alfabetycznie), albo "".

    Pusty wynik także przy wyłączonym wstrzykiwaniu (`MAYA_SKILLE=0`).
    """
    if not skills_enabled():
        return ""
    skills = load_skills() if skills is None else skills
    parts = [s.model_text for _, s in sorted(skills.items()) if task in s.used_in and not s.problem]
    return "\n\n".join(parts)
