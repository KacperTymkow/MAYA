"""Mapa typów (`skille/typy-dokumentow.yaml`, `maya/doctypes.py`): wczytanie, walidacja i zgodność z dotychczasowym zachowaniem.

Mapa musi dawać dokładnie to samo, co dotychczasowy kod (wzorzec `tests/fixtures/zamrozone-typy.yaml`) oraz być zgodna
ze słownikiem tagów, dopóki oba pliki istnieją obok siebie (M-079, krok 2).
"""

import copy
from pathlib import Path

import pytest
import yaml

from maya import tags
from maya.doctypes import DEFAULT_DOCTYPES, DoctypesError, load_doctypes, parse_doctypes

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = yaml.safe_load((ROOT / "tests" / "fixtures" / "zamrozone-typy.yaml").read_text(encoding="utf-8"))
DAY, SLUG = "2026-03-12", "acme"  # te same wartości, z którymi liczono wzorzec


@pytest.fixture(scope="module")
def dt():
    """Domyślna mapa z repozytorium (bez wpływu własnej mapy użytkownika)."""
    return load_doctypes(user_file=Path("/nie-ma-takiego-pliku"), default_file=DEFAULT_DOCTYPES)


def minimal() -> dict:
    """Najmniejsza poprawna mapa (do psucia w testach walidatora): typ z podtypami i typ bez miejsca w archiwum."""
    return {"wersja": 1, "typy": {
        "polisa": {"nazwa": "Polisa", "plik": "polisa", "katalog": "05_Ubezpieczenia/{podtyp}", "dziedziny": ["ubezpieczenia"],
                   "opis_dla_modelu": "ubezpieczenie", "podtypy": {"auto": {"tag": "auto", "regula": "polis.*\\boc\\b"}, "inne": {}},
                   "podtyp_domyslny": "inne"},
        "nieznane": {"nazwa": "Dokument", "dziedziny": [], "opis_dla_modelu": "nic nie pasuje"},
    }}


def test_default_map_loads_and_has_all_labels(dt):
    """Domyślna mapa wczytuje się bez błędów i ma te same typy, w tej samej kolejności, co wzorzec zachowania."""
    assert dt.labels() == tuple(GOLDEN["tabele"]["etykiety"])


@pytest.mark.parametrize("table, getter", [
    ("do_wyboru_recznego", lambda d: list(d.routable())),
    ("czlon_nazwy_pliku", lambda d: d.short()),
    ("nazwy_w_tytulach", lambda d: d.names()),
    ("nazwy_w_interfejsie", lambda d: d.ui_names()),
    ("podtypy", lambda d: {k: list(v) for k, v in d.subtypes().items()}),
])
def test_tables_match_current_behavior(dt, table, getter):
    """Tabele wyliczone z mapy są takie same jak w dotychczasowym kodzie (wzorzec zachowania)."""
    assert getter(dt) == GOLDEN["tabele"][table]


def test_directories_and_file_parts_match_current_behavior(dt):
    """Dla każdego typu i podtypu (także brak i nieznany) katalog, katalog z okresem i człon nazwy pliku zgadzają się ze wzorcem."""
    wrong = []
    for typ, per_sub in GOLDEN["typy"].items():
        for sub_key, expected in per_sub.items():
            sub = None if sub_key == "(brak)" else sub_key
            got = (dt.target_dir(typ, sub, DAY, SLUG), dt.target_dir(typ, sub, DAY, SLUG, 2025, 3),
                   f"{DAY}_{SLUG}_{dt.short()[typ]}.pdf" if typ in dt.short() else None)
            if got != (expected["katalog"], expected["katalog_z_okresem"], expected["plik"]):
                wrong.append((typ, sub_key, got))
    assert not wrong, wrong


def test_tag_vocabulary_takes_domains_and_subtype_tags_from_the_map(dt):
    """Słownik tagów nie ma własnych dziedzin ani tagów podtypów: bierze je z mapy (jedno źródło prawdy)."""
    vocab = tags.load_vocabulary(user_file=Path("/nie-ma-takiego-pliku"), default_file=tags.DEFAULT_VOCABULARY)
    assert {k: list(v) for k, v in dt.domains().items() if v} == vocab.domains
    assert dt.subtype_tags() == vocab.subtypes
    assert not {"dziedziny", "podtypy"} & set(yaml.safe_load(tags.DEFAULT_VOCABULARY.read_text(encoding="utf-8")))


def test_archive_dirs_are_the_fixed_part_of_every_template(dt):
    """Katalogi startowe: stała część szablonu każdego typu i podtypu (bez {rok}, {kontrahent}), posortowane, bez powtórzeń."""
    dirs = dt.archive_dirs()
    assert dirs == tuple(sorted(set(dirs)))
    assert "01_Dochody" in dirs and "02_Podatki/PIT-8C" in dirs and "03_Broker/zestawienia" in dirs
    assert "04_Mieszkanie/czynsz" in dirs and "04_Mieszkanie/media/prad" in dirs and "06_Kredyty" in dirs
    assert not any("{" in d for d in dirs)


