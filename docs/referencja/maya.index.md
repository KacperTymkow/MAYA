<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.index`

Plik: [`maya/index.py`](../../maya/index.py)

Indeks wyszukiwania: SQLite FTS5, trzymany LOKALNIE (nie na FAT32), w pełni odtwarzalny z kart.

Źródłem prawdy są karty. `rebuild()` zawsze buduje indeks od zera.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.cards`](maya.cards.md), [`maya.config`](maya.config.md), [`maya.extract`](maya.extract.md), [`maya.fields`](maya.fields.md), [`maya.period`](maya.period.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.ingest`](maya.ingest.md), [`maya.service`](maya.service.md), [`maya.tui`](maya.tui.md), [`scripts/eval.py`](scripts_eval.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `_YEAR_TAG` | `re.compile(r"^(?:19\|20)\d\d$")` | Tag roku w karcie (`2025`) i początek daty ISO. |
| `DB_ENV` | `"MAYA_INDEX_DB"` | Zmienna środowiskowa z ścieżką pliku indeksu. |
| `DEFAULT_DB` | `Path("~/.local/share/maya/index.sqlite").expanduser()` | Domyślny indeks: lokalnie w katalogu użytkownika (nigdy na FAT32). |
| `RESERVED_FILES` | `("ZASADY.md", "index.md", "log.md")` | Pliki .md, które nie są kartami dokumentów (OKF §3.1). |
| `SKIP_TOP` | `{"_wplyw", "_kontrahenci"}` | Katalogi główne archiwum, których karty nie trafiają do indeksu. |
| `STOPWORDS` | `{ "jaka", "jaki", "jakie", "jest", "mam", "moja", "moj", "moje", "gdzie", "czy", "ile", "kiedy", "co", "w", "…` | Słowa pytajne i spójniki (po fold()) pomijane w zapytaniu. |
| `SCHEMA_VERSION` | `6` | Wersja schematu indeksu (PRAGMA user_version); zmiana = indeks odbudowywany z kart. v3: koniec obowiązywania, v4: podtyp, v5: rok, v6: okres rozliczeniowy. |
| `VOWELS` | `frozenset("aeiouy")` | Samogłoski po fold(): tylko one mogą się różnić na końcu krótszego słowa (odmiana). |
| `RELATIVE_CUTOFF` | `0.3` | bm25 jest ujemny: zostaje wynik co najmniej 30% tak dobry jak najlepszy |
| `CANDIDATES` | `3` | Ile razy więcej kandydatów niż `k` pobieramy przed zawężaniem po kategoriach (`narrow`). |
| `MISSING_SHARE` | `0.5` | Gdy więcej niż ta część słów pytania nie występuje w ŻADNYM dokumencie i żadne słowo nie trafia w konkretną kategorię (tag, podtyp, kontrahent), pytanie dotyczy czegoś, czego archiwum nie ma ("umowa leasingu samochodu": nie ma "leasing" ani "samochód", a "umowę" to tylko ogólny typ), więc "Nie wiem" zamiast dokumentu dopasowanego jednym ogólnym słowem (D-42). Parafrazy przechodzą: "ile zapłaciłem za prąd w czerwcu" trafia w tag `prad`, choć "zapłaciłem" i "czerwcu" nie występują. |
| `LIST_NOISE` | `re.compile(r"^(wszystk\w*\|dokument\w*\|histori\w*\|papier\w*\|plik\w*\|list[aeyi]?\|wylistuj\w*)$")` | Słowa, które w pytaniu o listę nic nie zawężają ("pokaż wszystkie dokumenty z 2025" = wszystko z 2025), po fold(). |

## Klasy

### `RebuildReport`

_@dataclass_

Wynik przebudowy: liczba kart, karty uszkodzone i karty wskazujące nieistniejący plik.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `indexed` | `int` | `0` | liczba kart dodanych do indeksu |
| `broken_cards` | `list[str]` | `field(default_factory=list)` | karty, których nie da się odczytać |
| `orphans` | `list[str]` | `field(default_factory=list)` | karta bez pliku dokumentu |

### `Hit`

_@dataclass_

Jedno trafienie. `score` to bm25 z SQLite: im bardziej ujemny, tym lepsze dopasowanie.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `plik` | `str` | `—` | ścieżka względna dokumentu |
| `tytul` | `str` | `—` | tytuł karty (może być pusty w starych kartach) |
| `tagi` | `list[str]` | `—` | tagi z karty |
| `typ` | `str` | `—` | typ z karty |
| `kontrahent` | `str \| None` | `—` | slug kontrahenta z karty |
| `data_dokumentu` | `str \| None` | `—` | data ISO z karty |
| `streszczenie` | `str` | `—` | streszczenie z karty |
| `tekst` | `str` | `—` | pełny tekst dokumentu z indeksu |
| `score` | `float` | `—` | bm25: im bardziej ujemny, tym lepiej |
| `kontrahent_nazwa` | `str \| None` | `None` | pełna nazwa kontrahenta z karty (do wyświetlenia) |
| `obowiazuje_do` | `str \| None` | `None` | koniec obowiązywania lub gwarancji z karty (ISO); ważność liczy `maya.validity` |
| `podtyp` | `str \| None` | `None` | podtyp z karty (pole `kategoria`, np. telefon, auto) |
| `rok` | `int \| None` | `None` | rok dokumentu (`doc_year`): rok okresu albo daty; do filtrowania i sortowania list |

## Funkcje

### `db_path() -> Path`

Plik indeksu: MAYA_INDEX_DB albo ~/.local/share/maya/index.sqlite. Nigdy na dysku archiwum.

### `connect(path: Path | None=None, threads: bool=False) -> sqlite3.Connection`

Otwiera (i w razie potrzeby tworzy) bazę: `docs`, FTS5 `fts` o tych samych rowid i `meta`.

Indeks to pamięć podręczna odtwarzalna z kart: przy innej wersji schematu tabele są zakładane od
nowa, a w `meta` zapisywana jest flaga `needs_rebuild` (zob. `needs_rebuild`, `rebuild`).
`threads=True`: połączenia można używać z innego wątku niż ten, który je otworzył (interfejs pełnoekranowy pyta w wątku
roboczym, żeby ekran nie zamarzał); wołający odpowiada za to, żeby naraz korzystał z niego tylko jeden wątek.

### `needs_rebuild(con: sqlite3.Connection) -> bool`

Czy indeks został założony od nowa po zmianie schematu i czeka na przebudowę z kart.

### `known_hashes(con: sqlite3.Connection) -> dict[str, str]`

sha256 -> ścieżka względna wszystkich zaindeksowanych dokumentów (do wykrywania duplikatów).

### `doc_year(card: Card) -> int | None`

Rok dokumentu do filtrowania po czasie: tag roku z karty (rok okresu, którego dotyczy, np. PIT za 2025), a gdy go
brak, rok z `data_dokumentu`; None, gdy karta nie ma ani jednego (taki dokument nie trafia do pytań o zakres lat).

### `billing_period(card: Card, text: str) -> tuple[str | None, str | None]`

Okres rozliczeniowy do pytań o miesiąc: z karty, a gdy karta go nie ma (karty sprzed pola `okres_od`), z tekstu
dokumentu (`fields.find_billing_period`), więc stare karty nie muszą być przepisywane.

### `add(con: sqlite3.Connection, card: Card, text: str='') -> None`

Dodaje kartę i tekst dokumentu do indeksu (tagi i tytuł są wyszukiwalne). Pola FTS są po `fold()`,
separatory w ścieżce zamienione na spacje. Poprzedni wpis tego samego pliku lub hasha jest zastępowany.

### `rebuild(root: Path, con: sqlite3.Connection) -> RebuildReport`

Buduje indeks od zera ze wszystkich kart (`*.md`) w archiwum.

Pomija `_wplyw/`, `_kontrahenci/` i `ZASADY.md`. Karta trafia do indeksu tylko, gdy jej plik istnieje.

### `stem(word: str) -> str`

Prostacki stemming przez prefiks (słowo po `fold()`): dłuższe niż 5 znaków tracą do 2 ostatnich liter, pięcioznakowe
ostatnią ("umowy" -> "umow", żeby "jakie mam umowy" trafiało też w "umowa"); rdzeń ma najmniej 4 znaki.

### `query_terms(question: str) -> list[str]`

Tokeny zapytania bez słów pytajnych i bez słów jednoznakowych ("u" z "wizyta u dentysty" trafiało w "urząd").

Słowa dwuznakowe ("oc", "tv", "37") zostają, ale `search` szuka ich dokładnie, nie jako prefiksu.

### `_forms(word: str) -> set[str]` _(wewnętrzna)_

Słowo i jego postać bez ruchomego "e" ("rachunek" -> "rachunk", "podatek" -> "podatk"), żeby "rachunki" i
"rachunków" pasowały do "rachunek".

### `_similar_form(word: str, category: str) -> bool` _(wewnętrzna)_

Jedna para postaci (zob. `_similar`): wspólny początek i różnica tylko w samogłoskowej końcówce krótszego słowa.

### `_similar(word: str, category: str) -> bool` _(wewnętrzna)_

Czy słowo z pytania to ta sama kategoria mimo polskiej odmiany: wspólny początek co najmniej długości
krótszego słowa minus 1 (min. 3 znaki), a reszta krótszego słowa to samogłoska; długości różne najwyżej o 2:
"polise"~"polisa", "gwarancje"~"gwarancja", "auta"~"auto", "rachunki"~"rachunek" (ruchome "e", `_forms`). Spółgłoska
na końcu to inne słowo ("prad" to nie "praca"). Krótkie słowa i liczby (lata: "2025" to nie "2026") tylko dokładnie.

### `hit_categories(hit: 'Hit', with_type: bool=True) -> set[str]`

Kategorie trafienia do zawężania: tagi, części typu ("umowa", "najmu"), podtyp i części sluga kontrahenta (po `fold()`).

`with_type=False`: bez części typu, czyli tylko kategorie konkretne (ogólne "umowa" pasuje do każdej umowy).

### `_hits_specific_category(question: str, hits: list['Hit']) -> bool` _(wewnętrzna)_

Czy któreś słowo pytania trafia w konkretną kategorię trafień (tag, podtyp, kontrahent), a nie tylko w ogólny typ.

### `narrow(question: str, hits: list['Hit']) -> list['Hit']`

Zawężanie po kategoriach (TagRAG): słowa z pytania, które są tagiem, typem, podtypem albo kontrahentem któregoś
trafienia, wybierają dokumenty pasujące do największej ich liczby; kolejność bm25 zostaje.

Gdy żadne słowo pytania nie jest kategorią, trafienia wracają bez zmian. Przykład: "umowa na telefon" zostawia umowę
z tagiem `telefon`, a odrzuca umowę najmu i umowę zlecenia, które pasowały tylko słowem "umowa".

### `_hits(rows) -> list[Hit]` _(wewnętrzna)_

Wiersze z tabeli `docs` (z kolumną `score`) -> trafienia.

### `chronological(hits: list[Hit]) -> list[Hit]`

Trafienia od najstarszego: rok dokumentu, data, ścieżka (dokumenty bez roku na początku).

### `period_filter(period: Period | None) -> tuple[str, list]`

Warunek SQL (dopisywany po `AND`) i parametry dla przedziału czasu: lata po kolumnie `rok`, a przy miesiącach
nakładanie się okresu rozliczeniowego (bez okresu: data dokumentu) z dniami przedziału.

### `search(con: sqlite3.Connection, question: str, k: int=5, period: Period | None=None, listing: bool=False) -> list[Hit]`

Wyszukiwanie pełnotekstowe, opcjonalnie zawężone do lat i w trybie listy.

Tokeny pytania bez słów pytajnych (`query_terms`) jako prefiksy łączone OR (dwuznakowe dokładnie); ranking bm25
z wagami kolumn: typ 4, kontrahent 6, plik 3, tagi 3, tytuł 4, streszczenie 2, tekst 1. Trafienia słabsze niż
`RELATIVE_CUTOFF` najlepszego są odrzucane, a z reszty (do `CANDIDATES` razy `k`) `narrow` zostawia te, które
pasują do kategorii z pytania (tagi, typ, podtyp, kontrahent). Gdy większość słów pytania (`MISSING_SHARE`) nie
występuje w żadnym dokumencie, a żadne nie trafia w konkretną kategorię, wynik jest pusty ("Nie wiem").

`period`: tylko dokumenty, których rok (`doc_year`) leży w przedziale, a przy miesiącach te, których okres
rozliczeniowy albo data wypada w tych dniach (`period_filter`); określenie czasu ma już być usunięte z pytania
(`maya.period.parse_period`). Samo określenie czasu bez innych słów = wszystkie dokumenty z tych lat.
`listing` (pytanie o listę, np. "historia rachunków za prąd z 5 lat"): wszystkie pasujące dokumenty od najstarszego,
bez limitu `k` i bez odcinania słabszych trafień (zawęża tylko `narrow`); słowa `LIST_NOISE` nie są szukane.

### `main(argv: list[str] | None=None) -> int`

CLI: `python -m maya.index rebuild [--root] [--db]`.
