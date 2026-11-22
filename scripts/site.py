"""Strona Mayi (`web/index.html`): wstawia roadmapę, changelog i listę kontrybutorów między znaczniki w HTML.

Źródła: `ROADMAP.md` i `CHANGELOG.md` (po angielsku, w głównym katalogu repo) oraz historia git (autorzy commitów; same
nazwy, nigdy adresy e-mail). Vercel widzi tylko folder `web/` i niczego nie buduje, więc treść trafia do strony tutaj,
przed commitem. Sekcje są między znacznikami `<!-- site:NAZWA -->` i `<!-- /site:NAZWA -->`.

Uruchamianie:
  uv run python scripts/site.py           # dry-run: które sekcje by się zmieniły (nic nie zapisuje)
  uv run python scripts/site.py --apply   # zapis do web/index.html
  uv run python scripts/site.py --check   # kod 1, gdy roadmapa albo changelog na stronie różnią się od plików źródłowych
Kontrybutorzy zmieniają się z każdym commitem, więc `--check` ich nie sprawdza; odśwież je `--apply` przed wydaniem.
"""

import argparse
import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # Korzeń repozytorium.
PAGE = ROOT / "web" / "index.html"  # Strona, do której wstawiamy sekcje.
ROADMAP = ROOT / "ROADMAP.md"  # Źródło roadmapy (po angielsku).
CHANGELOG = ROOT / "CHANGELOG.md"  # Źródło changelogu (po angielsku).
CHECKED = ("roadmap", "changelog")  # Sekcje sprawdzane przez --check (deterministyczne, z plików w repo).
OPEN_RELEASES = 2  # Ile najnowszych wpisów changelogu jest rozwiniętych; starsze są pod "Earlier changes".
KINDS = ("Added", "Changed", "Fixed", "Security", "Removed")  # Dozwolone rodzaje zmian w CHANGELOG.md.
# Profile GitHub kontrybutorów (nazwa autora w git -> login), żeby nazwa na stronie była linkiem. Brak wpisu = sama nazwa.
PROFILES = {"Kacper Tymków": "KacperTymkow"}


def inline(text: str) -> str:
    """Markdown w jednej linii -> HTML: escapowanie, `**pogrubienie**`, `` `kod` `` i linki tylko https."""
    out = html.escape(text, quote=True)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"`(.+?)`", r"<code>\1</code>", out)
    return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', out)


def sections(md: str) -> list[tuple[str, list[str]]]:
    """Podział Markdownu na sekcje `## tytuł` z listami punktów (`- …`); tekst poza listami jest pomijany."""
    out: list[tuple[str, list[str]]] = []
    for line in md.splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and line.startswith(("### ", "- ")):
            out[-1][1].append(line)
    return out


def render_roadmap(md: str) -> str:
    """Roadmapa: kolumna na każdą sekcję (Now, Next, Later), punkt = tytuł pogrubiony i opis."""
    cols = []
    for title, lines in sections(md):
        items = "".join(f"<li>{inline(line[2:].strip())}</li>" for line in lines if line.startswith("- "))
        cols.append(f'<div class="col"><h3>{html.escape(title)}</h3><ul>{items}</ul></div>')
    return '<div class="roadmap">' + "".join(cols) + "</div>"


def render_changelog(md: str) -> str:
    """Changelog: wpis na datę lub wersję, każdy punkt z rodzajem zmiany; starsze wpisy zwinięte pod "Earlier changes".

    Rodzaj spoza `KINDS` to błąd (literówka w CHANGELOG.md nie może po cichu zniknąć ze strony).
    """
    entries = []
    for title, lines in sections(md):
        kind, items = None, []
        for line in lines:
            if line.startswith("### "):
                kind = line[4:].strip()
                if kind not in KINDS:
                    raise ValueError(f"CHANGELOG.md: nieznany rodzaj zmiany '{kind}' (dozwolone: {', '.join(KINDS)})")
            elif kind:
                items.append(f'<li><span class="kind k-{kind.lower()}">{kind}</span> {inline(line[2:].strip())}</li>')
        entries.append(f'<article class="release"><h3>{html.escape(title)}</h3><ul>{"".join(items)}</ul></article>')
    recent, older = entries[:OPEN_RELEASES], entries[OPEN_RELEASES:]
    folded = f'<details class="older"><summary>Earlier changes</summary>{"".join(older)}</details>' if older else ""
    return '<div class="changelog">' + "".join(recent) + folded + "</div>"


