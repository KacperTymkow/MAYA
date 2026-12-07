<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/check.py`

Plik: [`scripts/check.py`](../../scripts/check.py)

Bramka jakości przed commitem: zależności, testy, docstringi, bezpieczeństwo i dokumentacja.

Uruchamianie: `uv run python scripts/check.py` (szybka, offline) albo z `--audit` (dodatkowo sprawdza znane
podatności zależności; wymaga sieci). Hak `.githooks/pre-commit` woła ją przed każdym commitem, więc
commit z błędem się nie uda. Kod wyjścia: 0 = wszystko w porządku, 1 = są problemy (wypisane po polsku).
Kontrole napisane są jako funkcje zwracające listę problemów, żeby dało się je testować (`tests/test_check.py`).

**Importuje:** —  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` | Korzeń repozytorium. |
| `IMPORT_TO_DIST` | `{"yaml": "pyyaml", "dotenv": "python-dotenv"}` | Nazwa importu różna od nazwy pakietu. |
| `SECRET_PATTERNS` | `( # Wzorce sekretów w plikach śledzonych przez Git: (opis, wyrażenie). ("klucz prywatny", re.compile(r"-----B…` | Wzorce sekretów w plikach śledzonych przez Git: (opis, wyrażenie). |
| `FORBIDDEN_TRACKED` | `re.compile(r"(^\|/)\.env$\|\.(pdf\|sqlite\|sqlite3\|db\|key\|pem)$", re.I)` | Pliki, których nie wolno śledzić (dokumenty, bazy, klucze). |
| `DANGEROUS_CALLS` | `{"eval", "exec"}` | Wywołania zabronione w kodzie produkcyjnym. |
| `ARCHIVE_PATHS` | `("/mnt/archiwum", "/run/media", "/home/")` | Ścieżki z konkretnej maszyny: w kodzie nigdy, tylko w konfiguracji. |
| `SELF_SCANNED_EXEMPT` | `{"scripts/check.py", "tests/test_check.py"}` | Pliki z wzorcami testowymi: pomijane w skanie sekretów. |
| `PESEL_CENTURY` | `{0: 1900, 20: 2000, 40: 2100, 60: 2200, 80: 1800}` | Przesunięcie miesiąca w PESEL -> pierwszy rok stulecia. |
| `PESEL_RE` | `re.compile(r"(?<![0-9A-Za-z])\d{11}(?![0-9A-Za-z])")` | Kandydat na PESEL: 11 cyfr, nie w środku skrótu ani dłuższej liczby. |
| `IBAN_RE` | `re.compile(r"(?<![0-9A-Za-z])[A-Z]{2}\d{2}(?: ?[0-9A-Z]{4}){2,7}(?: ?[0-9A-Z]{1,3})?(?![0-9A-Za-z])")` | Kandydat na IBAN (z kodem kraju, ze spacjami co 4 znaki albo bez). |
| `NRB_RE` | `re.compile(r"(?<![0-9A-Za-z])\d{2}(?: ?\d{4}){6}(?![0-9A-Za-z])")` | Kandydat na polski numer konta bez "PL" (26 cyfr). |
| `EMAIL_RE` | `re.compile(r"(?<![\w.+-])[\w.%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")` | Adres e-mail; grupa 1 to domena. |
| `EXAMPLE_EMAIL_DOMAINS` | `("example.com", "example.net", "example.org", "users.noreply.github.com")` | Domeny przykładowe (RFC 2606) i adresy noreply GitHuba: wraz z subdomenami. |
| `EXAMPLE_EMAIL_TLDS` | `(".example", ".test", ".invalid", ".localhost")` | Zarezerwowane końcówki (RFC 2606, RFC 6761): adres nie może należeć do nikogo. |
| `PII_FAKE_VALUES` | `frozenset({ # Jawna lista zmyślonych wartości, które wolno trzymać w repo mimo poprawnej sumy kontrolnej. "44…` | Jawna lista zmyślonych wartości, które wolno trzymać w repo mimo poprawnej sumy kontrolnej. |
| `PRIVATE_VALUES_FILE` | `".dane-prywatne.txt"` | Lokalna lista prawdziwych wartości (imię, adres, kontrahent), poza Gitem; wiersz = wartość, # = komentarz. |
| `CODE_DIRS` | `("maya/", "skille/")` | Katalogi, których zmiana wymaga wpisu w dokumentacji. |
| `PRIVATE_NOTES` | `("BACKLOG.md", "docs/DZIENNIK.md")` | Prywatne notatki maintainera (poza Gitem): zmiana od ostatniego commitu. |
| `PUBLIC_NOTES` | `("CHANGELOG.md",)` | Publiczny wpis o zmianie (dla każdego, kto sklonował repo i nie ma prywatnych notatek). |

## Funkcje

