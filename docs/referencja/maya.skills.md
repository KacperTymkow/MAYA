<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.skills`

Plik: [`maya/skills.py`](../../maya/skills.py)

Biblioteka instrukcji Mayi (`skille/`): wczytywanie, wybór dla zadania i wstrzykiwanie do promptów.

Instrukcja to plik Markdown z nagłówkiem YAML (`name`, `opis`, `uzywany_w`) i sekcjami:
`## Dla modelu` (krótki tekst, który trafia do promptu, gdy zadanie pasuje; twardy limit znaków, bo
długie prompty psują mały model) oraz pozostałe sekcje z pełną procedurą krok po kroku dla człowieka.
Własne instrukcje: `~/.config/maya/skille/` (nazwa jak w repo zastępuje wersję z repo).
Wyłączenie wstrzykiwania (pomiary): zmienna `MAYA_SKILLE=0`. Format i dodawanie: `skille/README.md`.

**Importuje:** [`maya.config`](maya.config.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.classify`](maya.classify.md), [`maya.doctypes`](maya.doctypes.md), [`maya.tags`](maya.tags.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `_PKG` | `Path(__file__).resolve().parent` | Katalog pakietu `maya/`. |
| `SKILLS_DIR` | `_PKG.parent / "skille" if (_PKG.parent / "skille").is_dir() else _PKG / "skille"` | Instrukcje i słownik tagów: w repozytorium (`skille/` obok pakietu: klon, --editable) albo, w zwykłej instalacji, dołączone do pakietu jako `maya/skille/` (zob. `force-include` w pyproject.toml). |
| `TASK_CLASSIFY` | `"klasyfikacja"` | Zadanie: rozpoznanie typu dokumentu przez model. |
| `TASK_ANSWER` | `"odpowiedzi"` | Zadanie: odpowiedź na pytanie z danych z archiwum. |
| `TASKS` | `(TASK_CLASSIFY, TASK_ANSWER)` | Zadania, do których można podpiąć instrukcję (`uzywany_w`). |
| `MODEL_SECTION` | `"## Dla modelu"` | Nagłówek sekcji trafiającej do promptu. |
| `MAX_MODEL_CHARS` | `700` | Limit długości sekcji "Dla modelu" (dłuższe prompty psują Bielika 1.5B, decyzja D-05). |
| `NOT_SKILLS` | `("README.md",)` | Pliki .md w katalogu instrukcji, które nie są instrukcjami. |

## Klasy

### `Skill`

_@dataclass(frozen=True)_

Wczytana instrukcja. `problem` niepusty = instrukcja jest błędna i nie trafia do promptów.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `name` | `str` | `—` | nazwa (zgodna z nazwą pliku bez .md) |
| `description` | `str` | `—` | jednozdaniowy opis (`opis` w nagłówku) |
| `used_in` | `tuple[str, ...]` | `—` | zadania, do których trafia sekcja dla modelu (puste = tylko procedura dla człowieka) |
| `model_text` | `str` | `—` | sekcja "Dla modelu" (bez nagłówka) |
| `body` | `str` | `—` | pełna treść pliku po nagłówku YAML (do wyświetlenia przez /skille NAZWA) |
| `path` | `Path` | `—` | plik źródłowy |
| `source` | `str` | `—` | "repo" albo "użytkownik" |
| `problem` | `str` | `""` | opis błędu instrukcji (pusty = poprawna) |

## Funkcje

### `user_skills_dir() -> Path`

Własne instrukcje użytkownika: `skille/` obok pliku konfiguracji (`~/.config/maya/skille/`).

### `skills_enabled() -> bool`

Czy instrukcje trafiają do promptów (`MAYA_SKILLE=0` wyłącza; domyślnie włączone).

### `_section(body: str, heading: str) -> str` _(wewnętrzna)_

Treść sekcji `## …` do następnego nagłówka tego poziomu (pusta, gdy sekcji brak).

### `parse_skill(text: str, path: Path, source: str='repo') -> Skill`

Instrukcja z tekstu pliku. Błędy formatu nie rzucają wyjątku: trafiają do `Skill.problem`.

### `_read_dir(directory: Path, source: str) -> dict[str, Skill]` _(wewnętrzna)_

Instrukcje z jednego katalogu (brak katalogu = pusty wynik).

### `load_skills(user_dir: Path | None=None, repo_dir: Path | None=None) -> dict[str, Skill]`

Wszystkie instrukcje: z repo, zastępowane po nazwie instrukcjami użytkownika. Czytane na bieżąco.

### `model_instructions(task: str, skills: dict[str, Skill] | None=None) -> str`

Sklejone sekcje "Dla modelu" poprawnych instrukcji podpiętych do zadania (alfabetycznie), albo "".

Pusty wynik także przy wyłączonym wstrzykiwaniu (`MAYA_SKILLE=0`).
