<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.ingest`

Plik: [`maya/ingest.py`](../../maya/ingest.py)

Ingest: `_wplyw/` -> hash, duplikaty, tagowanie, nazwa, katalog, karta. Domyślnie dry-run.

Oryginał nigdy nie jest modyfikowany. Plik z `_wplyw/` jest przenoszony, plik spoza archiwum
kopiowany (oryginał zostaje u użytkownika); w obu przypadkach hash jest sprawdzany po zapisie.
Niczego nie kasujemy ani nie nadpisujemy: duplikaty i niepewne dokumenty zostają we wpływie.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.cards`](maya.cards.md), [`maya.classify`](maya.classify.md), [`maya.config`](maya.config.md), [`maya.extract`](maya.extract.md), [`maya.fields`](maya.fields.md), [`maya.index`](maya.index.md), [`maya.llm`](maya.llm.md), [`maya.okf`](maya.okf.md), [`maya.profile`](maya.profile.md), [`maya.routing`](maya.routing.md), [`maya.tags`](maya.tags.md)  
**Używany przez:** [`maya.diagnoza`](maya.diagnoza.md), [`maya.migrate`](maya.migrate.md), [`maya.service`](maya.service.md), [`maya.tui`](maya.tui.md), [`scripts/eval.py`](scripts_eval.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `INBOX` | `"_wplyw"` | Skrzynka odbiorcza archiwum: nowe pliki do przetworzenia. |
| `FAT32_MAX` | `4 * 1024**3 - 1` | Największy plik, który zmieści się na FAT32 (4 GiB - 1 B). |

## Klasy

### `Item`

_@dataclass_

Plan dla jednego pliku.

`status`: `nowy` (ma `target_rel` i `card`), `duplikat` albo `do_przegladu` (`reason` mówi dlaczego).
`text` to wyciągnięta treść (trafia do indeksu), `copy_only` mówi, czy plik spoza `_wplyw/`.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `src` | `Path` | `—` | plik źródłowy (w _wplyw/ albo spoza archiwum) |
| `status` | `str` | `—` | nowy \| duplikat \| do_przegladu |
| `reason` | `str` | `""` | dla duplikat / do_przegladu: dlaczego |
| `sha256` | `str` | `""` | hash pliku (pusty, gdy plik odrzucony przed liczeniem: pusty lub > 4 GB) |
| `cls` | `Classification \| None` | `None` | wynik klasyfikacji (jeśli doszło do klasyfikacji) |
| `target_rel` | `str \| None` | `None` | katalog + nazwa, względnie |
| `card` | `Card \| None` | `None` | karta do zapisu (tylko status nowy) |
| `text` | `str` | `field(default="", repr=False)` | tekst dokumentu do indeksu |
| `copy_only` | `bool` | `False` | plik spoza _wplyw/: kopiujemy, oryginał zostaje na miejscu |

## Funkcje

### `sha256_of(path: Path) -> str`

SHA-256 pliku czytanego blokami po 1 MB.

### `_review(src: Path, sha: str, reason: str, cls=None, copy_only: bool=False) -> Item` _(wewnętrzna)_

Skrót: plan ze statusem `do_przegladu`.

### `in_inbox(root: Path, src: Path) -> bool`

Czy plik leży w `_wplyw/` danego archiwum (po rozwiązaniu dowiązań i `..`).

### `plan_item(root: Path, src: Path, known: dict[str, str], seen: dict[str, Path], llm: LLMClient | None, taken: set[str] | None=None) -> Item`

Plan dla jednego pliku (tylko odczyt).

Kolejność kontroli: pusty, > 4 GB, duplikat (archiwum, potem paczka), format, tekst, klasyfikacja
(pewność >= 0.8), data, kontrahent (PIT: Urząd Skarbowy), katalog, wolna nazwa (z numerem, gdy zajęta).
`seen` jest uzupełniany o przyjęte pliki, żeby wykryć duplikaty w obrębie jednej paczki; `taken` o zaplanowane
ścieżki, żeby dwa różne dokumenty z jednej paczki nie dostały tej samej nazwy.

### `free_name(root: Path, rel: str, taken: set[str] | None=None) -> str`

Wolna ścieżka względna: `rel`, a gdy zajęta na dysku albo w tej samej paczce (`taken`), kolejny numer przed
rozszerzeniem: `…_zakup.pdf` -> `…_zakup-2.pdf`. Zapisuje wybraną ścieżkę w `taken`. Nic nie jest nadpisywane.

Ta sama nazwa dla INNEGO dokumentu jest normalna (faktura i karta gwarancyjna z tego samego dnia od tego samego
sprzedawcy); identyczne pliki odpadają wcześniej jako duplikaty (hash).

### `build_item(root: Path, src: Path, sha: str, text: str, cls: Classification, data: str, name: str, copy_only: bool=False, vocab: Vocabulary | None=None, taken: set[str] | None=None, year: int | None=None) -> Item`

Składa plan (ścieżka docelowa + karta OKF z tagami) z ustalonych pól.

Wspólne dla automatu i ręcznego przeglądu. `vocab`: słownik tagów (domyślnie wczytywany z pliku). `taken`: ścieżki
zaplanowane już w tej paczce (zob. `free_name`). `year`: rok podatkowy albo okresu podany ręcznie (wygrywa z odczytanym
z tekstu; np. PIT, którego rok reguły nie znalazły).

### `make_title(typ: str, podtyp: str | None, name: str, data: str) -> str`

Tytuł karty, deterministyczny: `Polisa auto, PZU S.A., 2026-04-20`.

### `make_description(typ: str, podtyp: str | None, name: str, data: str, valid_until: str | None) -> str`

Opis jednolinijkowy (OKF `description`): tytuł i, jeśli znana, data końca obowiązywania.

### `plan_manual(root: Path, item: Item, typ: str, podtyp: str | None, name: str, data: str, note: str='', year: int | None=None) -> Item`

Ręcznie ustalone pola dla pliku z przeglądu albo poprawianego przed wgraniem. Pewność: 100%, ekstrakcja: `reczna`.
`year`: rok podatkowy podany ręcznie (folder PIT-u).

Działa też dla formatów, z których nie umiemy jeszcze czytać tekstu (np. PDF): wtedy karta
nie ma treści, a streszczenie to `note` od użytkownika. Wyszukiwanie opiera się na metadanych.

### `_summary(text: str, n: int=280) -> str` _(wewnętrzna)_

Streszczenie deterministyczne (początek tekstu). Model nie generuje liczb ani dat.

### `plan_ingest(root: Path, con, llm: LLMClient | None) -> list[Item]`

Plan dla wszystkich (nieukrytych) plików z `_wplyw/`; krótsza nazwa pierwsza.

### `plan_files(root: Path, con, llm: LLMClient | None, files: list[Path]) -> list[Item]`

Plan dla podanych plików (z `_wplyw/` albo spoza archiwum). Tylko odczyt.

### `apply_item(root: Path, item: Item, con) -> None`

Zapisuje plik w archiwum i kartę (tryb wyłączny: nie nadpisze).

Plik z `_wplyw/` jest przenoszony, plik spoza archiwum (`copy_only`) kopiowany: oryginał
użytkownika zostaje na miejscu. Po zapisie hash jest weryfikowany.

### `_copy_verified(src: Path, dest: Path, sha: str) -> None` _(wewnętrzna)_

Kopiuje plik i sprawdza hash kopii; przy niezgodności usuwa kopię i rzuca `OSError`.

### `park_item(root: Path, item: Item) -> Path`

Kopiuje plik spoza archiwum do `_wplyw/` (do późniejszego przeglądu). Nie nadpisuje:
przy kolizji nazwy dodaje numer.

### `record_okf(root: Path, saved: list[Item]) -> None`

Po zapisie dokumentów odświeża `index.md` zmienionych katalogów i dopisuje `log.md` (OKF §8, §9).

Wspólne dla CLI (`Maya.commit`) i skryptu `python -m maya.ingest`. Rzuca `OSError`, gdy zapis
plików pomocniczych się nie uda (dokumenty i karty są wtedy już zapisane).

### `_ensure_counterparty(root: Path, card: Card) -> None` _(wewnętrzna)_

Tworzy kartę kontrahenta (OKF, `type: kontrahent`) w `_kontrahenci/`, jeśli jeszcze jej nie ma.

### `show(items: list[Item]) -> None`

Wydruk planu w trybie skryptowym (`python -m maya.ingest`).

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.ingest [--apply] [--yes] [--no-model] [--root] [--db]`.

Domyślnie dry-run. Kod 1 = odmowa przy potwierdzeniu, 2 = archiwum niedostępne.
