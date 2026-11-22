"""Normalizacja tekstu do wyszukiwania. SQLite `remove_diacritics` nie składa `ł`, więc robimy to sami."""

import re
import unicodedata

_EXTRA = str.maketrans({"ł": "l", "Ł": "L"})  # Znaki, których NFKD nie rozkłada (ł), zamieniane ręcznie.
_WORD = re.compile(r"[a-z0-9]+")  # Słowo po fold(): litery a-z i cyfry.
# Nazwy miesięcy po fold() w mianowniku, dopełniaczu i miejscowniku (czerwiec, czerwca, czerwcu) -> numer miesiąca.
MONTH_FORMS = {
    form: n for n, forms in enumerate((
        ("styczen", "stycznia", "styczniu"), ("luty", "lutego", "lutym"), ("marzec", "marca", "marcu"),
        ("kwiecien", "kwietnia", "kwietniu"), ("maj", "maja", "maju"), ("czerwiec", "czerwca", "czerwcu"),
        ("lipiec", "lipca", "lipcu"), ("sierpien", "sierpnia", "sierpniu"), ("wrzesien", "wrzesnia", "wrzesniu"),
        ("pazdziernik", "pazdziernika", "pazdzierniku"), ("listopad", "listopada", "listopadzie"),
        ("grudzien", "grudnia", "grudniu"),
    ), 1) for form in forms
}
# Dopełniacz miesiąca do zdań ("z czerwca 2026"), indeks = numer miesiąca (0 nieużywane).
MONTH_GENITIVE = ("", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września",
                  "października", "listopada", "grudnia")


def fold(s: str) -> str:
    """Małe litery bez polskich znaków diakrytycznych (ą→a, ł→l, ...)."""
    s = unicodedata.normalize("NFKD", s.translate(_EXTRA))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def words(s: str) -> list[str]:
    """Słowa (litery i cyfry) po `fold()`."""
    return _WORD.findall(fold(s))


def slugify(s: str) -> str:
    """Tekst -> slug: słowa po `fold()` połączone myślnikiem."""
    return "-".join(words(s))


# Znaki sterujące kierunkiem pisma (możliwe podszywanie się w nazwach plików).
_BIDI = {chr(c) for c in (*range(0x202A, 0x202F), *range(0x2066, 0x206A))}


def clean(s: str) -> str:
    """Usuwa znaki sterujące (w tym ESC) i sterowanie kierunkiem pisma z niezaufanego tekstu
    przed wyświetleniem w terminalu. Zostawia nową linię i tabulator."""
    return "".join(
        c for c in s
        if c in "\n\t" or (unicodedata.category(c) != "Cc" and c not in _BIDI)
    )
