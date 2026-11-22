"""Zakres lat z pytania ("z ostatnich 5 lat", "w zeszłym roku", "od 2021 do 2025", "za 2025"), liczony regułami, bez modelu.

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
"""

import re
from dataclasses import dataclass
from datetime import date

from maya.fields import month_end
from maya.text import MONTH_FORMS, MONTH_GENITIVE, fold

# Liczebniki słownie (po fold()) w "ostatnich pięciu lat"; cyfry obsługuje wyrażenie regularne.
NUMBERS = {
    "dwa": 2, "dwoch": 2, "dwu": 2, "trzy": 3, "trzech": 3, "cztery": 4, "czterech": 4, "piec": 5, "pieciu": 5,
    "szesc": 6, "szesciu": 6, "siedem": 7, "siedmiu": 7, "osiem": 8, "osmiu": 8, "dziewiec": 9, "dziewieciu": 9,
    "dziesiec": 10, "dziesieciu": 10,
}
_N = r"(\d{1,2}|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")"  # Liczba lat: cyfry albo słownie.
_BEFORE = r"(?<![\d./-])"  # Przed rokiem nie stoi cyfra ani separator daty (to nie fragment 20.04.2026 ani numeru).
_AFTER = r"(?!\d|[-./]\d)"  # Po roku nie stoi cyfra ani separator z cyfrą (to nie początek daty 2026-04-20).
_Y = r"((?:19|20)\d\d)"  # Rok 1900-2099 (grupa).
_YEAR = _BEFORE + _Y + _AFTER  # Samodzielny rok.
_PREP = r"(?:(?:w\s+ciagu|przez|w|z|ze|za|od|na|dla)\s+)?"  # Przyimek przed określeniem czasu (usuwany razem z nim).
_YEAR_WORD = r"(?:\s*r\b\.?|\s+roku\b|\s+rok\b)?"  # "2025 r.", "2025 roku" po roku.

_M = r"\b(" + "|".join(sorted(MONTH_FORMS, key=len, reverse=True)) + r")\b"  # Nazwa miesiąca w dowolnym przypadku (grupa).
_MY = _M + r"(?:\s+" + _Y + _AFTER + _YEAR_WORD + r")?"  # Miesiąc z opcjonalnym rokiem: "czerwca", "czerwiec 2025".

# Wzorce w kolejności sprawdzania (tekst po fold()); dopasowany fragment jest zastępowany spacją, żeby następne go nie
# łapały. Każdy wzorzec ma nazwę rodzaju, z której `_span` liczy przedział dat. Miesiące są przed latami, żeby
# "czerwiec 2025" było miesiącem, a nie całym rokiem.
PATTERNS = [
    ("miesiace_n", re.compile(_PREP + r"(?:ostatni\w*\s+" + _N + r"|" + _N + r"\s+ostatni\w*)\s+miesi\w*\b")),
    ("miesiace_n", re.compile(r"(?:z|ze|przez|w\s+ciagu)\s+" + _N + r"\s+miesi\w*\b")),
    ("ten_miesiac", re.compile(_PREP + r"(?:tym|tego|biezacym|biezacego|obecnym|obecnego)\s+miesi\w*\b")),
    ("zeszly_miesiac", re.compile(_PREP + r"(?:zeszl|ubiegl|poprzedni)\w*\s+miesi\w*\b")),
    ("miesiac_przedzial", re.compile(r"\bod\s+" + _MY + r"\s+do\s+" + _MY)),
    ("miesiac", re.compile(_PREP + r"(?:miesi\w*\s+)?" + _MY)),
    ("ostatnie_n", re.compile(_PREP + r"(?:ostatni\w*\s+" + _N + r"|" + _N + r"\s+ostatni\w*)\s+lat\w*\b")),
    ("ostatnie_n", re.compile(r"(?:(?:z|ze|przez|w\s+ciagu)\s+" + _N + r"\s+lat\w*\b|" + _N + r"\s+lat\w*\s+wstecz\b)")),
    ("ostatni_rok", re.compile(_PREP + r"ostatni\w*\s+rok\w*\b")),
    ("ten_rok", re.compile(_PREP + r"(?:(?:tym|tego|biezacym|biezacego|obecnym|obecnego)\s+roku\b|tegoroczn\w*)")),
    ("zeszly_rok", re.compile(_PREP + r"(?:(?:zeszl|ubiegl|poprzedni)\w*\s+rok\w*\b|zeszloroczn\w*|ubiegloroczn\w*)")),
    ("przedzial", re.compile(r"(?:(?:w\s+latach|z\s+lat|za\s+lata|lata|od(?:\s+roku)?)\s+)?" + _BEFORE + _Y
                             + _YEAR_WORD + r"\s*(?:-|–|—|do(?:\s+roku)?)\s*" + _Y + _AFTER + _YEAR_WORD)),
    ("od_roku", re.compile(r"\bod\s+(?:roku\s+)?" + _YEAR + _YEAR_WORD)),
    ("rok", re.compile(_PREP + r"(?:roku?\s+)?" + _YEAR + _YEAR_WORD)),
]


