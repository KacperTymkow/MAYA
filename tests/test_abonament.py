"""Umowa abonamentowa (M-089): typ dodany samą mapą, podtypy, koniec umowy z okresu, strony Operator/Abonent i cały potok."""

import pytest

from maya.classify import classify, rule_matches
from maya.fields import find_counterparty, find_party_roles, find_valid_until, my_direction
from maya.ingest import plan_item
from maya.init_archive import apply_plan, plan_init
from maya.profile import Profile, save_profile

ME = Profile(("Jan Testowy",))
UMOWA_TELEFON = """UMOWA O ŚWIADCZENIE USŁUG TELEKOMUNIKACYJNYCH nr TT/2026/03/1187
Data zawarcia umowy: 01.03.2026
Operator: Telekom Testowy S.A., ul. Przykładowa 1, 00-001 Warszawa
Abonent: Jan Testowy
Usługa: abonament komórkowy, karta SIM, numer telefonu 500 000 000
Umowa zostaje zawarta na czas określony 24 miesięcy od dnia 01.03.2026.
Opłata miesięczna: 49,99 zł"""


@pytest.fixture
def root(tmp_path):
    """Archiwum ze strukturą."""
    r = tmp_path / "arch"
    apply_plan(r, [a for a in plan_init(r) if a.kind != "skip"])
    return r


@pytest.mark.parametrize("text, podtyp", [
    (UMOWA_TELEFON, "telefon"),
    ("Umowa o świadczenie usług telekomunikacyjnych\nInternet światłowodowy 600 Mb/s", "internet"),
    ("UMOWA ABONAMENTOWA\nPakiet kanałów Premium, dekoder HD", "tv"),
    ("Umowa o świadczenie usług telekomunikacyjnych\nInternet światłowodowy 600 Mb/s\nTelewizja: pakiet kanałów Start", None),
])
def test_contract_and_subtype_are_recognized_by_rules_from_the_map(text, podtyp):
    """Umowa telekomunikacyjna jest rozpoznawana regułą z mapy; podtyp z usługi, a przy dwóch usługach niejednoznaczny (None)."""
    got = classify(text)
    assert (got.typ, got.podtyp, got.method) == ("umowa_abonament", podtyp, "regula")


@pytest.mark.parametrize("text", [
    "FAKTURA VAT nr 10/2026\nAbonament komórkowy za październik\nDo zapłaty: 49,99 zł",  # miesięczna faktura, nie umowa
    "Telefon komórkowy Samsung, karta gwarancyjna, okres gwarancji 24 miesiące",  # zakup telefonu
])
def test_monthly_invoice_or_phone_purchase_is_not_a_contract(text):
    """Faktura za abonament i zakup telefonu nie pasują do reguły umowy (reguła wymaga słów "umowa o świadczenie usług"...)."""
    assert "umowa_abonament" not in {label for label, _ in rule_matches(text)}


@pytest.mark.parametrize("text, expected", [
    ("Umowa zawarta na czas określony 24 miesięcy od dnia 01.03.2026.", "2028-03-01"),
    ("Umowa na okres 2 lat, licząc od 2026-03-01.", "2028-03-01"),
    ("na czas określony 12 miesięcy od dnia 31.01.2026", "2027-01-31"),
    ("Umowa zawarta na czas określony 24 miesięcy od dnia aktywacji usługi.", None),  # bez daty: nie zgadujemy
    ("Umowa obowiązuje do 2027-12-31. Zawarta na czas określony 24 miesięcy od dnia 01.03.2026.", "2027-12-31"),  # data wprost wygrywa
])
def test_contract_end_from_term_only_with_explicit_start(text, expected):
    """Koniec umowy = początek + okres, tylko gdy początek jest datą; data podana wprost ma pierwszeństwo."""
    assert find_valid_until(text) == expected


def test_operator_is_the_counterparty_and_subscriber_pays():
    """Operator to kontrahent (bez adresu w nazwie), abonent płaci: z profilem kierunek to wydatek."""
    assert find_party_roles(UMOWA_TELEFON) == [("operator", "Telekom Testowy S.A."), ("abonent", "Jan Testowy")]
    assert find_counterparty(UMOWA_TELEFON, ME) == "Telekom Testowy S.A." and my_direction(UMOWA_TELEFON, ME) == "wydatek"


def test_contract_through_the_pipeline_gets_folder_end_date_and_tags(root, tmp_path):
    """Cały potok: umowa na telefon ląduje w 10_Abonamenty/telefon, karta ma koniec umowy, tagi abonamenty, telefon, rok, wygasa."""
    save_profile(["Jan Testowy"])
    src = tmp_path / "umowa.txt"
    src.write_text(UMOWA_TELEFON, encoding="utf-8")
    item = plan_item(root, src, {}, {}, None)
    assert item.status == "nowy", item.reason
    assert item.target_rel == "10_Abonamenty/telefon/2026-03-01_telekom-testowy_abonament.txt"
    card = item.card
    assert card.kontrahent == "telekom-testowy" and card.obowiazuje_do == "2028-03-01"
    assert card.tags == ["abonamenty", "telefon", "2026", "wygasa"]