def contributors() -> list[tuple[str, int]]:
    """Autorzy commitów z liczbą commitów (bez scaleń), od największej; same nazwy, bez adresów e-mail."""
    out = subprocess.run(["git", "shortlog", "-sn", "--no-merges", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                         check=True).stdout
    rows = [line.strip().split("\t", 1) for line in out.splitlines() if "\t" in line]
    return [(name.strip(), int(count)) for count, name in rows]


def render_contributors(people: list[tuple[str, int]]) -> str:
    """Lista kontrybutorów: inicjały, nazwa (link do profilu GitHub, jeśli znany) i liczba commitów."""
    items = []
    for name, count in people:
        initials = "".join(part[0] for part in name.split()[:2]).upper()
        login = PROFILES.get(name)
        shown = f'<a href="https://github.com/{login}">{html.escape(name)}</a>' if login else html.escape(name)
        noun = "commit" if count == 1 else "commits"
        items.append(f'<li><span class="avatar" aria-hidden="true">{html.escape(initials)}</span>'
                     f'<span class="who">{shown}</span><span class="count">{count} {noun}</span></li>')
    return '<ol class="people">' + "".join(items) + "</ol>"


def build(with_people: bool = True) -> dict[str, str]:
    """Treść sekcji do wstawienia: nazwa sekcji -> HTML."""
    out = {"roadmap": render_roadmap(ROADMAP.read_text(encoding="utf-8")),
           "changelog": render_changelog(CHANGELOG.read_text(encoding="utf-8"))}
    if with_people:
        out["contributors"] = render_contributors(contributors())
    return out


def marker(name: str) -> re.Pattern:
    """Wzorzec sekcji `<!-- site:NAZWA -->…<!-- /site:NAZWA -->` (treść w grupie 2)."""
    return re.compile(rf"(<!-- site:{name} -->)(.*?)(<!-- /site:{name} -->)", re.S)


def current(page: str, name: str) -> str:
    """Obecna treść sekcji na stronie; brak znaczników to błąd."""
    m = marker(name).search(page)
    if not m:
        raise ValueError(f"web/index.html: brak znaczników sekcji '{name}'")
    return m.group(2).strip()


def apply(page: str, parts: dict[str, str]) -> str:
    """Strona z podmienioną treścią sekcji (znaczniki zostają)."""
    for name, body in parts.items():
        current(page, name)  # sprawdza, że znaczniki są
        page = marker(name).sub(lambda m, b=body: f"{m.group(1)}\n{b}\n{m.group(3)}", page)
    return page


def main() -> int:
    """Dry-run (domyślnie), `--apply` albo `--check`."""
    ap = argparse.ArgumentParser(description="Wstawia roadmapę, changelog i kontrybutorów do web/index.html")
    ap.add_argument("--apply", action="store_true", help="zapisz zmiany w web/index.html")
    ap.add_argument("--check", action="store_true", help="kod 1, gdy roadmapa lub changelog są nieaktualne")
    args = ap.parse_args()
    page = PAGE.read_text(encoding="utf-8")
    parts = build(with_people=not args.check)
    stale = [name for name, body in parts.items() if current(page, name) != body.strip()]
    if args.check:
        bad = [n for n in stale if n in CHECKED]
        print("Strona aktualna." if not bad else f"Nieaktualne na stronie: {', '.join(bad)} (uv run python scripts/site.py --apply)")
        return 1 if bad else 0
    if not stale:
        print("Nic do zmiany.")
        return 0
    print(("Zapisuję" if args.apply else "Dry-run, zmieniłoby się") + f": {', '.join(stale)}")
    if args.apply:
        PAGE.write_text(apply(page, parts), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