@dataclass(frozen=True)
class Period:
    """Przedział czasu, o który pyta człowiek: lata włącznie (np. 2022..2026), a przy pytaniu o miesiące także dni."""

    od: int  # pierwszy rok przedziału
    do: int  # ostatni rok przedziału (włącznie)
    dni: tuple[str, str] | None = None  # przy miesiącach: pierwszy i ostatni dzień (ISO); None = całe lata

    def years(self) -> int:
        """Liczba lat w przedziale (2024..2026 = 3)."""
        return self.do - self.od + 1

    def is_range(self) -> bool:
        """Czy to więcej niż jeden rok albo (przy miesiącach) więcej niż jeden miesiąc: wtedy pytanie dotyczy listy."""
        if self.dni:
            return self.dni[0][:7] != self.dni[1][:7]
        return self.years() > 1

    def phrase(self) -> str:
        """Przedział w zdaniu odpowiedzi: "z roku 2025", "z lat 2022–2026", "z czerwca 2026", "od kwietnia 2026 do
        czerwca 2026"."""
        if self.dni:
            (y1, m1), (y2, m2) = ((int(d[:4]), int(d[5:7])) for d in self.dni)
            if (y1, m1) == (y2, m2):
                return f"z {MONTH_GENITIVE[m1]} {y1}"
            return f"od {MONTH_GENITIVE[m1]} {y1} do {MONTH_GENITIVE[m2]} {y2}"
        return f"z roku {self.od}" if self.od == self.do else f"z lat {self.od}–{self.do}"


def _number(token: str) -> int:
    """Liczba lat albo miesięcy z cyfr albo słownie ("5", "pieciu")."""
    return int(token) if token.isdigit() else NUMBERS[token]


def _month(year: int, month: int) -> tuple[date, date]:
    """Pierwszy i ostatni dzień miesiąca; miesiąc spoza 1..12 jest przenoszony na sąsiedni rok (0 = grudzień poprzedniego)."""
    year, month = year + (month - 1) // 12, (month - 1) % 12 + 1
    return date(year, month, 1), month_end(year, month)


def _recent(month: int, year: str | None, today: date) -> int:
    """Rok miesiąca bez roku w pytaniu: ostatni taki miesiąc, który już był ("w czerwcu" w marcu = czerwiec zeszłego roku)."""
    if year:
        return int(year)
    return today.year if month <= today.month else today.year - 1


def _span(kind: str, m: re.Match, today: date) -> tuple[date, date, bool] | None:
    """(od, do, czy z dokładnością do miesięcy) dla dopasowania wzorca danego rodzaju; None, gdy liczba jest bez sensu
    (0 lat, rok z przyszłości)."""
    g = m.groups()
    nums = [x for x in g if x]
    y = today.year
    if kind == "miesiace_n":
        n = _number(nums[0])
        return (_month(y, today.month - n + 1)[0], _month(y, today.month)[1], True) if 1 <= n <= 120 else None
    if kind == "ten_miesiac":
        return (*_month(y, today.month), True)
    if kind == "zeszly_miesiac":
        return (*_month(y, today.month - 1), True)
    if kind == "miesiac_przedzial":
        m1, y1, m2, y2 = MONTH_FORMS[g[0]], g[1], MONTH_FORMS[g[2]], g[3]
        end_year = int(y2) if y2 else (int(y1) + (m2 < m1) if y1 else _recent(m2, None, today))
        start_year = int(y1) if y1 else end_year - (m1 > m2)
        return _month(start_year, m1)[0], _month(end_year, m2)[1], True
    if kind == "miesiac":
        month = MONTH_FORMS[g[0]]
        return (*_month(_recent(month, g[1], today), month), True)
    if kind == "ostatnie_n":
        n = _number(nums[0])
        return (date(y - n + 1, 1, 1), date(y, 12, 31), False) if 1 <= n <= 50 else None
    if kind == "ostatni_rok":
        return date(y - 1, 1, 1), date(y, 12, 31), False
    if kind == "ten_rok":
        return date(y, 1, 1), date(y, 12, 31), False
    if kind == "zeszly_rok":
        return date(y - 1, 1, 1), date(y - 1, 12, 31), False
    if kind == "przedzial":
        a, b = sorted((int(nums[0]), int(nums[1])))
        return date(a, 1, 1), date(b, 12, 31), False
    if kind == "od_roku":
        start = int(nums[0])
        return (date(start, 1, 1), date(y, 12, 31), False) if start <= y else None
    return date(int(nums[0]), 1, 1), date(int(nums[0]), 12, 31), False


def parse_period(question: str, today: date | None = None) -> tuple[Period | None, str]:
    """Pytanie -> (przedział czasu albo None, pytanie bez określeń czasu, po fold()).

    Gdy w pytaniu nie ma określenia czasu, zwraca (None, pytanie po fold()) i nic się nie zmienia w wyszukiwaniu.
    Kilka określeń w pytaniu: od najwcześniejszego do najpóźniejszego; gdy któreś dotyczy miesięcy, wynik ma dni (`dni`).
    `today`: dzisiejsza data (domyślnie `date.today()`; testy podają stałą).
    """
    today = today or date.today()
    text = fold(question)
    spans = []
    for kind, pattern in PATTERNS:
        while m := pattern.search(text):
            span = _span(kind, m, today)
            if span:
                spans.append(span)
            text = text[: m.start()] + " " + text[m.end():]
    rest = re.sub(r"\s+", " ", text).strip()
    if not spans:
        return None, rest
    start, end = min(s[0] for s in spans), max(s[1] for s in spans)
    days = (start.isoformat(), end.isoformat()) if any(s[2] for s in spans) else None
    return Period(start.year, end.year, days), rest
