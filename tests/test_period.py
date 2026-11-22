"""Pytania o zakres czasu (M-090): lata z pytania liczy kod, Maya szuka tylko w tych latach, a pytanie o listę zwraca
wszystkie pasujące dokumenty od najstarszego, nie 3 najlepsze (problem "historia z 5 lat leży w 5 folderach")."""

from datetime import date

import pytest

from maya import index
from maya.ask import answer_full, is_listing_question, plural_documents
from maya.cards import Card
from maya.fields import find_billing_period
from maya.period import Period, parse_period

TODAY = date(2026, 11, 13)  # Stała "dzisiejsza" data testów.


@pytest.mark.parametrize("question, period, rest", [
    ("rachunki za prąd z ostatnich 3 lat", (2024, 2026), "rachunki za prad"),
    ("PIT-y z ostatnich pięciu lat", (2022, 2026), "pit-y"),
    ("dwa ostatnie lata", (2025, 2026), ""),
    ("rachunki z 5 lat", (2022, 2026), "rachunki"),
    ("z ostatniego roku", (2025, 2026), ""),
    ("polisy z tego roku", (2026, 2026), "polisy"),
    ("tegoroczne polisy", (2026, 2026), "polisy"),
    ("w zeszłym roku", (2025, 2025), ""),
    ("umowy od 2021 do 2025", (2021, 2025), "umowy"),
    ("umowy 2021-2025", (2021, 2025), "umowy"),
    ("w latach 2021–2024 polisy", (2021, 2024), "polisy"),
    ("od 2023 roku umowy", (2023, 2026), "umowy"),
    ("co mam z 2025 roku?", (2025, 2025), "co mam ?"),
    ("Ile wyniosła nadpłata w PIT-37 za 2025?", (2025, 2025), "ile wyniosla nadplata w pit-37 ?"),
    ("pity za 2024 i 2025", (2024, 2025), "pity i"),
])
def test_period_is_parsed_and_removed_from_question(question, period, rest):
    """Określenie czasu daje przedział lat (razem z bieżącym) i znika z pytania, żeby nie było szukane jako słowo."""
    assert parse_period(question, TODAY) == (Period(*period), rest)


@pytest.mark.parametrize("question", [
    "Gdzie jest umowa z ACME?", "polisa z 2026-04-20", "faktura nr 2025/123", "umowa na 24 miesiące", "PIT-37",
])
def test_no_period_without_time_expression(question):
    """Bez określenia czasu nic się nie zmienia: data, numer dokumentu i "PIT-37" to nie rok."""
    assert parse_period(question, TODAY)[0] is None


def test_period_phrase_shows_how_maya_understood_the_range():
    """Zdanie z zakresem jest w odpowiedzi, żeby było widać, jak Maya zrozumiała "ostatnie 5 lat"."""
    assert Period(2025, 2025).phrase() == "z roku 2025"
    assert Period(2022, 2026).phrase() == "z lat 2022–2026"


@pytest.mark.parametrize("n, expected", [(1, "1 dokument"), (3, "3 dokumenty"), (5, "5 dokumentów"),
                                         (12, "12 dokumentów"), (22, "22 dokumenty"), (114, "114 dokumentów")])
def test_plural_documents(n, expected):
    """Polska odmiana liczby dokumentów."""
    assert plural_documents(n) == expected


@pytest.mark.parametrize("question, listing", [
    ("rachunki za prąd z ostatnich 3 lat", True), ("pokaż polisy", True), ("historia rachunków", True),
    ("wszystkie umowy", True), ("jakie mam umowy?", True),
    ("gdzie jest polisa auto?", False), ("Ile wyniosła nadpłata w PIT-37 za 2025?", False),
])
def test_listing_question(question, listing):
    """Lista: zakres dłuższy niż rok, słowo listy albo "pokaż/jakie mam"; "gdzie jest" i pytanie o kwotę to nie lista."""
    assert is_listing_question(question, parse_period(question, TODAY)[0]) is listing


def card(plik, typ, data, tags, podtyp=None, kontrahent="x"):
    """Karta testowa z rokiem w tagach (jak przy wgrywaniu)."""
    return Card(typ, plik, plik, "t", "regula", title=plik, tags=tags, data_dokumentu=data, kategoria=podtyp,
                kontrahent=kontrahent)


