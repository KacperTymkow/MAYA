<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/snapshot_types.py`

Plik: [`scripts/snapshot_types.py`](../../scripts/snapshot_types.py)

Zdjęcie zachowania typów dokumentów: pilnuje, żeby refaktoryzacja (M-079) niczego nie zmieniła po cichu.

Dla każdego typu i podtypu liczy to, co Maya z nich wyprowadza: katalog docelowy, nazwę pliku, tagi, a także
tabele (etykiety, podtypy, katalogi archiwum, nazwy w interfejsie), wzorce reguł klasyfikacji i prompt klasyfikacji modelem. Wynik jest
porównywany z plikiem wzorcowym `tests/fixtures/zamrozone-typy.yaml` (test: `tests/test_type_snapshot.py`).

Użycie:
  uv run python scripts/snapshot_types.py           # pokazuje różnice względem pliku wzorcowego (tylko odczyt)
  uv run python scripts/snapshot_types.py --write   # SWIADOMIE zapisuje nowy wzorzec (po zmianie typów)
Kod wyjścia: 0 = zgodne, 1 = są różnice. Różnicę po zmianie typów zawsze obejrzyj, zanim użyjesz `--write`.

**Importuje:** [`maya.classify`](maya.classify.md), [`maya.init_archive`](maya.init_archive.md), [`maya.routing`](maya.routing.md), [`maya.tags`](maya.tags.md)  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` | Korzeń repozytorium. |
| `GOLDEN` | `ROOT / "tests" / "fixtures" / "zamrozone-typy.yaml"` | Plik wzorcowy zachowania typów. |
| `SAMPLE_DAY` | `"2026-03-12"` | Data dokumentu użyta do liczenia ścieżek i nazw plików. |
| `SAMPLE_COUNTERPARTY` | `"acme"` | Slug kontrahenta użyty do liczenia ścieżek i nazw plików. |
| `TRIGGER_TEXT` | `"do zapłaty termin płatności nadpłata do zwrotu gwarancja"` | Tekst uruchamiający reguły tagów z treści. |
| `UNKNOWN_SUBTYPE` | `"(nieznany)"` | Podtyp spoza listy: sprawdza zachowanie awaryjne (zwykle katalog `inne`). |
| `NO_SUBTYPE` | `"(brak)"` | Klucz w zdjęciu dla dokumentu bez podtypu. |

## Funkcje

### `classification_prompt() -> str`

Prompt systemowy klasyfikacji modelem (z instrukcjami włączonymi), niezależnie od `MAYA_SKILLE` w środowisku.

Ten sam prompt = model widzi to samo = jakość klasyfikacji nie mogła się zmienić (bez wielominutowego pomiaru).

### `snapshot() -> dict`

Zdjęcie zachowania typów jako zwykłe słowniki i listy (bez zapisu i bez sieci).

### `dump(data: dict) -> str`

Zdjęcie jako tekst YAML (stały porządek kluczy, polskie znaki bez zamiany na kody).

### `diff(expected: str, actual: str, limit: int=60) -> list[str]`

Pierwsze `limit` linii różnic (plik wzorcowy -> kod), puste, gdy teksty są identyczne.

### `main(argv: list[str] | None=None) -> int`

CLI: bez opcji porównuje kod z wzorcem (kod 1 przy różnicach); `--write` zapisuje nowy wzorzec.
