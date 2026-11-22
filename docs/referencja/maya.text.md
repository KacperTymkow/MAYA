<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.text`

Plik: [`maya/text.py`](../../maya/text.py)

Normalizacja tekstu do wyszukiwania. SQLite `remove_diacritics` nie składa `ł`, więc robimy to sami.

**Importuje:** —  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.classify`](maya.classify.md), [`maya.diagnoza`](maya.diagnoza.md), [`maya.fields`](maya.fields.md), [`maya.index`](maya.index.md), [`maya.period`](maya.period.md), [`maya.profile`](maya.profile.md), [`maya.skills`](maya.skills.md), [`maya.tags`](maya.tags.md), [`maya.tui`](maya.tui.md), [`maya.tui_screens`](maya.tui_screens.md), [`maya.tui_suggest`](maya.tui_suggest.md), [`maya.validity`](maya.validity.md), [`scripts/eval.py`](scripts_eval.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `_EXTRA` | `str.maketrans({"ł": "l", "Ł": "L"})` | Znaki, których NFKD nie rozkłada (ł), zamieniane ręcznie. |
| `_WORD` | `re.compile(r"[a-z0-9]+")` | Słowo po fold(): litery a-z i cyfry. |
| `MONTH_FORMS` | `{ form: n for n, forms in enumerate(( ("styczen", "stycznia", "styczniu"), ("luty", "lutego", "lutym"), ("mar…` | Nazwy miesięcy po fold() w mianowniku, dopełniaczu i miejscowniku (czerwiec, czerwca, czerwcu) -> numer miesiąca. |
| `MONTH_GENITIVE` | `("", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "paździer…` | Dopełniacz miesiąca do zdań ("z czerwca 2026"), indeks = numer miesiąca (0 nieużywane). |
| `_BIDI` | `{chr(c) for c in (*range(0x202A, 0x202F), *range(0x2066, 0x206A))}` | Znaki sterujące kierunkiem pisma (możliwe podszywanie się w nazwach plików). |

## Funkcje

### `fold(s: str) -> str`

Małe litery bez polskich znaków diakrytycznych (ą→a, ł→l, ...).

### `words(s: str) -> list[str]`

Słowa (litery i cyfry) po `fold()`.

### `slugify(s: str) -> str`

Tekst -> slug: słowa po `fold()` połączone myślnikiem.

### `clean(s: str) -> str`

Usuwa znaki sterujące (w tym ESC) i sterowanie kierunkiem pisma z niezaufanego tekstu
przed wyświetleniem w terminalu. Zostawia nową linię i tabulator.
