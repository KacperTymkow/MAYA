"""Heurystyczna ekstrakcja pól: data dokumentu, kontrahent, okres obowiązywania, okres rozliczeniowy.

To celowo proste wzorce. Wynik zawsze trafia do karty z oznaczoną pewnością, a brak
daty/kontrahenta kieruje dokument do przeglądu. Wzorce dopracujemy na prawdziwych dokumentach.
"""

import re
from datetime import date, timedelta

from maya.text import MONTH_FORMS, fold, slugify

# Polskie nazwy miesięcy w dopełniaczu (po fold()) -> numer.
_MONTHS = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "wrzesnia": 9, "pazdziernika": 10, "listopada": 11, "grudnia": 12,
}
_ISO = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")  # Data RRRR-MM-DD.
_DOT = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(20\d{2})\b")  # Data DD.MM.RRRR.
# Data słownie: '12 marca 2026'.
_WORDS = re.compile(r"\b(\d{1,2})\s+(" + "|".join(_MONTHS) + r")\s+(20\d{2})\b")
# Linia 'Rola: Nazwa' (Zleceniodawca:, Dane Wykonawcy:, Ubezpieczyciel:, Bank: …) na tekście po fold().
_ROLE = re.compile(
    r"^(?:dane\s+)?(?P<role>zleceniodaw\w*|zleceniobiorc\w*|wykonawc\w*|zamawiajac\w*|wynajmujac\w*|najemc\w*|"
    r"sprzedawc\w*|nabywc\w*|ubezpieczyciel\w*|ubezpieczajac\w*|wystawc\w*|dostawc\w*|odbiorc\w*|"
    r"operator\w*|abonent\w*|platnik\w*|dom maklerski|bank|kontrahent|firma)\s*:\s*(?P<value>.*)$",
    re.M,
)
# Role, w których strona dostaje pieniądze ("dochod") albo płaci ("wydatek"); pozostałe role są neutralne.
INCOME_ROLES = ("wykonawc", "sprzedawc", "zleceniobiorc", "wystawc", "wynajmujac", "operator")  # początki słów po fold()
EXPENSE_ROLES = ("zamawiajac", "nabywc", "zleceniodaw", "najemc", "odbiorc", "ubezpieczajac", "abonent")  # Role płacącego (początki słów po fold()).
_BETWEEN = re.compile(r"\bmiedzy\s+(.+?)\s+(?:a|i)\s", re.I)  # 'zawarta między X a Y': X to kontrahent.
# Formy prawne (polskie i zagraniczne: UAB, GmbH, Ltd, LLC, ...) usuwane ze sluga kontrahenta, razem z resztą nazwy po nich.
_LEGAL = re.compile(
    r"\b(sp\.?\s*z\s*o\.?\s*o\.?|s\.?\s*a\.?|spolka akcyjna|sp\.?\s*k\.?|sp\.?\s*j\.?|"
    r"uab|gmbh|ltd|llc|inc|ag|bv|sia|oy|plc|srl|sarl|s\.?\s*r\.?\s*o\.?)\b.*$"
)


def _valid(y: int, m: int, d: int) -> str | None:
    """Data ISO albo None, gdy dzień lub miesiąc są niepoprawne (np. 31.02)."""
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def find_dates(text: str) -> list[str]:
    """Wszystkie rozpoznane daty (ISO) w kolejności występowania w tekście."""
    f = fold(text)
    found: list[tuple[int, str]] = []
    for m in _ISO.finditer(f):
        if v := _valid(int(m[1]), int(m[2]), int(m[3])):
            found.append((m.start(), v))
    for m in _DOT.finditer(f):
        if v := _valid(int(m[3]), int(m[2]), int(m[1])):
            found.append((m.start(), v))
    for m in _WORDS.finditer(f):
        if v := _valid(int(m[3]), _MONTHS[m[2]], int(m[1])):
            found.append((m.start(), v))
    return [v for _, v in sorted(found)]


_ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4}  # Kwartały zapisane cyframi rzymskimi.
# 'II kwartał 2026', '2 kwartał 2026', 'Q2 2026'.
_QUARTER = (
    re.compile(r"\b(iv|iii|ii|i)\s*kwartal\w*\s*(20\d{2})"),
    re.compile(r"\b([1-4])\s*kwartal\w*\s*(20\d{2})"),
    re.compile(r"\bq([1-4])\s*(20\d{2})"),
)
# 'w roku podatkowym 2025', 'za rok 2025', 'za 2025'.
_TAX_YEAR = re.compile(r"(?:w roku podatkowym|za rok(?: podatkowy)?|za)\s*(20\d{2})")


def find_quarter(text: str) -> tuple[int, int] | None:
    """(rok, kwartał) z opisu okresu, np. 'II kwartał 2026' albo 'Q2 2026'."""
    f = fold(text)
    for rx in _QUARTER:
        if m := rx.search(f):
            q = _ROMAN.get(m[1]) or int(m[1])
            return int(m[2]), q
    return None


