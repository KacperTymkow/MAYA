"""Ewaluacja Mayi na syntetycznym archiwum: ingest fixtures -> indeks -> pytania z questions.yaml.

Działa w katalogu tymczasowym: nie dotyka archiwum deweloperskiego ani prawdziwego dysku.
Użycie: uv run python scripts/eval.py [--no-model]
"""

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent  # Katalog repozytorium.
sys.path.insert(0, str(ROOT))

from maya import index  # noqa: E402
from maya.ask import answer  # noqa: E402
from maya.cards import Card  # noqa: E402
from maya.config import load_llm_config  # noqa: E402
from maya.ingest import apply_item, plan_ingest, sha256_of  # noqa: E402
from maya.init_archive import apply_plan, plan_init  # noqa: E402
from maya.llm import LLMClient  # noqa: E402
from maya.text import fold  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "wplyw"  # Dokumenty syntetyczne (to samo, co w testach).
QUESTIONS = ROOT / "tests" / "eval" / "questions.yaml"  # Zestaw pytań ewaluacyjnych.


def build_archive(tmp: Path) -> tuple[Path, "sqlite3.Connection"]:  # noqa: F821
    """Syntetyczne archiwum w katalogu tymczasowym: fixtures przez prawdziwy ingest (bez modelu)
    oraz zatruty mail dodany jako zatwierdzona korespondencja.
    """
    root = tmp / "arch"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    for f in FIX.iterdir():
        shutil.copy2(f, root / "_wplyw" / f.name)
    con = index.connect(tmp / "idx.sqlite")
    for it in plan_ingest(root, con, llm=None):
        if it.status == "nowy":
            apply_item(root, it, con)
    # Zatruty mail: symulujemy, że Kacper zatwierdził go jako korespondencję (trafia do indeksu).
    rel = "08_Korespondencja/2026-06-02_zlosliwa_korespondencja.eml"
    dest = root / rel
    dest.parent.mkdir(parents=True)
    shutil.copy2(FIX / "mail_zatruty.eml", dest)
    card = Card("korespondencja", rel, sha256_of(dest), "eval", "reczna",
                kontrahent="zlosliwa", data_dokumentu="2026-06-02", streszczenie="Mail o fakturze.")
    dest.with_name(dest.name + ".md").write_text(card.to_markdown(), encoding="utf-8")
    from maya.extract import extract_text

    index.add(con, card, extract_text(dest))
    return root, con


def norm(s: str) -> str:
    """Normalizacja do porównań: `fold()` i bez spacji (także twardych)."""
    return fold(s).replace(" ", "").replace(" ", "")


def main() -> int:
    """Uruchamia pytania z questions.yaml; kod 0 tylko, gdy wszystkie przeszły."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-model", action="store_true", help="sprawdź tylko wskazanie plików, bez odpowiedzi modelu")
    args = ap.parse_args()
    llm = None if args.no_model else LLMClient(load_llm_config())
    questions = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))
    passed = 0
    with tempfile.TemporaryDirectory() as t:
        _, con = build_archive(Path(t))
        for item in questions:
            hits, text = answer(item["q"], con, llm)
            checks = []
            if "file" in item:
                checks.append(("plik", bool(hits) and item["file"] in hits[0].plik))
            if "answer" in item and llm:
                checks.append(("odpowiedź", norm(item["answer"]) in norm(text)))
            if item.get("unknown"):
                checks.append(("nie wiem", fold(text).startswith("nie wiem")))
            for bad in item.get("forbid", []):
                checks.append((f"brak '{bad}'", norm(bad) not in norm(text)))
            ok = all(c for _, c in checks)
            passed += ok
            fails = ", ".join(n for n, c in checks if not c)
            print(f"{'OK  ' if ok else 'FAIL'} {item['q']}")
            if not ok:
                top = hits[0].plik if hits else "(brak trafień)"
                print(f"       nie przeszło: {fails}\n       top: {top}\n       odp: {text[:160]}")
    print(f"\nWynik: {passed}/{len(questions)}")
    return 0 if passed == len(questions) else 1


if __name__ == "__main__":
    raise SystemExit(main())
