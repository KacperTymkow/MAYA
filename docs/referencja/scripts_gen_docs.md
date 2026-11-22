<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/gen_docs.py`

Plik: [`scripts/gen_docs.py`](../../scripts/gen_docs.py)

Generuje referencję kodu (`docs/referencja/`) z docstringów i AST. Nie edytuj tych plików ręcznie.

Użycie:
    uv run python scripts/gen_docs.py           # zapisuje docs/referencja/
    uv run python scripts/gen_docs.py --check   # kod 1, gdy pliki są nieaktualne (używa tego test)

Dla każdego modułu z `maya/` i `scripts/`: opis modułu, zależności (importuje / używany przez),
stałe z komentarzami, klasy (pola, metody) i funkcje z sygnaturami i docstringami.
Osobno katalog testów: każdy test z docstringiem, pogrupowany po plikach.

**Importuje:** —  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` | Katalog repozytorium. |
| `OUT` | `ROOT / "docs" / "referencja"` | Katalog generowanej referencji. |
| `HEADER` | `"<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->\n\n"` | Nagłówek każdego generowanego pliku. |

## Funkcje

### `comments_by_line(src: str) -> dict[int, str]`

Numer linii -> treść komentarza `#` na tej linii (bez znaku #).

### `comment_for(node: ast.AST, src_lines: list[str], comments: dict[int, str]) -> str`

Komentarz końca linii albo blok komentarzy tuż nad instrukcją.

### `short(text: str, n: int=110) -> str`

Jednolinijkowy skrót wartości do tabeli.

### `signature(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str`

`nazwa(argumenty) -> typ` odtworzone z AST.

### `doc_block(node: ast.AST) -> str`

Docstring jako akapit albo ostrzeżenie o jego braku.

### `cell(text: str) -> str`

Tekst bezpieczny w komórce tabeli Markdown.

### `module_name(path: Path) -> str`

`maya/ingest.py` -> `maya.ingest`; `scripts/eval.py` -> `scripts/eval.py`.

### `imports_of(tree: ast.Module) -> set[str]`

Moduły `maya.*` importowane przez dany moduł.

### `page_slug(name: str) -> str`

Nazwa pliku strony referencji dla modułu.

### `render_module(path: Path, uses: set[str], used_by: set[str]) -> str`

Strona referencji jednego modułu.

### `render_tests() -> str`

Katalog testów: plik -> opis modułu i lista testów z docstringami.

### `render_index(modules: list[tuple[str, Path]]) -> str`

Spis modułów z pierwszym zdaniem docstringu.

### `build() -> dict[Path, str]`

Wszystkie pliki referencji: ścieżka -> treść.

### `main() -> int`

Zapisuje albo (z --check) porównuje wygenerowaną referencję z plikami na dysku.
