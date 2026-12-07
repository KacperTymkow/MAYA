<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.archive`

Plik: [`maya/archive.py`](../../maya/archive.py)

Wykrywanie korzenia archiwum i bezpieczna praca na ścieżkach względnych.

Archiwum może leżeć w zwykłym folderze, na pendrivie albo dysku sieciowym, a ten sam dysk bywa podłączany
na zmianę na dwa sposoby (np. przez sieć albo kablem). Kod nigdy nie ma ścieżki na sztywno: korzeń wskazuje
`ARCHIWUM_ROOT` (`/path`) albo lista miejsc do sprawdzenia `ARCHIWUM_KANDYDACI` z konfiguracji użytkownika.
W kartach i indeksach zapisujemy wyłącznie ścieżki względne, więc zmiana sposobu podłączenia niczego nie psuje.

**Importuje:** [`maya.config`](maya.config.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.init_archive`](maya.init_archive.md), [`maya.migrate`](maya.migrate.md), [`maya.okf`](maya.okf.md), [`maya.service`](maya.service.md), [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ENV_VAR` | `"ARCHIWUM_ROOT"` | Zmienna środowiskowa (lub wpis w .env) nadpisująca wykrywanie korzenia archiwum. |
| `CANDIDATES_VAR` | `"ARCHIWUM_KANDYDACI"` | Miejsca do sprawdzenia po kolei, rozdzielone jak w PATH (`:` w Linuksie i macOS, `;` w Windowsie), np. dysk sieciowy, a potem ten sam dysk przez USB. Wygrywa pierwsze niepuste. |

## Klasy

### `ArchiveUnavailable(RuntimeError)`


Archiwum niedostępne. Nie ponawiaj w pętli: pierwszy dostęp przez automount
może trwać kilka sekund, ale to jedna próba, nie powód do retry.

## Funkcje

### `candidates_from_env(env: dict[str, str]) -> tuple[Path, ...]`

Lista kandydatów na korzeń archiwum z `ARCHIWUM_KANDYDACI` (pusta, gdy zmienna nie jest ustawiona).

### `_is_usable(path: Path) -> bool` _(wewnętrzna)_

Katalog istnieje i nie jest pusty (pusty punkt montowania = dysk niezamontowany).

### `archive_configured(env: dict[str, str] | None=None) -> bool`

Czy cokolwiek wskazuje archiwum (`ARCHIWUM_ROOT` albo `ARCHIWUM_KANDYDACI`).

False oznacza pierwsze uruchomienie: Maya prowadzi przez założenie archiwum. True przy niedostępnym archiwum to inna
sytuacja (np. odłączony pendrive) i wtedy Maya niczego nie zakłada sama.

### `find_archive_root(candidates: Sequence[Path] | None=None, env: dict[str, str] | None=None) -> Path`

Zwraca korzeń archiwum albo rzuca `ArchiveUnavailable`.

1. `ARCHIWUM_ROOT` (jeśli ustawione) ma pierwszeństwo i nie ma dla niego fallbacku:
   jawne nadpisanie, które nie działa, to błąd, a nie ciche przejście na inny dysk.
2. W przeciwnym razie pierwszy użyteczny z `candidates` (domyślnie z `ARCHIWUM_KANDYDACI`).

### `to_relative(path: Path | str, root: Path) -> str`

Ścieżka bezwzględna -> względna wobec korzenia (z `/`, bez `..`).

### `from_relative(rel: str, root: Path) -> Path`

Ścieżka względna z karty -> bezwzględna. Odrzuca absolutne i wychodzące poza korzeń.
