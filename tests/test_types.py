"""Nowe typy dokumentów: rachunek wystawiony przeze mnie, zakup z gwarancją, dokumenty osobiste, czynsz, grunt, PIT-8C."""

import pytest

from maya import index
from maya.classify import classify, rule_matches
from maya.fields import add_months, find_warranty_end, my_direction
from maya.ingest import plan_item, plan_manual
from maya.init_archive import ARCHIVE_DIRS, apply_plan, plan_init
from maya.profile import Profile
from maya.routing import LABELS, SHORT, SUBTYPES, canonical_name, target_dir
from maya.tags import derive_tags, load_vocabulary, unknown_tags

ME = Profile(("Adam Wzorów",))
MOJ_RACHUNEK = """Warszawa, 2026-10-14
RACHUNEK NR AW/01/10/2026
Dane Wykonawcy:
Adam Wzorów
ul. Testowa 1/2
Dane Zamawiającego:
Examplia UAB
Testo g. 1-1, Vilnius
Realizacja usług testowych we wrześniu 2026.
Kwota brutto: 1 234,56 zł
Termin płatności: 14 dni od daty wystawienia rachunku
"""
PARAGON = """PARAGON FISKALNY
Sprzedawca:
MediaMarkt Sp. z o.o.
Data zakupu: 2026-05-10
Pralka Samsung WW90, cena 2 490,00 zł
Gwarancja producenta 24 miesiące od daty zakupu.
"""


@pytest.fixture
def root(tmp_path):
    """Archiwum ze strukturą."""
    r = tmp_path / "arch"
    apply_plan(r, [a for a in plan_init(r) if a.kind != "skip"])
    return r


def write(tmp_path, name, text):
    """Plik tekstowy testowy."""
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_new_types_are_registered_everywhere():
    """Nowe typy mają etykietę, człon nazwy i katalog; podtypy PIT-8C, czynsz, grunt i dokumentów osobistych istnieją."""
    for typ in ("rachunek_dochod", "zakup", "dokument_osobisty"):
        assert typ in LABELS and typ in SHORT
    assert "PIT-8C" in SUBTYPES["pit"] and {"czynsz", "grunt"} <= set(SUBTYPES["rachunek"])
    assert {"szczepienie", "dyplom", "certyfikat"} <= set(SUBTYPES["dokument_osobisty"])
    for d in ("02_Podatki/PIT-8C", "04_Mieszkanie/czynsz", "04_Mieszkanie/grunt", "08_Zakupy", "09_Dokumenty_osobiste/szczepienie"):
        assert d in ARCHIVE_DIRS


def test_target_directories_and_names_for_new_types():
    """Katalogi i nazwy: rachunek wystawiony do zleceń kontrahenta, zakup wg roku, dokumenty osobiste wg podtypu."""
    assert target_dir("rachunek_dochod", None, "2026-10-14", "examplia") == "01_Dochody/2026/zlecenia/examplia"
    assert target_dir("zakup", None, "2026-05-10", "mediamarkt") == "08_Zakupy/2026"
    assert target_dir("dokument_osobisty", "szczepienie", "2026-01-02", "x") == "09_Dokumenty_osobiste/szczepienie"
    assert target_dir("dokument_osobisty", None, "2026-01-02", "x") == "09_Dokumenty_osobiste/inne"
    assert target_dir("rachunek", "czynsz", "2026-03-01", "x") == "04_Mieszkanie/czynsz"
    assert target_dir("rachunek", "grunt", "2026-03-01", "x") == "04_Mieszkanie/grunt"
    assert target_dir("rachunek", "prad", "2026-03-01", "x") == "04_Mieszkanie/media/prad"  # dotychczasowe bez zmian
    assert target_dir("pit", "PIT-8C", "2026-02-10", "x", period_year=2025) == "02_Podatki/PIT-8C/2025"
    assert canonical_name("2026-10-14", "examplia", "rachunek_dochod", ".PDF") == "2026-10-14_examplia_rachunek.pdf"
    assert canonical_name("2026-05-10", "mediamarkt", "zakup", ".pdf") == "2026-05-10_mediamarkt_zakup.pdf"


@pytest.mark.parametrize("text, typ, podtyp", [
    ("PIT-8C Informacja o dochodach z odpłatnego zbycia papierów wartościowych", "pit", "PIT-8C"),
    ("Opłata czynszowa za marzec, spółdzielnia mieszkaniowa Osiedle", "rachunek", "czynsz"),
    ("Podatek od nieruchomości za działkę, rata 1", "rachunek", "grunt"),
    ("PARAGON FISKALNY Pralka Samsung", "zakup", None),
    ("Karta gwarancyjna: okres gwarancji 36 miesięcy", "zakup", None),
    ("Certyfikat szczepień COVID-19: dwie dawki", "dokument_osobisty", "szczepienie"),
    ("DYPLOM ukończenia studiów magisterskich", "dokument_osobisty", "dyplom"),
])
def test_keyword_rules_for_new_types(text, typ, podtyp):
    """Słowa kluczowe rozpoznają nowe typy i podtypy; konkretny podtyp (szczepienie) wygrywa z ogólnym (certyfikat)."""
    cls = classify(text)
    assert (cls.typ, cls.podtyp, cls.method) == (typ, podtyp, "regula"), rule_matches(text)