### `git_lines(*args: str, root: Path=ROOT) -> list[str]`

Wynik polecenia git jako lista niepustych linii (pusta, gdy git zwróci błąd).

### `declared_dependencies(root: Path=ROOT) -> set[str]`

Nazwy pakietów z `pyproject.toml` (zależności i grupy deweloperskie), małymi literami, bez dodatków.

### `imported_modules(path: Path) -> set[str]`

Nazwy najwyższego poziomu importowanych modułów w pliku (bez importów względnych).

### `check_dependencies(root: Path=ROOT, lock_check: bool=True) -> list[str]`

Zależności: każdy zewnętrzny import jest zadeklarowany w pyproject, a `uv.lock` zgadza się z pyproject.

### `check_security(root: Path=ROOT, files: list[str] | None=None) -> list[str]`

Bezpieczeństwo: sekrety, śledzone dokumenty/bazy/klucze, `shell=True`, eval/exec, `yaml.load`, ścieżki archiwum.

### `changed_files(root: Path=ROOT) -> list[str]`

Pliki zmienione względem ostatniego commitu (także nowe i zatwierdzone do commitu), ścieżki względne.

### `last_commit_time(root: Path=ROOT) -> float`

Czas ostatniego commitu (sekundy od epoki); 0, gdy repozytorium nie ma jeszcze commitów.

### `pesel_valid(digits: str) -> bool`

Czy 11 cyfr to możliwy PESEL: poprawna data urodzenia (z kodowaniem stulecia w miesiącu) i cyfra kontrolna.

### `iban_valid(value: str) -> bool`

Czy napis (bez spacji, z kodem kraju) ma poprawną sumę kontrolną IBAN (mod 97 == 1).

### `email_is_example(domain: str) -> bool`

Czy domena e-maila jest przykładowa (RFC 2606/6761 albo noreply GitHuba), więc adres nie należy do żadnej osoby.

### `find_personal_data(text: str, allowed: frozenset[str]=PII_FAKE_VALUES) -> list[str]`

Dane osobowe w tekście: PESEL z poprawną sumą, numer konta (IBAN/NRB) z poprawną sumą, e-mail spoza domen przykładowych.

Zwraca opisy znalezisk z zamaskowaną wartością (bramka nie powtarza danych, które znalazła). Wartości z `allowed`
(jawna lista zmyślonych danych testowych) są pomijane.

### `private_values(root: Path=ROOT) -> list[str]`

Prawdziwe wartości z lokalnego `.dane-prywatne.txt` (małymi literami, bez pustych wierszy i komentarzy); brak pliku = pusta lista.

Wzorce nie rozpoznają imienia, adresu ani nazwy kontrahenta, więc maintainer pracujący na prawdziwych dokumentach
wpisuje je tu. Plik jest w `.gitignore`; w CI go nie ma i ta część kontroli działa tylko lokalnie (hak przed commitem).

### `check_personal_data(root: Path=ROOT, files: list[str] | None=None) -> list[str]`

Dane osobowe w plikach śledzonych przez Git (M-113): po publikacji repo taki commit to nieodwracalny wyciek.

Skanuje każdy śledzony plik tekstowy, także samą bramkę i jej testy (zmyślone wartości są na liście
`PII_FAKE_VALUES`). Do testów: zmyślone dane z domen `.example`, PESEL i konta z listy albo z błędną sumą.
Dodatkowo szuka wartości z lokalnego `.dane-prywatne.txt` (bez rozróżniania wielkości liter).

### `check_docs(root: Path=ROOT, changed: list[str] | None=None, since: float | None=None) -> list[str]`

Dokumentacja: zmiana w `maya/` albo `skille/` wymaga wpisu o niej.

Wpis to zmiana publicznego `CHANGELOG.md` w tym samym commicie albo (u maintainera) prywatnych notatek
(`BACKLOG.md`, `docs/DZIENNIK.md`), które są poza Gitem (D-64): liczy się, czy plik zmieniono po ostatnim commicie
(`since`, domyślnie jego czas). W klonie repozytorium bez prywatnych notatek wystarcza `CHANGELOG.md`.
Aktualność referencji, linków, backlogu i docstringów sprawdzają testy (`tests/test_docs.py`).

### `run_tests(root: Path=ROOT) -> list[str]`

Testy (w tym docstringi, referencja, backlog, linki): uruchamia pytest i sprawdza prawdziwy kod wyjścia.

### `audit_dependencies(root: Path=ROOT) -> list[str]`

Znane podatności zależności (pip-audit przez uvx, wymaga sieci). Błąd narzędzia też jest problemem.

### `main(argv: list[str] | None=None) -> int`

CLI: `scripts/check.py [--audit] [--no-tests]`. Wypisuje problemy; kod 1, gdy jakikolwiek jest.
