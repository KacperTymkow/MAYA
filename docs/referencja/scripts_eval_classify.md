<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/eval_classify.py`

Plik: [`scripts/eval_classify.py`](../../scripts/eval_classify.py)

Ewaluacja klasyfikacji modelem na dokumentach bez słów kluczowych (tests/eval/klasyfikacja.yaml).

Porównuje dwa warunki: instrukcje Mayi wstrzyknięte do promptu (`MAYA_SKILLE=1`) i bez nich (`=0`).
Kluczowa metryka to FAŁSZYWE PRZYJĘCIA: błędny typ z pewnością >= CONFIDENT, który trafiłby do archiwum
bez przeglądu. Trzeci wiersz mierzy cały potok (wykrywacz poleceń w treści, reguły, model, próg). Użycie: uv run python scripts/eval_classify.py [--out docs/eval-wyniki.md]

**Importuje:** [`maya.classify`](maya.classify.md), [`maya.config`](maya.config.md), [`maya.llm`](maya.llm.md)  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` |  |
| `DATASET` | `ROOT / "tests" / "eval" / "klasyfikacja.yaml"` | Dokumenty testowe i oczekiwane typy. |

## Funkcje

### `run(llm: LLMClient, items: list[dict], skills: bool) -> list[tuple[dict, str, float]]`

Klasyfikuje każdy dokument modelem w danym warunku; zwraca (dokument, typ, pewność).

### `run_pipeline(llm: LLMClient, items: list[dict]) -> dict`

Cały potok (wykrywacz poleceń + reguły + model + próg) z włączonymi instrukcjami.

Przyjęcie = typ inny niż nieznane/korespondencja z pewnością >= CONFIDENT (tak jak `ingest.plan_item`).
Zwraca liczbę przyjętych poprawnie, przyjętych błędnie (fałszywe przyjęcia) i skierowanych do przeglądu.

### `summarize(results: list[tuple[dict, str, float]]) -> dict`

Trafność, fałszywe przyjęcia (zły typ z pewnością >= CONFIDENT) i średnia pewność poprawnych odpowiedzi.

### `main() -> int`

Uruchamia oba warunki i drukuje porównanie; z `--out` dopisuje wiersze do pliku Markdown.
