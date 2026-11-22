<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.cards`

Plik: [`maya/cards.py`](../../maya/cards.py)

Karty dokumentów w formacie OKF v0.2 (Open Knowledge Format, Google Cloud).

Karta to plik Markdown obok dokumentu: nagłówek YAML (metadane) + treść. Pola OKF: `type` (jedyne
obowiązkowe), `title`, `description`, `resource`, `tags`, `generated`, `verified`, `status`, `stale_after`.
Pola własne Mayi (kontrahent, data_dokumentu, sha256, …) są dozwolone przez specyfikację, nieznane pola
są zachowywane przy odczycie i zapisie. Powiązania to zwykłe linki markdown w treści (sekcja
"Powiązania"). Specyfikacja i różnice względem starych kart: docs/03-formaty-danych.md, decyzja D-23.

**Importuje:** —  
**Używany przez:** [`maya.diagnoza`](maya.diagnoza.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.migrate`](maya.migrate.md), [`maya.okf`](maya.okf.md), [`scripts/eval.py`](scripts_eval.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `FRONT` | `"---"` | Separator nagłówka YAML w karcie. |
| `OKF_VERSION` | `"0.2"` | Wersja specyfikacji OKF, według której zapisujemy karty. |
| `OKF_STATUSES` | `("draft", "stable", "deprecated")` | Dozwolone wartości pola `status` w OKF v0.2. |
| `ENUM_PEWNOSC` | `("reczna", "regula", "model", "niepewna")` | Dozwolone wartości pola `pewnosc_ekstrakcji`. |
| `LINKS_HEADING` | `"## Powiązania"` | Sekcja z linkami generowana z pól karty (przy odczycie pomijana). |
| `KONTRAHENCI_DIR` | `"_kontrahenci"` | Katalog kart kontrahentów w archiwum. |
| `_OKF_KEYS` | `("type", "title", "description", "resource", "tags", "generated", "verified", "status", "stale_after")` | Klucze nagłówka, które mają własne pole w `Card` (reszta trafia do `Card.extra` i jest zachowywana). |
| `_OWN_KEYS` | `("sha256", "zrodlo", "pewnosc_ekstrakcji", "kontrahent", "kontrahent_nazwa", "kategoria", "data_dokumentu", "…` | Własne klucze Mayi (rozszerzenia OKF), każdy ma pole w `Card`. |

## Klasy

### `CardError(ValueError)`


Karty nie da się odczytać: brak nagłówka YAML, błędny YAML albo brak pól wymaganych.

### `Card`

_@dataclass_

Karta dokumentu: metadane (nagłówek YAML OKF) i streszczenie (treść pod nagłówkiem).

Wymagane: `type`, `plik` (ścieżka WZGLĘDNA, w YAML jako `resource: /plik`), `sha256`, `zrodlo`,
`pewnosc_ekstrakcji`. Pozostałe pola są opcjonalne. `streszczenie` nie bierze udziału w porównaniach.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `type` | `str` | `—` | typ dokumentu = etykieta z routing.LABELS (np. polisa, pit); w OKF pole `type` |
| `plik` | `str` | `—` | ścieżka WZGLĘDNA względem korzenia archiwum, bez wiodącego `/` (w OKF: `resource`) |
| `sha256` | `str` | `—` | SHA-256 pliku dokumentu (wykrywanie duplikatów, kontrola integralności) |
| `zrodlo` | `str` | `—` | skąd przyszedł dokument, np. 'wpływ: scan_0012.txt' albo 'plik: polisa.pdf' |
| `pewnosc_ekstrakcji` | `str` | `—` | kto ustalił metadane: reczna \| regula \| model \| niepewna |
| `title` | `str` | `""` | OKF: nazwa do wyświetlania, np. "Polisa auto, PZU S.A., 2026-04-20" |
| `description` | `str` | `""` | OKF: jednolinijkowy opis |
| `tags` | `list[str]` | `field(default_factory=list)` | OKF: tagi ze słownika zamkniętego (maya/tags.py) |
| `generated` | `dict \| None` | `None` | OKF: {by: aktor, at: czas} ostatniej istotnej zmiany treści karty |
| `verified` | `list[dict] \| None` | `None` | OKF: lista {by, at} zdarzeń weryfikacji (human: = człowiek) |
| `status` | `str \| None` | `None` | OKF: draft \| stable \| deprecated; brak = stable (karta automatu = draft) |
| `stale_after` | `str \| None` | `None` | OKF: chwila (ISO z offsetem), po której treść uznajemy za nieaktualną |
| `kontrahent` | `str \| None` | `None` | slug kontrahenta (np. pzu); link do karty w sekcji Powiązania |
| `kontrahent_nazwa` | `str \| None` | `None` | nazwa kontrahenta z dokumentu (np. "PZU S.A.") |
| `kategoria` | `str \| None` | `None` | podtyp, np. PIT-37, auto, prad |
| `data_dokumentu` | `str \| None` | `None` | data dokumentu (ISO), z treści albo nagłówka maila |
| `obowiazuje_do` | `str \| None` | `None` | koniec obowiązywania (ISO), jeśli znaleziony w treści |
| `okres_od` | `str \| None` | `None` | początek okresu rozliczeniowego (ISO), np. rachunek za czerwiec: 2026-06-01 |
| `okres_do` | `str \| None` | `None` | koniec okresu rozliczeniowego (ISO), np. 2026-06-30 |
| `aktywnosc` | `str` | `"aktywna"` | aktywna \| nieaktywna (nieaktywne trafiają do 99_Archiwum_nieaktywne/) |
| `podpis_cyfrowy` | `str` | `"nieznane"` | tak (zweryfikowany) \| nie \| nieznane; na razie zawsze nieznane |
| `pewnosc_tagowania` | `float \| None` | `None` | pewność klasyfikacji 0..1 (reguła i ręczna = 1.0) |
| `extra` | `dict` | `field(default_factory=dict)` | nieznane klucze nagłówka, zachowywane przy zapisie |
| `streszczenie` | `str` | `field(default="", compare=False)` | treść pod nagłówkiem: początek tekstu dokumentu albo opis z przeglądu |

#### `Card.trust_tier(self) -> str`

Poziom zaufania wg OKF §5.3: `unverified`, `machine-confirmed` albo `human-reviewed`.

#### `Card.links_section(self) -> str`

Sekcja "Powiązania": zwykłe linki markdown (ścieżki względem korzenia archiwum, z `/`).

#### `Card.to_markdown(self) -> str`

Serializuje kartę: nagłówek OKF (kolejność stała, puste pola pomijane), streszczenie, Powiązania.

#### `@classmethod Card.from_markdown(cls, text: str) -> 'Card'`

Parsuje kartę. Przyjmuje też stary format (`plik:`, `kontrahent: "[[slug]]"`, `status: aktywna`).

Nieznane klucze trafiają do `extra`; sekcja "Powiązania" jest pomijana (generowana z pól).
Rzuca `CardError` (brak nagłówka, zły YAML, brak `type`, ścieżki albo `sha256`).

## Funkcje

### `producer() -> str`

Aktor "producent" wg konwencji OKF (`<producent>/<wersja>`), np. `maya/0.1.0`.

### `human_actor() -> str`

Aktor "człowiek" wg OKF (`human:<id>`): `MAYA_USER` albo nazwa użytkownika systemu.

### `now_iso() -> str`

Bieżąca chwila w ISO 8601 z przesunięciem strefy, jak wymaga OKF (np. 2026-10-17T20:10:00+02:00).

### `end_of_day(day: str | None) -> str | None`

Data `RRRR-MM-DD` -> koniec tego dnia (23:59:59, strefa lokalna) w ISO 8601; None dla braku lub błędu.

### `_iso(value)` _(wewnętrzna)_

Wartość YAML-a na tekst ISO (YAML zamienia niezacytowane daty na obiekty date/datetime).

### `_actor_entry(entry) -> dict` _(wewnętrzna)_

Wpis `generated`/`verified` ({by, at}) ze znormalizowanymi datami.

### `read_card(path: Path) -> Card`

Czyta kartę z pliku (UTF-8). Rzuca `CardError` albo `OSError`.
