<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.profile`

Plik: [`maya/profile.py`](../../maya/profile.py)

Profil właściciela: kim jestem w dokumentach (nazwy, pod którymi występuję), żeby kontrahentem była druga strona.

Dokumenty mają zwykle dwie strony (wykonawca i zamawiający, sprzedawca i nabywca). Maya musi wiedzieć, która z nich
to Ty, inaczej wybrałaby Ciebie jako kontrahenta. Profil to lista nazw (imię i nazwisko w dowolnej kolejności,
bez znaczenia polskich znaków; ewentualnie nazwa własnej firmy). Leży lokalnie w `~/.config/maya/ja.yaml`
(poza repozytorium); zawiera tylko nazwy, nigdy PESEL-u, NIP-u ani numerów kont. Zmienna `MAYA_WLASCICIEL`
(nazwy rozdzielone średnikiem) dodaje nazwy na czas jednego uruchomienia.

**Importuje:** [`maya.config`](maya.config.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.diagnoza`](maya.diagnoza.md), [`maya.ingest`](maya.ingest.md), [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ENV_VAR` | `"MAYA_WLASCICIEL"` | Nazwy właściciela rozdzielone średnikiem (dodatkowo do pliku ja.yaml). |

## Klasy

### `Profile`

_@dataclass(frozen=True)_

Nazwy, pod którymi właściciel występuje w dokumentach.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `names` | `tuple[str, ...]` | `()` | np. ("Adam Wzorów",); puste = Maya nie wie, kim jesteś |

#### `Profile.is_me(self, text: str) -> bool`

Czy tekst (nazwa strony z dokumentu) to właściciel.

Dopasowanie bez polskich znaków i bez kolejności słów: "Wzorów Adam" i "Adam Wzorow" to ta sama osoba,
a "Adam Wzorów ul. Testowa 1" też (wszystkie słowa mojej nazwy występują w tekście strony).

## Funkcje

### `profile_path() -> Path`

Plik profilu: `ja.yaml` obok pliku konfiguracji (`~/.config/maya/ja.yaml`).

### `_words(text: str) -> frozenset[str]` _(wewnętrzna)_

Słowa nazwy po `fold()` (małe litery, bez polskich znaków), bez kolejności.

### `same_name(a: str, b: str) -> bool`

Czy dwa zapisy to ta sama nazwa (te same słowa, bez względu na kolejność, wielkość liter i polskie znaki).

### `load_profile(path: Path | None=None) -> Profile`

Profil z `ja.yaml` i zmiennej `MAYA_WLASCICIEL`; brak pliku daje pusty profil (nie błąd).

### `save_profile(names: list[str], path: Path | None=None) -> Path`

Zapisuje nazwy do `ja.yaml` (zastępuje poprzednią zawartość tego pliku) i zwraca jego ścieżkę.
