"""Pomiar tokenów/s i RAM-u modelu przez API zgodne z OpenAI.

Użycie: uv run python scripts/benchmark.py [--model TAG] [--out docs/pomiary.md]
Wynik dopisuje do pliku Markdown. Mierzy RSS procesów `ollama` i `llama-server` (runner) (runner ładuje model).
"""

import argparse
import datetime as dt
import os
import platform
from pathlib import Path

from maya.config import LLMConfig, load_llm_config
from maya.llm import LLMClient

# Stałe prompty pomiarowe (krótki, średni, długi), żeby wyniki były porównywalne.
PROMPTS = {
    "krótki": "Napisz jedno zdanie o tym, czym jest umowa zlecenie.",
    "średni": "Wyjaśnij po polsku, czym różni się PIT-37 od PIT-38. Maksymalnie 5 zdań.",
    "długi": (
        "Napisz po polsku listę 10 dokumentów, które warto przechowywać w domowym "
        "archiwum papierów, z jednym zdaniem uzasadnienia przy każdym."
    ),
}


def ollama_rss_mb() -> float:
    """Suma RSS procesów `ollama` i `llama-server` (runner z modelem) w MB, z /proc."""
    total_kb = 0
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            comm = Path(f"/proc/{pid}/comm").read_text().strip()
            if "ollama" not in comm and "llama-server" not in comm:
                continue
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total_kb += int(line.split()[1])
        except OSError:
            continue
    return total_kb / 1024


def mem_available_mb() -> float:
    """MemAvailable z /proc/meminfo w MB."""
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024
    return float("nan")


def main() -> None:
    """Zimny start, potem każdy prompt `--runs` razy; wynik dopisuje do `--out` (Markdown)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="tag modelu w Ollamie (domyślnie LLM_MODEL)")
    ap.add_argument("--out", default="docs/pomiary.md", help="plik Markdown, do którego dopisać wynik")
    ap.add_argument("--runs", type=int, default=2, help="powtórzenia na prompt")
    args = ap.parse_args()

    cfg = load_llm_config()
    if args.model:
        cfg = LLMConfig(cfg.base_url, args.model, cfg.timeout)
    client = LLMClient(cfg)

    avail_before = mem_available_mb()
    rows = []
    # Pierwsze wywołanie ładuje model do RAM-u: mierzymy je osobno (zimny start).
    cold = client.chat([{"role": "user", "content": "Powiedz: gotowe."}], max_tokens=8)
    rows.append(("zimny start", cold))
    for name, prompt in PROMPTS.items():
        for i in range(args.runs):
            r = client.chat([{"role": "user", "content": prompt}], max_tokens=256)
            rows.append((f"{name} #{i + 1}", r))
    rss = ollama_rss_mb()
    avail_after = mem_available_mb()

    lines = [
        f"\n## {cfg.model} — {dt.datetime.now():%Y-%m-%d %H:%M}\n",
        f"Maszyna: {platform.node()}, CPU only. RSS ollama + runner: **{rss:.0f} MB**. "
        f"MemAvailable przed/po: {avail_before:.0f} / {avail_after:.0f} MB.\n",
        "| próba | TTFT [s] | tok/s | tokeny wyj. | tokeny wej. |",
        "|---|---|---|---|---|",
    ]
    for name, r in rows:
        f = lambda v, fmt: "?" if v is None else format(v, fmt)
        lines.append(
            f"| {name} | {f(r.time_to_first_token, '.1f')} | {f(r.tokens_per_second, '.1f')} "
            f"| {r.completion_tokens or '?'} | {r.prompt_tokens or '?'} |"
        )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        out.write_text("# Pomiary modeli\n")
    with out.open("a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