@pytest.fixture
def con(tmp_path):
    """Indeks z rachunkami za prąd w pięciu folderach rocznych, rachunkiem za wodę, umową zlecenia (tag "praca", który
    nie może pasować do "prąd") i PIT-em za 2025 złożonym w 2026."""
    con = index.connect(tmp_path / "i.sqlite")
    for year in range(2021, 2027):
        index.add(con, card(f"04/prad/{year}/{year}-06-05_tauron_rachunek.pdf", "rachunek", f"{year}-06-05",
                            ["mieszkanie", "media", "prad", str(year)], "prad", "tauron"), "rachunek za energie")
    index.add(con, card("04/woda/2026-08-02_wodociagi_rachunek.pdf", "rachunek", "2026-08-02",
                        ["mieszkanie", "media", "woda", "2026"], "woda", "wodociagi"), "rachunek za wode")
    index.add(con, card("01/2025/acme_umowa.pdf", "umowa_zlecenia", "2025-09-30", ["praca", "dochody", "2025"],
                        kontrahent="acme"), "umowa zlecenia, wynagrodzenie na rachunek bankowy")
    index.add(con, card("02/PIT-37/2025/2026-03-20_us_pit.pdf", "pit", "2026-03-20", ["podatki", "pit-37", "2025"],
                        "PIT-37", "urzad-skarbowy"), "zeznanie PIT-37 za rok 2025")
    return con


def test_doc_year_prefers_period_year_tag_over_document_date(con):
    """PIT za 2025 złożony w 2026 należy do 2025 (tag roku), nie do roku daty."""
    hits = index.search(con, "pit", period=Period(2025, 2025))
    assert [h.plik for h in hits] == ["02/PIT-37/2025/2026-03-20_us_pit.pdf"]
    assert index.search(con, "pit", period=Period(2026, 2026)) == []


def test_history_from_five_year_folders_is_one_complete_list(con):
    """"Rachunki za prąd z ostatnich 5 lat": wszystkie z 5 folderów rocznych, od najstarszego, bez wody i umowy."""
    ans = answer_full("rachunki za prąd z ostatnich 5 lat", con, None, today=TODAY)
    assert [h.rok for h in ans.hits] == [2022, 2023, 2024, 2025, 2026]
    assert all(h.podtyp == "prad" for h in ans.hits)
    assert ans.text == "Znalazłam 5 dokumentów z lat 2022–2026:"


def test_only_period_lists_everything_from_that_year(con):
    """"Co mam z 2025?": samo określenie czasu = wszystkie dokumenty z roku, model nie jest potrzebny."""
    ans = answer_full("co mam z 2025 roku?", con, None, today=TODAY)
    assert {h.plik for h in ans.hits} == {"04/prad/2025/2025-06-05_tauron_rachunek.pdf", "01/2025/acme_umowa.pdf",
                                          "02/PIT-37/2025/2026-03-20_us_pit.pdf"}
    assert ans.text == "Znalazłam 3 dokumenty z roku 2025:"


def test_empty_period_says_which_years_were_searched(con):
    """Brak dokumentów w zakresie: "Nie wiem" z latami, w których Maya szukała."""
    ans = answer_full("polisy z 2020", con, None, today=TODAY)
    assert ans.hits == [] and ans.text == "Nie wiem: w kartach archiwum nie ma pasujących dokumentów z roku 2020."


def test_listing_is_not_cut_to_three_results(con):
    """"Pokaż rachunki za prąd" bez zakresu: wszystkie 6, nie 3 najlepsze."""
    ans = answer_full("pokaż rachunki za prąd", con, None, today=TODAY)
    assert len(ans.hits) == 6 and ans.text == "Znalazłam 6 dokumentów:"


def test_single_answer_question_keeps_top_hits_within_year(con):
    """Pytanie o jedną rzecz z rokiem ("ile… za 2025") szuka tylko w 2025 i nie jest listą."""
    ans = answer_full("Ile kosztował rachunek za prąd w 2025?", con, None, today=TODAY)
    assert [h.rok for h in ans.hits] == [2025] and ans.text == ""


