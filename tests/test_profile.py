"""Profil właściciela (`/me`): rozpoznawanie "to ja", kontrahent jako druga strona, zapis lokalny, brak zgadywania bez profilu."""


import pytest

from maya.fields import find_counterparty, find_parties, needs_profile
from maya.ingest import plan_item
from maya.init_archive import apply_plan, plan_init
from maya.profile import Profile, load_profile, profile_path, save_profile

FAKTURA = """Warszawa, 2026-10-14
RACHUNEK NR AW/01/10/2026
Dane Wykonawcy:
Adam Wzorów
ul. Testowa 1/2
Dane Zamawiającego:
Examplia UAB
Testo g. 1-1, Vilnius
Zamawiający
Wykonawca
"""
UMOWA = """UMOWA ZLECENIA nr 5/2026 zawarta 12 marca 2026 r.
Zleceniodawca: ACME sp. z o.o.
Zleceniobiorca: Kacper Testowy
Wynagrodzenie 5 000 zł. Umowa obowiązuje do 31.12.2026.
"""


@pytest.mark.parametrize("candidate, expected", [
    ("Adam Wzorów", True), ("Wzorów Adam", True), ("ADAM WZOROW", True),  # kolejność, wielkość liter, polskie znaki
    ("Adam Wzorów ul. Testowa 1/2", True),  # nazwa z adresem w tej samej linii
    ("Examplia UAB", False), ("Kacper Nowak", False), ("Wzorów sp. z o.o.", False), ("", False),
])
def test_is_me_ignores_order_case_and_diacritics(candidate, expected):
    """Dopasowanie nazwy właściciela nie zależy od kolejności słów, wielkości liter ani polskich znaków."""
    assert Profile(("Adam Wzorów",)).is_me(candidate) is expected


def test_empty_profile_is_nobody():
    """Pusty profil nie uznaje nikogo za właściciela."""
    assert Profile().is_me("Adam Wzorów") is False


def test_save_load_roundtrip_env_and_broken_file(tmp_path, monkeypatch):
    """Zapis i odczyt `ja.yaml`; `MAYA_WLASCICIEL` dodaje nazwy; zepsuty plik nie przeszkadza; zapis jest lokalny."""
    path = save_profile(["Adam Wzorów", " Adam Wzorów ", "Wzorów Consulting"], tmp_path / "ja.yaml")
    assert load_profile(path).names == ("Adam Wzorów", "Wzorów Consulting")  # bez powtórzeń i spacji
    monkeypatch.setenv("MAYA_WLASCICIEL", "Jan Inny; Adam Wzorów")
    assert load_profile(path).names == ("Adam Wzorów", "Wzorów Consulting", "Jan Inny")
    broken = tmp_path / "zly.yaml"
    broken.write_text("nazwy: [niezamknięta", encoding="utf-8")
    monkeypatch.delenv("MAYA_WLASCICIEL")
    assert load_profile(broken).names == () and load_profile(tmp_path / "nie_ma.yaml").names == ()
    assert profile_path().name == "ja.yaml" and profile_path().parent.name == "maya"


def test_parties_include_wykonawca_and_zamawiajacy_with_value_on_next_line():
    """"Dane Wykonawcy:" i "Dane Zamawiającego:" są rolami, a nazwa jest w następnej linii; podpisy bez dwukropka są pomijane."""
    assert find_parties(FAKTURA) == ["Adam Wzorów", "Examplia UAB"]


def test_counterparty_is_the_other_party_not_me():
    """Z profilem kontrahentem jest strona, która nie jest mną (tu zamawiający); w odwrotnej roli wykonawca."""
    me = Profile(("Adam Wzorów",))
    assert find_counterparty(FAKTURA, me) == "Examplia UAB"
    assert find_counterparty(FAKTURA.replace("Adam Wzorów", "Firma X").replace("Examplia UAB", "Adam Wzorów"), me) == "Firma X"


def test_without_profile_two_parties_are_not_guessed():
    """Bez profilu i z dwiema stronami: brak kontrahenta (pierwsza strona mogłaby być właścicielem) i sygnał `needs_profile`."""
    assert find_counterparty(FAKTURA, Profile()) is None and needs_profile(FAKTURA, Profile())
    assert find_counterparty(FAKTURA) is None


def test_single_party_documents_work_without_profile():
    """Dokument z jedną stroną (polisa, rachunek za prąd) nie wymaga profilu i działa jak dotąd."""
    text = "POLISA OC/AC\nUbezpieczyciel:\nPZU S.A.\nData: 2026-04-20\n"
    assert find_counterparty(text) == "PZU S.A." and not needs_profile(text)
    assert find_counterparty("Zleceniodawca: ACME sp. z o.o.\nx") == "ACME sp. z o.o."


def test_all_parties_being_me_gives_no_counterparty():
    """Gdy każda strona to ja (np. przelew własny), kontrahenta nie ma i nie zgadujemy."""
    assert find_counterparty("Wykonawca: Adam Wzorów\nZamawiający: Wzorów Adam\n", Profile(("Adam Wzorów",))) is None


# --- w potoku ---
@pytest.fixture
def root(tmp_path):
    """Archiwum ze strukturą."""
    r = tmp_path / "arch"
    apply_plan(r, [a for a in plan_init(r) if a.kind != "skip"])
    return r


def test_two_party_document_goes_to_review_with_a_clear_reason_until_profile_exists(root, tmp_path):
    """Bez profilu dokument z dwiema stronami idzie do przeglądu z powodem "/me"; z profilem przechodzi z właściwym kontrahentem."""
    src = tmp_path / "umowa.txt"
    src.write_text(UMOWA, encoding="utf-8")
    first = plan_item(root, src, {}, {}, None)
    assert first.status == "do_przegladu" and "/me" in first.reason
    save_profile(["Kacper Testowy"])  # profil w (izolowanym) katalogu konfiguracji testu
    second = plan_item(root, src, {}, {}, None)
    assert second.status == "nowy" and second.card.kontrahent == "acme" and second.card.kontrahent_nazwa == "ACME sp. z o.o."
