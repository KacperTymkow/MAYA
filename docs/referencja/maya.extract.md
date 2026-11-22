<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.extract`

Plik: [`maya/extract.py`](../../maya/extract.py)

Ekstrakcja tekstu z plików wpływu (txt, md, eml, PDF). Pracuje na bajtach w pamięci, oryginału nie zmienia.

PDF czytamy biblioteką pypdf (tylko warstwa tekstowa; skany wymagają OCR, M-029). Pliki z zewnątrz są
traktowane jak niezaufane: limity stron, rozmiaru strumienia strony i długości tekstu chronią pamięć
(dokumentacja pypdf ostrzega, że jedna strona potrafi zająć wiele GB RAM-u).

**Importuje:** —  
**Używany przez:** [`maya.diagnoza`](maya.diagnoza.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.migrate`](maya.migrate.md), [`maya.tui`](maya.tui.md), [`scripts/eval.py`](scripts_eval.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `SUPPORTED` | `{".txt", ".md", ".eml", ".pdf"}` | Formaty, z których umiemy czytać tekst. |
| `MAX_PDF_PAGES` | `30` | Ile pierwszych stron PDF czytamy (PIT, polisa, umowa mieszczą się w kilku). |
| `MAX_PAGE_STREAM` | `5 * 1024 * 1024` | Strona z większym strumieniem treści jest pomijana (ochrona pamięci). |
| `MAX_PDF_CHARS` | `200_000` | Tekst z PDF dłuższy niż to jest ucinany. |
| `_CID` | `re.compile(r"\(cid:\d+\)")` | Znak bez mapowania Unicode w PDF: "(cid:123)" zamiast litery. |

## Klasy

### `UnsupportedFormat(ValueError)`


Format albo plik, z którego nie umiemy czytać tekstu (np. uszkodzony PDF, PDF zaszyfrowany hasłem).

### `PdfText`

_@dataclass(frozen=True)_

Wynik czytania PDF: tekst i dane do diagnostyki (strony, pominięcia, szyfrowanie).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `text` | `str` | `—` | tekst ze stron (po NFC, bez znaków NUL), ucięty do MAX_PDF_CHARS |
| `pages` | `int` | `—` | liczba stron w pliku |
| `pages_read` | `int` | `—` | ile stron faktycznie przeczytano (limit MAX_PDF_PAGES) |
| `pages_skipped` | `int` | `—` | strony pominięte (za duży strumień treści albo błąd odczytu) |
| `encrypted` | `bool` | `—` | plik był zaszyfrowany (otwarty pustym hasłem użytkownika) |

## Funkcje

### `_decode(raw: bytes) -> str` _(wewnętrzna)_

Bajty -> tekst: UTF-8, potem cp1250 (polskie eksporty), w ostateczności UTF-8 z zamianą.

### `_strip_html(html: str) -> str` _(wewnętrzna)_

Bardzo prosty HTML -> tekst (usuwa znaczniki, zwija białe znaki). Tylko do ekstrakcji.

### `_extract_eml(raw: bytes) -> str` _(wewnętrzna)_

Mail .eml -> nagłówki From/To/Date/Subject, treść (preferowany text/plain) i nazwy załączników.

### `looks_garbled(text: str) -> bool`

Czy tekst z PDF wygląda na nieczytelny (brak mapowania znaków: `(cid:123)`, krzaki, znaki zastępcze).

Dotyczy tekstów dłuższych niż 100 znaków; krótkie uznajemy za czytelne.

### `read_pdf(raw: bytes) -> PdfText`

Tekst z bajtów PDF z limitami; `UnsupportedFormat` dla uszkodzonego pliku i szyfrowania hasłem.

PDF zaszyfrowany tylko hasłem właściciela (częste w dokumentach z banków i urzędów) otwiera się
pustym hasłem użytkownika. Zbyt ciężkie strony (strumień > MAX_PAGE_STREAM) i strony, których nie da się
odczytać, są pomijane i liczone w `pages_skipped`. Skan bez warstwy tekstowej daje pusty `text`.

### `extract_text(path: Path) -> str`

Tekst pliku w formacie z SUPPORTED. Rzuca `UnsupportedFormat`. Pliku nie modyfikuje.

PDF z nieczytelnym tekstem (zob. `looks_garbled`) jest odrzucany z czytelnym powodem, żeby nie
klasyfikować krzaków; skan bez warstwy tekstowej daje pusty tekst.