def find_tax_year(text: str) -> int | None:
    """Rok podatkowy z fraz 'w roku podatkowym 2025', 'za rok 2025', 'za 2025'."""
    m = _TAX_YEAR.search(fold(text))
    return int(m[1]) if m else None


def find_document_date(text: str) -> str | None:
    """Data dokumentu. Dla maila: nagłówek Date. W pozostałych: pierwsza data w tekście."""
    from email.utils import parsedate_to_datetime

    if m := re.search(r"^Date:\s*(.+)$", text, re.M):
        try:
            return parsedate_to_datetime(m[1].strip()).date().isoformat()
        except (TypeError, ValueError):
            pass
    dates = find_dates(text)
    return dates[0] if dates else None


# Umowa na czas określony: 'na czas określony 24 miesięcy od dnia 01.03.2026', 'na okres 2 lat, licząc od 2026-03-01' (po fold()).
_TERM = re.compile(r"\bna\s+(?:czas\s+okreslony\s+|okres\s+)?(\d{1,2})\s*(miesi\w*|lat\w*|rok\w*)\s*,?\s*(?:licz\w*\s+)?od\s+(?:dnia\s+)?(.{0,30})")


def find_valid_until(text: str) -> str | None:
    """Data końca obowiązywania: z fraz 'obowiązuje do', 'do dnia', 'ważna do', z zakresu
    'od <data> do <data>' (np. "Okres ubezpieczenia: od 2026-05-01 do 2027-04-30"), wtedy druga data,
    albo z okresu umowy 'na czas określony 24 miesięcy od dnia <data>' (początek + okres; tylko gdy data
    początku jest podana wprost, bez zgadywania daty aktywacji).
    """
    f = fold(text)
    m = re.search(r"(?:obowiazuje do|do dnia|wazn\w+ do|gwarancj\w* do)[: ]+(.{0,30})", f)
    if m:
        dates = find_dates(m[1])
        if dates:
            return dates[0]
    for m in re.finditer(r"\bod\s+(\S+(?:\s+\S+){0,2}?)\s+do\s+(.{0,30})", f):
        start, end = find_dates(m[1]), find_dates(m[2])
        if start and end:
            return end[0]
    m = _TERM.search(f)
    if m and (start := find_dates(m[3])):
        return add_months(start[0], int(m[1]) * (12 if m[2].startswith(("lat", "rok")) else 1))
    return None


# Zapowiedź okresu rozliczeniowego (po fold()): 'rozliczenie za energię w okresie', 'okres rozliczeniowy:', 'za okres'.
_BILLING = re.compile(r"rozlicz\w*[^.\n]{0,60}?\bokres\w*|\bokres\w*\s+rozlicz\w*|\bza\s+okres\w*")
# Rachunek za miesiąc: 'za czerwiec 2026', 'za miesiąc wrzesień 2026', 'w okresie lipiec 2026' (po fold()).
_FOR_MONTH = re.compile(r"(?:\bza|\bokres\w*:?)\s+(?:miesiac\s+)?(" + "|".join(sorted(MONTH_FORMS, key=len, reverse=True))
                        + r")\s+(20\d{2})\b")


def month_end(year: int, month: int) -> date:
    """Ostatni dzień miesiąca."""
    return date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)


def find_billing_period(text: str) -> tuple[str, str] | None:
    """Okres, którego dotyczy rachunek (ISO od, do): dwie daty po zapowiedzi okresu ("Rozliczenie za energię w okresie
    01.06.2026–30.06.2026") albo miesiąc ("za czerwiec 2026", "w okresie lipiec 2026"). Służy pytaniom "w czerwcu": rachunek za czerwiec wystawiony
    5 lipca dotyczy czerwca. None, gdy dokument okresu nie podaje (wtedy liczy się data dokumentu).
    Okres obowiązywania umowy ("od … do …") to coś innego: `find_valid_until`.
    """
    f = fold(text)
    for m in _BILLING.finditer(f):
        dates = find_dates(f[m.end(): m.end() + 60])
        if len(dates) >= 2 and dates[0] <= dates[1]:
            return dates[0], dates[1]
    if m := _FOR_MONTH.search(f):
        year, month = int(m[2]), MONTH_FORMS[m[1]]
        return date(year, month, 1).isoformat(), month_end(year, month).isoformat()
    return None


# Początek adresu po nazwie strony ("Telekom S.A., ul. Polna 1, 00-001 Warszawa"): nazwa kończy się przed nim.
_ADDRESS = re.compile(r",\s*(?:ul\.|al\.|os\.|pl\.|\d{2}-\d{3}\b)", re.I)


