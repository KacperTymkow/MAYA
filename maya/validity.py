"""Ważność dokumentów liczona przez kod (nie przez model): ile dni zostało do końca umowy, polisy albo gwarancji.

Mały model myli daty i mówi "Nie wiem" nawet wtedy, gdy karta ma datę końca (`obowiazuje_do`). Dlatego na pytania
o ważność ("kiedy kończy się umowa…", "czy lodówka ma jeszcze gwarancję?") odpowiada ten moduł, z karty najlepiej
pasującego dokumentu, a model nie jest wołany. Funkcje są czyste: dzisiejsza data przychodzi z zewnątrz (testy).
"""

import re
from datetime import date

from maya.text import fold

# Pytanie o ważność / koniec (tekst po fold()): "kiedy kończy się", "do kiedy", "ważna", "gwarancja", "wygasa", "koniec".
VALIDITY_QUESTION = re.compile(
    r"\bkiedy\s+(?:sie\s+)?(?:konczy|uplywa|wygasa|minie|mija)|\bdo\s+kiedy\b|\bwazn\w*|\bgwarancj\w*|\bwygas\w*"
    r"|\bkoniec\b|\bkonczy\b|\bobowiazuj\w*|\buplyw\w*"
)


def is_validity_question(question: str) -> bool:
    """Czy pytanie dotyczy końca obowiązywania (umowy, polisy, gwarancji)."""
    return bool(VALIDITY_QUESTION.search(fold(question)))


def days_label(n: int) -> str:
    """Liczba dni po polsku: `1 dzień`, `2 dni`, `483 dni`."""
    return f"{n} dzień" if n == 1 else f"{n} dni"


def validity_note(end: str | None, today: date) -> str:
    """Krótki dopisek do źródła: "ważne do 30 kwietnia 2027 r." albo "wygasło 31 sierpnia 2026 r."; "" bez (poprawnej) daty."""
    try:
        until = date.fromisoformat(end or "")
    except ValueError:
        return ""
    return f"ważne do {human_date(until)}" if until >= today else f"wygasło {human_date(until)}"


MONTHS = ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",  # Miesiące w dopełniaczu.
          "września", "października", "listopada", "grudnia")


def human_date(day: date) -> str:
    """Data po ludzku: `1 marca 2028 r.`."""
    return f"{day.day} {MONTHS[day.month - 1]} {day.year} r."


def human_span(days: int) -> str:
    """Odstęp po ludzku: dokładnie do 44 dni ("12 dni"), potem w przybliżeniu: do 20 miesięcy w miesiącach ("około 16
    miesięcy"), dalej w latach ("około 2 lat").

    Po "około" dopełniacz: "około miesiąca", "około 2 miesięcy", "około 5 lat". Przybliżenie jest celowe: dokładną
    datę podaje zdanie obok, a "483 dni" nic człowiekowi nie mówi.
    """
    if days < 45:
        return days_label(days)
    months = round(days / 30.44)
    if months <= 20:
        return "około miesiąca" if months == 1 else f"około {months} miesięcy"
    return f"około {round(days / 365.25)} lat"


# Formy zależne od rodzaju gramatycznego nazwy dokumentu (ż, m, n): Twoja/Twój/Twoje, ważna/ważny/ważne, wygasła/wygasł/wygasło.
FORMS = {
    "ż": ("Twoja", "ważna", "wygasła"),
    "m": ("Twój", "ważny", "wygasł"),
    "n": ("Twoje", "ważne", "wygasło"),
}


def remaining(days: int) -> str:
    """"zostało ci …" z odmianą czasownika: "został ci 1 dzień", "zostały ci 3 dni", "zostało ci 12 dni", "zostało ci około 6 miesięcy"."""
    span = human_span(days)
    if days >= 45:
        return f"zostało ci {span}"
    if days == 1:
        return f"został ci {span}"
    if days % 10 in (2, 3, 4) and days % 100 not in (12, 13, 14):
        return f"zostały ci {span}"
    return f"zostało ci {span}"


def validity_answer(phrase: str, counterparty: str | None, end: str | None, today: date, yes_no: bool = False,
                    gender: str = "ż") -> str:
    """Odpowiedź po ludzku o ważności jednego dokumentu albo "" bez (poprawnej) daty końca (wtedy odpowiada model).

    Przykład: "Twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r., zostało ci około 6 miesięcy."
    `phrase`: nazwa w zdaniu z mapy typów, `gender`: jej rodzaj (ż, m, n; z mapy), `counterparty`: pełna nazwa kontrahenta
    (w nawiasie, bez odmiany, której kod nie zrobi dobrze), `yes_no`: pytanie zaczyna się od "czy" -> "Tak," / "Nie,".
    Źródło (ścieżkę) pokazuje interfejs pod odpowiedzią, nie zdanie.
    """
    try:
        until = date.fromisoformat(end or "")
    except ValueError:
        return ""
    yours, valid, expired = FORMS.get(gender, FORMS["ż"])
    what = f"{yours} {phrase}" + (f" ({counterparty})" if counterparty else "")
    left = (until - today).days
    if left > 0:
        core = f"{what} jest {valid} do {human_date(until)}, {remaining(left)}."
    elif left == 0:
        core = f"{what} jest {valid} jeszcze tylko dziś, {human_date(until)}"
    else:
        core = f"{what} {expired} {human_date(until)}, {human_span(-left)} temu."
    if not yes_no:
        return core
    if left == 0:
        return f"Tak, ale tylko dziś: {what[0].lower()}{what[1:]} jest {valid} do {human_date(until)}"
    return f"{'Nie' if left < 0 else 'Tak'}, {core[0].lower()}{core[1:]}"
