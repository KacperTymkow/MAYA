<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.diagnoza`

Plik: [`maya/diagnoza.py`](../../maya/diagnoza.py)

Diagnostyka jednego pliku: co Maya robi z dokumentem krok po kroku (tylko odczyt, nic nie zapisuje).

Służy do oceny, jak radzi sobie model i reguły na konkretnym dokumencie (np. prawdziwym PDF-ie): odczyt
tekstu, polecenia w treści, reguły, **osobno wynik modelu**, pola, tagi, werdykt potoku i (opcjonalnie)
werdykt potoku. Pytania zadaje się dopiero po wgraniu i otagowaniu dokumentu (nie ma pytań do pliku spoza archiwum). Podgląd tekstu maskuje identyfikatory osobiste (PESEL, NIP, konta, e-maile, telefony). Tryb `bez_tresci` ukrywa treść i wartości (zostają struktura,
etykiety i liczby), żeby wynik dało się bezpiecznie wkleić poza komputer.
Uruchamianie: `/check PLIK` w Mayi albo `python -m maya.diagnoza PLIK`.

**Importuje:** [`maya.cards`](maya.cards.md), [`maya.classify`](maya.classify.md), [`maya.config`](maya.config.md), [`maya.extract`](maya.extract.md), [`maya.fields`](maya.fields.md), [`maya.ingest`](maya.ingest.md), [`maya.llm`](maya.llm.md), [`maya.profile`](maya.profile.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `NO_ARCHIVE` | `Path("/nieistniejace-archiwum-diagnoza")` | Korzeń "zerowy": plan bez archiwum (nic nie istnieje, nic się nie zapisze). |
| `HIDDEN` | `"<ukryte>"` | Zamiennik wartości w trybie bez treści. |
| `_PII` | `( (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<e-mail>"), (re.compile(r"\b(?:PL)?\s?\d{2}(?:[ -]?\d{4}){6}…` | Identyfikatory osobiste maskowane w podglądzie tekstu: (wzorzec, zamiennik). Kolejność ma znaczenie. |

## Klasy

### `Diagnosis`

_@dataclass_

Wynik diagnostyki jednego pliku (surowe dane; wyświetlanie: `render`).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `path` | `Path` | `—` | badany plik |
| `size` | `int` | `—` | rozmiar w bajtach |
| `sha256` | `str` | `—` | hash pliku |
| `text` | `str` | `""` | wyciągnięty tekst (pusty przy błędzie albo skanie) |
| `pdf` | `PdfText \| None` | `None` | szczegóły czytania PDF (strony, pominięcia, szyfrowanie) |
| `extract_error` | `str` | `""` | powód, dla którego tekstu nie ma albo jest nieużyteczny |
| `injection` | `bool` | `False` | polecenie do asystenta w treści |
| `rules` | `list[tuple[str, str \| None]]` | `field(default_factory=list)` | pasujące reguły (etykieta, podtyp) |
| `model` | `Classification \| None` | `None` | sam model, niezależnie od reguł |
| `model_seconds` | `float` | `0.0` | czas klasyfikacji modelem |
| `item` | `Item \| None` | `None` | werdykt całego potoku (plan bez archiwum) |
| `found` | `dict` | `field(default_factory=dict)` | pola znalezione w tekście (data, kontrahent, okres, koniec) |

## Funkcje

### `diagnose(path: Path, llm: LLMClient | None) -> Diagnosis`

Diagnoza pliku. Model jest wołany osobno (nawet gdy reguły rozstrzygają), żeby było widać jego jakość.

### `_pl(value: float, digits: int=2) -> str` _(wewnętrzna)_

Liczba z przecinkiem dziesiętnym (polski zapis).

### `render(d: Diagnosis, mask: bool=False) -> list[tuple[str, str]]`

Diagnoza jako wiersze (krok, wynik) do tabeli. `mask`: bez treści i wartości (struktura i liczby zostają).

### `redact_identifiers(text: str) -> str`

Maskuje PESEL, NIP, numery kont, e-maile i telefony (podgląd tekstu nie powinien ich ujawniać).

### `excerpt(d: Diagnosis, n: int=700, full: bool=False) -> str`

Początek tekstu (spłaszczony, bez znaków sterujących, z zamaskowanymi identyfikatorami) do podglądu.

`full=True` pokazuje wszystko (bez maskowania). Pusty, gdy tekstu brak.

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.diagnoza PLIK [--bez-tresci] [--no-model]`. Kod 2: brak pliku.