@pytest.mark.parametrize("text", [
    "Certyfikat ubezpieczenia OC pojazdu mechanicznego nr 88/2026, składka roczna 1 120 zł",  # to polisa, nie dokument osobisty
    "Certyfikat ukończenia kursu Python",  # ogólny certyfikat: rozpoznaje model albo człowiek (/przeglad), nie słowo kluczowe
])
def test_generic_certificate_word_is_not_a_rule(text):
    """Samo słowo "certyfikat" nie jest regułą (fałszywe przyjęcie polisy jako dokumentu osobistego z pewnością 1,0)."""
    assert classify(text).method != "regula" and not any(label == "dokument_osobisty" for label, _ in rule_matches(text))


def test_my_invoice_is_income_only_when_i_am_the_contractor():
    """Rachunek, w którym JA jestem wykonawcą, to `rachunek_dochod` (reguła z profilu); bez profilu albo w roli zamawiającego nie."""
    assert my_direction(MOJ_RACHUNEK, ME) == "dochod" and my_direction(MOJ_RACHUNEK, None) is None
    got = classify(MOJ_RACHUNEK, None, ME)
    assert (got.typ, got.method, got.confidence) == ("rachunek_dochod", "regula", 1.0)
    assert classify(MOJ_RACHUNEK, None).typ == "nieznane"  # bez profilu Maya nie wie, kim jestem
    reversed_roles = MOJ_RACHUNEK.replace("Adam Wzorów", "Ktoś").replace("Examplia UAB", "Adam Wzorów")
    assert my_direction(reversed_roles, ME) == "wydatek" and classify(reversed_roles, None, ME).typ != "rachunek_dochod"


def test_utility_invoice_where_i_am_the_buyer_stays_a_normal_bill():
    """Faktura za prąd, w której jestem nabywcą, nie jest dochodem: zostaje `rachunek` z podtypem prad."""
    text = "FAKTURA VAT nr 1\nSprzedawca: Tauron Sprzedaż\nNabywca: Adam Wzorów\nEnergia elektryczna 312 kWh\nDo zapłaty: 287 zł"
    got = classify(text, None, ME)
    assert (got.typ, got.podtyp) == ("rachunek", "prad") and my_direction(text, ME) == "wydatek"


def test_non_bill_documents_signed_as_contractor_are_not_income_bills():
    """Umowa z moją rolą wykonawcy nie ma w tytule rachunku ani faktury, więc nie staje się `rachunek_dochod`."""
    text = "UMOWA O DZIEŁO\nWykonawca: Adam Wzorów\nZamawiający: ACME sp. z o.o.\nWynagrodzenie 5 000 zł"
    assert classify(text, None, ME).typ != "rachunek_dochod"


def test_my_invoice_through_the_pipeline_gets_counterparty_path_and_no_payable_tag(root, tmp_path, monkeypatch):
    """Cały potok: rachunek wystawiony przeze mnie ląduje w zleceniach kontrahenta; tag `do-zaplaty` (to należność dla mnie) nie jest nadany."""
    from maya.profile import save_profile
    save_profile(["Adam Wzorów"])
    item = plan_item(root, write(tmp_path, "rachunek.txt", MOJ_RACHUNEK), {}, {}, None)
    assert item.status == "nowy" and item.target_rel == "01_Dochody/2026/zlecenia/examplia/2026-10-14_examplia_rachunek.txt"
    assert item.card.kontrahent == "examplia" and item.card.tags == ["praca", "dochody", "2026"]
    assert "do-zaplaty" not in item.card.tags


def test_purchase_with_warranty_gets_end_date_tags_and_folder(root, tmp_path):
    """Zakup z gwarancją: koniec gwarancji = data zakupu + okres z dokumentu, tagi zakupy, gwarancja, wygasa, folder 08_Zakupy/rok."""
    item = plan_item(root, write(tmp_path, "paragon.txt", PARAGON), {}, {}, None)
    assert item.status == "nowy" and item.target_rel == "08_Zakupy/2026/2026-05-10_mediamarkt_zakup.txt"
    card = item.card
    assert card.kontrahent == "mediamarkt" and card.obowiazuje_do == "2028-05-10"
    assert card.tags == ["zakupy", "2026", "gwarancja", "wygasa"] and card.stale_after.startswith("2028-05-10T23:59:59")


