"""Generuje referencję kodu (`docs/referencja/`) z docstringów i AST. Nie edytuj tych plików ręcznie.

Użycie:
    uv run python scripts/gen_docs.py           # zapisuje docs/referencja/
    uv run python scripts/gen_docs.py --check   # kod 1, gdy pliki są nieaktualne (używa tego test)

Dla każdego modułu z `maya/` i `scripts/`: opis modułu, zależności (importuje / używany przez),
stałe z komentarzami, klasy (pola, metody) i funkcje z sygnaturami i docstringami.
Osobno katalog testów: każdy test z docstringiem, pogrupowany po plikach.
"""

import argparse
import ast
import io
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # Katalog repozytorium.
OUT = ROOT / "docs" / "referencja"  # Katalog generowanej referencji.
# Nagłówek każdego generowanego pliku.
HEADER = "<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->\n\n"


def comments_by_line(src: str) -> dict[int, str]:
    """Numer linii -> treść komentarza `#` na tej linii (bez znaku #)."""
    out = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            out[tok.start[0]] = tok.string.lstrip("#").strip()
    return out


def comment_for(node: ast.AST, src_lines: list[str], comments: dict[int, str]) -> str:
    """Komentarz końca linii albo blok komentarzy tuż nad instrukcją."""
    if node.lineno in comments and not src_lines[node.lineno - 1].lstrip().startswith("#"):
        return comments[node.lineno]
    above, i = [], node.lineno - 1
    while i >= 1 and src_lines[i - 1].lstrip().startswith("#"):
        above.insert(0, comments.get(i, ""))
        i -= 1
    return " ".join(above)


def short(text: str, n: int = 110) -> str:
    """Jednolinijkowy skrót wartości do tabeli."""
    flat = " ".join(text.split())
    return flat if len(flat) <= n else flat[: n - 1] + "…"


def signature(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """`nazwa(argumenty) -> typ` odtworzone z AST."""
    ret = f" -> {ast.unparse(fn.returns)}" if fn.returns else ""
    return f"{fn.name}({ast.unparse(fn.args)}){ret}"


def doc_block(node: ast.AST) -> str:
    """Docstring jako akapit albo ostrzeżenie o jego braku."""
    d = ast.get_docstring(node)
    return d.strip() if d else "_(brak docstringu)_"


def cell(text: str) -> str:
    """Tekst bezpieczny w komórce tabeli Markdown."""
    return text.replace("|", "\\|").replace("\n", " ")


def module_name(path: Path) -> str:
    """`maya/ingest.py` -> `maya.ingest`; `scripts/eval.py` -> `scripts/eval.py`."""
    rel = path.relative_to(ROOT)
    return ".".join(rel.with_suffix("").parts) if rel.parts[0] == "maya" else rel.as_posix()


def imports_of(tree: ast.Module) -> set[str]:
    """Moduły `maya.*` importowane przez dany moduł."""
    found = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("maya"):
            if n.module == "maya":
                found |= {f"maya.{a.name}" for a in n.names}
            else:
                found.add(n.module)
        elif isinstance(n, ast.Import):
            found |= {a.name for a in n.names if a.name.startswith("maya.")}
    return found


def page_slug(name: str) -> str:
    """Nazwa pliku strony referencji dla modułu."""
    return name.replace("/", "_").replace(".py", "") + ".md"


def render_module(path: Path, uses: set[str], used_by: set[str]) -> str:
    """Strona referencji jednego modułu."""
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    lines, comments = src.split("\n"), comments_by_line(src)
    name = module_name(path)
    out = [HEADER, f"# `{name}`\n", f"Plik: [`{path.relative_to(ROOT).as_posix()}`](../../{path.relative_to(ROOT).as_posix()})\n",
           doc_block(tree) + "\n"]
    link = lambda m: f"[`{m}`]({page_slug(m)})"
    out.append(f"**Importuje:** {', '.join(link(m) for m in sorted(uses)) or '—'}  ")
    out.append(f"**Używany przez:** {', '.join(link(m) for m in sorted(used_by)) or '—'}\n")

    consts = [n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))]
    if consts:
        out += ["## Stałe i zmienne modułu\n", "| nazwa | wartość | opis |", "|---|---|---|"]
        for n in consts:
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            names = ", ".join(ast.unparse(t) for t in targets)
            value = ast.get_source_segment(src, n.value) if n.value else ""
            out.append(f"| `{cell(names)}` | `{cell(short(value or ''))}` | {cell(comment_for(n, lines, comments))} |")
        out.append("")

    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    if classes:
        out.append("## Klasy\n")
    for c in classes:
        bases = f"({', '.join(ast.unparse(b) for b in c.bases)})" if c.bases else ""
        deco = " ".join(f"@{ast.unparse(d)}" for d in c.decorator_list)
        out += [f"### `{c.name}{bases}`\n", (f"_{deco}_\n" if deco else ""), doc_block(c) + "\n"]
        fields = [n for n in c.body if isinstance(n, (ast.AnnAssign, ast.Assign))]
        if fields:
            out += ["| pole | typ | domyślnie | opis |", "|---|---|---|---|"]
            for f in fields:
                if isinstance(f, ast.AnnAssign):
                    fname, ftype = ast.unparse(f.target), ast.unparse(f.annotation)
                else:
                    fname, ftype = ", ".join(ast.unparse(t) for t in f.targets), ""
                default = ast.get_source_segment(src, f.value) if f.value else ""
                out.append(f"| `{cell(fname)}` | `{cell(ftype)}` | `{cell(short(default or '—', 60))}` "
                           f"| {cell(comment_for(f, lines, comments))} |")
            out.append("")
        for m in c.body:
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                deco = "".join(f"@{ast.unparse(d)} " for d in m.decorator_list)
                out += [f"#### `{deco}{c.name}.{signature(m)}`\n", doc_block(m) + "\n"]

    funcs = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if funcs:
        out.append("## Funkcje\n")
    for f in funcs:
        tag = " _(wewnętrzna)_" if f.name.startswith("_") else ""
        out += [f"### `{signature(f)}`{tag}\n", doc_block(f) + "\n"]
    return "\n".join(x for x in out if x is not None).rstrip() + "\n"


