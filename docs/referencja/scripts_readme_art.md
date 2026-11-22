<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/readme_art.py`

Plik: [`scripts/readme_art.py`](../../scripts/readme_art.py)

Grafiki do README (SVG w `docs/img/`, wersja jasna i ciemna): baner, zrzut z podpisami, szybkość, jakość odpowiedzi.

Liczby pochodzą z dokumentacji, nie są wpisane ręcznie w obrazki: szybkość z pierwszego pomiaru w `docs/pomiary.md`,
klasyfikacja z `docs/eval-wyniki.md`, golden set ze stałej `GOLDEN` (historia w `docs/04-testy-i-ewaluacja.md`).
Po nowym pomiarze: `uv run python scripts/readme_art.py --apply`; `tests/test_readme.py` pilnuje, że obrazki są aktualne.
Kolory par serii sprawdzone walidatorem palety (daltonizm, kontrast) dla obu motywów.

Użycie:
    uv run python scripts/readme_art.py           # co by się zmieniło (nic nie zapisuje)
    uv run python scripts/readme_art.py --apply   # zapisuje obrazki

**Importuje:** —  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parents[1]` | Korzeń repozytorium. |
| `IMG` | `ROOT / "docs" / "img"` | Folder obrazków README. |
| `POMIARY` | `ROOT / "docs" / "pomiary.md"` | Pomiary szybkości modeli (scripts/benchmark.py). |
| `EVAL` | `ROOT / "docs" / "eval-wyniki.md"` | Wyniki klasyfikacji modelem (scripts/eval_classify.py). |
| `SCREEN` | `IMG / "maya-screen.png"` | Prawdziwy zrzut interfejsu na dev-archiwum (polski), osadzany w obrazku z podpisami. |
| `EXCHANGES` | `[ {"y": (0.118, 0.330), "x": 0.656, "q": "When does my car insurance end?", "a": "Valid until 30 April 2027, …` | Rozmowy na zrzucie i ich angielskie podpisy. Położenie jako ułamek wysokości (środek wymiany pytanie+odpowiedź) i szerokości (lewy brzeg dymka pytania) zrzutu `SCREEN`; po nowym zrzucie trzeba je poprawić (podgląd: --apply i obejrzeć). |
| `GOLDEN` | `{"with_model": 11, "with_model_date": "2026-11-13", "without_model": 12, "without_model_date": "2026-11-14", …` | Ostatni golden set (12 pytań, scripts/eval.py): wynik z modelem i bez modelu (`--no-model`), data i pytanie, które nie przeszło. |
| `SANS` | `"-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"` | Czcionki systemowe (SVG w <img> nie pobiera czcionek). |
| `SERIF` | `"'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, serif"` | Szeryfowa jak nagłówki strony. |
| `MONO` | `"ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"` | Pismo maszynowe na liczby i etykiety. |
| `THEMES` | `{ "light": {"surface": "#FBF9F4", "rule": "#DDD6C6", "ink": "#1C1A17", "muted": "#5F5A50", "grid": "#E8E2D4",…` | Motywy jak na stronie (web/index.html); `with`/`without`: para serii przepuszczona przez walidator palety. |
| `RUN_NAMES` | `{"zimny start": "cold start", "krótki": "short", "średni": "medium", "długi": "long"}` | Próby z pomiarów po angielsku. |

## Funkcje

### `speed_data(text: str) -> dict`

Pierwszy (najnowszy) pomiar z `docs/pomiary.md`: model, data, RAM w MB i próby (nazwa, TTFT, tokeny/s).

### `classify_data(text: str) -> list[dict]`

Przebiegi klasyfikacji z `docs/eval-wyniki.md`: data i poprawne odpowiedzi bez instrukcji i z instrukcjami.

### `text(x, y, s, size=16, fill='ink', weight=400, family=SANS, anchor='start', t=None) -> str`

Element <text>; `fill` to nazwa koloru z motywu `t`, treść jest escapowana.

### `frame(w: int, h: int, body: str, title: str, t: dict) -> str`

Cały plik SVG: karta w kolorze powierzchni z ramką, tytuł dla czytników ekranu i treść.

### `logo(x: float, y: float, size: float, gid: str) -> str`

Logo Mayi (cztery zaokrąglone romby w gradiencie zieleni, jak `web/favicon.svg`) w kwadracie `size`.

### `hero(t: dict) -> str`

Baner README: logo, nazwa i jedno zdanie o tym, co Maya robi.

### `speed(d: dict, t: dict) -> str`

Szybkość na laptopie: kafelki z najważniejszymi liczbami i słupki tokenów na sekundę w kolejnych próbach.

### `quality(runs: list[dict], g: dict, t: dict) -> str`

Jakość: golden set jako 12 kwadratów (zaliczone i niezaliczone) i rozpoznawanie typu dokumentu bez instrukcji i z
instrukcjami w kolejnych przebiegach (słupki w procentach z podpisem "13/23").

### `png_size(data: bytes) -> tuple[int, int]`

Szerokość i wysokość obrazka PNG z nagłówka IHDR (bez dodatkowych bibliotek).

### `badge(cx: float, cy: float, n: int, t: dict) -> str`

Numer w kółku w kolorze Mayi: łączy pytanie na zrzucie z jego podpisem.

### `screen(png: bytes, t: dict) -> str`

Prawdziwy zrzut (polski interfejs) z numerami przy pytaniach i angielskimi podpisami obok: co zapytano, co Maya
odpowiedziała i skąd wzięła odpowiedź. Zrzut osadzony w SVG (obrazek w <img> nie wczyta pliku obok).

### `build() -> dict[Path, str]`

Wszystkie obrazki: ścieżka -> treść SVG (każdy w wersji jasnej i ciemnej).

### `stale(files: dict[Path, str]) -> list[Path]`

Obrazki, których brak albo których treść różni się od wygenerowanej.

### `main(argv: list[str] | None=None) -> int`

Pokazuje nieaktualne obrazki; z `--apply` je zapisuje. Kod 1, gdy coś jest nieaktualne bez `--apply`.