@pytest.mark.parametrize("day, months, expected", [
    ("2026-01-31", 1, "2026-02-28"), ("2026-05-10", 24, "2028-05-10"), ("2024-02-29", 12, "2025-02-28"),
    ("2026-11-30", 3, "2027-02-28"), ("zły", 1, None),
])
def test_add_months_clamps_the_day(day, months, expected):
    """Dodawanie miesięcy ucina dzień do długości miesiąca (31 stycznia + 1 miesiąc = 28 lutego); zła data to None."""
    assert add_months(day, months) == expected


def test_warranty_end_only_from_what_the_document_says():
    """Koniec gwarancji: data wprost albo zakup + okres; bez wzmianki o okresie albo bez daty zakupu nic nie zakładamy."""
    assert find_warranty_end("Gwarancja do 2028-01-15", "2026-01-15") == "2028-01-15"
    assert find_warranty_end("Gwarancja na 2 lata", "2026-05-10") == "2028-05-10"
    assert find_warranty_end("Gwarancja 18 miesięcy", "2026-05-10") == "2027-11-10"
    assert find_warranty_end("Sprzęt z gwarancją", "2026-05-10") is None  # brak okresu: nie zakładamy rękojmi ani 24 miesięcy
    assert find_warranty_end("Gwarancja 24 miesiące", None) is None


def test_type_limited_tag_rules():
    """`do-zaplaty` nie dotyczy rachunku wystawionego przeze mnie, `zwrot` tylko PIT, `gwarancja` tylko zakupu."""
    v = load_vocabulary()
    text = "Termin płatności 14 dni. Nadpłata do zwrotu. Gwarancja 24 miesiące."
    assert "do-zaplaty" not in derive_tags(v, "rachunek_dochod", None, 2026, text)
    assert "do-zaplaty" in derive_tags(v, "rachunek", "prad", 2026, text)
    assert "zwrot" in derive_tags(v, "pit", "PIT-37", 2025, text) and "zwrot" not in derive_tags(v, "rachunek", None, 2026, text)
    assert "gwarancja" in derive_tags(v, "zakup", None, 2026, text) and "gwarancja" not in derive_tags(v, "polisa", None, 2026, text)
    assert unknown_tags(v, derive_tags(v, "dokument_osobisty", "szczepienie", 2026, text)) == []


def test_personal_document_can_be_tagged_manually_in_review(root, tmp_path):
    """Certyfikat bez tekstu (skan/PDF): ręczny opis z /przeglad daje katalog podtypu i tagi osobiste."""
    from tests.pdfutil import make_pdf
    pdf = tmp_path / "skan.pdf"
    pdf.write_bytes(make_pdf([[]]))
    item = plan_item(root, pdf, {}, {}, None)
    done = plan_manual(root, item, "dokument_osobisty", "szczepienie", "Przychodnia Zdrowie", "2026-01-15", "Certyfikat COVID-19")
    assert done.status == "nowy" and done.target_rel == "09_Dokumenty_osobiste/szczepienie/2026-01-15_przychodnia-zdrowie_dokument.pdf"
    assert done.card.tags == ["osobiste", "szczepienie", "2026"] and done.card.verified is not None


@pytest.mark.parametrize("name, slug", [
    ("Examplia UAB", "examplia"), ("ACME GmbH", "acme"), ("Beta Ltd.", "beta"), ("PZU S.A.", "pzu"),
    ("Tauron Sprzedaż sp. z o.o.", "tauron-sprzedaz"), ("Gamma s.r.o.", "gamma"), ("Alfa Invest", "alfa-invest"),
    ("UAB", "uab"),  # sama forma prawna: nie zostawiamy pustego sluga
])
def test_counterparty_slug_strips_polish_and_foreign_legal_forms(name, slug):
    """Slug kontrahenta nie zawiera formy prawnej (także zagranicznej), żeby jeden kontrahent nie rozpadał się na kilka katalogów."""
    from maya.fields import counterparty_slug
    assert counterparty_slug(name) == slug


def test_unknown_pit_subtype_goes_to_default_folder_not_to_arbitrary_name():
    """Nieznany podtyp PIT trafia do `PIT-37` (jak brak podtypu), a nie do katalogu o dowolnej nazwie (jak podtypy innych typów: `inne`)."""
    from maya.routing import target_dir
    assert target_dir("pit", "../../x", "2026-03-12", "acme") == "02_Podatki/PIT-37/2026"
    assert target_dir("pit", None, "2026-03-12", "acme") == "02_Podatki/PIT-37/2026"
    assert target_dir("pit", "PIT-11", "2026-03-12", "acme", 2025) == "02_Podatki/PIT-11/2025"
