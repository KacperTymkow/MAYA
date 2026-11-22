<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/eval.py`

Plik: [`scripts/eval.py`](../../scripts/eval.py)

Ewaluacja Mayi na syntetycznym archiwum: ingest fixtures -> indeks -> pytania z questions.yaml.

Działa w katalogu tymczasowym: nie dotyka archiwum deweloperskiego ani prawdziwego dysku.
Użycie: uv run python scripts/eval.py [--no-model]

**Importuje:** [`maya.ask`](maya.ask.md), [`maya.cards`](maya.cards.md), [`maya.config`](maya.config.md), [`maya.extract`](maya.extract.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.init_archive`](maya.init_archive.md), [`maya.llm`](maya.llm.md), [`maya.text`](maya.text.md)  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` | Katalog repozytorium. |
| `FIX` | `ROOT / "tests" / "fixtures" / "wplyw"` | Dokumenty syntetyczne (to samo, co w testach). |
| `QUESTIONS` | `ROOT / "tests" / "eval" / "questions.yaml"` | Zestaw pytań ewaluacyjnych. |

## Funkcje

### `build_archive(tmp: Path) -> tuple[Path, 'sqlite3.Connection']`

Syntetyczne archiwum w katalogu tymczasowym: fixtures przez prawdziwy ingest (bez modelu)
oraz zatruty mail dodany jako zatwierdzona korespondencja.

### `norm(s: str) -> str`

Normalizacja do porównań: `fold()` i bez spacji (także twardych).

### `main() -> int`

Uruchamia pytania z questions.yaml; kod 0 tylko, gdy wszystkie przeszły.
