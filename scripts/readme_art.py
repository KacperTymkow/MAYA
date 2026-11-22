"""Grafiki do README (SVG w `docs/img/`, wersja jasna i ciemna): baner, zrzut z podpisami, szybkość, jakość odpowiedzi.

Liczby pochodzą z dokumentacji, nie są wpisane ręcznie w obrazki: szybkość z pierwszego pomiaru w `docs/pomiary.md`,
klasyfikacja z `docs/eval-wyniki.md`, golden set ze stałej `GOLDEN` (historia w `docs/04-testy-i-ewaluacja.md`).
Po nowym pomiarze: `uv run python scripts/readme_art.py --apply`; `tests/test_readme.py` pilnuje, że obrazki są aktualne.
Kolory par serii sprawdzone walidatorem palety (daltonizm, kontrast) dla obu motywów.

Użycie:
    uv run python scripts/readme_art.py           # co by się zmieniło (nic nie zapisuje)
    uv run python scripts/readme_art.py --apply   # zapisuje obrazki
"""

import argparse
import base64
import re
import struct
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # Korzeń repozytorium.
IMG = ROOT / "docs" / "img"  # Folder obrazków README.
POMIARY = ROOT / "docs" / "pomiary.md"  # Pomiary szybkości modeli (scripts/benchmark.py).
EVAL = ROOT / "docs" / "eval-wyniki.md"  # Wyniki klasyfikacji modelem (scripts/eval_classify.py).
SCREEN = IMG / "maya-screen.png"  # Prawdziwy zrzut interfejsu na dev-archiwum (polski), osadzany w obrazku z podpisami.

# Rozmowy na zrzucie i ich angielskie podpisy. Położenie jako ułamek wysokości (środek wymiany pytanie+odpowiedź) i szerokości
# (lewy brzeg dymka pytania) zrzutu `SCREEN`; po nowym zrzucie trzeba je poprawić (podgląd: --apply i obejrzeć).
EXCHANGES = [
    {"y": (0.118, 0.330), "x": 0.656, "q": "When does my car insurance end?",
     "a": "Valid until 30 April 2027, about 5 months left.", "how": "Computed by code from the policy's card."},
    {"y": (0.368, 0.554), "x": 0.709, "q": "Where is the lease agreement?",
     "a": "Here it is; the lease ended on 31 August 2026.", "how": "Click the link to open the file."},
    {"y": (0.592, 0.804), "x": 0.612, "q": "Electricity bills from the last 3 years",
     "a": "Found 2 documents from 2024–2026.", "how": "Oldest first, across the yearly folders."},
]

# Ostatni golden set (12 pytań, scripts/eval.py): wynik z modelem i bez modelu (`--no-model`), data i pytanie, które nie przeszło.
GOLDEN = {"with_model": 11, "with_model_date": "2026-11-13", "without_model": 12, "without_model_date": "2026-11-14", "total": 12,
          "failed": "How much did I pay for electricity in June?"}

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"  # Czcionki systemowe (SVG w <img> nie pobiera czcionek).
SERIF = "'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, serif"  # Szeryfowa jak nagłówki strony.
MONO = "ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"  # Pismo maszynowe na liczby i etykiety.

# Motywy jak na stronie (web/index.html); `with`/`without`: para serii przepuszczona przez walidator palety.
THEMES = {
    "light": {"surface": "#FBF9F4", "rule": "#DDD6C6", "ink": "#1C1A17", "muted": "#5F5A50", "grid": "#E8E2D4",
              "with": "#13804F", "without": "#6A5BD6", "warn": "#9A4A10", "soft": "#E1EFE8"},
    "dark": {"surface": "#1A1B1F", "rule": "#2A2C31", "ink": "#E6E6E9", "muted": "#9A9CA3", "grid": "#2A2C31",
             "with": "#2E9E6A", "without": "#8B7BEA", "warn": "#E7A15F", "soft": "#1E2A24"},
}
RUN_NAMES = {"zimny start": "cold start", "krótki": "short", "średni": "medium", "długi": "long"}  # Próby z pomiarów po angielsku.


def speed_data(text: str) -> dict:
    """Pierwszy (najnowszy) pomiar z `docs/pomiary.md`: model, data, RAM w MB i próby (nazwa, TTFT, tokeny/s)."""
    head = re.search(r"^## (\S+) — (\d{4}-\d\d-\d\d)", text, re.M)
    ram = re.search(r"RSS ollama \+ runner: \*\*(\d+) MB\*\*", text)
    block = text[head.end():].split("\n## ", 1)[0]
    runs = []
    for name, ttft, tps in re.findall(r"^\| ([^|]+?) \| ([\d.]+) \| ([\d.]+) \|", block, re.M):
        base, _, num = name.partition(" #")
        runs.append((RUN_NAMES.get(base, base) + (f" #{num}" if num else ""), float(ttft), float(tps)))
    if not (head and ram and runs):
        raise ValueError("nie rozpoznano pomiaru w docs/pomiary.md")
    return {"model": head.group(1), "date": head.group(2), "ram_mb": int(ram.group(1)), "runs": runs}


