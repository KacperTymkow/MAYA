<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.validity`

Plik: [`maya/validity.py`](../../maya/validity.py)

Ważność dokumentów liczona przez kod (nie przez model): ile dni zostało do końca umowy, polisy albo gwarancji.

Mały model myli daty i mówi "Nie wiem" nawet wtedy, gdy karta ma datę końca (`obowiazuje_do`). Dlatego na pytania
o ważność ("kiedy kończy się umowa…", "czy lodówka ma jeszcze gwarancję?") odpowiada ten moduł, z karty najlepiej
pasującego dokumentu, a model nie jest wołany. Funkcje są czyste: dzisiejsza data przychodzi z zewnątrz (testy).

**Importuje:** [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `VALIDITY_QUESTION` | `re.compile( r"\bkiedy\s+(?:sie\s+)?(?:konczy\|uplywa\|wygasa\|minie\|mija)\|\bdo\s+kiedy\b\|\bwazn\w*\|\bgwarancj\w*…` | Pytanie o ważność / koniec (tekst po fold()): "kiedy kończy się", "do kiedy", "ważna", "gwarancja", "wygasa", "koniec". |
| `MONTHS` | `("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", # Miesiące w dopełniaczu.…` | Miesiące w dopełniaczu. |
| `FORMS` | `{ "ż": ("Twoja", "ważna", "wygasła"), "m": ("Twój", "ważny", "wygasł"), "n": ("Twoje", "ważne", "wygasło"), }` | Formy zależne od rodzaju gramatycznego nazwy dokumentu (ż, m, n): Twoja/Twój/Twoje, ważna/ważny/ważne, wygasła/wygasł/wygasło. |

## Funkcje

### `is_validity_question(question: str) -> bool`

Czy pytanie dotyczy końca obowiązywania (umowy, polisy, gwarancji).

### `days_label(n: int) -> str`

Liczba dni po polsku: `1 dzień`, `2 dni`, `483 dni`.

### `validity_note(end: str | None, today: date) -> str`

Krótki dopisek do źródła: "ważne do 30 kwietnia 2027 r." albo "wygasło 31 sierpnia 2026 r."; "" bez (poprawnej) daty.

### `human_date(day: date) -> str`

Data po ludzku: `1 marca 2028 r.`.

### `human_span(days: int) -> str`

Odstęp po ludzku: dokładnie do 44 dni ("12 dni"), potem w przybliżeniu: do 20 miesięcy w miesiącach ("około 16
miesięcy"), dalej w latach ("około 2 lat").

Po "około" dopełniacz: "około miesiąca", "około 2 miesięcy", "około 5 lat". Przybliżenie jest celowe: dokładną
datę podaje zdanie obok, a "483 dni" nic człowiekowi nie mówi.

### `remaining(days: int) -> str`

"zostało ci …" z odmianą czasownika: "został ci 1 dzień", "zostały ci 3 dni", "zostało ci 12 dni", "zostało ci około 6 miesięcy".

### `validity_answer(phrase: str, counterparty: str | None, end: str | None, today: date, yes_no: bool=False, gender: str='ż') -> str`

Odpowiedź po ludzku o ważności jednego dokumentu albo "" bez (poprawnej) daty końca (wtedy odpowiada model).

Przykład: "Twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r., zostało ci około 6 miesięcy."
`phrase`: nazwa w zdaniu z mapy typów, `gender`: jej rodzaj (ż, m, n; z mapy), `counterparty`: pełna nazwa kontrahenta
(w nawiasie, bez odmiany, której kod nie zrobi dobrze), `yes_no`: pytanie zaczyna się od "czy" -> "Tak," / "Nie,".
Źródło (ścieżkę) pokazuje interfejs pod odpowiedzią, nie zdanie.
