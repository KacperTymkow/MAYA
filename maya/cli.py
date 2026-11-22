"""Polecenie `maya`: uruchamia interfejs Mayi w terminalu (pełny ekran, `maya.tui`).

Klasyczny widok linia po linii został usunięty (D-52): wszystko, co umiał, ma interfejs pełnoekranowy. Opcje `--root`,
`--db` i `--no-model` działają jak wcześniej. Maya wymaga interaktywnego terminala.
"""

import argparse
import sys
from pathlib import Path

from maya.service import Maya


def _tolerate_narrow_encoding() -> None:
    """Przekierowane wyjście na Windowsie ma kodowanie cp1252 (bez "ń", "ś"): znak nie do zapisania zostaje zastąpiony
    znakiem zapytania, zamiast wywracać `maya --help` (wywołuje je instalator)."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main(argv: list[str] | None = None) -> int:
    """Punkt wejścia polecenia `maya` (`[project.scripts]`); kod 2 bez interaktywnego terminala."""
    _tolerate_narrow_encoding()
    ap = argparse.ArgumentParser(prog="maya", description="Maya: lokalna asystentka i archiwum papierów")
    ap.add_argument("--root", type=Path, help="korzeń archiwum (domyślnie ARCHIWUM_ROOT / wykrywanie)")
    ap.add_argument("--db", type=Path, help="plik indeksu (domyślnie MAYA_INDEX_DB / lokalny)")
    ap.add_argument("--no-model", action="store_true", help="bez modelu: tylko wskazywanie plików")
    args = ap.parse_args(argv)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("[błąd] Maya wymaga interaktywnego terminala.", file=sys.stderr)
        return 2
    from maya.tui import run_tui  # Textual ładowany dopiero przy starcie interfejsu

    maya = Maya.open(args.root, args.db, args.no_model, threads=True)
    try:
        return run_tui(maya)
    finally:
        if maya.llm:
            maya.llm.close()


if __name__ == "__main__":
    raise SystemExit(main())