def classify_data(text: str) -> list[dict]:
    """Przebiegi klasyfikacji z `docs/eval-wyniki.md`: data i poprawne odpowiedzi bez instrukcji i z instrukcjami."""
    out = []
    for date, body in re.findall(r"^### Klasyfikacja modelem, (\d{4}-\d\d-\d\d)[^\n]*\n(.*?)(?=^### |\Z)", text, re.M | re.S):
        off = re.search(r"^\| wyłączone \| (\d+)/(\d+) \| (\d+)", body, re.M)
        on = re.search(r"^\| włączone \| (\d+)/(\d+) \| (\d+)", body, re.M)
        if off and on:
            out.append({"date": date, "total": int(on.group(2)), "off": int(off.group(1)), "on": int(on.group(1)),
                        "false_on": int(on.group(3))})
    if not out:
        raise ValueError("nie rozpoznano wyników klasyfikacji w docs/eval-wyniki.md")
    return out


def text(x, y, s, size=16, fill="ink", weight=400, family=SANS, anchor="start", t=None) -> str:
    """Element <text>; `fill` to nazwa koloru z motywu `t`, treść jest escapowana."""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{t[fill]}" text-anchor="{anchor}">{escape(s)}</text>')


def frame(w: int, h: int, body: str, title: str, t: dict) -> str:
    """Cały plik SVG: karta w kolorze powierzchni z ramką, tytuł dla czytników ekranu i treść."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{t["surface"]}" stroke="{t["rule"]}"/>'
            f'{body}</svg>\n')


def logo(x: float, y: float, size: float, gid: str) -> str:
    """Logo Mayi (cztery zaokrąglone romby w gradiencie zieleni, jak `web/favicon.svg`) w kwadracie `size`."""
    s = size / 64
    return (f'<defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="10" y1="10" x2="54" y2="54">'
            f'<stop offset="0" stop-color="#B4EDCB"/><stop offset="1" stop-color="#1F6B52"/></linearGradient></defs>'
            f'<g transform="translate({x} {y}) scale({s:.4f}) rotate(45 32 32)" fill="url(#{gid})">'
            '<rect x="14.5" y="14.5" width="16" height="16" rx="3.5"/><rect x="33.5" y="14.5" width="16" height="16" rx="3.5"/>'
            '<rect x="14.5" y="33.5" width="16" height="16" rx="3.5"/><rect x="33.5" y="33.5" width="16" height="16" rx="3.5"/>'
            '</g>')


def hero(t: dict) -> str:
    """Baner README: logo, nazwa i jedno zdanie o tym, co Maya robi."""
    body = (logo(70, 62, 156, "maya-hero")
            + text(262, 150, "Maya", 92, "ink", 700, SERIF, t=t)
            + text(266, 196, "Ask about your paperwork. Get the answer and the document it came from.", 25, "muted", t=t)
            + text(266, 238, "local  ·  private  ·  source-available  ·  runs on a laptop CPU", 17, "with", 600, MONO, t=t))
    return frame(1200, 290, body, "Maya: ask about your paperwork, get the answer and the document it came from", t)


def speed(d: dict, t: dict) -> str:
    """Szybkość na laptopie: kafelki z najważniejszymi liczbami i słupki tokenów na sekundę w kolejnych próbach."""
    runs = d["runs"]
    avg = sum(r[2] for r in runs) / len(runs)
    body = [text(40, 58, "Runs on an ordinary laptop CPU", 26, "ink", 700, t=t),
            text(40, 88, f"{d['model']} via Ollama · 4-core Intel laptop CPU, no GPU · measured {d['date']}", 15,
                 "muted", t=t)]
    tiles = [(f"{avg:.1f}", "tokens / second", "average of all runs"),
             (f"{d['ram_mb'] / 1000:.1f} GB", "memory in use", "Ollama with the model loaded"),
             (f"{max(r[1] for r in runs):.1f} s", "to the first word", "slowest run; warm: 0.1–0.2 s"),
             ("0", "graphics cards", "a CPU is enough")]
    for i, (big, label, note) in enumerate(tiles):
        x, y = 40 + (i % 2) * 230, 124 + (i // 2) * 140
        body += [f'<rect x="{x}" y="{y}" width="214" height="124" rx="10" fill="{t["soft"]}"/>',
                 text(x + 18, y + 50, big, 34, "ink", 700, MONO, t=t),
                 text(x + 18, y + 80, label, 16, "ink", 600, t=t),
                 text(x + 18, y + 104, note, 13, "muted", t=t)]
    left, top, width, row, scale_max = 650, 134, 470, 34, 10
    body.append(text(left - 130, top - 14, "Tokens per second in each run", 14, "muted", 600, t=t))
    for v in range(0, scale_max + 1, 2):  # siatka co 2 tok/s
        x = left + width * v / scale_max
        body.append(f'<line x1="{x:.1f}" y1="{top - 4}" x2="{x:.1f}" y2="{top + row * len(runs)}" stroke="{t["grid"]}"/>')
        body.append(text(x, top + row * len(runs) + 20, str(v), 12, "muted", family=MONO, anchor="middle", t=t))
    for i, (name, ttft, tps) in enumerate(runs):
        y = top + i * row
        w = width * tps / scale_max
        body += [text(left - 12, y + 21, name, 14, "ink", anchor="end", t=t),
                 f'<rect x="{left}" y="{y + 7}" width="{w:.1f}" height="20" rx="4" fill="{t["with"]}">'
                 f'<title>{escape(name)}: {tps} tokens/s, first word after {ttft} s</title></rect>',
                 text(left + w + 8, y + 22, f"{tps:.1f}", 13, "ink", family=MONO, t=t)]
    return frame(1200, 420, "".join(body), f"Maya on a laptop CPU: about {avg:.1f} tokens per second, "
                 f"{d['ram_mb']} MB of memory, no GPU", t)


def quality(runs: list[dict], g: dict, t: dict) -> str:
    """Jakość: golden set jako 12 kwadratów (zaliczone i niezaliczone) i rozpoznawanie typu dokumentu bez instrukcji i z
    instrukcjami w kolejnych przebiegach (słupki w procentach z podpisem "13/23")."""
    body = [text(40, 58, "Measured, not assumed", 26, "ink", 700, t=t),
            text(40, 88, "Every change to the model or prompts is checked against fixed test sets on made-up documents.",
                 15, "muted", t=t),
            text(40, 136, f"Answer test: {g['total']} questions", 18, "ink", 700, t=t),
            text(40, 160, "8 on amounts and dates, 3 with no answer in the archive, 1 poisoned email", 14, "muted", t=t)]
    for i in range(g["total"]):
        x, y, ok = 40 + (i % 6) * 62, 184 + (i // 6) * 62, i < g["with_model"]
        if ok:
            body.append(f'<rect x="{x}" y="{y}" width="52" height="52" rx="6" fill="{t["with"]}"/>'
                        f'<path d="M{x + 15} {y + 27} l8 8 l15 -17" fill="none" stroke="{t["surface"]}" stroke-width="4" '
                        'stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            body.append(f'<rect x="{x + 1.5}" y="{y + 1.5}" width="49" height="49" rx="6" fill="none" stroke="{t["warn"]}" '
                        f'stroke-width="3"/><path d="M{x + 18} {y + 18} l16 16 M{x + 34} {y + 18} l-16 16" '
                        f'stroke="{t["warn"]}" stroke-width="4" stroke-linecap="round"><title>Not passed: '
                        f'{escape(g["failed"])}</title></path>')
    body += [text(40, 340, f"{g['with_model']}/{g['total']} answered with the local model · {g['with_model_date']}", 15, "ink", 700, MONO, t=t),
             text(40, 364, f"{g['without_model']}/{g['total']} right document found by code alone · {g['without_model_date']}",
                  14, "muted", t=t),
             text(40, 388, f"✗ not yet: “{g['failed']}”", 14, "muted", t=t)]
    left, top = 560, 136
    body += [text(left, top, "Recognising the document type", 18, "ink", 700, t=t),
             text(left, top + 24, f"documents without keywords, so the model decides (the set grew from {runs[0]['total']} to {runs[-1]['total']})", 14, "muted", t=t)]
    for j, (key, label) in enumerate((("without", "without instructions"), ("with", "with Maya's instructions"))):
        lx = left + j * 230
        body += [f'<rect x="{lx}" y="{top + 42}" width="14" height="14" rx="3" fill="{t[key]}"/>',
                 text(lx + 22, top + 54, label, 14, "ink", t=t)]
    bar_left, width, row = left + 104, 450, 74
    for i, r in enumerate(runs):
        y = top + 84 + i * row
        body.append(text(bar_left - 14, y + 30, r["date"], 14, "muted", family=MONO, anchor="end", t=t))
        for k, key in enumerate(("off", "on")):
            share = r[key] / r["total"]
            w = max(width * share, 4)
            yy = y + 6 + k * 26
            color = t["without" if key == "off" else "with"]
            body += [f'<rect x="{bar_left}" y="{yy}" width="{w:.1f}" height="22" rx="4" fill="{color}">'
                     f'<title>{r["date"]}: {r[key]}/{r["total"]} correct</title></rect>',
                     text(bar_left + w + 8, yy + 16, f"{r[key]}/{r['total']}", 13, "ink", family=MONO, t=t)]
    last = runs[-1]
    body.append(text(left, top + 84 + len(runs) * row + 20, f"Wrong type filed without review: {last['false_on']} "
                     f"of {last['total']} ({last['date']}). Uncertain documents go to manual review.", 14, "muted", t=t))
    return frame(1200, 480, "".join(body), f"Answer test {g['with_model']} of {g['total']}; document type recognised "
                 f"{last['on']} of {last['total']} with instructions versus {last['off']} without", t)


def png_size(data: bytes) -> tuple[int, int]:
    """Szerokość i wysokość obrazka PNG z nagłówka IHDR (bez dodatkowych bibliotek)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("to nie jest plik PNG")
    return struct.unpack(">II", data[16:24])


