"""Tagi: słownik zamknięty, wczytywanie (domyślny i własny), deterministyczne nadawanie z typu, podtypu, roku i treści."""

import pytest

from maya.tags import (
    DEFAULT_VOCABULARY, VocabularyError, derive_tags, load_vocabulary, parse_vocabulary, unknown_tags,
)


@pytest.fixture
def vocab():
    """Domyślny słownik z repozytorium."""
    return load_vocabulary(user_file=DEFAULT_VOCABULARY.with_name("brak.yaml"))


def test_default_vocabulary_loads_and_covers_every_routable_type(vocab):
    """Każdy typ z routingu ma dziedzinę; wersja i źródło są ustawione."""
    from maya.routing import LABELS
    assert vocab.source == DEFAULT_VOCABULARY and vocab.version == 1
    assert all(vocab.domains.get(t) for t in LABELS if t != "nieznane")


def test_tags_from_type_subtype_year_in_fixed_order(vocab):
    """Kolejność: dziedziny, podtyp, rok; tagi są tekstami (rok też)."""
    assert derive_tags(vocab, "polisa", "auto", 2026) == ["ubezpieczenia", "auto", "2026"]
    assert derive_tags(vocab, "pit", "PIT-37", 2025) == ["podatki", "pit-37", "2025"]
    assert derive_tags(vocab, "rachunek", "inne", 2026) == ["mieszkanie", "media", "2026"]  # "inne" bez tagu


def test_content_rules_and_field_rules(vocab):
    """Wzorce działają na tekście po fold() (bez polskich znaków); `wygasa` zależy od pola karty."""
    tags = derive_tags(vocab, "rachunek", "prad", 2026, "Do zapłaty: 287,40 zł", {"obowiazuje_do": None})
    assert tags == ["mieszkanie", "media", "prad", "2026", "do-zaplaty"]
    assert "zwrot" in derive_tags(vocab, "pit", "PIT-37", 2025, "Nadpłata do zwrotu: 412 zł")
    assert derive_tags(vocab, "umowa_zlecenia", None, 2026, "", {"obowiazuje_do": "2026-12-31"})[-1] == "wygasa"


def test_no_duplicates_and_unknown_type_gets_only_year(vocab):
    """Tagi się nie powtarzają; nieznany typ nie dostaje dziedziny, ale rok tak."""
    assert derive_tags(vocab, "polisa", "mieszkanie", 2026) == ["ubezpieczenia", "mieszkanie", "2026"]
    assert derive_tags(vocab, "dziwny", None, 2026) == ["2026"]


def test_everything_derived_is_in_the_closed_vocabulary(vocab):
    """Każdy tag nadany przez kod należy do słownika (albo jest rokiem); obcy tag jest wykrywany."""
    from maya.routing import LABELS, SUBTYPES
    for typ in LABELS:
        for sub in [None, *SUBTYPES.get(typ, ())]:
            assert unknown_tags(vocab, derive_tags(vocab, typ, sub, 2026, "do zapłaty nadpłata do zwrotu")) == []
    assert unknown_tags(vocab, ["podatki", "2026", "wymyslony"]) == ["wymyslony"]


def test_user_vocabulary_replaces_default(tmp_path):
    """Własny słownik zastępuje domyślny w całości (tu: bez tagu roku i bez reguł z treści); dziedziny dalej z mapy typów."""
    mine = tmp_path / "moj.yaml"
    mine.write_text("wersja: 1\nrok: false\n", encoding="utf-8")
    v = load_vocabulary(user_file=mine)
    assert v.source == mine and derive_tags(v, "polisa", "auto", 2026, "do zapłaty") == ["ubezpieczenia", "auto"]


@pytest.mark.parametrize("section", ["dziedziny", "podtypy"])
def test_old_domain_and_subtype_sections_are_an_error(section):
    """Sekcje przeniesione do mapy typów są w słowniku błędem z podpowiedzią (nie są po cichu ignorowane)."""
    with pytest.raises(VocabularyError, match="mapie typów"):
        parse_vocabulary({section: {"polisa": ["x"]}})


def test_domains_and_subtype_tags_come_from_the_doctype_map():
    """Dziedziny i tagi podtypów pochodzą z mapy typów: inna mapa = inne tagi, bez zmiany słownika."""
    from maya.doctypes import parse_doctypes
    dt = parse_doctypes({"typy": {"polisa": {"nazwa": "Polisa", "plik": "polisa", "katalog": "05/{podtyp}", "dziedziny": ["ubezp"],
                                             "opis_dla_modelu": "ubezpieczenie", "podtypy": {"zycie": {"tag": "zycie"}, "inne": {}}, "podtyp_domyslny": "inne"}}})
    v = parse_vocabulary({"rok": True}, doctypes=dt)
    assert derive_tags(v, "polisa", "zycie", 2026) == ["ubezp", "zycie", "2026"]
    assert unknown_tags(v, ["ubezp", "zycie"]) == []


@pytest.mark.parametrize("data", [{"z_tresci": {"x": {"opis": "brak wzorca i pola"}}},
                                  {"z_tresci": {"x": {"wzorzec": "([nie zamknięty"}}}])
def test_broken_vocabulary_is_a_clear_error(data):
    """Błędna reguła (brak wzorca i pola, zły regex) to VocabularyError, nie zwykły wyjątek."""
    with pytest.raises(VocabularyError):
        parse_vocabulary(data)


def test_missing_vocabulary_is_a_clear_error(tmp_path):
    """Brak obu plików słownika: czytelny błąd."""
    with pytest.raises(VocabularyError, match="brak słownika"):
        load_vocabulary(tmp_path / "a.yaml", tmp_path / "b.yaml")
