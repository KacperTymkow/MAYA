<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.llm`

Plik: [`maya/llm.py`](../../maya/llm.py)

Cienki klient API zgodnego z OpenAI (Ollama). Nic nie zakłada o konkretnym modelu.

**Importuje:** [`maya.config`](maya.config.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.classify`](maya.classify.md), [`maya.diagnoza`](maya.diagnoza.md), [`maya.ingest`](maya.ingest.md), [`maya.service`](maya.service.md), [`scripts/benchmark.py`](scripts_benchmark.md), [`scripts/eval.py`](scripts_eval.md), [`scripts/eval_classify.py`](scripts_eval_classify.md)

## Klasy

### `LLMError(RuntimeError)`


Błąd komunikacji z modelem (brak połączenia, timeout, HTTP != 200) z czytelnym komunikatem.

### `ChatResult`

_@dataclass_

Odpowiedź modelu i pomiary: tokeny (z `usage`), czas do pierwszego tokenu, czas generowania.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `text` | `str` | `—` | pełna odpowiedź |
| `prompt_tokens` | `int \| None` | `None` | tokeny wejścia (z usage; None, gdy serwer nie podał) |
| `completion_tokens` | `int \| None` | `None` | tokeny wyjścia (z usage) |
| `time_to_first_token` | `float \| None` | `None` | s, od wysłania żądania |
| `decode_seconds` | `float \| None` | `None` | s, od pierwszego tokenu do końca |
| `chunks` | `list[str]` | `field(default_factory=list, repr=False)` | kolejne fragmenty strumienia |

#### `@property ChatResult.tokens_per_second(self) -> float | None`

Tokeny wyjściowe na sekundę generowania albo None, gdy brak danych.

### `LLMClient`


Klient `/chat/completions` (API zgodne z OpenAI, np. Ollama).

Nie zakłada nic o modelu: wszystko ustawia `LLMConfig`. `transport` pozwala podstawić atrapę
(httpx.MockTransport) w testach.

#### `LLMClient.__init__(self, config: LLMConfig, transport: httpx.BaseTransport | None=None)`

Tworzy klienta HTTP dla podanej konfiguracji.

#### `LLMClient.close(self) -> None`

Zamyka połączenia HTTP.

#### `LLMClient._payload(self, messages: list[dict], **options) -> dict`

Treść żądania strumieniowego (z `usage` w ostatnim fragmencie).

#### `LLMClient.stream(self, messages: list[dict], **options) -> Iterator[dict]`

Zwraca kolejne fragmenty SSE jako dict-y (już sparsowane).

#### `LLMClient.complete(self, messages: list[dict], **options) -> dict`

Odpowiedź bez strumienia (JSON-schema, logprobs). Zwraca surowy dict z API.

#### `LLMClient.chat(self, messages: list[dict], on_text=None, **options) -> ChatResult`

Pełna odpowiedź ze strumienia + pomiary czasu. `on_text(str)` dla wydruku na żywo.
