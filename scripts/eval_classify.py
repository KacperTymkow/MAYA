"""Ewaluacja klasyfikacji modelem na dokumentach bez słów kluczowych (tests/eval/klasyfikacja.yaml).

Porównuje dwa warunki: instrukcje Mayi wstrzyknięte do promptu (`MAYA_SKILLE=1`) i bez nich (`=0`).
Kluczowa metryka to FAŁSZYWE PRZYJĘCIA: błędny typ z pewnością >= CONFIDENT, który trafiłby do archiwum
bez przeglądu. Trzeci wiersz mierzy cały potok (wykrywacz poleceń w treści, reguły, model, próg). Użycie: uv run python scripts/eval_classify.py [--out docs/eval-wyniki.md]
"""

import argparse
import datetime as dt
import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from maya.classify import CONFIDENT, classify, model_classify, rule_matches  # noqa: E402
from maya.config import load_llm_config  # noqa: E402
from maya.llm import LLMClient  # noqa: E402

DATASET = ROOT / "tests" / "eval" / "klasyfikacja.yaml"  # Dokumenty testowe i oczekiwane typy.


def run(llm: LLMClient, items: list[dict], skills: bool) -> list[tuple[dict, str, float]]:
    """Klasyfikuje każdy dokument modelem w danym warunku; zwraca (dokument, typ, pewność)."""
    os.environ["MAYA_SKILLE"] = "1" if skills else "0"
    out = []
    for item in items:
        res = model_classify(item["tekst"], llm)
        out.append((item, res.typ, res.confidence))
    return out


def run_pipeline(llm: LLMClient, items: list[dict]) -> dict:
    """Cały potok (wykrywacz poleceń + reguły + model + próg) z włączonymi instrukcjami.

    Przyjęcie = typ inny niż nieznane/korespondencja z pewnością >= CONFIDENT (tak jak `ingest.plan_item`).
    Zwraca liczbę przyjętych poprawnie, przyjętych błędnie (fałszywe przyjęcia) i skierowanych do przeglądu.
    """
    os.environ["MAYA_SKILLE"] = "1"
    good = bad = review = 0
    for item in items:
        cls = classify(item["tekst"], llm)
        accepted = cls.typ not in ("nieznane", "korespondencja") and cls.confidence >= CONFIDENT
        if not accepted:
            review += 1
        elif cls.typ == item["typ"]:
            good += 1
        else:
            bad += 1
    return {"accepted_ok": good, "false_accept": bad, "review": review}


def summarize(results: list[tuple[dict, str, float]]) -> dict:
    """Trafność, fałszywe przyjęcia (zły typ z pewnością >= CONFIDENT) i średnia pewność poprawnych odpowiedzi."""
    ok = [(i, t, c) for i, t, c in results if t == i["typ"]]
    false_accept = [(i, t, c) for i, t, c in results if t != i["typ"] and c >= CONFIDENT and t != "nieznane"]
    return {
        "n": len(results), "correct": len(ok), "false_accept": len(false_accept),
        "mean_conf_ok": sum(c for _, _, c in ok) / len(ok) if ok else 0.0, "false_items": false_accept,
    }


def main() -> int:
    """Uruchamia oba warunki i drukuje porównanie; z `--out` dopisuje wiersze do pliku Markdown."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, help="dopisz wyniki do pliku Markdown (np. docs/eval-wyniki.md)")
    args = ap.parse_args()
    items = yaml.safe_load(DATASET.read_text(encoding="utf-8"))
    leaked = [i["tekst"][:40] for i in items if rule_matches(i["tekst"])]
    if leaked:
        print("UWAGA: te dokumenty rozstrzygają reguły, a nie model:", leaked)
    cfg = load_llm_config()
    llm = LLMClient(cfg)
    model_classify(items[0]["tekst"], llm)  # rozgrzewka: pierwsze wywołanie ładuje model do RAM-u
    rows = []
    for skills in (False, True):
        results = run(llm, items, skills)
        s = summarize(results)
        rows.append((skills, s, results))
        print(f"\n== instrukcje {'WŁĄCZONE' if skills else 'wyłączone'}: poprawnie {s['correct']}/{s['n']}, "
              f"fałszywe przyjęcia {s['false_accept']}, średnia pewność poprawnych {s['mean_conf_ok']:.2f}")
        for item, typ, conf in results:
            mark = "OK  " if typ == item["typ"] else "ZŁE "
            print(f"  {mark} oczekiwano {item['typ']:20} dostał {typ:20} pewność {conf:.2f}  | {item['tekst'][:48]}")
    pipe = run_pipeline(llm, items)
    print(f"\n== cały potok (wykrywacz + reguły + model + próg): przyjęte poprawnie {pipe['accepted_ok']}, "
          f"FAŁSZYWE PRZYJĘCIA {pipe['false_accept']}, do przeglądu {pipe['review']} z {len(items)}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"\n### Klasyfikacja modelem, {dt.date.today()}, model {cfg.model}\n",
                 "| instrukcje | poprawnie | fałszywe przyjęcia | średnia pewność poprawnych |", "|---|---|---|---|"]
        for skills, s, _ in rows:
            lines.append(f"| {'włączone' if skills else 'wyłączone'} | {s['correct']}/{s['n']} | "
                         f"{s['false_accept']} | {s['mean_conf_ok']:.2f} |")
        lines += [f"| cały potok | przyjęte poprawnie {pipe['accepted_ok']}, do przeglądu {pipe['review']} | "
                  f"{pipe['false_accept']} | - |"]
        with args.out.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
