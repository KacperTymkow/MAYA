<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.init_archive`

Plik: [`maya/init_archive.py`](../../maya/init_archive.py)

Tworzy strukturę katalogów archiwum i `ZASADY.md`.

Domyślnie tylko pokazuje plan (`--dry-run`). Zapis wymaga `--apply` i potwierdzenia.
Niczego nie nadpisuje ani nie kasuje; istniejące katalogi i pliki zostawia w spokoju.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.okf`](maya.okf.md), [`maya.routing`](maya.routing.md)  
**Używany przez:** [`maya.tui`](maya.tui.md), [`scripts/eval.py`](scripts_eval.md), [`scripts/snapshot_types.py`](scripts_snapshot_types.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `FIXED_DIRS` | `("07_Wideo", "99_Archiwum_nieaktywne", "_kontrahenci", "_wplyw")` | Katalogi, które nie wynikają z typów dokumentów (wideo, nieaktywne, kontrahenci, skrzynka odbiorcza). |
| `ARCHIVE_DIRS` | `tuple(sorted(set(DOCTYPES.archive_dirs()) \| set(FIXED_DIRS)))` | Katalogi nowego archiwum: z mapy typów (stała część szablonów) + stałe. Podkatalogi roczne (RRRR/...) powstają przy wpływie. |
| `LEGACY_ALIASES` | `{"07_Wideo": "Wideo"}` | Istniejące katalogi o starych nazwach: nie tworzymy duplikatu, decyzja o zmianie nazwy należy do Kacpra (przenoszenie wymaga potwierdzenia). |
| `ZASADY_NAME` | `"ZASADY.md"` | Nazwa pliku z regułami archiwum w jego korzeniu. |
| `ZASADY_SOURCE` | `Path(__file__).parent / "data" / "ZASADY.md"` | Wzorzec ZASADY.md w repozytorium (kopiowany do archiwum). |

## Klasy

### `Action`

_@dataclass(frozen=True)_

Jeden krok planu: `mkdir`, `write` albo `skip` (z powodem w `note`).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `kind` | `str` | `—` | "mkdir" \| "write" \| "skip" |
| `rel` | `str` | `—` | ścieżka względna katalogu lub pliku |
| `note` | `str` | `""` | powód pominięcia albo rozmiar pliku |

#### `Action.__str__(self) -> str`

Linia do wydruku planu.

## Funkcje

### `plan_init(root: Path) -> list[Action]`

Plan zmian względem aktualnego stanu archiwum. Tylko odczyt.

### `apply_plan(root: Path, actions: list[Action]) -> None`

Wykonuje plan krótkimi operacjami (FAT32/SMB1). Plik tworzy w trybie wyłącznym ("x").

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.init_archive [--root] [--apply] [--yes]`. Domyślnie dry-run.

Kod 1 = odmowa przy potwierdzeniu, 2 = archiwum niedostępne.
