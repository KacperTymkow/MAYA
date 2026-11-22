"""Tagi dokumentów (pole `tags` w karcie OKF): słownik zamknięty i deterministyczne nadawanie.

Słownik to plik YAML (`skille/slownik-tagow.yaml`, własna wersja: `~/.config/maya/slownik-tagow.yaml`): reguły tagów
z treści, tag roku i tagi specjalne. Dziedziny typów i tagi podtypów są w mapie typów (`skille/typy-dokumentow.yaml`).
Tag powstaje z typu dokumentu, podtypu, roku i reguł treści; model niczego tu nie wymyśla.
Zasady dla ludzi i modelu: `skille/tagowanie.md`.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from maya.config import user_config_path
from maya.doctypes import DocTypes
from maya.skills import SKILLS_DIR
from maya.text import fold

DEFAULT_VOCABULARY = SKILLS_DIR / "slownik-tagow.yaml"  # Domyślny słownik tagów (w repozytorium).
# Rok jako tag: cztery cyfry.
_YEAR = re.compile(r"^\d{4}$")


class VocabularyError(ValueError):
    """Słownik tagów jest nieczytelny albo ma błędną strukturę."""


@dataclass(frozen=True)
class TagRule:
    """Reguła tagu z treści: wzorzec regex (po fold()) albo pole karty, które ma być ustawione."""

    opis: str  # co oznacza tag (po polsku, dla człowieka i modelu)
    wzorzec: re.Pattern | None = None  # regex na tekście po fold()
    pole: str | None = None  # nazwa pola karty (np. obowiazuje_do); tag, gdy pole jest ustawione
    typy: tuple[str, ...] | None = None  # tylko dla tych typów dokumentów (None = wszystkie)


@dataclass(frozen=True)
class Vocabulary:
    """Wczytany słownik tagów."""

    version: int  # wersja formatu słownika
    domains: dict[str, list[str]]  # typ dokumentu -> tagi dziedzin (z mapy typów)
    subtypes: dict[str, str]  # podtyp -> tag (z mapy typów)
    year: bool  # czy dokument dostaje tag z rokiem
    rules: dict[str, TagRule] = field(default_factory=dict)  # tag -> reguła z treści
    special: tuple[str, ...] = ()  # tagi kart niebędących dokumentami (kontrahent, zasady)
    source: Path | None = None  # plik, z którego wczytano

    def allowed(self) -> set[str]:
        """Wszystkie dozwolone tagi (bez roku, który jest dozwolony zawsze jako `RRRR`)."""
        out = {t for tags in self.domains.values() for t in tags} | set(self.subtypes.values()) | set(self.rules) | set(self.special)
        return out


MOVED_TO_DOCTYPES = ("dziedziny", "podtypy")  # Sekcje przeniesione do mapy typów (M-079): w słowniku są błędem, nie są ignorowane.


def parse_vocabulary(data: dict, source: Path | None = None, doctypes: DocTypes | None = None) -> Vocabulary:
    """Słownik z już wczytanego YAML-a; sprawdza strukturę i kompiluje wzorce.

    Dziedziny typów i tagi podtypów pochodzą z mapy typów (`doctypes`, domyślnie mapa wczytana przez `maya.routing`).
    """
    moved = [k for k in MOVED_TO_DOCTYPES if k in (data or {})]
    if moved:
        raise VocabularyError(f"{source or 'słownik tagów'}: sekcje {', '.join(moved)} są teraz w mapie typów "
                              "(typy-dokumentow.yaml: pola 'dziedziny' i 'tag' podtypu); usuń je ze słownika")
    if doctypes is None:
        from maya.routing import DOCTYPES  # mapa wczytywana raz przy starcie (własna albo domyślna)
        doctypes = DOCTYPES
    try:
        rules = {}
        for tag, spec in (data.get("z_tresci") or {}).items():
            pattern = re.compile(spec["wzorzec"]) if spec.get("wzorzec") else None
            if not pattern and not spec.get("pole"):
                raise VocabularyError(f"reguła '{tag}' nie ma ani wzorca, ani pola")
            typy = tuple(str(t) for t in spec["typy"]) if spec.get("typy") else None
            rules[tag] = TagRule(spec.get("opis", ""), pattern, spec.get("pole"), typy)
        domains = {k: list(v) for k, v in doctypes.domains().items() if v}
        subtypes = doctypes.subtype_tags()
        special = tuple(str(t) for t in (data.get("specjalne") or ()))
        return Vocabulary(int(data.get("wersja", 1)), domains, subtypes, bool(data.get("rok", True)), rules, special, source)
    except (re.error, KeyError, TypeError, AttributeError, ValueError) as e:
        raise VocabularyError(f"błędny słownik tagów: {e}") from e


def user_vocabulary_path() -> Path:
    """Własny słownik: `slownik-tagow.yaml` obok pliku konfiguracji (`~/.config/maya/`)."""
    return user_config_path().with_name("slownik-tagow.yaml")


def load_vocabulary(user_file: Path | None = None, default_file: Path | None = None) -> Vocabulary:
    """Słownik użytkownika (jeśli istnieje, zastępuje domyślny w całości), w przeciwnym razie domyślny."""
    for path in (user_file or user_vocabulary_path(), default_file or DEFAULT_VOCABULARY):
        if path.is_file():
            try:
                return parse_vocabulary(yaml.safe_load(path.read_text(encoding="utf-8")) or {}, path)
            except (OSError, yaml.YAMLError) as e:
                raise VocabularyError(f"nie można wczytać {path}: {e}") from e
    raise VocabularyError("brak słownika tagów (skille/slownik-tagow.yaml)")


def derive_tags(vocab: Vocabulary, typ: str, podtyp: str | None, year: int | str | None, text: str = "",
                fields: dict | None = None) -> list[str]:
    """Tagi dokumentu w stałej kolejności: dziedziny, podtyp, rok, tagi z treści i z pól.

    `fields`: pola karty do reguł `pole` (np. `{"obowiazuje_do": "2026-12-31"}`). Bez duplikatów.
    """
    tags = list(vocab.domains.get(typ, []))
    if podtyp and podtyp in vocab.subtypes:
        tags.append(vocab.subtypes[podtyp])
    if vocab.year and year and _YEAR.match(str(year)):
        tags.append(str(year))
    folded = fold(text)
    for tag, rule in vocab.rules.items():
        if rule.typy is not None and typ not in rule.typy:
            continue  # reguła ograniczona do innych typów (np. do-zaplaty nie dotyczy rachunku wystawionego przeze mnie)
        if (rule.wzorzec and rule.wzorzec.search(folded)) or (rule.pole and (fields or {}).get(rule.pole)):
            tags.append(tag)
    return list(dict.fromkeys(tags))


def unknown_tags(vocab: Vocabulary, tags: list[str]) -> list[str]:
    """Tagi spoza słownika (rok `RRRR` jest zawsze dozwolony)."""
    allowed = vocab.allowed()
    return [t for t in tags if t not in allowed and not _YEAR.match(t)]
