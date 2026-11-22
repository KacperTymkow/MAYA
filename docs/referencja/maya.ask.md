<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.ask`

Plik: [`maya/ask.py`](../../maya/ask.py)

Pytanie -> karty z indeksu -> wskazanie pliku i jego położenia (+ krótka odpowiedź modelu).

Wskazanie pliku jest deterministyczne i nie zależy od modelu. Na pytanie o ważność ("kiedy kończy się umowa…",
"czy jest jeszcze gwarancja") odpowiada kod z karty najlepszego trafienia (`maya.validity`), bez modelu. Na pytanie o
położenie ("gdzie jest…", "pokaż…") też odpowiada kod: lista pasujących dokumentów (RAI, D-46). Na pozostałe model
streszcza tylko to, co dostał w bloku DANYCH; przy braku trafień nie jest w ogóle wywoływany ("Nie wiem"). Gdy model
mówi "Nie wiem", a trafienia są, kod zamienia to na jasne zdanie, że odpowiedzi nie ma w treści, i wskazuje dokumenty.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.config`](maya.config.md), [`maya.index`](maya.index.md), [`maya.llm`](maya.llm.md), [`maya.period`](maya.period.md), [`maya.routing`](maya.routing.md), [`maya.skills`](maya.skills.md), [`maya.text`](maya.text.md), [`maya.validity`](maya.validity.md)  
**Używany przez:** [`maya.service`](maya.service.md), [`maya.tui`](maya.tui.md), [`scripts/eval.py`](scripts_eval.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `NO_ANSWER` | `"Nie wiem: w kartach archiwum nie ma nic na ten temat."` | Odpowiedź przy braku trafień w indeksie (model nie jest wtedy wołany). |
| `FOUND` | `"To znalazłam w archiwum:"` | Odpowiedź na pytanie o położenie dokumentu: kod wskazuje pliki (lista pod spodem), model nie jest wołany. |
| `NOT_IN_TEXT` | `"Nie wiem: tej informacji nie ma w treści dokumentów. Najbliżej pasują te:"` | Zamiast samego "Nie wiem." modelu, gdy trafienia są: wiadomo, że brakuje informacji, a nie dokumentów. |
| `LOCATE_QUESTION` | `re.compile(r"^\s*(gdzie\|pokaz\w*\|znajdz\w*\|wyszukaj\|wyswietl\w*\|(jakie\|ktore) mam\|lista)\b")` | Pytanie o położenie (po `fold`): "gdzie jest/mam…", "pokaż…", "znajdź…", "wyświetl…", "jakie/które mam…", "lista…". |
| `MAX_CONTEXT` | `1200` | znaków tekstu na dokument; mały model, ciasny kontekst |
| `LISTING_WORDS` | `re.compile(r"\b(wszystk\w*\|histori\w*\|lista\|liste\|listy\|wylistuj\w*)\b")` | Pytanie o listę (po `fold`): "wszystkie…", "historia…", "lista…" w dowolnym miejscu albo "pokaż/wyświetl/jakie mam…" na początku; wtedy Maya wymienia wszystkie pasujące dokumenty od najstarszego, nie 3 najlepsze ("gdzie jest…" to jeden). |
| `LISTING_START` | `re.compile(r"^\s*(pokaz\w*\|wyswietl\w*\|(jakie\|ktore) mam\|lista)\b")` | Początek pytania o listę: "pokaż…", "wyświetl…", "jakie mam…", "które mam…", "lista…" (bez "gdzie" i "znajdź": to jeden dokument). |
| `LIST_MAX` | `50` | Najwięcej dokumentów pokazanych na liście; liczba wszystkich pasujących jest podana w zdaniu. |
| `SYSTEM` | `"Odpowiadasz po polsku, jednym zdaniem, wyłącznie na podstawie DANYCH. " "Jeśli DANE nie zawierają odpowiedzi…` | Zapasowy system prompt odpowiedzi (używany, gdy instrukcja `czytanie` jest niedostępna albo wyłączona). Celowo krótki: zob. komentarz poniżej i docs/06-decyzje.md. |

## Klasy

### `Answer`

_@dataclass_

Odpowiedź na pytanie: trafienia, tekst, wynik modelu (tokeny) i kto odpowiedział.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `hits` | `list` | `—` | trafienia z indeksu (index.Hit), najlepsze pierwsze |
| `text` | `str` | `—` | tekst odpowiedzi ("" = tylko wskazanie plików) |
| `result` | `ChatResult \| None` | `None` | wynik modelu z liczbą tokenów (None, gdy model nie odpowiadał) |
| `by_code` | `bool` | `False` | True: zdanie z karty pierwszego trafienia (kod), więc źródłem jest dokładnie hits[0] |

## Funkcje

### `answer_system() -> str`

System prompt odpowiedzi: sekcja "Dla modelu" instrukcji `czytanie` albo zapasowy `SYSTEM`.

### `build_messages(question: str, hits: list[index.Hit], model: str='') -> list[dict]`

Buduje wiadomości dla modelu: krótki system prompt (`answer_system`) i blok <DANE> z treścią trafień.

Każdy dokument jest ucięty do MAX_CONTEXT znaków (mały model, ciasny kontekst); bez tekstu
używane jest streszczenie z karty. Parametr `model` jest ignorowany (zgodność wywołań).

### `is_locate_question(question: str) -> bool`

Czy pytanie dotyczy położenia dokumentu ("gdzie jest mój PIT-37", "pokaż rachunki z 2025").

### `is_listing_question(question: str, period: Period | None) -> bool`

Czy pytanie prosi o listę dokumentów: zakres dłuższy niż rok albo miesiąc ("z ostatnich 5 lat"), słowo listy ("wszystkie",
"historia") albo "pokaż/wyświetl/jakie mam…" na początku.

### `plural_documents(n: int) -> str`

Liczba z odmienionym słowem: "1 dokument", "3 dokumenty", "5 dokumentów", "22 dokumenty", "12 dokumentów".

### `listing_text(total: int, period: Period | None) -> str`

Zdanie nad listą: ile dokumentów i z jakich lat (żeby było widać, jak Maya zrozumiała zakres czasu).

### `no_answer_text(period: Period | None) -> str`

"Nie wiem" przy braku trafień; z zakresem lat, gdy pytanie go miało (widać, w jakich latach Maya szukała).

### `answer_full(question: str, con, llm: LLMClient | None, k: int=3, today: date | None=None) -> Answer`

Pytanie -> `Answer`.

Najpierw kod wyciąga z pytania zakres lat (`maya.period.parse_period`) i szuka tylko w tych latach.
- brak trafień: tekst `NO_ANSWER` (z zakresem lat: `no_answer_text`), model NIE jest wołany,
- pytanie o listę (`is_listing_question` albo sam zakres lat, np. "co mam z 2025?"): wszystkie pasujące dokumenty od najstarszego (do `LIST_MAX`) i zdanie
  z ich liczbą i zakresem lat (`listing_text`), bez modelu,
- pytanie o ważność, a najlepsze trafienie ma datę końca: zdanie z kodu (`validity_answer`, `by_code=True`), bez modelu,
- pytanie o położenie ("gdzie jest…", "pokaż…"): `FOUND` i lista trafień, bez modelu,
- bez modelu (`llm=None`): pusty tekst, czyli tylko wskazanie plików,
- model mówi "Nie wiem", a trafienia są: `NOT_IN_TEXT` (dokumenty pod spodem),
- błąd modelu: trafienia zostają, tekst opisuje błąd (bez wyjątku).
`today`: dzisiejsza data do liczenia ważności (domyślnie `date.today()`; testy podają stałą).

### `answer_with_usage(question: str, con, llm: LLMClient | None, k: int=3, today: date | None=None) -> tuple[list[index.Hit], str, ChatResult | None]`

Pytanie -> (trafienia, tekst odpowiedzi, wynik modelu albo None); jak `answer_full`, w formie krotki.

### `answer(question: str, con, llm: LLMClient | None, k: int=3) -> tuple[list[index.Hit], str]`

Pytanie -> (trafienia, tekst odpowiedzi); jak `answer_with_usage`, bez informacji o tokenach.

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.ask PYTANIE [--root] [--db] [--no-model]`. Kod 2 = archiwum niedostępne.
