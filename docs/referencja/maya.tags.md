<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.tags`

Plik: [`maya/tags.py`](../../maya/tags.py)

Tagi dokumentów (pole `tags` w karcie OKF): słownik zamknięty i deterministyczne nadawanie.

Słownik to plik YAML (`skille/slownik-tagow.yaml`, własna wersja: `~/.config/maya/slownik-tagow.yaml`): reguły tagów
z treści, tag roku i tagi specjalne. Dziedziny typów i tagi podtypów są w mapie typów (`skille/typy-dokumentow.yaml`).
Tag powstaje z typu dokumentu, podtypu, roku i reguł treści; model niczego tu nie wymyśla.
Zasady dla ludzi i modelu: `skille/tagowanie.md`.

**Importuje:** [`maya.config`](maya.config.md), [`maya.doctypes`](maya.doctypes.md), [`maya.routing`](maya.routing.md), [`maya.skills`](maya.skills.md), [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.ingest`](maya.ingest.md), [`maya.migrate`](maya.migrate.md), [`maya.okf`](maya.okf.md), [`scripts/snapshot_types.py`](scripts_snapshot_types.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `DEFAULT_VOCABULARY` | `SKILLS_DIR / "slownik-tagow.yaml"` | Domyślny słownik tagów (w repozytorium). |
| `_YEAR` | `re.compile(r"^\d{4}$")` | Rok jako tag: cztery cyfry. |
| `MOVED_TO_DOCTYPES` | `("dziedziny", "podtypy")` | Sekcje przeniesione do mapy typów (M-079): w słowniku są błędem, nie są ignorowane. |

## Klasy

### `VocabularyError(ValueError)`


Słownik tagów jest nieczytelny albo ma błędną strukturę.

### `TagRule`

_@dataclass(frozen=True)_

Reguła tagu z treści: wzorzec regex (po fold()) albo pole karty, które ma być ustawione.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `opis` | `str` | `—` | co oznacza tag (po polsku, dla człowieka i modelu) |
| `wzorzec` | `re.Pattern \| None` | `None` | regex na tekście po fold() |
| `pole` | `str \| None` | `None` | nazwa pola karty (np. obowiazuje_do); tag, gdy pole jest ustawione |
| `typy` | `tuple[str, ...] \| None` | `None` | tylko dla tych typów dokumentów (None = wszystkie) |

### `Vocabulary`

_@dataclass(frozen=True)_

Wczytany słownik tagów.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `version` | `int` | `—` | wersja formatu słownika |
| `domains` | `dict[str, list[str]]` | `—` | typ dokumentu -> tagi dziedzin (z mapy typów) |
| `subtypes` | `dict[str, str]` | `—` | podtyp -> tag (z mapy typów) |
| `year` | `bool` | `—` | czy dokument dostaje tag z rokiem |
| `rules` | `dict[str, TagRule]` | `field(default_factory=dict)` | tag -> reguła z treści |
| `special` | `tuple[str, ...]` | `()` | tagi kart niebędących dokumentami (kontrahent, zasady) |
| `source` | `Path \| None` | `None` | plik, z którego wczytano |

#### `Vocabulary.allowed(self) -> set[str]`

Wszystkie dozwolone tagi (bez roku, który jest dozwolony zawsze jako `RRRR`).

## Funkcje

### `parse_vocabulary(data: dict, source: Path | None=None, doctypes: DocTypes | None=None) -> Vocabulary`

Słownik z już wczytanego YAML-a; sprawdza strukturę i kompiluje wzorce.

Dziedziny typów i tagi podtypów pochodzą z mapy typów (`doctypes`, domyślnie mapa wczytana przez `maya.routing`).

### `user_vocabulary_path() -> Path`

Własny słownik: `slownik-tagow.yaml` obok pliku konfiguracji (`~/.config/maya/`).

### `load_vocabulary(user_file: Path | None=None, default_file: Path | None=None) -> Vocabulary`

Słownik użytkownika (jeśli istnieje, zastępuje domyślny w całości), w przeciwnym razie domyślny.

### `derive_tags(vocab: Vocabulary, typ: str, podtyp: str | None, year: int | str | None, text: str='', fields: dict | None=None) -> list[str]`

Tagi dokumentu w stałej kolejności: dziedziny, podtyp, rok, tagi z treści i z pól.

`fields`: pola karty do reguł `pole` (np. `{"obowiazuje_do": "2026-12-31"}`). Bez duplikatów.

### `unknown_tags(vocab: Vocabulary, tags: list[str]) -> list[str]`

Tagi spoza słownika (rok `RRRR` jest zawsze dozwolony).
