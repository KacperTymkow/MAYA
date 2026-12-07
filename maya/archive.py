"""Wykrywanie korzenia archiwum i bezpieczna praca na ścieżkach względnych.

Archiwum może leżeć w zwykłym folderze, na pendrivie albo dysku sieciowym, a ten sam dysk bywa podłączany
na zmianę na dwa sposoby (np. przez sieć albo kablem). Kod nigdy nie ma ścieżki na sztywno: korzeń wskazuje
`ARCHIWUM_ROOT` (`/path`) albo lista miejsc do sprawdzenia `ARCHIWUM_KANDYDACI` z konfiguracji użytkownika.
W kartach i indeksach zapisujemy wyłącznie ścieżki względne, więc zmiana sposobu podłączenia niczego nie psuje.
"""

import os
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from maya.config import load_env

ENV_VAR = "ARCHIWUM_ROOT"  # Zmienna środowiskowa (lub wpis w .env) nadpisująca wykrywanie korzenia archiwum.
# Miejsca do sprawdzenia po kolei, rozdzielone jak w PATH (`:` w Linuksie i macOS, `;` w Windowsie),
# np. dysk sieciowy, a potem ten sam dysk przez USB. Wygrywa pierwsze niepuste.
CANDIDATES_VAR = "ARCHIWUM_KANDYDACI"


def candidates_from_env(env: dict[str, str]) -> tuple[Path, ...]:
    """Lista kandydatów na korzeń archiwum z `ARCHIWUM_KANDYDACI` (pusta, gdy zmienna nie jest ustawiona)."""
    raw = env.get(CANDIDATES_VAR, "")
    return tuple(Path(p.strip()).expanduser() for p in raw.split(os.pathsep) if p.strip())


class ArchiveUnavailable(RuntimeError):
    """Archiwum niedostępne. Nie ponawiaj w pętli: pierwszy dostęp przez automount
    może trwać kilka sekund, ale to jedna próba, nie powód do retry."""


def _is_usable(path: Path) -> bool:
    """Katalog istnieje i nie jest pusty (pusty punkt montowania = dysk niezamontowany)."""
    try:
        return path.is_dir() and any(path.iterdir())
    except OSError:  # np. SMB wyłączony, brak uprawnień, przerwane połączenie
        return False


def archive_configured(env: dict[str, str] | None = None) -> bool:
    """Czy cokolwiek wskazuje archiwum (`ARCHIWUM_ROOT` albo `ARCHIWUM_KANDYDACI`).

    False oznacza pierwsze uruchomienie: Maya prowadzi przez założenie archiwum. True przy niedostępnym archiwum to inna
    sytuacja (np. odłączony pendrive) i wtedy Maya niczego nie zakłada sama.
    """
    if env is None:
        load_env()
        env = os.environ  # type: ignore[assignment]
    return bool(env.get(ENV_VAR, "").strip() or candidates_from_env(env))


def find_archive_root(
    candidates: Sequence[Path] | None = None, env: dict[str, str] | None = None
) -> Path:
    """Zwraca korzeń archiwum albo rzuca `ArchiveUnavailable`.

    1. `ARCHIWUM_ROOT` (jeśli ustawione) ma pierwszeństwo i nie ma dla niego fallbacku:
       jawne nadpisanie, które nie działa, to błąd, a nie ciche przejście na inny dysk.
    2. W przeciwnym razie pierwszy użyteczny z `candidates` (domyślnie z `ARCHIWUM_KANDYDACI`).
    """
    if env is None:
        load_env()
        env = os.environ  # type: ignore[assignment]
    override = env.get(ENV_VAR, "").strip()
    if override:
        path = Path(override).expanduser()
        if _is_usable(path):
            return path
        raise ArchiveUnavailable(
            f"archiwum niedostępne: {ENV_VAR}={path} nie istnieje albo jest puste"
        )
    paths = tuple(candidates) if candidates is not None else candidates_from_env(env)
    if not paths:
        raise ArchiveUnavailable(
            f"archiwum niedostępne: nie wskazano, gdzie leży. Wskaż folder komendą /path albo w {ENV_VAR}"
        )
    for path in paths:
        if _is_usable(path):
            return path
    tried = ", ".join(str(p) for p in paths)
    raise ArchiveUnavailable(
        f"archiwum niedostępne (sprawdzono: {tried}). Dysk może być niepodłączony albo dysk sieciowy "
        "dopiero się montuje: sprawdź połączenie i spróbuj ponownie ręcznie."
    )


def to_relative(path: Path | str, root: Path) -> str:
    """Ścieżka bezwzględna -> względna wobec korzenia (z `/`, bez `..`)."""
    try:
        rel = Path(path).relative_to(root)
    except ValueError as e:
        raise ValueError(f"ścieżka {path} leży poza archiwum {root}") from e
    return rel.as_posix()


def from_relative(rel: str, root: Path) -> Path:
    """Ścieżka względna z karty -> bezwzględna. Odrzuca absolutne i wychodzące poza korzeń."""
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"niedozwolona ścieżka względna: {rel!r}")
    return root.joinpath(*p.parts)
