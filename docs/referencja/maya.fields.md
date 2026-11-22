<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.fields`

Plik: [`maya/fields.py`](../../maya/fields.py)

Heurystyczna ekstrakcja pól: data dokumentu, kontrahent, okres obowiązywania, okres rozliczeniowy.

To celowo proste wzorce. Wynik zawsze trafia do karty z oznaczoną pewnością, a brak
daty/kontrahenta kieruje dokument do przeglądu. Wzorce dopracujemy na prawdziwych dokumentach.

**Importuje:** [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.classify`](maya.classify.md), [`maya.diagnoza`](maya.diagnoza.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.migrate`](maya.migrate.md), [`maya.period`](maya.period.md), [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `_MONTHS` | `{ "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6, "lipca": 7, "sierpnia": 8, …` | Polskie nazwy miesięcy w dopełniaczu (po fold()) -> numer. |
| `_ISO` | `re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")` | Data RRRR-MM-DD. |
| `_DOT` | `re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(20\d{2})\b")` | Data DD.MM.RRRR. |
| `_WORDS` | `re.compile(r"\b(\d{1,2})\s+(" + "\|".join(_MONTHS) + r")\s+(20\d{2})\b")` | Data słownie: '12 marca 2026'. |
| `_ROLE` | `re.compile( r"^(?:dane\s+)?(?P<role>zleceniodaw\w*\|zleceniobiorc\w*\|wykonawc\w*\|zamawiajac\w*\|wynajmujac\w*\|n…` | Linia 'Rola: Nazwa' (Zleceniodawca:, Dane Wykonawcy:, Ubezpieczyciel:, Bank: …) na tekście po fold(). |
| `INCOME_ROLES` | `("wykonawc", "sprzedawc", "zleceniobiorc", "wystawc", "wynajmujac", "operator")` | początki słów po fold() |
| `EXPENSE_ROLES` | `("zamawiajac", "nabywc", "zleceniodaw", "najemc", "odbiorc", "ubezpieczajac", "abonent")` | Role płacącego (początki słów po fold()). |
| `_BETWEEN` | `re.compile(r"\bmiedzy\s+(.+?)\s+(?:a\|i)\s", re.I)` | 'zawarta między X a Y': X to kontrahent. |
| `_LEGAL` | `re.compile( r"\b(sp\.?\s*z\s*o\.?\s*o\.?\|s\.?\s*a\.?\|spolka akcyjna\|sp\.?\s*k\.?\|sp\.?\s*j\.?\|" r"uab\|gmbh\|lt…` | Formy prawne (polskie i zagraniczne: UAB, GmbH, Ltd, LLC, ...) usuwane ze sluga kontrahenta, razem z resztą nazwy po nich. |
| `_ROMAN` | `{"i": 1, "ii": 2, "iii": 3, "iv": 4}` | Kwartały zapisane cyframi rzymskimi. |
| `_QUARTER` | `( re.compile(r"\b(iv\|iii\|ii\|i)\s*kwartal\w*\s*(20\d{2})"), re.compile(r"\b([1-4])\s*kwartal\w*\s*(20\d{2})"),…` | 'II kwartał 2026', '2 kwartał 2026', 'Q2 2026'. |
| `_TAX_YEAR` | `re.compile(r"(?:w roku podatkowym\|za rok(?: podatkowy)?\|za)\s*(20\d{2})")` | 'w roku podatkowym 2025', 'za rok 2025', 'za 2025'. |
| `_TERM` | `re.compile(r"\bna\s+(?:czas\s+okreslony\s+\|okres\s+)?(\d{1,2})\s*(miesi\w*\|lat\w*\|rok\w*)\s*,?\s*(?:licz\w*\s…` | Umowa na czas określony: 'na czas określony 24 miesięcy od dnia 01.03.2026', 'na okres 2 lat, licząc od 2026-03-01' (po fold()). |
| `_BILLING` | `re.compile(r"rozlicz\w*[^.\n]{0,60}?\bokres\w*\|\bokres\w*\s+rozlicz\w*\|\bza\s+okres\w*")` | Zapowiedź okresu rozliczeniowego (po fold()): 'rozliczenie za energię w okresie', 'okres rozliczeniowy:', 'za okres'. |
| `_FOR_MONTH` | `re.compile(r"(?:\bza\|\bokres\w*:?)\s+(?:miesiac\s+)?(" + "\|".join(sorted(MONTH_FORMS, key=len, reverse=True))…` | Rachunek za miesiąc: 'za czerwiec 2026', 'za miesiąc wrzesień 2026', 'w okresie lipiec 2026' (po fold()). |
| `_ADDRESS` | `re.compile(r",\s*(?:ul\.\|al\.\|os\.\|pl\.\|\d{2}-\d{3}\b)", re.I)` | Początek adresu po nazwie strony ("Telekom S.A., ul. Polna 1, 00-001 Warszawa"): nazwa kończy się przed nim. |
| `_WARRANTY` | `re.compile(r"gwarancj\w*[^.\n]{0,60}?(\d{1,2})\s*(miesi\w*\|lat\w*\|rok\w*)")` | Gwarancja z okresem: 'gwarancja 24 miesiące', 'gwarancja na 2 lata' (tekst po fold()). |

## Funkcje

### `_valid(y: int, m: int, d: int) -> str | None` _(wewnętrzna)_

Data ISO albo None, gdy dzień lub miesiąc są niepoprawne (np. 31.02).

### `find_dates(text: str) -> list[str]`

Wszystkie rozpoznane daty (ISO) w kolejności występowania w tekście.

### `find_quarter(text: str) -> tuple[int, int] | None`

(rok, kwartał) z opisu okresu, np. 'II kwartał 2026' albo 'Q2 2026'.

### `find_tax_year(text: str) -> int | None`

Rok podatkowy z fraz 'w roku podatkowym 2025', 'za rok 2025', 'za 2025'.

### `find_document_date(text: str) -> str | None`

Data dokumentu. Dla maila: nagłówek Date. W pozostałych: pierwsza data w tekście.

### `find_valid_until(text: str) -> str | None`

Data końca obowiązywania: z fraz 'obowiązuje do', 'do dnia', 'ważna do', z zakresu
'od <data> do <data>' (np. "Okres ubezpieczenia: od 2026-05-01 do 2027-04-30"), wtedy druga data,
albo z okresu umowy 'na czas określony 24 miesięcy od dnia <data>' (początek + okres; tylko gdy data
początku jest podana wprost, bez zgadywania daty aktywacji).

### `month_end(year: int, month: int) -> date`

Ostatni dzień miesiąca.

### `find_billing_period(text: str) -> tuple[str, str] | None`

Okres, którego dotyczy rachunek (ISO od, do): dwie daty po zapowiedzi okresu ("Rozliczenie za energię w okresie
01.06.2026–30.06.2026") albo miesiąc ("za czerwiec 2026", "w okresie lipiec 2026"). Służy pytaniom "w czerwcu": rachunek za czerwiec wystawiony
5 lipca dotyczy czerwca. None, gdy dokument okresu nie podaje (wtedy liczy się data dokumentu).
Okres obowiązywania umowy ("od … do …") to coś innego: `find_valid_until`.

### `find_party_roles(text: str) -> list[tuple[str, str]]`

Strony dokumentu jako pary (rola po `fold()`, nazwa) z linii "Rola: Nazwa" (Wykonawca, Zamawiający, Bank, ...).

Gdy po dwukropku nic nie ma (tak wychodzą tabele z PDF), nazwą jest najbliższa niepusta linia z następnych trzech.
Adres po przecinku (`, ul. …`, `, 00-001 …`) jest odcinany. Ta sama nazwa nie występuje dwa razy.

### `find_parties(text: str) -> list[str]`

Same nazwy stron dokumentu (zob. `find_party_roles`).

### `my_direction(text: str, profile) -> str | None`

Kierunek pieniędzy z mojej roli w dokumencie: `dochod` (jestem wykonawcą, sprzedawcą...), `wydatek`
(zamawiającym, nabywcą...) albo None (brak profilu, nie ma mnie wśród stron albo rola neutralna).

### `find_counterparty(text: str, profile=None) -> str | None`

Nazwa kontrahenta (jako tekst) albo None. Maile: nagłówek From.

Strony dokumentu pochodzą z `find_parties`. Z profilem właściciela (`maya.profile.Profile`) kontrahentem jest
pierwsza strona, która NIE jest mną. Bez profilu: jedyna strona; przy dwóch i więcej stronach nie zgadujemy
(zwracamy None, bo pierwsza mogłaby być właścicielem), zob. `needs_profile`.

### `needs_profile(text: str, profile=None) -> bool`

Czy dokument ma kilka stron, a Maya nie wie, kim jest właściciel (więc nie wybiera kontrahenta).

### `counterparty_slug(name: str) -> str`

Nazwa kontrahenta -> slug do nazw plików i kart: bez polskich znaków i form prawnych
(sp. z o.o., S.A., sp.k., sp.j.).

### `add_months(day: str, months: int) -> str | None`

Data ISO przesunięta o `months` miesięcy (dzień ucinany do długości miesiąca); None dla błędnej daty.

### `find_warranty_end(text: str, purchase_date: str | None) -> str | None`

Koniec gwarancji: data podana wprost ("gwarancja do ...") albo data zakupu + okres z tekstu
("gwarancja 24 miesiące", "gwarancja na 2 lata"). Bez wzmianki o okresie nic nie zakładamy (None).
