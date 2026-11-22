<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.migrate`

Plik: [`maya/migrate.py`](../../maya/migrate.py)

Migracja kart i plików pomocniczych archiwum ze starego formatu (v1) do OKF v0.2.

Domyślnie tylko pokazuje plan (dry-run). Każdy zmieniany plik dostaje kopię zapasową obok siebie
(`<plik>.v1.bak`, nigdy nie nadpisywaną), dokumentów (PDF, maile…) nie dotykamy. Migracja jest
idempotentna: karta w nowym formacie nie jest zmieniana. Uruchamianie: `python -m maya.migrate`.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.cards`](maya.cards.md), [`maya.extract`](maya.extract.md), [`maya.fields`](maya.fields.md), [`maya.ingest`](maya.ingest.md), [`maya.okf`](maya.okf.md), [`maya.tags`](maya.tags.md)  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ACTOR` | `"process:migrate-okf/0.2"` | Aktor wpisywany jako autor zmigrowanych kart (konwencja OKF: process:<id>). |
| `_YEAR_DIR` | `re.compile(r"^(20\d{2})(?:-Q[1-4])?$")` | Katalog z rokiem w ścieżce: `2025` albo `2026-Q2`. |

## Klasy

### `Change`

_@dataclass(frozen=True)_

Jedna zmiana planu migracji: plik, rodzaj (`karta`, `kontrahent`, `zasady`) i opis.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `path` | `Path` | `—` | plik do zmiany |
| `kind` | `str` | `—` | karta \| kontrahent \| zasady |
| `note` | `str` | `—` | co zostanie zrobione |

## Funkcje

### `plan_migration(root: Path) -> list[Change]`

Pliki wymagające migracji (tylko odczyt): stare karty, stare karty kontrahentów, ZASADY.md bez nagłówka.

### `_year_for(card: Card) -> int | None` _(wewnętrzna)_

Rok z katalogu w ścieżce (rok podatkowy, rok umowy, kwartał brokera), zastępczo rok z daty dokumentu.

### `migrated_text(root: Path, change: Change) -> str`

Nowa treść pliku dla zmiany (bez zapisu).

### `apply_migration(root: Path, changes: list[Change]) -> list[Path]`

Zapisuje zmiany: kopia `.v1.bak` (z numerem, gdy już istnieje), potem atomowy zapis nowej treści.

Potem odświeża `index.md` i dopisuje wpis do `log.md`. Zwraca pliki zapisane.

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.migrate [--root] [--apply] [--yes]`. Domyślnie dry-run. Kody: 0 ok, 1 odmowa, 2 brak archiwum.
