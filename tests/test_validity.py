"""Ważność dokumentów liczona przez kod (M-090): opis "ważne do / wygasło", odpowiedź po ludzku bez modelu, indeks z datą końca."""

import shutil
from datetime import date
from pathlib import Path

import pytest

from maya import index
from maya.ask import answer_with_usage
from maya.ingest import apply_item, plan_ingest
from maya.init_archive import apply_plan, plan_init
from maya.validity import days_label, human_date, human_span, is_validity_question, validity_answer, validity_note

FIX = Path(__file__).parent / "fixtures" / "wplyw"
TODAY = date(2026, 11, 4)


@pytest.mark.parametrize("end, expected", [
    ("2028-03-01", "ważne do 1 marca 2028 r."),
    ("2026-11-04", "ważne do 4 listopada 2026 r."),
    ("2026-11-03", "wygasło 3 listopada 2026 r."),
    (None, ""),
    ("", ""),
    ("31.08.2026", ""),  # nie-ISO: lepiej nic niż zła informacja
])
def test_validity_note_is_short_and_human(end, expected):
    """Dopisek do źródła: "ważne do <data słownie>" albo "wygasło <data>" (dziś jeszcze ważne); brak lub zła data = pusty."""
    assert validity_note(end, TODAY) == expected


def test_days_label_polish_forms():
    """1 dzień, 2 dni, 483 dni."""
    assert [days_label(n) for n in (1, 2, 483)] == ["1 dzień", "2 dni", "483 dni"]


@pytest.mark.parametrize("question, expected", [
    ("Kiedy kończy się moja umowa na telefon?", True),
    ("Do kiedy mam polisę OC?", True),
    ("Czy lodówka Whirlpool ma jeszcze gwarancję?", True),
    ("Czy polisa jest jeszcze ważna?", True),
    ("Kiedy wygasa umowa najmu?", True),
    ("Ile wynosi składka za OC?", False),
    ("Pokaż faktury wystawione w 2025", False),
    ("Kiedy podpisałem umowę najmu?", False),
])
def test_validity_question_detection(question, expected):
    """Pytania o koniec/ważność/gwarancję są rozpoznawane; pytania o kwoty, listy i datę podpisania nie."""
    assert is_validity_question(question) is expected


@pytest.mark.parametrize("end, yes_no, expected", [
    ("2027-04-30", False, "Twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r., zostało ci około 6 miesięcy."),
    ("2027-04-30", True, "Tak, twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r., zostało ci około 6 miesięcy."),
    ("2026-11-16", False, "Twoja polisa na auto (PZU S.A.) jest ważna do 16 listopada 2026 r., zostało ci 12 dni."),
    ("2026-11-07", False, "Twoja polisa na auto (PZU S.A.) jest ważna do 7 listopada 2026 r., zostały ci 3 dni."),
    ("2026-11-05", False, "Twoja polisa na auto (PZU S.A.) jest ważna do 5 listopada 2026 r., został ci 1 dzień."),
    ("2026-11-04", False, "Twoja polisa na auto (PZU S.A.) jest ważna jeszcze tylko dziś, 4 listopada 2026 r."),
    ("2026-11-04", True, "Tak, ale tylko dziś: twoja polisa na auto (PZU S.A.) jest ważna do 4 listopada 2026 r."),
    ("2026-08-31", False, "Twoja polisa na auto (PZU S.A.) wygasła 31 sierpnia 2026 r., około 2 miesięcy temu."),
    ("2026-08-31", True, "Nie, twoja polisa na auto (PZU S.A.) wygasła 31 sierpnia 2026 r., około 2 miesięcy temu."),
])
def test_validity_answer_sounds_human(end, yes_no, expected):
    """Odpowiedź jak od człowieka: "Twoja … jest ważna do <data>, zostało ci …", odmiana "został/zostały/zostało", Tak/Nie przy "czy"."""
    assert validity_answer("polisa na auto", "PZU S.A.", end, TODAY, yes_no) == expected


@pytest.mark.parametrize("phrase, gender, valid, expired", [
    ("kredyt", "m", "Twój kredyt jest ważny do 1 marca 2028 r.", "Twój kredyt wygasł 1 stycznia 2026 r."),
    ("zestawienie brokera", "n", "Twoje zestawienie brokera jest ważne do 1 marca 2028 r.", "Twoje zestawienie brokera wygasło 1 stycznia 2026 r."),
    ("gwarancja", "ż", "Twoja gwarancja jest ważna do 1 marca 2028 r.", "Twoja gwarancja wygasła 1 stycznia 2026 r."),
])
def test_validity_answer_follows_grammatical_gender(phrase, gender, valid, expired):
    """Formy Twój/Twoja/Twoje, ważny/ważna/ważne i wygasł/wygasła/wygasło zależą od rodzaju z mapy typów."""
    assert validity_answer(phrase, None, "2028-03-01", TODAY, gender=gender).startswith(valid)
    assert validity_answer(phrase, None, "2026-01-01", TODAY, gender=gender).startswith(expired)