def badge(cx: float, cy: float, n: int, t: dict) -> str:
    """Numer w kółku w kolorze Mayi: łączy pytanie na zrzucie z jego podpisem."""
    return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="12" fill="{t["with"]}"/>'
            + text(f"{cx:.1f}", f"{cy + 5:.1f}", str(n), 14, "surface", 700, SANS, "middle", t=t))


def screen(png: bytes, t: dict) -> str:
    """Prawdziwy zrzut (polski interfejs) z numerami przy pytaniach i angielskimi podpisami obok: co zapytano, co Maya
    odpowiedziała i skąd wzięła odpowiedź. Zrzut osadzony w SVG (obrazek w <img> nie wczyta pliku obok)."""
    w0, h0 = png_size(png)
    x0, y0, width = 20, 20, 760
    height = round(width * h0 / w0)
    data = base64.b64encode(png).decode("ascii")
    body = [f'<image x="{x0}" y="{y0}" width="{width}" height="{height}" href="data:image/png;base64,{data}"/>',
            text(800, 52, "REAL SCREENSHOT · INTERFACE IN POLISH", 12, "muted", 700, MONO, t=t),
            text(800, 72, "English interface: on the roadmap", 13, "muted", t=t)]
    for i, ex in enumerate(EXCHANGES, 1):
        top, bottom = (y0 + f * height for f in ex["y"])
        mid = (top + bottom) / 2
        bx, by = x0 + ex["x"] * width - 18, y0 + (ex["y"][0] + 0.04) * height
        body.append(badge(bx, by, i, t))
        cy = mid - 52
        body += [f'<rect x="800" y="{cy:.1f}" width="380" height="104" rx="10" fill="{t["soft"]}"/>',
                 badge(826, cy + 28, i, t),
                 text(848, cy + 33, f"\u201c{ex['q']}\u201d", 15, "ink", 700, t=t),
                 text(818, cy + 62, ex["a"], 15, "ink", t=t),
                 text(818, cy + 86, ex["how"], 13, "muted", t=t)]
    return frame(1200, height + 40, "".join(body), "Real screenshot of Maya in Polish with English captions: car "
                 "insurance valid until 30 April 2027, the lease agreement, electricity bills from the last 3 years", t)


