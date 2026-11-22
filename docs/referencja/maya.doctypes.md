<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.doctypes`

Plik: [`maya/doctypes.py`](../../maya/doctypes.py)

Mapa typów dokumentów: wczytanie `typy-dokumentow.yaml`, walidacja i wyliczanie z niej katalogów, nazw i tagów.

Mapa to plik YAML (`skille/typy-dokumentow.yaml`, własna wersja: `~/.config/maya/typy-dokumentow.yaml`, zastępuje
domyślną w całości). Opisuje, jakie typy i podtypy istnieją i gdzie trafiają w archiwum. Moduł niczego nie zapisuje
i nie zna reszty Mayi (klasyfikatora, kart, interfejsu), więc zmiana mapy nie psuje niczego poza własnymi testami.
Błędna mapa nie jest po cichu zastępowana domyślną: `DoctypesError` wymienia wszystkie znalezione błędy naraz.
Stan migracji i plan: BACKLOG.md (M-079); format pól: komentarz na początku pliku mapy.

**Importuje:** [`maya.config`](maya.config.md), [`maya.skills`](maya.skills.md)  
**Używany przez:** [`maya.routing`](maya.routing.md), [`maya.tags`](maya.tags.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `DEFAULT_DOCTYPES` | `SKILLS_DIR / "typy-dokumentow.yaml"` | Domyślna mapa typów (w repozytorium). |
| `PLACEHOLDERS` | `("rok", "kwartal", "kontrahent", "podtyp")` | Miejsca dozwolone w szablonie katalogu. |
| `_KEY` | `re.compile(r"^[a-z][a-z0-9_]*$")` | Klucz typu: etykieta klasyfikatora (małe litery, cyfry, `_`). |
| `_SUBTYPE` | `re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")` | Nazwa podtypu (np. `PIT-8C`, `prad`). |
| `_TAG` | `re.compile(r"^[a-z0-9][a-z0-9-]*$")` | Tag i człon nazwy pliku: małe litery, cyfry, `-`. |
| `_PLACEHOLDER` | `re.compile(r"\{([^{}]*)\}")` | Miejsce w szablonie: `{rok}`. |
| `_SEGMENT` | `re.compile(r"^[A-Za-z0-9_.{}-]+$")` | Dozwolony segment szablonu katalogu (bez spacji i separatorów). |
| `_SAFE_SLUG` | `re.compile(r"^[a-z0-9][a-z0-9_-]*$")` | Slug kontrahenta wstawiany do ścieżki (bez `/`, `..`, kropek). |
| `_TYPE_FIELDS` | `{"nazwa", "nazwa_ui", "plik", "katalog", "dziedziny", "podtypy", "podtyp_domyslny", # Znane pola typu. "opis_…` | Znane pola typu. |
| `_SUBTYPE_FIELDS` | `{"tag", "katalog", "regula", "w_zdaniu", "rodzaj"}` | Znane pola podtypu. |
| `GENDERS` | `("ż", "m", "n")` | Rodzaj gramatyczny nazwy w zdaniu (Twoja/Twój/Twoje polisa/kredyt/zestawienie); domyślny "ż". |
| `_NOT_FOLDED` | `re.compile(r"(?<!\\)[A-ZĄĆĘŁŃÓŚŹŻąćęłńóśźż]")` | Litera, której nie ma w tekście po fold() (wielka albo polska). |

## Klasy

### `DoctypesError(ValueError)`


Mapa typów jest nieczytelna albo ma błędną strukturę (komunikat wymienia wszystkie błędy).

### `Subtype`

_@dataclass(frozen=True)_

Podtyp dokumentu (np. `prad` w typie `rachunek`).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `name` | `str` | `—` | nazwa podtypu |
| `tag` | `str \| None` | `—` | tag nadawany dokumentowi z tym podtypem (None = bez tagu) |
| `katalog` | `str \| None` | `—` | własny szablon katalogu (None = szablon typu) |
| `regula` | `re.Pattern \| None` | `None` | słowa kluczowe rozpoznające ten podtyp (na tekście po fold()) |
| `w_zdaniu` | `str \| None` | `None` | nazwa w zdaniu odpowiedzi, np. "umowa na telefon" (None = nazwa typu) |
| `rodzaj` | `str \| None` | `None` | rodzaj gramatyczny nazwy podtypu (None = rodzaj typu), np. "opłata za grunt" w rachunku |

### `DocType`

_@dataclass(frozen=True)_

Jeden typ dokumentu z mapy.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `key` | `str` | `—` | etykieta zwracana przez klasyfikator |
| `nazwa` | `str` | `—` | nazwa z wielkiej litery do tytułów kart |
| `nazwa_ui` | `str \| None` | `—` | nazwa w interfejsie (None = typ nie jest pokazywany do wyboru ręcznego) |
| `plik` | `str \| None` | `—` | człon `typ` w nazwie pliku (None = typ nie trafia do archiwum) |
| `katalog` | `str \| None` | `—` | szablon katalogu względem korzenia archiwum (None = zawsze przegląd) |
| `dziedziny` | `tuple[str, ...]` | `—` | tagi nadawane każdemu dokumentowi tego typu |
| `podtypy` | `tuple[Subtype, ...]` | `—` | podtypy w kolejności wyboru ręcznego (puste = typ bez podtypów) |
| `podtyp_domyslny` | `str \| None` | `—` | podtyp wstawiany do {podtyp}, gdy dokument nie ma (znanego) podtypu |
| `opis_dla_modelu` | `str` | `""` | krótka definicja typu w prompcie klasyfikacji ("- etykieta: opis") |
| `regula` | `re.Pattern \| None` | `None` | słowa kluczowe rozpoznające typ (na tekście po fold()); None = tylko model lub człowiek |
| `wygrywa_z` | `tuple[str, ...]` | `()` | etykiety, z którymi ten typ wygrywa, gdy pasują obie reguły (aneks > umowa) |
| `w_zdaniu` | `str` | `""` | nazwa w zdaniu odpowiedzi, mianownik małą literą, np. "umowa najmu" ("" = `nazwa` małą literą) |
| `rodzaj` | `str` | `"ż"` | rodzaj gramatyczny nazwy w zdaniu: ż (Twoja umowa), m (Twój kredyt), n (Twoje zestawienie) |