def test_validity_answer_without_counterparty_or_date():
    """Bez kontrahenta: bez nawiasu; bez daty albo z błędną datą: pusta odpowiedź (wtedy odpowiada model)."""
    assert validity_answer("umowa zlecenia", None, "2026-12-31", TODAY).startswith("Twoja umowa zlecenia jest ważna do 31 grudnia 2026 r.")
    assert validity_answer("umowa zlecenia", None, None, TODAY) == ""
    assert validity_answer("umowa zlecenia", None, "31.12.2026", TODAY) == ""


@pytest.mark.parametrize("days, expected", [
    (1, "1 dzień"), (12, "12 dni"), (44, "44 dni"), (45, "około miesiąca"), (65, "około 2 miesięcy"),
    (483, "około 16 miesięcy"), (610, "około 20 miesięcy"), (640, "około 2 lat"), (1100, "około 3 lat"),
])
def test_human_span(days, expected):
    """Do 44 dni dokładnie, potem około N miesięcy (do 20), dalej około N lat; po "około" dopełniacz."""
    assert human_span(days) == expected


def test_human_date():
    """Data słownie z miesiącem w dopełniaczu."""
    assert [human_date(date(2028, 3, 1)), human_date(date(2026, 12, 31))] == ["1 marca 2028 r.", "31 grudnia 2026 r."]


class Boom:
    """Atrapa modelu, która wywala test przy każdym wywołaniu (pytanie o ważność ma się obyć bez modelu)."""

    config = type("C", (), {"model": "atrapa"})()

    def chat(self, *a, **kw):
        """Model nie powinien być wołany."""
        raise AssertionError("model wywołany przy pytaniu o ważność")


class Fixed:
    """Atrapa modelu ze stałą odpowiedzią."""

    config = type("C", (), {"model": "atrapa"})()

    def chat(self, *a, **kw):
        """Stała odpowiedź tekstowa."""
        from maya.llm import ChatResult
        return ChatResult("1 850 zł.")


@pytest.fixture
def con(tmp_path):
    """Indeks z wgranymi dokumentami testowymi (polisa auto do 2027-04-30, najem do 2026-08-31, ...)."""
    root = tmp_path / "arch"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    for f in FIX.iterdir():
        shutil.copy2(f, root / "_wplyw" / f.name)
    c = index.connect(tmp_path / "idx.sqlite")
    for it in plan_ingest(root, c, llm=None):
        if it.status == "nowy":
            apply_item(root, it, c)
    return c


def test_index_keeps_end_date_and_full_counterparty_name(con):
    """Indeks przechowuje koniec obowiązywania, pełną nazwę kontrahenta i podtyp (trafienie je zwraca)."""
    hit = index.search(con, "polisa OC Skoda", k=1)[0]
    assert (hit.obowiazuje_do, hit.kontrahent_nazwa, hit.podtyp) == ("2027-04-30", "PZU S.A.", "auto")


def test_validity_question_is_answered_by_code_without_model(con):
    """Pytanie o ważność: zdanie z karty najlepszego trafienia, liczone od dziś; model nie jest wołany, brak tokenów."""
    hits, text, res = answer_with_usage("Do kiedy mam polisę OC na Skodę?", con, Boom(), today=TODAY)
    assert hits[0].plik.startswith("05_Ubezpieczenia/auto/")
    assert text == "Twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r., zostało ci około 6 miesięcy." and res is None


def test_expired_document_is_reported_as_expired(con):
    """Umowa po terminie: odpowiedź mówi "wygasło", z liczbą dni."""
    _, text, _ = answer_with_usage("Kiedy wygasa umowa najmu?", con, Boom(), today=TODAY)
    assert text == "Twoja umowa najmu (Anna Nowak) wygasła 31 sierpnia 2026 r., około 2 miesięcy temu."


def test_yes_no_question_starts_with_yes(con):
    """Pytanie "czy…" o ważny dokument zaczyna odpowiedź od "Tak,"."""
    _, text, _ = answer_with_usage("Czy polisa OC na Skodę jest jeszcze ważna?", con, Boom(), today=TODAY)
    assert text.startswith("Tak, twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r.")


def test_other_questions_still_go_to_the_model(con):
    """Pytanie nie o ważność (kwota) dalej idzie do modelu."""
    _, text, _ = answer_with_usage("Ile wynosi składka za OC?", con, Fixed(), today=TODAY)
    assert text == "1 850 zł."


def test_old_index_schema_is_marked_for_rebuild(tmp_path):
    """Indeks w starej wersji schematu (v2) jest zakładany od nowa (z nowymi kolumnami) i oznaczony do przebudowy z kart."""
    import sqlite3
    path = tmp_path / "stary.sqlite"
    old = sqlite3.connect(path)
    old.executescript("CREATE TABLE docs(id INTEGER PRIMARY KEY, plik TEXT); INSERT INTO docs(plik) VALUES ('x');"
                      "PRAGMA user_version = 2;")
    old.close()
    con = index.connect(path)
    assert index.needs_rebuild(con) and con.execute("SELECT count(*) FROM docs").fetchone()[0] == 0
    assert {"obowiazuje_do", "podtyp"} <= {r[1] for r in con.execute("PRAGMA table_info(docs)")}