def test_quarter_is_taken_from_date_or_period(dt):
    """Kwartał zestawienia liczony z daty (marzec = Q1), a gdy okres jest podany, z okresu."""
    assert dt.target_dir("zestawienie_brokera", None, "2026-03-12", SLUG) == "03_Broker/zestawienia/2026-Q1"
    assert dt.target_dir("zestawienie_brokera", None, "2026-11-02", SLUG) == "03_Broker/zestawienia/2026-Q4"
    assert dt.target_dir("zestawienie_brokera", None, "2026-11-02", SLUG, 2025, 2) == "03_Broker/zestawienia/2025-Q2"


def test_unknown_type_and_type_without_archive_place_return_none(dt):
    """Typ spoza mapy i typ bez katalogu (korespondencja, nieznane) nie mają miejsca w archiwum."""
    assert dt.target_dir("wymyslony", None, DAY, SLUG) is None
    assert dt.target_dir("korespondencja", None, DAY, SLUG) is None


@pytest.mark.parametrize("slug", ["../x", "a/b", "..", "", "Acme Corp", ".ukryty"])
def test_unsafe_contractor_slug_is_rejected(dt, slug):
    """Slug kontrahenta, który mógłby wyjść poza katalog albo złamać ścieżkę, jest odrzucany."""
    with pytest.raises(ValueError):
        dt.target_dir("umowa_zlecenia", None, DAY, slug)


def test_unsafe_slug_is_ignored_when_template_does_not_use_it(dt):
    """Slug nie jest sprawdzany, gdy szablon go nie używa (np. kredyt), więc nic nie zmienia się dla takich typów."""
    assert dt.target_dir("kredyt", None, DAY, "") == "06_Kredyty"


def mutate(change) -> dict:
    """Kopia minimalnej mapy po zastosowaniu zmiany `change(typy)`."""
    data = copy.deepcopy(minimal())
    change(data["typy"])
    return data


@pytest.mark.parametrize("change, expected", [
    (lambda t: t["polisa"].update(katalog="/etc/{podtyp}"), "ścieżką względną"),
    (lambda t: t["polisa"].update(katalog="a/../b/{podtyp}"), "ścieżką względną"),
    (lambda t: t["polisa"].update(katalog="a b/{podtyp}"), "ścieżką względną"),
    (lambda t: t["polisa"].update(katalog="05/{nieznane}/{podtyp}"), "nieznane miejsce {nieznane}"),
    (lambda t: t["polisa"].pop("katalog"), "idą w parze"),
    (lambda t: t["polisa"].pop("plik"), "idą w parze"),
    (lambda t: t["polisa"].update(plik="Duże Litery"), "człon nazwy pliku"),
    (lambda t: t["polisa"].pop("nazwa"), "brak pola 'nazwa'"),
    (lambda t: t["polisa"].update(wymyslone=1), "nieznane pole 'wymyslone'"),
    (lambda t: t["polisa"].update(podtyp_domyslny="nie-ma"), "podtyp_domyslny"),
    (lambda t: t["polisa"].pop("podtyp_domyslny"), "podtyp_domyslny"),
    (lambda t: t["polisa"].update(podtypy={}, podtyp_domyslny=None), "nie ma podtypów"),
    (lambda t: t["polisa"]["podtypy"].update(zly={"tag": "Duże"}), "tag musi być"),
    (lambda t: t["polisa"]["podtypy"].update(zly={"inne_pole": 1}), "dozwolone pola"),
    (lambda t: t["polisa"]["podtypy"].update({"zły podtyp": {}}), "niedozwolona nazwa podtypu"),
    (lambda t: t["polisa"].update(dziedziny="ubezpieczenia"), "'dziedziny' to lista"),
    (lambda t: t.update({"Zly Klucz": {"nazwa": "X", "dziedziny": []}}), "klucz typu"),
    (lambda t: t["polisa"].update(nazwa_ui=5), "'nazwa_ui' musi być tekstem"),
    (lambda t: t["polisa"].pop("opis_dla_modelu"), "brak pola 'opis_dla_modelu'"),
    (lambda t: t["polisa"].update(opis_dla_modelu="dwie\nlinie"), "brak pola 'opis_dla_modelu'"),
    (lambda t: t["polisa"].update(regula="([niezamknięty"), "wielką lub polską literę"),
    (lambda t: t["polisa"].update(regula="([niezamkniety"), "błędne wyrażenie regularne"),
    (lambda t: t["polisa"].update(regula="Polisa"), "wielką lub polską literę"),
    (lambda t: t["polisa"]["podtypy"]["auto"].update(regula="ubezpieczenie ŻYCIA"), "wielką lub polską literę"),
    (lambda t: t["polisa"].update(regula=""), "niepustym tekstem"),
    (lambda t: t["polisa"].update(wygrywa_z=["nie_ma_takiego"]), "nieznaną etykietę 'nie_ma_takiego'"),
    (lambda t: t["polisa"].update(wygrywa_z="nieznane"), "'wygrywa_z' to lista"),
])
def test_validator_reports_each_kind_of_mistake(change, expected):
    """Każdy rodzaj błędu w mapie jest zgłaszany z opisem po polsku (a poprawna minimalna mapa przechodzi)."""
    parse_doctypes(minimal())  # punkt odniesienia: bez zmian jest poprawna
    with pytest.raises(DoctypesError, match=expected.replace("{", r"\{").replace("}", r"\}").replace("'", ".")):
        parse_doctypes(mutate(change))


