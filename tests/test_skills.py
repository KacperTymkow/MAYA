"""Biblioteka instrukcji: format, zgodność z kodem, nadpisywanie, limity, wstrzykiwanie do promptów, /skille."""

import importlib
import re

import pytest

from maya.ask import SYSTEM, answer_system, build_messages
from maya.classify import _prompt
from maya.routing import LABELS
from maya.skills import (
    MAX_MODEL_CHARS, SKILLS_DIR, TASK_ANSWER, TASK_CLASSIFY, load_skills, model_instructions, parse_skill,
    skills_enabled,
)

REPO_SKILLS = load_skills(user_dir=SKILLS_DIR.with_name("brak-katalogu"))  # instrukcje z repo, bez własnych użytkownika


def write(path, text):
    """Zapisuje plik instrukcji (z katalogami)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def skill_text(name="x", used="[klasyfikacja]", model="Krótko.", opis="Opis."):
    """Minimalna poprawna instrukcja jako tekst."""
    return f"---\nname: {name}\nopis: {opis}\nuzywany_w: {used}\n---\n# T\n\n## Dla modelu\n{model}\n\n## Procedura\nKroki.\n"


def test_repo_has_the_four_instructions_all_valid():
    """W repo są: tagowanie, zapisywanie, czytanie, przeglad; żadna nie ma błędu formatu."""
    assert set(REPO_SKILLS) == {"tagowanie", "zapisywanie", "czytanie", "przeglad"}
    assert {n: s.problem for n, s in REPO_SKILLS.items() if s.problem} == {}


def test_model_sections_fit_the_limit_and_only_prompt_instructions_have_one():
    """Sekcja "Dla modelu" mieści się w limicie; instrukcje tylko dla człowieka jej nie mają (nic nie trafia do promptu)."""
    for s in REPO_SKILLS.values():
        assert len(s.model_text) <= MAX_MODEL_CHARS, s.name
        assert bool(s.model_text) == bool(s.used_in), s.name


def test_classification_prompt_lists_every_label_and_fits_the_limit():
    """Instrukcja `tagowanie` ma miejsce {etykiety}, a gotowa sekcja (z definicjami typów z mapy) wymienia każdą etykietę
    i mieści się w limicie znaków (dłuższe prompty psują Bielika 1.5B, D-05)."""
    from maya.classify import LABELS_PLACEHOLDER
    from maya.routing import DOCTYPES
    text = REPO_SKILLS["tagowanie"].model_text
    assert LABELS_PLACEHOLDER in text
    rendered = text.replace(LABELS_PLACEHOLDER, DOCTYPES.model_labels())
    assert [label for label in LABELS if f"- {label}:" not in rendered] == []
    assert len(rendered) <= MAX_MODEL_CHARS, f"{len(rendered)} znaków: skróć opis_dla_modelu w mapie typów"


def test_every_code_reference_in_instructions_exists():
    """Każde `maya.modul.funkcja` (także Klasa.metoda) w instrukcjach wskazuje na istniejący obiekt."""
    pattern = re.compile(r"`(maya(?:\.[A-Za-z_][A-Za-z_0-9]*)+)`")
    refs = {(s.name, ref) for s in REPO_SKILLS.values() for ref in pattern.findall(s.body)}
    assert len(refs) >= 20
    dead = []
    for name, ref in sorted(refs):
        parts = ref.split(".")
        obj = None
        for cut in range(len(parts), 0, -1):  # najdłuższy prefiks będący modułem, reszta to atrybuty
            try:
                obj = importlib.import_module(".".join(parts[:cut]))
            except ImportError:
                continue
            for attr in parts[cut:]:
                obj = getattr(obj, attr, None)
            break
        if obj is None:
            dead.append(f"{name}: {ref}")
    assert dead == []


def test_tags_and_files_mentioned_in_tagging_instruction_match_the_vocabulary():
    """Tagi z treści (`do-zaplaty`, `zwrot`, `wygasa`) i plik słownika wymieniane w instrukcji istnieją naprawdę."""
    from maya.tags import load_vocabulary
    body = REPO_SKILLS["tagowanie"].body
    assert set(load_vocabulary().rules) <= set(re.findall(r"`([a-z-]+)`", body))
    assert (SKILLS_DIR / "slownik-tagow.yaml").is_file() and "skille/slownik-tagow.yaml" in body


@pytest.mark.parametrize("text, expected", [
    ("bez nagłówka", "brak nagłówka"),
    ("---\nname: x\nopis: o\nuzywany_w: [klasyfikacja]\n---\n# T\nbrak sekcji\n", "brak sekcji"),
    ("---\nname: inna\nopis: o\n---\n", "różni się od nazwy pliku"),
    ("---\nname: x\n---\n", "brak pola `opis`"),
    ("---\nname: x\nopis: o\nuzywany_w: [latanie]\n---\n", "nieznane zadanie"),
    (skill_text(model="a" * (MAX_MODEL_CHARS + 1)), "znaków (limit"),
])
def test_invalid_instructions_are_marked_not_raised(tmp_path, text, expected):
    """Błędna instrukcja nie rzuca wyjątku, tylko dostaje `problem` i nie trafia do promptów."""
    skill = parse_skill(text, tmp_path / "x.md")
    assert expected in skill.problem
    assert model_instructions(TASK_CLASSIFY, {"x": skill}) == ""


def test_user_instruction_replaces_repo_one_by_name(tmp_path):
    """Własna instrukcja o tej samej nazwie zastępuje wersję z repo; nowe nazwy są dodawane."""
    write(tmp_path / "u" / "czytanie.md", skill_text("czytanie", "[odpowiedzi]", "Moja wersja."))
    write(tmp_path / "u" / "moja.md", skill_text("moja", "[]"))
    skills = load_skills(user_dir=tmp_path / "u")
    assert skills["czytanie"].source == "użytkownik" and skills["czytanie"].model_text == "Moja wersja."
    assert skills["tagowanie"].source == "repo" and "moja" in skills


def test_model_instructions_selects_by_task_and_honours_the_switch(monkeypatch):
    """Do zadania trafiają tylko pasujące instrukcje; `MAYA_SKILLE=0` wyłącza wszystko."""
    assert "Wybierz jedną etykietę" in model_instructions(TASK_CLASSIFY, REPO_SKILLS)
    assert "Nie wiem" in model_instructions(TASK_ANSWER, REPO_SKILLS)
    assert "umowa_zlecenia" not in model_instructions(TASK_ANSWER, REPO_SKILLS)
    monkeypatch.setenv("MAYA_SKILLE", "0")
    assert not skills_enabled() and model_instructions(TASK_CLASSIFY, REPO_SKILLS) == ""


def test_prompts_use_instructions_and_fall_back_when_disabled(monkeypatch):
    """Klasyfikator dostaje definicje typów z instrukcji, odpowiedzi jej treść; po wyłączeniu zostają teksty bazowe."""
    assert "wyciąg z rachunku maklerskiego" in _prompt("tekst")[0]["content"]
    assert answer_system() == SYSTEM  # treść instrukcji `czytanie` = zapasowy SYSTEM (identyczne zachowanie)
    assert build_messages("pytanie", [])[0]["content"] == answer_system()
    monkeypatch.setenv("MAYA_SKILLE", "0")
    assert "wyciąg z rachunku" not in _prompt("tekst")[0]["content"] and answer_system() == SYSTEM


def test_classifier_prompt_stays_short_for_the_small_model():
    """Cały prompt systemowy klasyfikatora z instrukcją nie przekracza 900 znaków (D-05: długie prompty psują 1.5B)."""
    assert len(_prompt("x")[0]["content"]) <= 900
