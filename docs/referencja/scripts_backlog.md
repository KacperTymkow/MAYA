<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/backlog.py`

Plik: [`scripts/backlog.py`](../../scripts/backlog.py)

Walidacja i podsumowanie BACKLOG.md.

Użycie:
    uv run python scripts/backlog.py            # podsumowanie: co w trakcie, co zablokowane, co dalej
    uv run python scripts/backlog.py --check    # tylko walidacja formatu (kod 1 przy błędach; używa tego test)

Format BACKLOG.md (opis dla ludzi jest na początku samego pliku):
- sekcja `## <Status>` to status zadania (przeniesienie zadania = przeniesienie bloku),
- zadanie zaczyna nagłówek `### M-NNN · Tytuł`,
- pola to linie `- **Pole:** wartość` (wartość może ciągnąć się w kolejnych wciętych liniach).

**Importuje:** —  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` | Katalog repozytorium. |
| `BACKLOG` | `ROOT / "BACKLOG.md"` | Plik backlogu. |
| `STATUSES` | `("W trakcie", "Następne", "Zablokowane", "Odłożone", "Pomysły", "Zrobione")` | Statusy = nagłówki sekcji `##`, w kolejności wyświetlania. |
| `PRIORITIES` | `("P0", "P1", "P2", "P3")` | P0 blokuje wszystko, P1 następny krok, P2 ważne, P3 kiedyś. |
| `FIELDS` | `("Priorytet", "Obszar", "Zależy od", "Opis", "Gotowe, gdy", "Problemy", "Blokada", "Dlaczego odłożone", "Wróc…` | Pola dozwolone w zadaniu; wymagalność zależy od statusu (REQUIRED). |
| `REQUIRED` | `{ # pola wymagane w danym statusie "W trakcie": ("Priorytet", "Obszar", "Opis", "Gotowe, gdy"), "Następne": (…` | pola wymagane w danym statusie |
| `WIP_LIMIT` | `3` | więcej zadań "W trakcie" to sygnał, że coś utknęło |
| `_ITEM` | `re.compile(r"^### (M-\d{3}) · (.+)$")` |  |
| `_FIELD` | `re.compile(r"^- \*\*(.+?):\*\* ?(.*)$")` |  |
| `_IDREF` | `re.compile(r"M-\d{3}")` |  |

## Klasy

### `Task`

_@dataclass_

Jedno zadanie z backlogu.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `id` | `str` | `—` | M-NNN |
| `title` | `str` | `—` |  |
| `status` | `str` | `—` | nazwa sekcji |
| `line` | `int` | `—` | numer linii nagłówka (do komunikatów) |
| `fields` | `dict[str, str]` | `field(default_factory=dict)` |  |

#### `@property Task.priority(self) -> str`

Priorytet albo `-` (pomysły i zrobione mogą go nie mieć).

## Funkcje

### `parse(text: str) -> tuple[list[Task], list[str]]`

Tekst BACKLOG.md -> (zadania, błędy składni).

### `check(tasks: list[Task]) -> list[str]`

Reguły treści: unikalne ID, wymagane pola, poprawne priorytety, daty i zależności.

### `next_free_id(tasks: list[Task]) -> str`

Pierwsze wolne ID po największym użytym.

### `summary(tasks: list[Task]) -> str`

Krótki obraz stanu: liczby, co w trakcie, co zablokowane, co następne (wg priorytetu).

### `main() -> int`

Wypisuje podsumowanie albo (z --check) tylko błędy formatu.