def find_party_roles(text: str) -> list[tuple[str, str]]:
    """Strony dokumentu jako pary (rola po `fold()`, nazwa) z linii "Rola: Nazwa" (Wykonawca, Zamawiający, Bank, ...).

    Gdy po dwukropku nic nie ma (tak wychodzą tabele z PDF), nazwą jest najbliższa niepusta linia z następnych trzech.
    Adres po przecinku (`, ul. …`, `, 00-001 …`) jest odcinany. Ta sama nazwa nie występuje dwa razy.
    """
    lines = text.splitlines()
    out: list[tuple[str, str]] = []
    # Dopasowujemy na wersji zfoldowanej, nazwę wycinamy z oryginału po tych samych offsetach linii.
    for i, (original, ff) in enumerate(zip(lines, fold(text).splitlines())):
        m = _ROLE.match(ff.strip())
        if m:
            value = original.split(":", 1)[1].strip()
            if not value:
                value = next((ln.strip() for ln in lines[i + 1:i + 4] if ln.strip()), "")
            value = _ADDRESS.split(value, maxsplit=1)[0].strip(" ,")
            if value and all(value != name for _, name in out):
                out.append((m["role"], value))
    return out


def find_parties(text: str) -> list[str]:
    """Same nazwy stron dokumentu (zob. `find_party_roles`)."""
    return [name for _, name in find_party_roles(text)]


def my_direction(text: str, profile) -> str | None:
    """Kierunek pieniędzy z mojej roli w dokumencie: `dochod` (jestem wykonawcą, sprzedawcą...), `wydatek`
    (zamawiającym, nabywcą...) albo None (brak profilu, nie ma mnie wśród stron albo rola neutralna)."""
    if profile is None or not profile.names:
        return None
    for role, name in find_party_roles(text):
        if profile.is_me(name):
            if role.startswith(INCOME_ROLES):
                return "dochod"
            if role.startswith(EXPENSE_ROLES):
                return "wydatek"
    return None


def find_counterparty(text: str, profile=None) -> str | None:
    """Nazwa kontrahenta (jako tekst) albo None. Maile: nagłówek From.

    Strony dokumentu pochodzą z `find_parties`. Z profilem właściciela (`maya.profile.Profile`) kontrahentem jest
    pierwsza strona, która NIE jest mną. Bez profilu: jedyna strona; przy dwóch i więcej stronach nie zgadujemy
    (zwracamy None, bo pierwsza mogłaby być właścicielem), zob. `needs_profile`.
    """
    parties = find_parties(text)
    if profile is not None and profile.names:
        others = [p for p in parties if not profile.is_me(p)]
        if others:
            return others[0]
    elif len(parties) == 1:
        return parties[0]
    elif len(parties) == 0:
        pass
    else:
        return None
    if m := _BETWEEN.search(text):
        return m[1].strip()
    if m := re.search(r"^From:\s*(?:\"?([^<\"\n]+?)\"?\s*)?<([^>\n]+)>", text, re.M):
        return (m[1] or m[2].split("@")[1].split(".")[0]).strip()
    return None


def needs_profile(text: str, profile=None) -> bool:
    """Czy dokument ma kilka stron, a Maya nie wie, kim jest właściciel (więc nie wybiera kontrahenta)."""
    return len(find_parties(text)) > 1 and not (profile is not None and profile.names)


def counterparty_slug(name: str) -> str:
    """Nazwa kontrahenta -> slug do nazw plików i kart: bez polskich znaków i form prawnych
    (sp. z o.o., S.A., sp.k., sp.j.).
    """
    base = _LEGAL.sub("", fold(name)).strip(" ,.-")
    return slugify(base) or slugify(name)


# Gwarancja z okresem: 'gwarancja 24 miesiące', 'gwarancja na 2 lata' (tekst po fold()).
_WARRANTY = re.compile(r"gwarancj\w*[^.\n]{0,60}?(\d{1,2})\s*(miesi\w*|lat\w*|rok\w*)")


def add_months(day: str, months: int) -> str | None:
    """Data ISO przesunięta o `months` miesięcy (dzień ucinany do długości miesiąca); None dla błędnej daty."""
    try:
        d = date.fromisoformat(day)
    except ValueError:
        return None
    index = d.month - 1 + months
    year, month = d.year + index // 12, index % 12 + 1
    for last in (31, 30, 29, 28):
        try:
            return date(year, month, min(d.day, last)).isoformat()
        except ValueError:
            continue
    return None


def find_warranty_end(text: str, purchase_date: str | None) -> str | None:
    """Koniec gwarancji: data podana wprost ("gwarancja do ...") albo data zakupu + okres z tekstu
    ("gwarancja 24 miesiące", "gwarancja na 2 lata"). Bez wzmianki o okresie nic nie zakładamy (None)."""
    explicit = find_valid_until(text)
    if explicit:
        return explicit
    m = _WARRANTY.search(fold(text))
    if m and purchase_date:
        n = int(m[1]) * (12 if m[2].startswith(("lat", "rok")) else 1)
        return add_months(purchase_date, n)
    return None
