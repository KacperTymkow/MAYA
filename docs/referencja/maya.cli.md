<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.cli`

Plik: [`maya/cli.py`](../../maya/cli.py)

Polecenie `maya`: uruchamia interfejs Mayi w terminalu (pełny ekran, `maya.tui`).

Klasyczny widok linia po linii został usunięty (D-52): wszystko, co umiał, ma interfejs pełnoekranowy. Opcje `--root`,
`--db` i `--no-model` działają jak wcześniej. Maya wymaga interaktywnego terminala.

**Importuje:** [`maya.service`](maya.service.md), [`maya.tui`](maya.tui.md)  
**Używany przez:** —

## Funkcje

### `_tolerate_narrow_encoding() -> None` _(wewnętrzna)_

Przekierowane wyjście na Windowsie ma kodowanie cp1252 (bez "ń", "ś"): znak nie do zapisania zostaje zastąpiony
znakiem zapytania, zamiast wywracać `maya --help` (wywołuje je instalator).

### `main(argv: list[str] | None=None) -> int`

Punkt wejścia polecenia `maya` (`[project.scripts]`); kod 2 bez interaktywnego terminala.