def render_tests() -> str:
    """Katalog testów: plik -> opis modułu i lista testów z docstringami."""
    out = [HEADER, "# Katalog testów\n",
           "Generowany z docstringów testów. Jak uruchamiać i co obejmują: "
           "[04-testy-i-ewaluacja.md](../04-testy-i-ewaluacja.md).\n"]
    total = 0
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        tests = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        total += len(tests)
        out += [f"## `{path.relative_to(ROOT).as_posix()}` ({len(tests)})\n", doc_block(tree) + "\n",
                "| test | co sprawdza |", "|---|---|"]
        for t in tests:
            marks = [ast.unparse(d) for d in t.decorator_list]
            extra = ""
            if any("integration" in m for m in marks):
                extra = " **[integration: wymaga Ollamy]**"
            elif any("parametrize" in m for m in marks):
                extra = " _(parametryzowany)_"
            out.append(f"| `{t.name}` | {cell(doc_block(t))}{extra} |")
        out.append("")
    out.insert(2, f"Funkcji testowych: **{total}** (przypadki parametryzowane liczą się w pytest osobno).\n")
    return "\n".join(out).rstrip() + "\n"


def render_index(modules: list[tuple[str, Path]]) -> str:
    """Spis modułów z pierwszym zdaniem docstringu."""
    out = [HEADER, "# Referencja kodu\n",
           "Generowana z kodu. Opis architektury i przepływów: [01-architektura.md](../01-architektura.md).\n",
           "| moduł | do czego służy |", "|---|---|"]
    for name, path in modules:
        first = (ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or "").split("\n")[0]
        out.append(f"| [`{name}`]({page_slug(name)}) | {cell(first)} |")
    out += ["", "Testy: [katalog testów](testy.md)."]
    return "\n".join(out) + "\n"


def build() -> dict[Path, str]:
    """Wszystkie pliki referencji: ścieżka -> treść."""
    paths = sorted((ROOT / "maya").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py"))
    trees = {p: ast.parse(p.read_text(encoding="utf-8")) for p in paths}
    names = {p: module_name(p) for p in paths}
    uses = {names[p]: imports_of(trees[p]) & set(names.values()) for p in paths}
    used_by = {n: {m for m, u in uses.items() if n in u} for n in names.values()}
    files = {OUT / page_slug(names[p]): render_module(p, uses[names[p]], used_by[names[p]]) for p in paths}
    files[OUT / "README.md"] = render_index([(names[p], p) for p in paths])
    files[OUT / "testy.md"] = render_tests()
    return files


def main() -> int:
    """Zapisuje albo (z --check) porównuje wygenerowaną referencję z plikami na dysku."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="tylko sprawdź, czy pliki są aktualne")
    args = ap.parse_args()
    files = build()
    stale = sorted(str(p.relative_to(ROOT)) for p, text in files.items()
                   if not p.exists() or p.read_text(encoding="utf-8") != text)
    extra = sorted(str(p.relative_to(ROOT)) for p in OUT.glob("*.md") if p not in files) if OUT.exists() else []
    if args.check:
        if stale or extra:
            print("Referencja nieaktualna. Uruchom: uv run python scripts/gen_docs.py")
            for s in stale + extra:
                print("  ", s)
            return 1
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for p, text in files.items():
        p.write_text(text, encoding="utf-8", newline="\n")
    for s in extra:
        (ROOT / s).unlink()
    print(f"Zapisano {len(files)} plików w {OUT.relative_to(ROOT)}/" + (f" (usunięto {len(extra)})" if extra else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
