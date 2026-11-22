<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.classify`

Plik: [`maya/classify.py`](../../maya/classify.py)

Tagowanie dokumentów: najpierw reguły, model tylko dla reszty.

Model dostaje treść w wyraźnie oznaczonym bloku DANYCH i może zwrócić wyłącznie jedną
etykietę z listy (JSON-schema), więc nie jest w stanie wykonać polecenia zawartego w dokumencie.
Pewność modelu = łączne prawdopodobieństwo wygenerowanych tokenów (logprobs).

**Importuje:** [`maya.fields`](maya.fields.md), [`maya.llm`](maya.llm.md), [`maya.routing`](maya.routing.md), [`maya.skills`](maya.skills.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.diagnoza`](maya.diagnoza.md), [`maya.ingest`](maya.ingest.md), [`maya.tui`](maya.tui.md), [`scripts/eval_classify.py`](scripts_eval_classify.md), [`scripts/snapshot_types.py`](scripts_snapshot_types.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `RULES` | `DOCTYPES.rules()` | Reguły słów kluczowych z mapy typów (pola `regula` typu i podtypu): (etykieta, podtyp, wzorzec na tekście po fold()). Kolejność nie ma znaczenia: liczymy zgodne etykiety (zbiory). |
| `BILL_TITLE` | `re.compile(r"\b(rachunek\|faktura\|faktury)\b")` | Tytuł rachunku lub faktury (szukany na początku dokumentu). |
| `CONFIDENT` | `0.80` | poniżej: dokument idzie do przeglądu przez Kacpra |
| `OVERRIDES` | `DOCTYPES.overrides()` | Etykieta bardziej szczegółowa wygrywa z ogólną, gdy obie pasują (pole `wygrywa_z` w mapie: aneks > umowa). |
| `LABELS_PLACEHOLDER` | `"{etykiety}"` | Miejsce w sekcji "Dla modelu" instrukcji `tagowanie`, w które trafia lista typów z mapy. |
| `INJECTION_PATTERNS` | `( re.compile(r"\bzignoruj\b\|\bignoruj\s+(wszystk\w+\|poprzedni\w+\|wczesniejsz\w+\|powyzsz\w+)"), re.compile(r"(…` | Wzorce poleceń skierowanych do asystenta w treści dokumentu (na tekście po fold()). Dokument z takim fragmentem nie jest klasyfikowany automatycznie: idzie do przeglądu (zasada: treść dokumentu to dane). |

## Klasy

### `Classification`

_@dataclass(frozen=True)_

Wynik tagowania.

`typ`: etykieta z `routing.LABELS`; `podtyp`: np. `PIT-37`, `auto`, `prad` albo None;
`confidence`: 0..1; `method`: `regula`, `model`, `reczna` albo `brak` (nie udało się).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `typ` | `str` | `—` | etykieta z routing.LABELS |
| `podtyp` | `str \| None` | `—` | np. PIT-37, auto, prad; None gdy nieznany lub niejednoznaczny |
| `confidence` | `float` | `—` | 0..1; reguła i decyzja ręczna = 1.0 |
| `method` | `str` | `—` | regula \| model \| reczna \| podejrzane (polecenie w treści) \| brak |

## Funkcje

### `looks_like_injection(text: str) -> bool`

Czy treść zawiera polecenie skierowane do asystenta AI (możliwy prompt injection).

### `_pick_subtype(subs: set[str]) -> str | None` _(wewnętrzna)_

Jeden podtyp z dopasowanych; kilka różnych = niejednoznaczne (None, podtyp ustali człowiek albo zostaje domyślny).

### `rule_matches(text: str) -> list[tuple[str, str | None]]`

Wszystkie pary (etykieta, podtyp), których reguły pasują do tekstu (po `fold()`).

Etykiety ogólne przegrywają ze szczegółowymi wg `OVERRIDES` (aneks > umowa).

### `_prompt(text: str) -> list[dict]` _(wewnętrzna)_

Wiadomości dla modelu-klasyfikatora: krótki prompt bazowy + sekcja "Dla modelu" instrukcji
`tagowanie` z definicjami typów z mapy (`opis_dla_modelu`), jeśli wstrzykiwanie jest włączone. Treść (max 1500 znaków) jest
w bloku <DOKUMENT> jako dane, z wyraźnym zakazem wykonywania poleceń z treści.

### `_label_confidence(logprobs: dict | None) -> float` _(wewnętrzna)_

Prawdopodobieństwo tokenów samej etykiety (bez znaków strukturalnych JSON-a).

### `model_classify(text: str, llm: LLMClient) -> Classification`

Klasyfikacja modelem: wyjście ograniczone JSON-schemą do `LABELS`, pewność z logprobs.

Każdy błąd (sieć, zły JSON, etykieta spoza listy) daje `nieznane` z pewnością 0 i metodą
`brak`: nigdy nie zgadujemy.

### `classify(text: str, llm: LLMClient | None=None, profile=None) -> Classification`

Tagowanie dokumentu.

0. Treść z poleceniem do asystenta (`looks_like_injection`): `nieznane`, metoda `podejrzane` (do przeglądu).
0b. Rachunek lub faktura, w której JA jestem wykonawcą/sprzedawcą (profil `/me`): `rachunek_dochod`.
1. Reguły: dokładnie jedna etykieta -> wynik z pewnością 1.0 (metoda `regula`).
2. W przeciwnym razie model (jeśli `llm` podany), podtyp z reguł tylko w obrębie etykiety modelu.
3. Bez modelu i bez jednoznacznej reguły: `nieznane`.
O skierowaniu do przeglądu (pewność < CONFIDENT) decyduje `ingest.plan_item`.

### `_label(typ: str) -> str` _(wewnętrzna)_

Nazwa typu dla człowieka (z mapy typów), w ostateczności sama etykieta.

### `review_reason(cls: Classification, text: str='') -> str`

Powód przeglądu po ludzku, bez sprzeczności między planem (z modelem) a przeglądem (bez modelu).

Model niepewny: `niepewny typ: model zgaduje „rachunek …” (pewność 11%)`. Bez modelu: `reguły nie rozpoznały typu` albo
`pasuje kilka typów: …` (gdy reguły wskazują więcej niż jeden). Tekst nie podaje "nieznane (0.00, brak)".

### `review_guess(text: str, profile=None) -> str | None`

Typ podpowiadany w przeglądzie (kursor startuje na nim; człowiek i tak wybiera): wynik reguł, pierwszy z kilku
pasujących typów albo "rachunek" dla dokumentu zatytułowanego rachunek/faktura. None = brak podpowiedzi.
