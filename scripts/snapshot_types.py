"""Zdjęcie zachowania typów dokumentów: pilnuje, żeby refaktoryzacja (M-079) niczego nie zmieniła po cichu.

Dla każdego typu i podtypu liczy to, co Maya z nich wyprowadza: katalog docelowy, nazwę pliku, tagi, a także
tabele (etykiety, podtypy, katalogi archiwum, nazwy w interfejsie), wzorce reguł klasyfikacji i prompt klasyfikacji modelem. Wynik jest
porównywany z plikiem wzorcowym `tests/fixtures/zamrozone-typy.yaml` (test: `tests/test_type_snapshot.py`).

Użycie:
  uv run python scripts/snapshot_types.py           # pokazuje różnice względem pliku wzorcowego (tylko odczyt)
  uv run python scripts/snapshot_types.py --write   # SWIADOMIE zapisuje nowy wzorzec (po zmianie typów)
Kod wyjścia: 0 = zgodne, 1 = są różnice. Różnicę po zmianie typów zawsze obejrzyj, zanim użyjesz `--write`.
"""

import argparse
import difflib
import os
import sys
from pathlib import Path

import yaml

from maya import classify, init_archive, routing, tags

ROOT = Path(__file__).resolve().parent.parent  # Korzeń repozytorium.

GOLDEN = ROOT / "tests" / "fixtures" / "zamrozone-typy.yaml"  # Plik wzorcowy zachowania typów.
SAMPLE_DAY = "2026-03-12"  # Data dokumentu użyta do liczenia ścieżek i nazw plików.
SAMPLE_COUNTERPARTY = "acme"  # Slug kontrahenta użyty do liczenia ścieżek i nazw plików.
TRIGGER_TEXT = "do zapłaty termin płatności nadpłata do zwrotu gwarancja"  # Tekst uruchamiający reguły tagów z treści.
UNKNOWN_SUBTYPE = "(nieznany)"  # Podtyp spoza listy: sprawdza zachowanie awaryjne (zwykle katalog `inne`).
NO_SUBTYPE = "(brak)"  # Klucz w zdjęciu dla dokumentu bez podtypu.


def classification_prompt() -> str:
    """Prompt systemowy klasyfikacji modelem (z instrukcjami włączonymi), niezależnie od `MAYA_SKILLE` w środowisku.

    Ten sam prompt = model widzi to samo = jakość klasyfikacji nie mogła się zmienić (bez wielominutowego pomiaru).
    """
    saved = os.environ.pop("MAYA_SKILLE", None)
    try:
        return classify._prompt("TREŚĆ")[0]["content"]
    finally:
        if saved is not None:
            os.environ["MAYA_SKILLE"] = saved


def snapshot() -> dict:
    """Zdjęcie zachowania typów jako zwykłe słowniki i listy (bez zapisu i bez sieci)."""
    vocab = tags.load_vocabulary(user_file=Path("/nie-ma-takiego-pliku"), default_file=tags.DEFAULT_VOCABULARY)
    types: dict = {}
    for typ in routing.LABELS:
        per_subtype: dict = {}
        subtypes = [None, *routing.SUBTYPES.get(typ, ()), UNKNOWN_SUBTYPE]
        for sub in subtypes:
            try:
                file_name = routing.canonical_name(SAMPLE_DAY, SAMPLE_COUNTERPARTY, typ, ".pdf")
            except KeyError:
                file_name = None  # typ bez miejsca w archiwum (korespondencja, nieznane)
            per_subtype[sub or NO_SUBTYPE] = {
                "katalog": routing.target_dir(typ, sub, SAMPLE_DAY, SAMPLE_COUNTERPARTY),
                "katalog_z_okresem": routing.target_dir(typ, sub, SAMPLE_DAY, SAMPLE_COUNTERPARTY, 2025, 3),
                "plik": file_name,
                "tagi": tags.derive_tags(vocab, typ, sub, 2026),
                "tagi_z_trescia": tags.derive_tags(vocab, typ, sub, 2026, TRIGGER_TEXT, {"obowiazuje_do": "2027-01-01"}),
            }
        types[typ] = per_subtype
    return {
        "tabele": {
            "etykiety": list(routing.LABELS),
            "do_wyboru_recznego": list(routing.ROUTABLE),
            "czlon_nazwy_pliku": dict(routing.SHORT),
            "nazwy_w_tytulach": dict(routing.TYPE_NAMES),
            "podtypy": {k: list(v) for k, v in routing.SUBTYPES.items()},
            "nazwy_w_interfejsie": dict(routing.DOCTYPES.ui_names()),
            "katalogi_archiwum": list(init_archive.ARCHIVE_DIRS),
        },
        "typy": types,
        "prompt_klasyfikacji": classification_prompt(),
        "reguly_klasyfikacji": [[label, sub, rx.pattern] for label, sub, rx in classify.RULES],
        "reguly_pierwszenstwo": {k: sorted(v) for k, v in classify.OVERRIDES.items()},
    }


def dump(data: dict) -> str:
    """Zdjęcie jako tekst YAML (stały porządek kluczy, polskie znaki bez zamiany na kody)."""
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=True, width=200)


def diff(expected: str, actual: str, limit: int = 60) -> list[str]:
    """Pierwsze `limit` linii różnic (plik wzorcowy -> kod), puste, gdy teksty są identyczne."""
    lines = difflib.unified_diff(expected.splitlines(), actual.splitlines(), "wzorzec", "kod", lineterm="", n=1)
    return list(lines)[:limit]


def main(argv: list[str] | None = None) -> int:
    """CLI: bez opcji porównuje kod z wzorcem (kod 1 przy różnicach); `--write` zapisuje nowy wzorzec."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="zapisz nowy wzorzec (świadoma zmiana typów)")
    args = ap.parse_args(argv)
    actual = dump(snapshot())
    if args.write:
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(actual, encoding="utf-8")
        print(f"Zapisano wzorzec: {GOLDEN.relative_to(ROOT)}")
        return 0
    expected = GOLDEN.read_text(encoding="utf-8") if GOLDEN.is_file() else ""
    changes = diff(expected, actual)
    print("Zgodne z wzorcem." if not changes else "\n".join(changes))
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
