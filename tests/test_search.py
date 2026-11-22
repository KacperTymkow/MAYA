"""Wyszukiwanie (M-048): krótkie słowa nie trafiają w przypadkowe dokumenty, a słowa-kategorie z pytania zawężają listę (TagRAG)."""

import pytest

from maya.index import Hit, _similar, hit_categories, narrow, query_terms


def hit(name, typ, tags=(), kontrahent="x", podtyp=None):
    """Trafienie testowe o podanym typie, tagach, kontrahencie i podtypie."""
    return Hit(name, name, list(tags), typ, kontrahent, "2026-01-01", "", "", -1.0, None, None, podtyp)


TELEFON = hit("telefon", "umowa_abonament", ["abonamenty", "telefon", "2026"], "telekom-testowy", "telefon")
NAJEM = hit("najem", "umowa_najmu", ["mieszkanie", "najem", "2025"], "anna-nowak")
ZLECENIE = hit("zlecenie", "umowa_zlecenia", ["praca", "dochody", "2026"], "acme")
POLISA = hit("polisa", "polisa", ["ubezpieczenia", "auto", "2026"], "pzu", "auto")


def test_single_letters_are_dropped_and_two_letter_words_kept():
    """"u" (wizyta u dentysty) nie trafia do zapytania; "oc" i "37" zostają (szukane dokładnie)."""
    assert query_terms("Kiedy mam wizytę u dentysty?") == ["wizy", "dentys"]
    assert query_terms("polisa OC na PIT-37") == ["poli", "oc", "pit", "37"]  # dłuższe słowa jako prefiks (stem)
    assert query_terms("jakie mam umowy") == ["umow"]  # pięcioznakowe bez ostatniej litery: trafia też "umowa"


@pytest.mark.parametrize("word, category, expected", [
    ("polise", "polisa", True), ("gwarancje", "gwarancja", True), ("auta", "auto", True), ("telefonu", "telefon", True),
    ("umowe", "umowa", True), ("mieszkania", "mieszkanie", True), ("2025", "2025", True), ("oc", "oc", True),
    ("telefon", "telekom", False), ("dom", "domena", False), ("2025", "2026", False), ("2025", "20255", False),
    ("oc", "ocena", False), ("prad", "praca", False), ("praca", "prad", False), ("rachunki", "rachunek", True),
    ("rachunkow", "rachunek", True), ("podatku", "podatek", True), ("dochodow", "dochody", True),
])
def test_similar_tolerates_polish_endings_only(word, category, expected):
    """Ta sama kategoria mimo odmiany (wspólny początek bez ostatniej litery krótszego słowa, długości różne najwyżej o 2);
    inne słowa nie, a liczby (lata) tylko dokładnie."""
    assert _similar(word, category) is expected


def test_categories_cover_tags_type_parts_subtype_and_counterparty():
    """Kategorie trafienia: tagi, części typu, podtyp i części sluga kontrahenta."""
    assert hit_categories(TELEFON) == {"abonamenty", "telefon", "2026", "umowa", "abonament", "telekom", "testowy"}


@pytest.mark.parametrize("question, expected", [
    ("Kiedy kończy się moja umowa na telefon?", ["telefon"]),  # "umowa" pasuje do trzech, "telefon" tylko do jednej
    ("pokaż moje umowy", ["telefon", "najem", "zlecenie"]),  # tylko "umowy": wszystkie umowy, bez polisy
    ("polisa na auto", ["polisa"]),
    ("dokumenty z 2025", ["najem"]),  # rok jest tagiem
    ("umowa z ACME", ["zlecenie"]),  # kontrahent
    ("ile wynosi składka", ["telefon", "najem", "zlecenie", "polisa"]),  # żadne słowo nie jest kategorią: bez zmian
])
def test_narrow_keeps_documents_matching_most_category_words(question, expected):
    """Zostają dokumenty pasujące do największej liczby słów-kategorii z pytania, w kolejności bm25; bez kategorii nic nie odpada."""
    assert [h.plik for h in narrow(question, [TELEFON, NAJEM, ZLECENIE, POLISA])] == expected
