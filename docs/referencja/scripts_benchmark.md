<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/benchmark.py`

Plik: [`scripts/benchmark.py`](../../scripts/benchmark.py)

Pomiar tokenów/s i RAM-u modelu przez API zgodne z OpenAI.

Użycie: uv run python scripts/benchmark.py [--model TAG] [--out docs/pomiary.md]
Wynik dopisuje do pliku Markdown. Mierzy RSS procesów `ollama` i `llama-server` (runner) (runner ładuje model).

**Importuje:** [`maya.config`](maya.config.md), [`maya.llm`](maya.llm.md)  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `PROMPTS` | `{ "krótki": "Napisz jedno zdanie o tym, czym jest umowa zlecenie.", "średni": "Wyjaśnij po polsku, czym różni…` | Stałe prompty pomiarowe (krótki, średni, długi), żeby wyniki były porównywalne. |

## Funkcje

### `ollama_rss_mb() -> float`

Suma RSS procesów `ollama` i `llama-server` (runner z modelem) w MB, z /proc.

### `mem_available_mb() -> float`

MemAvailable z /proc/meminfo w MB.

### `main() -> None`

Zimny start, potem każdy prompt `--runs` razy; wynik dopisuje do `--out` (Markdown).
