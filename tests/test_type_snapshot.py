"""Zachowanie typów dokumentów (katalogi, nazwy plików, tagi, reguły) zgadza się ze wzorcem `tests/fixtures/zamrozone-typy.yaml`.

Wzorzec chroni refaktoryzację mapy typów (M-079): zmiana, która coś przesuwa, wywala test z widocznym diffem.
Świadoma zmiana typów: `uv run python scripts/snapshot_types.py` (obejrzyj różnice), potem `--write`.
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def snap():
    """Moduł `scripts/snapshot_types.py` zaimportowany bez dokładania scripts/ do sys.path."""
    spec = importlib.util.spec_from_file_location("snapshot_types", ROOT / "scripts" / "snapshot_types.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_behavior_matches_golden_file(snap):
    """Aktualny kod daje dokładnie to samo zdjęcie, co plik wzorcowy; przy różnicy test pokazuje diff i jak go zaktualizować."""
    expected = snap.GOLDEN.read_text(encoding="utf-8")
    changes = snap.diff(expected, snap.dump(snap.snapshot()))
    assert not changes, ("Zachowanie typów różni się od wzorca. Jeśli zmiana jest zamierzona: "
                         "uv run python scripts/snapshot_types.py --write\n" + "\n".join(changes))


def test_snapshot_is_deterministic(snap):
    """Dwa kolejne zdjęcia są identyczne (inaczej test wyżej byłby losowy i błędów nie dałoby się powtórzyć)."""
    assert snap.dump(snap.snapshot()) == snap.dump(snap.snapshot())


def test_snapshot_ignores_user_configuration(snap, tmp_path, monkeypatch):
    """Własny słownik tagów użytkownika nie zmienia zdjęcia (liczone jest z domyślnego słownika z repo)."""
    before = snap.dump(snap.snapshot())
    config = tmp_path / "maya"
    config.mkdir()
    (config / "slownik-tagow.yaml").write_text("wersja: 1\nrok: false\n", encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert snap.dump(snap.snapshot()) == before


def test_snapshot_detects_removed_subtype(snap, monkeypatch):
    """Usunięcie podtypu z kodu daje różnicę (dowód, że zdjęcie coś wyłapuje)."""
    from maya import routing
    monkeypatch.setattr(routing, "SUBTYPES", {**routing.SUBTYPES, "polisa": ("auto", "mieszkanie", "inne")})
    changes = snap.diff(snap.GOLDEN.read_text(encoding="utf-8"), snap.dump(snap.snapshot()))
    assert any("zdrowie" in line for line in changes)


def test_snapshot_detects_changed_rule(snap, monkeypatch):
    """Zmiana wzorca reguły klasyfikacji daje różnicę."""
    import re
    from maya import classify
    rules = list(classify.RULES)
    rules[0] = (rules[0][0], rules[0][1], re.compile(r"\bpit[- ]?99\b"))
    monkeypatch.setattr(classify, "RULES", rules)
    changes = snap.diff(snap.GOLDEN.read_text(encoding="utf-8"), snap.dump(snap.snapshot()))
    assert any("pit[- ]?99" in line for line in changes)


def test_diff_is_empty_for_equal_texts_and_limited_for_large_ones(snap):
    """`diff`: puste dla równych tekstów, a dla bardzo różnych ucięte do limitu linii."""
    assert snap.diff("a: 1\n", "a: 1\n") == []
    assert len(snap.diff("", "\n".join(f"k{i}: {i}" for i in range(500)), limit=60)) == 60
