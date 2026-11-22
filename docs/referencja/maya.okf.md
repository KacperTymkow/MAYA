<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.okf`

Plik: [`maya/okf.py`](../../maya/okf.py)

OKF v0.2 dla archiwum: walidator zgodności, `index.md` w katalogach i `log.md` z dziennikiem zmian.

Archiwum jest "bundlem" OKF: katalogiem plików `.md`, z których każdy (poza zarezerwowanymi `index.md`
i `log.md`) jest konceptem z nagłówkiem YAML i niepustym `type`. Reguły zgodności to §11 specyfikacji:
błędy to naruszenia tych reguł, ostrzeżenia to braki pól zalecanych i niespójności, których konsument
OKF nie może odrzucać. Pliki `index.md`/`log.md` są generowane przez Mayę (atomowo, przez plik tymczasowy).

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.cards`](maya.cards.md), [`maya.tags`](maya.tags.md)  
**Używany przez:** [`maya.ingest`](maya.ingest.md), [`maya.init_archive`](maya.init_archive.md), [`maya.migrate`](maya.migrate.md), [`maya.service`](maya.service.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `RESERVED` | `("index.md", "log.md")` | Zarezerwowane nazwy plików OKF (§3.1): nie mogą być konceptami. |
| `SKIP_DIRS` | `("_wplyw",)` | Katalogi poza bundlem: skrzynka odbiorcza z plikami do przetworzenia. |
| `LOG_TITLE` | `"# Dziennik zmian archiwum"` | Nagłówek najwyższego poziomu w `log.md`. |
| `_ENTRY` | `re.compile(r"^[*-] \[[^\]]+\]\([^)\s]+\)( - .+)?$")` | Wpis listy w index.md (§8): `* [Tytuł](adres) - opis`. |
| `_TZ` | `re.compile(r"(Z\|[+-]\d{2}:\d{2})$")` | Czas ISO 8601 musi mieć jawne przesunięcie strefy (§5). |
| `_LINK` | `re.compile(r"\]\((/[^)\s]*)\)")` | Linki względem korzenia bundla (zaczynające się od `/`). |

## Klasy

### `Issue`

_@dataclass(frozen=True)_

Jedna uwaga walidatora: ścieżka względna, poziom (`błąd` albo `ostrzeżenie`) i opis.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `path` | `str` | `—` | ścieżka pliku względem korzenia archiwum |
| `level` | `str` | `—` | "błąd" = naruszenie zgodności OKF; "ostrzeżenie" = brak zalecanego pola lub niespójność |
| `message` | `str` | `—` | co jest nie tak |

## Funkcje

### `concept_files(root: Path) -> list[Path]`

Wszystkie pliki `.md` bundla poza zarezerwowanymi i katalogami z `SKIP_DIRS` (posortowane).

### `split_front(text: str) -> tuple[dict | None, str]`

Nagłówek YAML i treść; `(None, tekst)`, gdy brak nagłówka lub jest nieparsowalny.

### `validate_concept(root: Path, path: Path, vocab=None) -> list[Issue]`

Zgodność jednego konceptu: nagłówek, `type` (błędy) oraz zalecane pola i spójność (ostrzeżenia).

### `validate_index(root: Path, path: Path) -> list[Issue]`

`index.md` wg §8: bez nagłówka YAML (wyjątek: `okf_version` w korzeniu), sekcje `#`, wpisy `* [t](u) - opis`.

### `validate_log(root: Path, path: Path) -> list[Issue]`

`log.md` wg §9: nagłówek najwyższego poziomu, grupy `## RRRR-MM-DD` (daty ISO).

### `validate_bundle(root: Path) -> list[Issue]`

Pełna walidacja archiwum: koncepty, wszystkie `index.md` i `log.md`. Zbiór uwag posortowany po ścieżce.

### `is_conformant(issues: list[Issue]) -> bool`

Czy nie ma żadnego błędu (ostrzeżenia nie przesądzają o zgodności).

### `atomic_write(path: Path, text: str) -> None`

Zapis przez plik tymczasowy i zamianę: nigdy nie zostaje pół pliku (ważne na FAT32/SMB).

### `_entry_for(root: Path, path: Path) -> str | None` _(wewnętrzna)_

Wpis listy dla konceptu: `* [tytuł](./plik.md) - opis` (tytuł i opis z nagłówka, zastępczo z nazwy pliku).

### `render_index(root: Path, directory: Path) -> str`

Treść `index.md` katalogu: podkatalogi (z liczbą pozycji) i koncepty; korzeń ma `okf_version`.

### `refresh_indexes(root: Path, changed: list[Path] | None=None) -> list[Path]`

Odtwarza `index.md` w korzeniu i w katalogach, które mają koncepty (bezpośrednio albo głębiej).

`changed`: ścieżki plików zmienionych przy ostatnim zapisie; wtedy odświeżane są tylko ich katalogi
i przodkowie (szybko, mało zapisów na dysku sieciowym). Bez argumentu: całe archiwum, łącznie z katalogami
pośrednimi (np. `02_Podatki/`), żeby po usunięciu dokumentów nie zostały w nich stare liczniki i linki.
Zwraca zapisane pliki.

### `_parse_log(text: str) -> dict[str, list[str]]` _(wewnętrzna)_

`log.md` -> {data: [wpisy]} w kolejności pliku (najnowsze pierwsze).

### `append_log(root: Path, entries: list[str], day: str | None=None) -> Path`

Dopisuje gotowe wpisy (linie `* …`) do `log.md` w korzeniu: grupa `## RRRR-MM-DD`, najnowsze na górze.

### `record_log(root: Path, cards: list[tuple[Path, Card]], day: str | None=None) -> Path`

Wpisy "Creation" w `log.md` dla zapisanych kart (z tytułem, typem i tagami, link do karty).

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.okf check|refresh [--root]`. `check`: kod 0 = zgodne, 1 = są błędy; 2 = brak archiwum.
