<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.tui_suggest`

Plik: [`maya/tui_suggest.py`](../../maya/tui_suggest.py)

Podpowiedzi w polu pytania widoku pełnoekranowego: komendy po `/` i pliki lub foldery po `@` (czysta logika, bez Textual).

`suggest(tekst)` zwraca listę `Suggestion`: co pokazać w menu nad polem i jaką wartość wstawić do pola po wyborze.
Ścieżki są podpowiadane od skrótów (Pobrane, Dokumenty, Pulpit, katalog domowy), a potem folder po folderze. Pliki i
foldery ukryte (z kropką) są pomijane, chyba że użytkownik sam zaczął nazwę od kropki.

**Importuje:** [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `COMMANDS` | `( # Maya's commands in menu order (names and descriptions in English, D-59). Command("/upload", "add a file o…` | Maya's commands in menu order (names and descriptions in English, D-59). |
| `ALIASES` | `{"/wgraj": "/upload", "/sprawdz": "/check", "/sprawdź": "/check", "/przeglad": "/review", "/przegląd": "/revi…` | Other spellings of commands -> command name: the earlier Polish names (with and without Polish letters) keep working. |
| `SHORTCUTS` | `("Pobrane", "Downloads", "Dokumenty", "Documents", "Pulpit", "Desktop")` | Foldery podpowiadane po samym `@`. |
| `_MENTION` | `re.compile(r"@([^@]*)$")` | Ostatnie `@…` w tekście (to, co użytkownik właśnie wpisuje). |

## Klasy

### `Command`

_@dataclass(frozen=True)_

Komenda Mayi do menu po `/` (panel z opisem, D-53): nazwa, krótki opis na liście, objaśnienie w panelu, przykład,
podpowiedź argumentu i skrót klawiszowy.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `name` | `str` | `—` | np. "/me" |
| `short` | `str` | `—` | krótki opis na liście (i w palecie Ctrl+P) |
| `about` | `str` | `—` | objaśnienie w panelu obok listy, dla kogoś, kto nie zna Mayi |
| `example` | `str` | `""` | przykład użycia |
| `arg` | `str` | `""` | podpowiedź argumentu, np. "imię nazwisko" |
| `key` | `str` | `""` | skrót klawiszowy, np. "Ctrl+T" |

### `Suggestion`

_@dataclass(frozen=True)_

Pozycja menu podpowiedzi: `value` trafia do pola po wyborze, `label` i `help` są pokazywane.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `value` | `str` | `—` | pełna nowa zawartość pola po wyborze |
| `label` | `str` | `—` | co widać w menu (nazwa komendy albo pliku) |
| `help` | `str` | `""` | opis (komendy) albo rodzaj (folder, plik) |
| `is_dir` | `bool` | `False` | folder: po wyborze menu podpowiada jego zawartość |
| `command` | `Command \| None` | `None` | komenda (panel z opisem); None dla plików i folderów |

## Funkcje

### `split_command(text: str) -> tuple[str, str]`

`/check @plik` -> ("/check", "@plik"); nazwa małymi literami, inne pisownie zamienione (`ALIASES`).

### `parse_ref(rest: str) -> Path | None`

Ścieżka z `@…` w argumentach komendy (wszystko po `@` do końca, bez cudzysłowów, z `~`); None bez `@`.

### `_commands(text: str) -> list[Suggestion]` _(wewnętrzna)_

Komendy pasujące do wpisanego tekstu po nazwie albo po opisie (wpisujesz, co chcesz zrobić, np. "/arch"), bez
polskich znaków i wielkości liter. Kolejność zawsze ta sama co w `COMMANDS` (komendy nie przeskakują).

### `_paths(before: str, partial: str, home: Path, limit: int) -> list[Suggestion]` _(wewnętrzna)_

Pliki i foldery pasujące do `partial` (to, co po `@`); `before` to tekst przed `@`.

### `suggest(text: str, home: Path | None=None, limit: int=30) -> list[Suggestion]`

Podpowiedzi dla aktualnej zawartości pola: komendy (tekst zaczyna się od `/`, bez spacji) albo ścieżki (po `@`).