def test_validator_reports_all_mistakes_at_once():
    """Wszystkie błędy trafiają do jednego komunikatu, żeby nie poprawiać mapy w pętli po jednym."""
    data = mutate(lambda t: t["polisa"].update(katalog="/x", plik="Zle", wymyslone=1))
    with pytest.raises(DoctypesError) as info:
        parse_doctypes(data)
    assert str(info.value).count(";") >= 2


@pytest.mark.parametrize("data", [None, [], {}, {"typy": {}}, {"typy": []}, {"wersja": 1}])
def test_map_without_types_section_is_rejected(data):
    """Pusta mapa albo zła struktura główna to błąd z czytelnym komunikatem."""
    with pytest.raises(DoctypesError, match="brak sekcji 'typy'"):
        parse_doctypes(data)


def test_user_map_replaces_default_entirely(tmp_path):
    """Własna mapa użytkownika zastępuje domyślną w całości."""
    user = tmp_path / "typy-dokumentow.yaml"
    user.write_text(yaml.safe_dump(minimal(), sort_keys=False), encoding="utf-8")
    assert load_doctypes(user_file=user, default_file=DEFAULT_DOCTYPES).labels() == ("polisa", "nieznane")


def test_broken_user_map_is_an_error_not_a_silent_fallback(tmp_path):
    """Zepsuta własna mapa daje błąd z nazwą pliku (nie wraca po cichu do domyślnej)."""
    user = tmp_path / "typy-dokumentow.yaml"
    user.write_text("typy: [to nie jest słownik", encoding="utf-8")
    with pytest.raises(DoctypesError, match="typy-dokumentow.yaml"):
        load_doctypes(user_file=user, default_file=DEFAULT_DOCTYPES)


def test_missing_maps_raise_clear_error(tmp_path):
    """Brak obu plików (użytkownika i domyślnego) to czytelny błąd."""
    with pytest.raises(DoctypesError, match="brak mapy typów"):
        load_doctypes(user_file=tmp_path / "a.yaml", default_file=tmp_path / "b.yaml")


def test_rules_overrides_and_model_labels_come_from_the_map(dt):
    """Reguły, pierwszeństwo (aneks > umowa) i definicje typów dla modelu są wyliczane z mapy; każda etykieta ma definicję."""
    assert ("pit", "PIT-38", dt.types["pit"].podtypy[2].regula) in dt.rules()
    assert dt.overrides() == {"aneks_umowy": {"umowa_zlecenia", "umowa_najmu"}, "pit": {"zestawienie_brokera"}}
    lines = dt.model_labels().splitlines()
    assert [line.split(":")[0] for line in lines] == [f"- {k}" for k in dt.labels()]


def test_escaped_uppercase_in_rule_is_allowed():
    """Wielka litera po backslashu to składnia regexu (\\S, \\W, \\B), a nie litera z tekstu: reguła jest poprawna."""
    data = mutate(lambda t: t["polisa"].update(regula=r"polis\S*\W+oc"))
    assert parse_doctypes(data).types["polisa"].regula.pattern == r"polis\S*\W+oc"


def test_new_subtype_is_just_one_entry_in_the_map():
    """Cel M-079: nowy podtyp (polisa na życie) to jeden wpis; katalog, lista wyboru i tag wynikają z niego."""
    data = minimal()
    data["typy"]["polisa"]["podtypy"]["zycie"] = {"tag": "zycie"}
    dt = parse_doctypes(data)
    assert dt.target_dir("polisa", "zycie", DAY, SLUG) == "05_Ubezpieczenia/zycie"
    assert dt.subtypes()["polisa"] == ("auto", "inne", "zycie")
    assert dt.subtype_tags()["zycie"] == "zycie"


def test_sentence_phrase_from_subtype_type_or_name(dt):
    """Nazwa w zdaniu: z podtypu ("umowa na telefon"), z typu ("gwarancja" dla zakupu), z `nazwa` małą literą; nieznany typ = "dokument"."""
    assert dt.phrase("umowa_abonament", "telefon") == "umowa na telefon"
    assert dt.phrase("umowa_abonament", "inne") == "umowa abonamentowa"
    assert dt.phrase("zakup", None) == "gwarancja" and dt.phrase("umowa_najmu", None) == "umowa najmu"
    assert dt.phrase("wymyslony", None) == "dokument"


@pytest.mark.parametrize("change", [lambda t: t["polisa"].update(w_zdaniu=5), lambda t: t["polisa"]["podtypy"]["auto"].update(w_zdaniu="")])
def test_bad_sentence_phrase_is_reported(change):
    """`w_zdaniu` musi być tekstem (w podtypie niepustym)."""
    with pytest.raises(DoctypesError, match="w_zdaniu"):
        parse_doctypes(mutate(change))