#### `DocType.subtype(self, name: str | None) -> Subtype | None`

Podtyp o podanej nazwie albo domyślny, gdy nazwa jest pusta lub nieznana (None, gdy typ nie ma podtypów).

### `DocTypes`

_@dataclass(frozen=True)_

Wczytana mapa typów; wszystko, co z niej wynika, liczą metody (jedno źródło prawdy).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `version` | `int` | `—` | wersja formatu mapy |
| `types` | `dict[str, DocType]` | `—` | typy w kolejności z pliku |
| `source` | `Path \| None` | `None` | plik, z którego wczytano |

#### `DocTypes.labels(self) -> tuple[str, ...]`

Wszystkie etykiety, które może zwrócić klasyfikator (kolejność z pliku).

#### `DocTypes.short(self) -> dict[str, str]`

Człon `typ` w nazwie pliku dla typów, które trafiają do archiwum.

#### `DocTypes.routable(self) -> tuple[str, ...]`

Typy mające miejsce w archiwum (można je wybrać ręcznie).

#### `DocTypes.names(self) -> dict[str, str]`

Polskie nazwy typów (z wielkiej litery) do tytułów kart.

#### `DocTypes.ui_names(self) -> dict[str, str]`

Nazwy typów w interfejsie (tylko typy, które je mają).

#### `DocTypes.subtypes(self) -> dict[str, tuple[str, ...]]`

Dopuszczalne podtypy (tylko typy, które je mają).

#### `DocTypes.domains(self) -> dict[str, tuple[str, ...]]`

Tagi dziedzin dla każdego typu.

#### `DocTypes.subtype_tags(self) -> dict[str, str]`

Tagi podtypów (nazwa podtypu -> tag; podtypy bez tagu pominięte).

#### `DocTypes.rules(self) -> tuple[tuple[str, str | None, re.Pattern], ...]`

Reguły słów kluczowych: (etykieta, podtyp albo None, wzorzec), w kolejności z mapy (kolejność nie zmienia wyniku).

#### `DocTypes.overrides(self) -> dict[str, set[str]]`

Etykieta -> etykiety, z którymi wygrywa, gdy pasują reguły obu (np. aneks z umową, której dotyczy).

#### `DocTypes.phrase(self, typ: str, podtyp: str | None) -> str`

Nazwa dokumentu w zdaniu odpowiedzi (mianownik, małą literą): podtypu, typu albo `nazwa` typu; "dokument" dla nieznanego.

#### `DocTypes.gender(self, typ: str, podtyp: str | None) -> str`

Rodzaj gramatyczny nazwy w zdaniu: podtypu, typu albo "m" ("dokument") dla nieznanego typu.

#### `DocTypes.model_labels(self) -> str`

Definicje typów do promptu klasyfikacji: jedna linia `- etykieta: opis` na typ, w kolejności z mapy.

#### `DocTypes.archive_dirs(self) -> tuple[str, ...]`

Katalogi do utworzenia w nowym archiwum: stała część szablonu każdego typu i podtypu (do pierwszego miejsca
innego niż `{podtyp}`, np. `01_Dochody` z `01_Dochody/{rok}/...`), bez powtórzeń, posortowane.

#### `DocTypes.target_dir(self, typ: str, podtyp: str | None, data: str, kontrahent: str, period_year: int | None=None, quarter: int | None=None) -> str | None`

Katalog względny dla dokumentu albo None, gdy typ nie ma miejsca w archiwum (zostaje we wpływie).

`period_year`/`quarter` pochodzą z okresu, którego dotyczy dokument; gdy ich brak, liczone z `data`
(RRRR-MM-DD). Podtyp spoza listy działa jak brak podtypu (wartość domyślna), więc do ścieżki nigdy nie
trafia tekst spoza mapy. Slug kontrahenta z `/` lub `..` jest odrzucany (`ValueError`).

## Funkcje

### `user_doctypes_path() -> Path`

Własna mapa użytkownika: `typy-dokumentow.yaml` obok pliku konfiguracji (`~/.config/maya/`).

### `_compile_rule(pattern: object, where: str, problems: list[str]) -> re.Pattern | None` _(wewnętrzna)_

Kompiluje regułę słów kluczowych; zła reguła (nie tekst, błąd regexu, wielka lub polska litera) trafia do `problems`.

### `_check_template(template: object, where: str, problems: list[str]) -> set[str]` _(wewnętrzna)_

Sprawdza szablon katalogu (tekst, ścieżka względna bez `..`, znane miejsca); zwraca użyte miejsca.

### `_parse_subtypes(key: str, raw: object, problems: list[str]) -> tuple[tuple[Subtype, ...], set[str]]` _(wewnętrzna)_

Podtypy jednego typu; zwraca (podtypy, miejsca użyte w ich własnych katalogach).

### `parse_doctypes(data: object, source: Path | None=None) -> DocTypes`

Mapa z już wczytanego YAML-a; sprawdza całą strukturę i zgłasza wszystkie błędy naraz.

### `load_doctypes(user_file: Path | None=None, default_file: Path | None=None) -> DocTypes`

Mapa użytkownika (jeśli istnieje, zastępuje domyślną w całości), w przeciwnym razie domyślna. Błąd = `DoctypesError`.
