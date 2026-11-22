"""Routing czyta mapę typów: stałe i `target_dir` pochodzą z `skille/typy-dokumentow.yaml`, a własna mapa użytkownika działa.

Dowody w osobnych procesach (`python -c`), bo mapa wczytuje się przy starcie: nie psują stanu pozostałych testów.
Pełna zgodność z dotychczasowym zachowaniem: `tests/test_type_snapshot.py` i `tests/test_doctypes.py`.
"""

import os
import subprocess
import sys
from pathlib import Path

import yaml

from maya import routing
from maya.classify import Classification
from maya.ingest import build_item
from maya.doctypes import DEFAULT_DOCTYPES, load_doctypes

ROOT = Path(__file__).resolve().parent.parent


def run_python(code: str, config_home: Path) -> subprocess.CompletedProcess:
    """Uruchamia kod w osobnym procesie z `XDG_CONFIG_HOME` wskazującym na podany katalog (izolowana konfiguracja)."""
    # UTF-8 po obu stronach potoku: na Windowsie domyślne cp1252 zamienia "ą" w komunikacie na "\\u0105".
    env = {**os.environ, "XDG_CONFIG_HOME": str(config_home), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")


def test_routing_constants_are_derived_from_the_default_map():
    """Stałe routingu są dokładnie tym, co wylicza domyślna mapa (nie osobnymi tabelami)."""
    dt = load_doctypes(user_file=Path("/nie-ma-takiego-pliku"), default_file=DEFAULT_DOCTYPES)
    assert (routing.LABELS, routing.SHORT, routing.TYPE_NAMES, routing.ROUTABLE, routing.SUBTYPES) == (
        dt.labels(), dt.short(), dt.names(), dt.routable(), dt.subtypes())


def test_user_map_changes_routing(tmp_path):
    """Własna mapa w `~/.config/maya/` zmienia etykiety i katalogi routingu: dopisanie typu = wpis w mapie."""
    data = yaml.safe_load(DEFAULT_DOCTYPES.read_text(encoding="utf-8"))
    data["typy"]["polisa"]["podtypy"]["zycie"] = {"tag": "zycie"}
    data["typy"]["wyciag_bankowy"] = {"nazwa": "Wyciąg bankowy", "plik": "wyciag", "katalog": "10_Bank/{rok}", "dziedziny": [],
                                      "opis_dla_modelu": "wyciąg z konta bankowego"}
    config = tmp_path / "maya"
    config.mkdir()
    (config / "typy-dokumentow.yaml").write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    done = run_python("from maya import routing as r; "
                      "print(r.target_dir('polisa', 'zycie', '2026-01-05', 'pzu')); "
                      "print(r.target_dir('wyciag_bankowy', None, '2026-01-05', 'bank')); "
                      "print('wyciag_bankowy' in r.LABELS, r.SUBTYPES['polisa'])", tmp_path)
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == ["05_Ubezpieczenia/zycie", "10_Bank/2026", "True ('auto', 'mieszkanie', 'zdrowie', 'inne', 'zycie')"]


def test_new_type_in_user_map_is_recognized_by_rule_and_offered_to_the_model(tmp_path):
    """Cel M-079: nowy typ dopisany TYLKO w mapie jest rozpoznawany regułą, ma katalog i trafia do listy etykiet i promptu modelu."""
    data = yaml.safe_load(DEFAULT_DOCTYPES.read_text(encoding="utf-8"))
    data["typy"]["wyciag_bankowy"] = {"nazwa": "Wyciąg bankowy", "nazwa_ui": "wyciąg bankowy", "plik": "wyciag",
                                      "katalog": "10_Bank/{rok}", "dziedziny": ["finanse"],
                                      "opis_dla_modelu": "wyciąg z konta bankowego", "regula": "wyciag z rachunku bankowego"}
    config = tmp_path / "maya"
    config.mkdir()
    (config / "typy-dokumentow.yaml").write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    done = run_python("from maya import classify as c, routing as r; "
                      "x = c.classify('WYCIĄG Z RACHUNKU BANKOWEGO za październik 2026'); "
                      "print(x.typ, x.method, x.confidence); "
                      "print('- wyciag_bankowy: wyciąg z konta bankowego' in c._prompt('t')[0]['content']); "
                      "print(r.target_dir(x.typ, None, '2026-10-31', 'mbank'))", tmp_path)
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == ["wyciag_bankowy regula 1.0", "True", "10_Bank/2026"]


def test_broken_user_map_stops_startup_with_clear_message(tmp_path):
    """Zepsuta własna mapa zatrzymuje start z nazwą pliku i opisem błędu (nie jest po cichu zastępowana domyślną)."""
    config = tmp_path / "maya"
    config.mkdir()
    (config / "typy-dokumentow.yaml").write_text("typy:\n  polisa:\n    nazwa: Polisa\n    katalog: /etc/passwd\n", encoding="utf-8")
    done = run_python("import maya.routing", tmp_path)
    assert done.returncode != 0
    assert "DoctypesError" in done.stderr and "typy-dokumentow.yaml" in done.stderr and "ścieżką względną" in done.stderr


def test_contractor_name_without_latin_letters_goes_to_review_not_to_odd_folder(tmp_path):
    """Kontrahent w innym alfabecie (pusty slug) nie tworzy katalogu z pustym członem ani nie wywala przyjęcia: idzie do przeglądu z powodem."""
    cls = Classification("umowa_zlecenia", None, 1.0, "regula")
    item = build_item(tmp_path, tmp_path / "plik.pdf", "a" * 64, "Umowa zlecenia", cls, "2026-03-12", "Москва ООО")
    assert item.status == "do_przegladu" and "nie ma liter a-z" in item.reason
