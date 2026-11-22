"""Klient LLM na atrapie HTTP (httpx.MockTransport); test `integration` woła prawdziwą Ollamę."""
import json

import httpx
import pytest

from maya.config import LLMConfig
from maya.llm import LLMClient, LLMError

CFG = LLMConfig(base_url="http://test/v1", model="dummy")


def sse(*events) -> bytes:
    """Buduje odpowiedź strumieniową SSE w formacie OpenAI z podanych zdarzeń."""
    body = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"
    return body.encode()


def delta(text):
    """Jeden fragment strumienia z tekstem."""
    return {"choices": [{"delta": {"content": text}}]}


def client_for(handler) -> LLMClient:
    """Klient LLM, którego żądania obsługuje funkcja `handler` (bez sieci)."""
    return LLMClient(CFG, transport=httpx.MockTransport(handler))


def test_chat_collects_text_and_usage():
    """Fragmenty strumienia składają się w tekst, `usage` jest odczytane, żądanie ma poprawny model i adres."""
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        seen["url"] = str(request.url)
        return httpx.Response(
            200,
            content=sse(
                delta("Cze"),
                delta("ść"),
                {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 2}},
            ),
        )

    pieces = []
    r = client_for(handler).chat(
        [{"role": "user", "content": "hej"}], on_text=pieces.append
    )
    assert r.text == "Cześć"
    assert pieces == ["Cze", "ść"]
    assert (r.prompt_tokens, r.completion_tokens) == (7, 2)
    assert seen["url"] == "http://test/v1/chat/completions"
    assert seen["body"]["model"] == "dummy"
    assert seen["body"]["stream"] is True


def test_http_error_becomes_llmerror():
    """HTTP != 200 daje LLMError z kodem w komunikacie."""
    client = client_for(lambda req: httpx.Response(404, text="model not found"))
    with pytest.raises(LLMError, match="404"):
        client.chat([{"role": "user", "content": "x"}])


def test_connection_error_has_readable_message():
    """Brak połączenia: komunikat podpowiada `ollama serve`."""
    def handler(request):
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="ollama serve"):
        client_for(handler).chat([{"role": "user", "content": "x"}])


def test_empty_stream_gives_empty_text():
    """Pusty strumień: pusty tekst, brak tok/s (bez dzielenia przez zero)."""
    r = client_for(lambda req: httpx.Response(200, content=sse())).chat(
        [{"role": "user", "content": "x"}]
    )
    assert r.text == "" and r.tokens_per_second is None


@pytest.mark.integration
def test_real_model_answers():
    """Prawdziwy model odpowiada po polsku ("Warszaw…"). Uruchamiaj: pytest -m integration."""
    from maya.config import load_llm_config

    client = LLMClient(load_llm_config())
    r = client.chat([{"role": "user", "content": "Odpowiedz jednym słowem: stolica Polski?"}])
    assert "Warszaw" in r.text
