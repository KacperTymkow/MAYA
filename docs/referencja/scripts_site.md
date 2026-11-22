<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/site.py`

Plik: [`scripts/site.py`](../../scripts/site.py)

Strona Mayi (`web/index.html`): wstawia roadmapę, changelog i listę kontrybutorów między znaczniki w HTML.

Źródła: `ROADMAP.md` i `CHANGELOG.md` (po angielsku, w głównym katalogu repo) oraz historia git (autorzy commitów; same
nazwy, nigdy adresy e-mail). Vercel widzi tylko folder `web/` i niczego nie buduje, więc treść trafia do strony tutaj,
przed commitem. Sekcje są między znacznikami `<!-- site:NAZWA -->` i `<!-- /site:NAZWA -->`.

Uruchamianie:
  uv run python scripts/site.py           # dry-run: które sekcje by się zmieniły (nic nie zapisuje)
  uv run python scripts/site.py --apply   # zapis do web/index.html
  uv run python scripts/site.py --check   # kod 1, gdy roadmapa albo changelog na stronie różnią się od plików źródłowych
Kontrybutorzy zmieniają się z każdym commitem, więc `--check` ich nie sprawdza; odśwież je `--apply` przed wydaniem.

**Importuje:** —  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parents[1]` | Korzeń repozytorium. |
| `PAGE` | `ROOT / "web" / "index.html"` | Strona, do której wstawiamy sekcje. |
| `ROADMAP` | `ROOT / "ROADMAP.md"` | Źródło roadmapy (po angielsku). |
| `CHANGELOG` | `ROOT / "CHANGELOG.md"` | Źródło changelogu (po angielsku). |
| `CHECKED` | `("roadmap", "changelog")` | Sekcje sprawdzane przez --check (deterministyczne, z plików w repo). |
| `OPEN_RELEASES` | `2` | Ile najnowszych wpisów changelogu jest rozwiniętych; starsze są pod "Earlier changes". |
| `KINDS` | `("Added", "Changed", "Fixed", "Security", "Removed")` | Dozwolone rodzaje zmian w CHANGELOG.md. |
| `PROFILES` | `{"Kacper Tymków": "KacperTymkow"}` | Profile GitHub kontrybutorów (nazwa autora w git -> login), żeby nazwa na stronie była linkiem. Brak wpisu = sama nazwa. |

## Funkcje

### `inline(text: str) -> str`

Markdown w jednej linii -> HTML: escapowanie, `**pogrubienie**`, `` `kod` `` i linki tylko https.

### `sections(md: str) -> list[tuple[str, list[str]]]`

Podział Markdownu na sekcje `## tytuł` z listami punktów (`- …`); tekst poza listami jest pomijany.

### `render_roadmap(md: str) -> str`

Roadmapa: kolumna na każdą sekcję (Now, Next, Later), punkt = tytuł pogrubiony i opis.

### `render_changelog(md: str) -> str`

Changelog: wpis na datę lub wersję, każdy punkt z rodzajem zmiany; starsze wpisy zwinięte pod "Earlier changes".

Rodzaj spoza `KINDS` to błąd (literówka w CHANGELOG.md nie może po cichu zniknąć ze strony).

### `contributors() -> list[tuple[str, int]]`

Autorzy commitów z liczbą commitów (bez scaleń), od największej; same nazwy, bez adresów e-mail.

### `render_contributors(people: list[tuple[str, int]]) -> str`

Lista kontrybutorów: inicjały, nazwa (link do profilu GitHub, jeśli znany) i liczba commitów.

### `build(with_people: bool=True) -> dict[str, str]`

Treść sekcji do wstawienia: nazwa sekcji -> HTML.

### `marker(name: str) -> re.Pattern`

Wzorzec sekcji `<!-- site:NAZWA -->…<!-- /site:NAZWA -->` (treść w grupie 2).

### `current(page: str, name: str) -> str`

Obecna treść sekcji na stronie; brak znaczników to błąd.

### `apply(page: str, parts: dict[str, str]) -> str`

Strona z podmienioną treścią sekcji (znaczniki zostają).

### `main() -> int`

Dry-run (domyślnie), `--apply` albo `--check`.
