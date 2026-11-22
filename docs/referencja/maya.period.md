<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.period`

Plik: [`maya/period.py`](../../maya/period.py)

Zakres lat z pytania ("z ostatnich 5 lat", "w zeszłym roku", "od 2021 do 2025", "za 2025"), liczony regułami, bez modelu.

Wynik to przedział lat włącznie (`Period`) i pytanie bez tych słów (reszta trafia do wyszukiwania pełnotekstowego). Rok
dokumentu to rok okresu, którego dotyczy (PIT za 2025 złożony w 2026 to 2025), a gdy go brak, rok daty dokumentu
(zob. `maya.index.doc_year`). Model nie liczy dat (CLAUDE.md: lokalny model zawodzi na datach), więc robi to kod.

Zasady (rok bieżący = R):
- "ostatnie N lat", "N ostatnich lat", "z N lat", "przez N lat", "N lat wstecz": N lat kalendarzowych razem z bieżącym, czyli R-N+1..R;
- "ostatni rok", "w ostatnim roku": R-1..R (ostatnie 12 miesięcy zahaczają o dwa lata kalendarzowe);
- "w tym roku", "tegoroczne": R; "w zeszłym roku", "ubiegłoroczne": R-1;
- "od 2021 do 2025", "2021-2025", "w latach 2021–2025": przedział; "od 2021": 2021..R;
- sam rok ("za 2025", "z 2025 r."): ten rok; kilka lat w pytaniu: od najmniejszego do największego;
- miesiąc ("w czerwcu", "za czerwiec 2025"): bez roku ostatni taki miesiąc, który już był; "w tym/zeszłym miesiącu",
  "z ostatnich 3 miesięcy" (razem z bieżącym), "od marca do czerwca". Dokument pasuje, gdy jego okres rozliczeniowy
  (rachunek za czerwiec wystawiony 5 lipca), a bez okresu data dokumentu, wypada w tych dniach.

**Importuje:** [`maya.fields`](maya.fields.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.index`](maya.index.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `NUMBERS` | `{ "dwa": 2, "dwoch": 2, "dwu": 2, "trzy": 3, "trzech": 3, "cztery": 4, "czterech": 4, "piec": 5, "pieciu": 5,…` | Liczebniki słownie (po fold()) w "ostatnich pięciu lat"; cyfry obsługuje wyrażenie regularne. |
| `_N` | `r"(\d{1,2}\|" + "\|".join(sorted(NUMBERS, key=len, reverse=True)) + r")"` | Liczba lat: cyfry albo słownie. |
| `_BEFORE` | `r"(?<![\d./-])"` | Przed rokiem nie stoi cyfra ani separator daty (to nie fragment 20.04.2026 ani numeru). |
| `_AFTER` | `r"(?!\d\|[-./]\d)"` | Po roku nie stoi cyfra ani separator z cyfrą (to nie początek daty 2026-04-20). |
| `_Y` | `r"((?:19\|20)\d\d)"` | Rok 1900-2099 (grupa). |
| `_YEAR` | `_BEFORE + _Y + _AFTER` | Samodzielny rok. |
| `_PREP` | `r"(?:(?:w\s+ciagu\|przez\|w\|z\|ze\|za\|od\|na\|dla)\s+)?"` | Przyimek przed określeniem czasu (usuwany razem z nim). |
| `_YEAR_WORD` | `r"(?:\s*r\b\.?\|\s+roku\b\|\s+rok\b)?"` | "2025 r.", "2025 roku" po roku. |
| `_M` | `r"\b(" + "\|".join(sorted(MONTH_FORMS, key=len, reverse=True)) + r")\b"` | Nazwa miesiąca w dowolnym przypadku (grupa). |
| `_MY` | `_M + r"(?:\s+" + _Y + _AFTER + _YEAR_WORD + r")?"` | Miesiąc z opcjonalnym rokiem: "czerwca", "czerwiec 2025". |
| `PATTERNS` | `[ ("miesiace_n", re.compile(_PREP + r"(?:ostatni\w*\s+" + _N + r"\|" + _N + r"\s+ostatni\w*)\s+miesi\w*\b")), …` | Wzorce w kolejności sprawdzania (tekst po fold()); dopasowany fragment jest zastępowany spacją, żeby następne go nie łapały. Każdy wzorzec ma nazwę rodzaju, z której `_span` liczy przedział dat. Miesiące są przed latami, żeby "czerwiec 2025" było miesiącem, a nie całym rokiem. |

## Klasy

### `Period`

_@dataclass(frozen=True)_

Przedział czasu, o który pyta człowiek: lata włącznie (np. 2022..2026), a przy pytaniu o miesiące także dni.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `od` | `int` | `—` | pierwszy rok przedziału |
| `do` | `int` | `—` | ostatni rok przedziału (włącznie) |
| `dni` | `tuple[str, str] \| None` | `None` | przy miesiącach: pierwszy i ostatni dzień (ISO); None = całe lata |

#### `Period.years(self) -> int`

Liczba lat w przedziale (2024..2026 = 3).

#### `Period.is_range(self) -> bool`

Czy to więcej niż jeden rok albo (przy miesiącach) więcej niż jeden miesiąc: wtedy pytanie dotyczy listy.

#### `Period.phrase(self) -> str`

Przedział w zdaniu odpowiedzi: "z roku 2025", "z lat 2022–2026", "z czerwca 2026", "od kwietnia 2026 do
czerwca 2026".

## Funkcje

### `_number(token: str) -> int` _(wewnętrzna)_

Liczba lat albo miesięcy z cyfr albo słownie ("5", "pieciu").

### `_month(year: int, month: int) -> tuple[date, date]` _(wewnętrzna)_

Pierwszy i ostatni dzień miesiąca; miesiąc spoza 1..12 jest przenoszony na sąsiedni rok (0 = grudzień poprzedniego).

### `_recent(month: int, year: str | None, today: date) -> int` _(wewnętrzna)_

Rok miesiąca bez roku w pytaniu: ostatni taki miesiąc, który już był ("w czerwcu" w marcu = czerwiec zeszłego roku).

### `_span(kind: str, m: re.Match, today: date) -> tuple[date, date, bool] | None` _(wewnętrzna)_

(od, do, czy z dokładnością do miesięcy) dla dopasowania wzorca danego rodzaju; None, gdy liczba jest bez sensu
(0 lat, rok z przyszłości).

### `parse_period(question: str, today: date | None=None) -> tuple[Period | None, str]`

Pytanie -> (przedział czasu albo None, pytanie bez określeń czasu, po fold()).

Gdy w pytaniu nie ma określenia czasu, zwraca (None, pytanie po fold()) i nic się nie zmienia w wyszukiwaniu.
Kilka określeń w pytaniu: od najwcześniejszego do najpóźniejszego; gdy któreś dotyczy miesięcy, wynik ma dni (`dni`).
`today`: dzisiejsza data (domyślnie `date.today()`; testy podają stałą).
