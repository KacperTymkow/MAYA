"""Tworzy strukturę katalogów archiwum i `ZASADY.md`.

Domyślnie tylko pokazuje plan (`--dry-run`). Zapis wymaga `--apply` i potwierdzenia.
Niczego nie nadpisuje ani nie kasuje; istniejące katalogi i pliki zostawia w spokoju.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from maya.archive import ArchiveUnavailable, find_archive_root
from maya.routing import DOCTYPES

# Katalogi, które nie wynikają z typów dokumentów (wideo, nieaktywne, kontrahenci, skrzynka odbiorcza).
FIXED_DIRS = ("07_Wideo", "99_Archiwum_nieaktywne", "_kontrahenci", "_wplyw")
# Katalogi nowego archiwum: z mapy typów (stała część szablonów) + stałe. Podkatalogi roczne (RRRR/...) powstają przy wpływie.
ARCHIVE_DIRS: tuple[str, ...] = tuple(sorted(set(DOCTYPES.archive_dirs()) | set(FIXED_DIRS)))
# Istniejące katalogi o starych nazwach: nie tworzymy duplikatu, decyzja o zmianie nazwy
# należy do Kacpra (przenoszenie wymaga potwierdzenia).
LEGACY_ALIASES = {"07_Wideo": "Wideo"}
ZASADY_NAME = "ZASADY.md"  # Nazwa pliku z regułami archiwum w jego korzeniu.
# Wzorzec ZASADY.md w repozytorium (kopiowany do archiwum).
ZASADY_SOURCE = Path(__file__).parent / "data" / "ZASADY.md"


@dataclass(frozen=True)
class Action:
    """Jeden krok planu: `mkdir`, `write` albo `skip` (z powodem w `note`)."""
    kind: str  # "mkdir" | "write" | "skip"
    rel: str  # ścieżka względna katalogu lub pliku
    note: str = ""  # powód pominięcia albo rozmiar pliku

    def __str__(self) -> str:
        """Linia do wydruku planu."""
        tag = {"mkdir": "UTWÓRZ KATALOG", "write": "ZAPISZ PLIK  ", "skip": "POMIŃ         "}
        return f"{tag[self.kind]} {self.rel}" + (f"  ({self.note})" if self.note else "")


def plan_init(root: Path) -> list[Action]:
    """Plan zmian względem aktualnego stanu archiwum. Tylko odczyt."""
    actions: list[Action] = []
    for rel in ARCHIVE_DIRS:
        target = root / rel
        alias = LEGACY_ALIASES.get(rel)
        if target.exists():
            actions.append(Action("skip", rel, "już istnieje"))
        elif alias and (root / alias).exists():
            actions.append(Action("skip", rel, f"istnieje '{alias}': nie tworzę duplikatu"))
        else:
            actions.append(Action("mkdir", rel))
    if (root / ZASADY_NAME).exists():
        actions.append(Action("skip", ZASADY_NAME, "już istnieje: nie nadpisuję"))
    else:
        actions.append(Action("write", ZASADY_NAME, f"{ZASADY_SOURCE.stat().st_size} B"))
    if (root / "index.md").exists():
        actions.append(Action("skip", "index.md", "już istnieje"))
    else:
        actions.append(Action("write", "index.md", "spis archiwum, OKF v0.2"))
    return actions


def apply_plan(root: Path, actions: list[Action]) -> None:
    """Wykonuje plan krótkimi operacjami (FAT32/SMB1). Plik tworzy w trybie wyłącznym ("x")."""
    for a in actions:
        if a.kind == "mkdir":
            (root / a.rel).mkdir(parents=True, exist_ok=True)
        elif a.kind == "write" and a.rel == ZASADY_NAME:
            with open(root / a.rel, "x", encoding="utf-8") as fh:  # FileExistsError, nie nadpisze
                fh.write(ZASADY_SOURCE.read_text(encoding="utf-8"))
        elif a.kind == "write" and a.rel == "index.md":
            from maya.okf import render_index

            with open(root / a.rel, "x", encoding="utf-8") as fh:  # po ZASADY.md, żeby trafiło do spisu
                fh.write(render_index(root, root))


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.init_archive [--root] [--apply] [--yes]`. Domyślnie dry-run.

    Kod 1 = odmowa przy potwierdzeniu, 2 = archiwum niedostępne.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, help="korzeń archiwum (domyślnie find_archive_root())")
    ap.add_argument("--apply", action="store_true", help="wykonaj plan (domyślnie tylko pokaż)")
    ap.add_argument("--yes", action="store_true", help="pomiń pytanie o potwierdzenie")
    args = ap.parse_args(argv)

    try:
        root = args.root or find_archive_root()
    except ArchiveUnavailable as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 2

    actions = plan_init(root)
    print(f"Korzeń archiwum: {root}")
    print("Tryb:", "ZAPIS" if args.apply else "dry-run (nic nie zostanie zmienione)")
    for a in actions:
        print(" ", a)
    todo = [a for a in actions if a.kind != "skip"]
    if not todo:
        print("Nic do zrobienia.")
        return 0
    if not args.apply:
        print(f"\n{len(todo)} zmian do wykonania. Dodaj --apply, aby je zastosować.")
        return 0
    if not args.yes and input(f"\nWykonać {len(todo)} zmian? Wpisz 'tak': ").strip() != "tak":
        print("Przerwano. Nic nie zmieniono.")
        return 1
    apply_plan(root, todo)
    print(f"Gotowe: {len(todo)} zmian.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