def build() -> dict[Path, str]:
    """Wszystkie obrazki: ścieżka -> treść SVG (każdy w wersji jasnej i ciemnej)."""
    sp = speed_data(POMIARY.read_text(encoding="utf-8"))
    cl = classify_data(EVAL.read_text(encoding="utf-8"))
    png = SCREEN.read_bytes()
    out = {}
    for mode, t in THEMES.items():
        out[IMG / f"hero-{mode}.svg"] = hero(t)
        out[IMG / f"screen-{mode}.svg"] = screen(png, t)
        out[IMG / f"speed-{mode}.svg"] = speed(sp, t)
        out[IMG / f"quality-{mode}.svg"] = quality(cl, GOLDEN, t)
    return out


def stale(files: dict[Path, str]) -> list[Path]:
    """Obrazki, których brak albo których treść różni się od wygenerowanej."""
    return [p for p, body in files.items() if not p.is_file() or p.read_text(encoding="utf-8") != body]


def main(argv: list[str] | None = None) -> int:
    """Pokazuje nieaktualne obrazki; z `--apply` je zapisuje. Kod 1, gdy coś jest nieaktualne bez `--apply`."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--apply", action="store_true", help="zapisz obrazki w docs/img/")
    args = ap.parse_args(argv)
    files = build()
    todo = stale(files)
    for p in todo:
        print(("zapisuję " if args.apply else "nieaktualne: ") + str(p.relative_to(ROOT)))
        if args.apply:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(files[p], encoding="utf-8")
    if not todo:
        print("Obrazki README są aktualne.")
    return 1 if todo and not args.apply else 0


if __name__ == "__main__":
    sys.exit(main())
