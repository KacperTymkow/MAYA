"""Mapa typów dokumentów: wczytanie `typy-dokumentow.yaml`, walidacja i wyliczanie z niej katalogów, nazw i tagów.

Mapa to plik YAML (`skille/typy-dokumentow.yaml`, własna wersja: `~/.config/maya/typy-dokumentow.yaml`, zastępuje
domyślną w całości). Opisuje, jakie typy i podtypy istnieją i gdzie trafiają w archiwum. Moduł niczego nie zapisuje
i nie zna reszty Mayi (klasyfikatora, kart, interfejsu), więc zmiana mapy nie psuje niczego poza własnymi testami.
Błędna mapa nie jest po cichu zastępowana domyślną: `DoctypesError` wymienia wszystkie znalezione błędy naraz.
Stan migracji i plan: BACKLOG.md (M-079); format pól: komentarz na początku pliku mapy.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from maya.config import user_config_path
from maya.skills import SKILLS_DIR

DEFAULT_DOCTYPES = SKILLS_DIR / "typy-dokumentow.yaml"  # Domyślna mapa typów (w repozytorium).
PLACEHOLDERS = ("rok", "kwartal", "kontrahent", "podtyp")  # Miejsca dozwolone w szablonie katalogu.
_KEY = re.compile(r"^[a-z][a-z0-9_]*$")  # Klucz typu: etykieta klasyfikatora (małe litery, cyfry, `_`).
_SUBTYPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")  # Nazwa podtypu (np. `PIT-8C`, `prad`).
_TAG = re.compile(r"^[a-z0-9][a-z0-9-]*$")  # Tag i człon nazwy pliku: małe litery, cyfry, `-`.
_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")  # Miejsce w szablonie: `{rok}`.
_SEGMENT = re.compile(r"^[A-Za-z0-9_.{}-]+$")  # Dozwolony segment szablonu katalogu (bez spacji i separatorów).
_SAFE_SLUG = re.compile(r"^[a-z0-9][a-z0-9_-]*$")  # Slug kontrahenta wstawiany do ścieżki (bez `/`, `..`, kropek).
_TYPE_FIELDS = {"nazwa", "nazwa_ui", "plik", "katalog", "dziedziny", "podtypy", "podtyp_domyslny",  # Znane pola typu.
                "opis_dla_modelu", "regula", "wygrywa_z", "w_zdaniu", "rodzaj"}
_SUBTYPE_FIELDS = {"tag", "katalog", "regula", "w_zdaniu", "rodzaj"}  # Znane pola podtypu.
GENDERS = ("ż", "m", "n")  # Rodzaj gramatyczny nazwy w zdaniu (Twoja/Twój/Twoje polisa/kredyt/zestawienie); domyślny "ż".
_NOT_FOLDED = re.compile(r"(?<!\\)[A-ZĄĆĘŁŃÓŚŹŻąćęłńóśźż]")  # Litera, której nie ma w tekście po fold() (wielka albo polska).


class DoctypesError(ValueError):
    """Mapa typów jest nieczytelna albo ma błędną strukturę (komunikat wymienia wszystkie błędy)."""


@dataclass(frozen=True)
class Subtype:
    """Podtyp dokumentu (np. `prad` w typie `rachunek`)."""

    name: str  # nazwa podtypu
    tag: str | None  # tag nadawany dokumentowi z tym podtypem (None = bez tagu)
    katalog: str | None  # własny szablon katalogu (None = szablon typu)
    regula: re.Pattern | None = None  # słowa kluczowe rozpoznające ten podtyp (na tekście po fold())
    w_zdaniu: str | None = None  # nazwa w zdaniu odpowiedzi, np. "umowa na telefon" (None = nazwa typu)
    rodzaj: str | None = None  # rodzaj gramatyczny nazwy podtypu (None = rodzaj typu), np. "opłata za grunt" w rachunku


@dataclass(frozen=True)
class DocType:
    """Jeden typ dokumentu z mapy."""

    key: str  # etykieta zwracana przez klasyfikator
    nazwa: str  # nazwa z wielkiej litery do tytułów kart
    nazwa_ui: str | None  # nazwa w interfejsie (None = typ nie jest pokazywany do wyboru ręcznego)
    plik: str | None  # człon `typ` w nazwie pliku (None = typ nie trafia do archiwum)
    katalog: str | None  # szablon katalogu względem korzenia archiwum (None = zawsze przegląd)
    dziedziny: tuple[str, ...]  # tagi nadawane każdemu dokumentowi tego typu
    podtypy: tuple[Subtype, ...]  # podtypy w kolejności wyboru ręcznego (puste = typ bez podtypów)
    podtyp_domyslny: str | None  # podtyp wstawiany do {podtyp}, gdy dokument nie ma (znanego) podtypu
    opis_dla_modelu: str = ""  # krótka definicja typu w prompcie klasyfikacji ("- etykieta: opis")
    regula: re.Pattern | None = None  # słowa kluczowe rozpoznające typ (na tekście po fold()); None = tylko model lub człowiek
    wygrywa_z: tuple[str, ...] = ()  # etykiety, z którymi ten typ wygrywa, gdy pasują obie reguły (aneks > umowa)
    w_zdaniu: str = ""  # nazwa w zdaniu odpowiedzi, mianownik małą literą, np. "umowa najmu" ("" = `nazwa` małą literą)
    rodzaj: str = "ż"  # rodzaj gramatyczny nazwy w zdaniu: ż (Twoja umowa), m (Twój kredyt), n (Twoje zestawienie)

    def subtype(self, name: str | None) -> Subtype | None:
        """Podtyp o podanej nazwie albo domyślny, gdy nazwa jest pusta lub nieznana (None, gdy typ nie ma podtypów)."""
        by_name = {s.name: s for s in self.podtypy}
        return by_name.get(name) or by_name.get(self.podtyp_domyslny)


@dataclass(frozen=True)
class DocTypes:
    """Wczytana mapa typów; wszystko, co z niej wynika, liczą metody (jedno źródło prawdy)."""

    version: int  # wersja formatu mapy
    types: dict[str, DocType]  # typy w kolejności z pliku
    source: Path | None = None  # plik, z którego wczytano

    def labels(self) -> tuple[str, ...]:
        """Wszystkie etykiety, które może zwrócić klasyfikator (kolejność z pliku)."""
        return tuple(self.types)

    def short(self) -> dict[str, str]:
        """Człon `typ` w nazwie pliku dla typów, które trafiają do archiwum."""
        return {k: t.plik for k, t in self.types.items() if t.plik}

    def routable(self) -> tuple[str, ...]:
        """Typy mające miejsce w archiwum (można je wybrać ręcznie)."""
        return tuple(self.short())

    def names(self) -> dict[str, str]:
        """Polskie nazwy typów (z wielkiej litery) do tytułów kart."""
        return {k: t.nazwa for k, t in self.types.items()}

    def ui_names(self) -> dict[str, str]:
        """Nazwy typów w interfejsie (tylko typy, które je mają)."""
        return {k: t.nazwa_ui for k, t in self.types.items() if t.nazwa_ui}

    def subtypes(self) -> dict[str, tuple[str, ...]]:
        """Dopuszczalne podtypy (tylko typy, które je mają)."""
        return {k: tuple(s.name for s in t.podtypy) for k, t in self.types.items() if t.podtypy}

    def domains(self) -> dict[str, tuple[str, ...]]:
        """Tagi dziedzin dla każdego typu."""
        return {k: t.dziedziny for k, t in self.types.items()}

    def subtype_tags(self) -> dict[str, str]:
        """Tagi podtypów (nazwa podtypu -> tag; podtypy bez tagu pominięte)."""
        return {s.name: s.tag for t in self.types.values() for s in t.podtypy if s.tag}

    def rules(self) -> tuple[tuple[str, str | None, re.Pattern], ...]:
        """Reguły słów kluczowych: (etykieta, podtyp albo None, wzorzec), w kolejności z mapy (kolejność nie zmienia wyniku)."""
        out = []
        for doc in self.types.values():
            if doc.regula is not None:
                out.append((doc.key, None, doc.regula))
            out += [(doc.key, s.name, s.regula) for s in doc.podtypy if s.regula is not None]
        return tuple(out)

    def overrides(self) -> dict[str, set[str]]:
        """Etykieta -> etykiety, z którymi wygrywa, gdy pasują reguły obu (np. aneks z umową, której dotyczy)."""
        return {k: set(t.wygrywa_z) for k, t in self.types.items() if t.wygrywa_z}

    def phrase(self, typ: str, podtyp: str | None) -> str:
        """Nazwa dokumentu w zdaniu odpowiedzi (mianownik, małą literą): podtypu, typu albo `nazwa` typu; "dokument" dla nieznanego."""
        doc = self.types.get(typ)
        if doc is None:
            return "dokument"
        sub = next((s for s in doc.podtypy if s.name == podtyp), None)
        return (sub.w_zdaniu if sub and sub.w_zdaniu else "") or doc.w_zdaniu or doc.nazwa.lower()

    def gender(self, typ: str, podtyp: str | None) -> str:
        """Rodzaj gramatyczny nazwy w zdaniu: podtypu, typu albo "m" ("dokument") dla nieznanego typu."""
        doc = self.types.get(typ)
        if doc is None:
            return "m"
        sub = next((s for s in doc.podtypy if s.name == podtyp), None)
        return (sub.rodzaj if sub and sub.rodzaj else "") or doc.rodzaj

    def model_labels(self) -> str:
        """Definicje typów do promptu klasyfikacji: jedna linia `- etykieta: opis` na typ, w kolejności z mapy."""
        return "\n".join(f"- {k}: {t.opis_dla_modelu}" for k, t in self.types.items())

    def archive_dirs(self) -> tuple[str, ...]:
        """Katalogi do utworzenia w nowym archiwum: stała część szablonu każdego typu i podtypu (do pierwszego miejsca
        innego niż `{podtyp}`, np. `01_Dochody` z `01_Dochody/{rok}/...`), bez powtórzeń, posortowane."""
        out = set()
        for doc in self.types.values():
            if doc.katalog is None:
                continue
            for sub in doc.podtypy or (None,):
                template = (sub.katalog if sub and sub.katalog else doc.katalog).replace("{podtyp}", sub.name if sub else "")
                fixed = []
                for segment in template.split("/"):
                    if "{" in segment:
                        break
                    fixed.append(segment)
                if fixed:
                    out.add("/".join(fixed))
        return tuple(sorted(out))

    def target_dir(self, typ: str, podtyp: str | None, data: str, kontrahent: str,
                   period_year: int | None = None, quarter: int | None = None) -> str | None:
        """Katalog względny dla dokumentu albo None, gdy typ nie ma miejsca w archiwum (zostaje we wpływie).

        `period_year`/`quarter` pochodzą z okresu, którego dotyczy dokument; gdy ich brak, liczone z `data`
        (RRRR-MM-DD). Podtyp spoza listy działa jak brak podtypu (wartość domyślna), więc do ścieżki nigdy nie
        trafia tekst spoza mapy. Slug kontrahenta z `/` lub `..` jest odrzucany (`ValueError`).
        """
        doc = self.types.get(typ)
        if doc is None or doc.katalog is None:
            return None
        sub = doc.subtype(podtyp)
        template = (sub.katalog if sub and sub.katalog else doc.katalog)
        values = {"rok": str(period_year) if period_year else data[:4], "podtyp": sub.name if sub else "", "kontrahent": kontrahent}
        if "{kwartal}" in template:
            values["kwartal"] = str(quarter or (int(data[5:7]) - 1) // 3 + 1)
        if "{kontrahent}" in template and not _SAFE_SLUG.match(kontrahent):
            raise ValueError(f"niebezpieczny slug kontrahenta: {kontrahent!r}")
        return _PLACEHOLDER.sub(lambda m: values[m.group(1)], template)


def user_doctypes_path() -> Path:
    """Własna mapa użytkownika: `typy-dokumentow.yaml` obok pliku konfiguracji (`~/.config/maya/`)."""
    return user_config_path().with_name("typy-dokumentow.yaml")


def _compile_rule(pattern: object, where: str, problems: list[str]) -> re.Pattern | None:
    """Kompiluje regułę słów kluczowych; zła reguła (nie tekst, błąd regexu, wielka lub polska litera) trafia do `problems`."""
    if pattern is None:
        return None
    if not isinstance(pattern, str) or not pattern:
        problems.append(f"{where}: reguła musi być niepustym tekstem (wyrażenie regularne)")
        return None
    if _NOT_FOLDED.search(pattern):
        problems.append(f"{where}: reguła działa na tekście po fold() (małe litery bez polskich znaków), a ma wielką lub polską literę")
    try:
        return re.compile(pattern)
    except re.error as e:
        problems.append(f"{where}: błędne wyrażenie regularne ({e})")
        return None


def _check_template(template: object, where: str, problems: list[str]) -> set[str]:
    """Sprawdza szablon katalogu (tekst, ścieżka względna bez `..`, znane miejsca); zwraca użyte miejsca."""
    if not isinstance(template, str) or not template.strip():
        problems.append(f"{where}: katalog musi być niepustym tekstem")
        return set()
    used = set(_PLACEHOLDER.findall(template))
    for name in sorted(used - set(PLACEHOLDERS)):
        problems.append(f"{where}: nieznane miejsce {{{name}}} w katalogu (dozwolone: {', '.join(PLACEHOLDERS)})")
    segments = template.split("/")
    if template.startswith("/") or any(s in ("", ".", "..") or not _SEGMENT.match(s) for s in segments):
        problems.append(f"{where}: katalog '{template}' musi być ścieżką względną z bezpiecznych segmentów (bez '..', spacji, pustych)")
    return used


def _parse_subtypes(key: str, raw: object, problems: list[str]) -> tuple[tuple[Subtype, ...], set[str]]:
    """Podtypy jednego typu; zwraca (podtypy, miejsca użyte w ich własnych katalogach)."""
    if raw is None:
        return (), set()
    if not isinstance(raw, dict):
        problems.append(f"typ '{key}': podtypy muszą być słownikiem (nazwa: {{tag, katalog}})")
        return (), set()
    out, used = [], set()
    for name, spec in raw.items():
        where = f"typ '{key}', podtyp '{name}'"
        spec = spec or {}
        if not isinstance(spec, dict) or set(spec) - _SUBTYPE_FIELDS:
            problems.append(f"{where}: dozwolone pola: {', '.join(sorted(_SUBTYPE_FIELDS))}")
            continue
        if not _SUBTYPE.match(str(name)):
            problems.append(f"{where}: niedozwolona nazwa podtypu")
        tag = spec.get("tag")
        if tag is not None and not (isinstance(tag, str) and _TAG.match(tag)):
            problems.append(f"{where}: tag musi być tekstem z małych liter, cyfr i '-'")
        katalog = spec.get("katalog")
        if katalog is not None:
            used |= _check_template(katalog, where, problems)
        phrase = spec.get("w_zdaniu")
        if phrase is not None and not (isinstance(phrase, str) and phrase.strip()):
            problems.append(f"{where}: 'w_zdaniu' musi być niepustym tekstem")
            phrase = None
        gender = spec.get("rodzaj")
        if gender is not None and gender not in GENDERS:
            problems.append(f"{where}: 'rodzaj' to jedno z: {', '.join(GENDERS)}")
            gender = None
        out.append(Subtype(str(name), tag, katalog, _compile_rule(spec.get("regula"), where, problems), phrase, gender))
    return tuple(out), used


def parse_doctypes(data: object, source: Path | None = None) -> DocTypes:
    """Mapa z już wczytanego YAML-a; sprawdza całą strukturę i zgłasza wszystkie błędy naraz."""
    problems: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("typy"), dict) or not data["typy"]:
        raise DoctypesError(f"{source or 'mapa typów'}: brak sekcji 'typy' (słownik typów dokumentów)")
    types: dict[str, DocType] = {}
    for key, spec in data["typy"].items():
        where = f"typ '{key}'"
        if not isinstance(spec, dict):
            problems.append(f"{where}: opis typu musi być słownikiem")
            continue
        if not _KEY.match(str(key)):
            problems.append(f"{where}: klucz typu to małe litery, cyfry i '_', zaczyna się od litery")
        for unknown in sorted(set(spec) - _TYPE_FIELDS):
            problems.append(f"{where}: nieznane pole '{unknown}' (dozwolone: {', '.join(sorted(_TYPE_FIELDS))})")
        nazwa = spec.get("nazwa")
        if not (isinstance(nazwa, str) and nazwa.strip()):
            problems.append(f"{where}: brak pola 'nazwa'")
        if spec.get("nazwa_ui") is not None and not isinstance(spec["nazwa_ui"], str):
            problems.append(f"{where}: 'nazwa_ui' musi być tekstem")
        plik, katalog = spec.get("plik"), spec.get("katalog")
        if (plik is None) != (katalog is None):
            problems.append(f"{where}: 'plik' i 'katalog' idą w parze (oba albo żadne; typ bez nich zawsze trafia do przeglądu)")
        if plik is not None and not (isinstance(plik, str) and _TAG.match(plik)):
            problems.append(f"{where}: 'plik' to małe litery, cyfry i '-' (człon nazwy pliku)")
        used = _check_template(katalog, where, problems) if katalog is not None else set()
        podtypy, used_in_subtypes = _parse_subtypes(str(key), spec.get("podtypy"), problems)
        used |= used_in_subtypes
        dziedziny = spec.get("dziedziny")
        if not (isinstance(dziedziny, list) and all(isinstance(t, str) and _TAG.match(t) for t in dziedziny)):
            problems.append(f"{where}: 'dziedziny' to lista tagów (może być pusta)")
            dziedziny = []
        default = spec.get("podtyp_domyslny")
        if (podtypy or "podtyp" in used) and default not in {s.name for s in podtypy}:
            problems.append(f"{where}: 'podtyp_domyslny' musi być jednym z podtypów (wymagany, gdy są podtypy albo katalog używa {{podtyp}})")
        if "podtyp" in used and not podtypy:
            problems.append(f"{where}: katalog używa {{podtyp}}, ale typ nie ma podtypów")
        if len({s.name for s in podtypy}) != len(podtypy):
            problems.append(f"{where}: powtórzona nazwa podtypu")
        opis = spec.get("opis_dla_modelu")
        if not (isinstance(opis, str) and opis.strip() and "\n" not in opis.strip()):
            problems.append(f"{where}: brak pola 'opis_dla_modelu' (jedna linia: definicja typu dla modelu)")
            opis = ""
        phrase = spec.get("w_zdaniu") or ""
        if not isinstance(phrase, str):
            problems.append(f"{where}: 'w_zdaniu' musi być tekstem")
            phrase = ""
        gender = spec.get("rodzaj", "ż")
        if gender not in GENDERS:
            problems.append(f"{where}: 'rodzaj' to jedno z: {', '.join(GENDERS)}")
            gender = "ż"
        wygrywa = spec.get("wygrywa_z") or []
        if not (isinstance(wygrywa, list) and all(isinstance(x, str) for x in wygrywa)):
            problems.append(f"{where}: 'wygrywa_z' to lista etykiet")
            wygrywa = []
        types[str(key)] = DocType(str(key), str(nazwa or ""), spec.get("nazwa_ui"), plik, katalog, tuple(dziedziny), podtypy,
                                  default if default in {s.name for s in podtypy} else None, opis.strip(),
                                  _compile_rule(spec.get("regula"), where, problems), tuple(wygrywa), phrase, gender)
    for doc in types.values():
        for other in doc.wygrywa_z:
            if other not in types or other == doc.key:
                problems.append(f"typ '{doc.key}': 'wygrywa_z' wskazuje nieznaną etykietę '{other}'")
    if problems:
        raise DoctypesError(f"{source or 'mapa typów'}: " + "; ".join(problems))
    return DocTypes(int(data.get("wersja") or 1), types, source)


def load_doctypes(user_file: Path | None = None, default_file: Path | None = None) -> DocTypes:
    """Mapa użytkownika (jeśli istnieje, zastępuje domyślną w całości), w przeciwnym razie domyślna. Błąd = `DoctypesError`."""
    for path in (user_file or user_doctypes_path(), default_file or DEFAULT_DOCTYPES):
        if path.is_file():
            try:
                return parse_doctypes(yaml.safe_load(path.read_text(encoding="utf-8")), path)
            except (OSError, yaml.YAMLError) as e:
                raise DoctypesError(f"nie można wczytać {path}: {e}") from e
    raise DoctypesError("brak mapy typów (skille/typy-dokumentow.yaml)")