# --- miesiące i okres rozliczeniowy ---

@pytest.mark.parametrize("question, days, phrase", [
    ("Ile zapłaciłem za prąd w czerwcu?", ("2026-06-01", "2026-06-30"), "z czerwca 2026"),
    ("w grudniu", ("2025-12-01", "2025-12-31"), "z grudnia 2025"),  # grudzień jeszcze nie minął: zeszłoroczny
    ("rachunki za czerwiec 2025", ("2025-06-01", "2025-06-30"), "z czerwca 2025"),
    ("w tym miesiącu", ("2026-11-01", "2026-11-30"), "z listopada 2026"),
    ("w zeszłym miesiącu", ("2026-10-01", "2026-10-31"), "z października 2026"),
    ("z ostatnich 3 miesięcy", ("2026-09-01", "2026-11-30"), "od września 2026 do listopada 2026"),
    ("od listopada do lutego", ("2025-11-01", "2026-02-28"), "od listopada 2025 do lutego 2026"),
    ("faktury z maja i czerwca", ("2026-05-01", "2026-06-30"), "od maja 2026 do czerwca 2026"),
])
def test_month_expressions_give_days(question, days, phrase):
    """Miesiąc bez roku to ostatni taki, który już był; zakres miesięcy przechodzi przez granicę roku."""
    period, _ = parse_period(question, TODAY)
    assert period.dni == days and period.phrase() == phrase


def test_month_range_is_listing_single_month_is_not():
    """Kilka miesięcy to lista, jeden miesiąc to zwykłe pytanie."""
    assert parse_period("od marca do czerwca", TODAY)[0].is_range()
    assert not parse_period("w czerwcu", TODAY)[0].is_range()


@pytest.mark.parametrize("text, expected", [
    ("Rozliczenie za energię elektryczną w okresie 01.06.2026–30.06.2026.", ("2026-06-01", "2026-06-30")),
    ("Okres rozliczeniowy: 2026-05-01 - 2026-06-30", ("2026-05-01", "2026-06-30")),
    ("Zużycie wody: 14 m3 w okresie lipiec 2026.", ("2026-07-01", "2026-07-31")),
    ("Faktura za luty 2024", ("2024-02-01", "2024-02-29")),
    ("Umowa na okres od 01.03.2026 do 28.02.2028", None),  # okres obowiązywania umowy to nie rozliczenie
    ("Data wystawienia: 5 lipca 2026", None),
])
def test_billing_period_from_text(text, expected):
    """Okres rozliczeniowy z dat po zapowiedzi okresu albo z nazwy miesiąca."""
    assert find_billing_period(text) == expected


def test_card_keeps_billing_period(tmp_path):
    """Pola `okres_od`/`okres_do` przechodzą przez zapis i odczyt karty."""
    c = card("x.pdf", "rachunek", "2026-07-05", ["2026"])
    c.okres_od, c.okres_do = "2026-06-01", "2026-06-30"
    back = Card.from_markdown(c.to_markdown())
    assert (back.okres_od, back.okres_do) == ("2026-06-01", "2026-06-30")


def test_month_question_uses_billing_period_not_issue_date(tmp_path):
    """Rachunek za czerwiec wystawiony 5 lipca odpowiada na "w czerwcu", nie na "w lipcu"; stara karta bez pola okresu
    dostaje okres z tekstu dokumentu, a dokument bez okresu pasuje po dacie."""
    con = index.connect(tmp_path / "i.sqlite")
    index.add(con, card("prad.txt", "rachunek", "2026-07-05", ["prad", "2026"], "prad"),
              "Rozliczenie za energię elektryczną w okresie 01.06.2026–30.06.2026.")
    index.add(con, card("woda.txt", "rachunek", "2026-07-20", ["woda", "2026"], "woda"), "Rachunek za wodę.")
    june = parse_period("rachunki z czerwca", TODAY)[0]
    july = parse_period("rachunki z lipca", TODAY)[0]
    assert [h.plik for h in index.search(con, "rachunki", period=june)] == ["prad.txt"]
    assert [h.plik for h in index.search(con, "rachunki", period=july)] == ["woda.txt"]
