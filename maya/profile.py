"""Profil właściciela: kim jestem w dokumentach (nazwy, pod którymi występuję), żeby kontrahentem była druga strona.

Dokumenty mają zwykle dwie strony (wykonawca i zamawiający, sprzedawca i nabywca). Maya musi wiedzieć, która z nich
to Ty, inaczej wybrałaby Ciebie jako kontrahenta. Profil to lista nazw (imię i nazwisko w dowolnej kolejności,
bez znaczenia polskich znaków; ewentualnie nazwa własnej firmy). Leży lokalnie w `~/.config/maya/ja.yaml`
(poza repozytorium); zawiera tylko nazwy, nigdy PESEL-u, NIP-u ani numerów kont. Zmienna `MAYA_WLASCICIEL`
(nazwy rozdzielone średnikiem) dodaje nazwy na czas jednego uruchomienia.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from maya.config import user_config_path
from maya.text import fold

ENV_VAR = "MAYA_WLASCICIEL"  # Nazwy właściciela rozdzielone średnikiem (dodatkowo do pliku ja.yaml).


def profile_path() -> Path:
    """Plik profilu: `ja.yaml` obok pliku konfiguracji (`~/.config/maya/ja.yaml`)."""
    return user_config_path().with_name("ja.yaml")


def _words(text: str) -> frozenset[str]:
    """Słowa nazwy po `fold()` (małe litery, bez polskich znaków), bez kolejności."""
    return frozenset(re.findall(r"[a-z0-9]+", fold(text)))


def same_name(a: str, b: str) -> bool:
    """Czy dwa zapisy to ta sama nazwa (te same słowa, bez względu na kolejność, wielkość liter i polskie znaki)."""
    return bool(_words(a)) and _words(a) == _words(b)


@dataclass(frozen=True)
class Profile:
    """Nazwy, pod którymi właściciel występuje w dokumentach."""

    names: tuple[str, ...] = ()  # np. ("Adam Wzorów",); puste = Maya nie wie, kim jesteś

    def is_me(self, text: str) -> bool:
        """Czy tekst (nazwa strony z dokumentu) to właściciel.

        Dopasowanie bez polskich znaków i bez kolejności słów: "Wzorów Adam" i "Adam Wzorow" to ta sama osoba,
        a "Adam Wzorów ul. Testowa 1" też (wszystkie słowa mojej nazwy występują w tekście strony).
        """
        candidate = _words(text)
        if not candidate:
            return False
        for name in self.names:
            mine = _words(name)
            if mine and (mine <= candidate or candidate <= mine):
                return True
        return False


def load_profile(path: Path | None = None) -> Profile:
    """Profil z `ja.yaml` i zmiennej `MAYA_WLASCICIEL`; brak pliku daje pusty profil (nie błąd)."""
    names: list[str] = []
    file = path or profile_path()
    if file.is_file():
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
            names += [str(n).strip() for n in (data.get("nazwy") or []) if str(n).strip()]
        except (OSError, yaml.YAMLError, AttributeError):
            pass  # zepsuty plik profilu nie może zatrzymać Mayi: traktujemy jak pusty
    names += [n.strip() for n in os.environ.get(ENV_VAR, "").split(";") if n.strip()]
    return Profile(tuple(dict.fromkeys(names)))


def save_profile(names: list[str], path: Path | None = None) -> Path:
    """Zapisuje nazwy do `ja.yaml` (zastępuje poprzednią zawartość tego pliku) i zwraca jego ścieżkę."""
    file = path or profile_path()
    file.parent.mkdir(parents=True, exist_ok=True)
    clean = list(dict.fromkeys(n.strip() for n in names if n.strip()))
    text = "# Kim jestem w dokumentach (Maya wybiera jako kontrahenta stronę, która NIE jest mną).\n"
    text += yaml.safe_dump({"nazwy": clean}, allow_unicode=True, sort_keys=False)
    file.write_text(text, encoding="utf-8")
    return file
