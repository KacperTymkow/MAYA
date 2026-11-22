"""Cienki klient API zgodnego z OpenAI (Ollama). Nic nie zakłada o konkretnym modelu."""

import json
import time
from collections.abc import Iterator
from dataclasses import dataclass, field

import httpx

from maya.config import LLMConfig


class LLMError(RuntimeError):
    """Błąd komunikacji z modelem (brak połączenia, timeout, HTTP != 200) z czytelnym komunikatem."""
    pass


@dataclass
class ChatResult:
    """Odpowiedź modelu i pomiary: tokeny (z `usage`), czas do pierwszego tokenu, czas generowania."""
    text: str  # pełna odpowiedź
    prompt_tokens: int | None = None  # tokeny wejścia (z usage; None, gdy serwer nie podał)
    completion_tokens: int | None = None  # tokeny wyjścia (z usage)
    time_to_first_token: float | None = None  # s, od wysłania żądania
    decode_seconds: float | None = None  # s, od pierwszego tokenu do końca
    chunks: list[str] = field(default_factory=list, repr=False)  # kolejne fragmenty strumienia

    @property
    def tokens_per_second(self) -> float | None:
        """Tokeny wyjściowe na sekundę generowania albo None, gdy brak danych."""
        if self.completion_tokens and self.decode_seconds:
            return self.completion_tokens / self.decode_seconds
        return None


class LLMClient:
    """Klient `/chat/completions` (API zgodne z OpenAI, np. Ollama).

    Nie zakłada nic o modelu: wszystko ustawia `LLMConfig`. `transport` pozwala podstawić atrapę
    (httpx.MockTransport) w testach.
    """

    def __init__(self, config: LLMConfig, transport: httpx.BaseTransport | None = None):
        """Tworzy klienta HTTP dla podanej konfiguracji."""
        self.config = config
        self._http = httpx.Client(
            base_url=config.base_url, timeout=config.timeout, transport=transport
        )

    def close(self) -> None:
        """Zamyka połączenia HTTP."""
        self._http.close()

    def _payload(self, messages: list[dict], **options) -> dict:
        """Treść żądania strumieniowego (z `usage` w ostatnim fragmencie)."""
        return {
            "model": self.config.model,
            "messages": messages,
            "stream": True,
            "stream_options": {"include_usage": True},
            **options,
        }

    def stream(self, messages: list[dict], **options) -> Iterator[dict]:
        """Zwraca kolejne fragmenty SSE jako dict-y (już sparsowane)."""
        try:
            with self._http.stream(
                "POST", "/chat/completions", json=self._payload(messages, **options)
            ) as r:
                if r.status_code != 200:
                    r.read()
                    raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
                for line in r.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        return
                    yield json.loads(data)
        except httpx.ConnectError as e:
            raise LLMError(
                f"Nie można połączyć z {self.config.base_url} (czy działa `ollama serve`?)"
            ) from e
        except httpx.TimeoutException as e:
            raise LLMError("Przekroczono limit czasu odpowiedzi modelu") from e

    def complete(self, messages: list[dict], **options) -> dict:
        """Odpowiedź bez strumienia (JSON-schema, logprobs). Zwraca surowy dict z API."""
        payload = {"model": self.config.model, "messages": messages, "stream": False, **options}
        try:
            r = self._http.post("/chat/completions", json=payload)
        except httpx.ConnectError as e:
            raise LLMError(
                f"Nie można połączyć z {self.config.base_url} (czy działa `ollama serve`?)"
            ) from e
        except httpx.TimeoutException as e:
            raise LLMError("Przekroczono limit czasu odpowiedzi modelu") from e
        if r.status_code != 200:
            raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
        return r.json()

    def chat(self, messages: list[dict], on_text=None, **options) -> ChatResult:
        """Pełna odpowiedź ze strumienia + pomiary czasu. `on_text(str)` dla wydruku na żywo."""
        start = time.perf_counter()
        first: float | None = None
        parts: list[str] = []
        usage: dict = {}
        for chunk in self.stream(messages, **options):
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices", []):
                piece = (choice.get("delta") or {}).get("content")
                if piece:
                    if first is None:
                        first = time.perf_counter()
                    parts.append(piece)
                    if on_text:
                        on_text(piece)
        end = time.perf_counter()
        return ChatResult(
            text="".join(parts),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            time_to_first_token=(first - start) if first else None,
            decode_seconds=(end - first) if first else None,
            chunks=parts,
        )
