<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.routing`

Plik: [`maya/routing.py`](../../maya/routing.py)

Typ dokumentu -> katalog docelowy i nazwa pliku. Cienka warstwa nad mapą typów (`maya.doctypes`).

Wszystko, co dotyczy typów (etykiety, podtypy, nazwy, katalogi), pochodzi z `skille/typy-dokumentow.yaml`
(własna wersja: `~/.config/maya/typy-dokumentow.yaml`). Tu zostają tylko stałe wyliczone z mapy przy starcie
(pod nazwami, których używa reszta Mayi) i dwie funkcje. Błędna mapa zatrzymuje start z komunikatem
`DoctypesError`, a nie jest po cichu zastępowana domyślną. Dodanie typu = wpis w mapie, nie zmiana tego pliku.

**Importuje:** [`maya.doctypes`](maya.doctypes.md)  
**Używany przez:** [`maya.ask`](maya.ask.md), [`maya.classify`](maya.classify.md), [`maya.ingest`](maya.ingest.md), [`maya.init_archive`](maya.init_archive.md), [`maya.tags`](maya.tags.md), [`maya.tui`](maya.tui.md), [`scripts/snapshot_types.py`](scripts_snapshot_types.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `DOCTYPES` | `load_doctypes()` | Wczytana mapa typów (domyślna z repozytorium albo własna użytkownika). |
| `LABELS` | `DOCTYPES.labels()` | Wszystkie etykiety, które może zwrócić klasyfikator (lista dla JSON-schemy modelu). |
| `SHORT` | `DOCTYPES.short()` | Człon `typ` w nazwie pliku RRRR-MM-DD_kontrahent_typ.ext (tylko typy z miejscem w archiwum). |
| `TYPE_NAMES` | `DOCTYPES.names()` | Polskie nazwy typów (z wielkiej litery) do tytułów kart. |
| `ROUTABLE` | `DOCTYPES.routable()` | Typy, które mają miejsce w archiwum (można je wybrać ręcznie). |
| `SUBTYPES` | `DOCTYPES.subtypes()` | Dopuszczalne podtypy przy ręcznym przeglądzie (tylko typy, które je mają). |

## Funkcje

### `target_dir(typ: str, podtyp: str | None, data: str, kontrahent_slug: str, period_year: int | None=None, quarter: int | None=None) -> str | None`

Zwraca katalog względny albo None, gdy typ nie ma miejsca w archiwum (zostaje we wpływie).

`period_year`/`quarter` pochodzą z OKRESU, którego dotyczy dokument (rok podatkowy,
kwartał zestawienia). Gdy ich brak, używamy daty dokumentu. Szczegóły: `DocTypes.target_dir`.

### `canonical_name(data: str, kontrahent_slug: str, typ: str, ext: str) -> str`

Nazwa pliku w archiwum: `RRRR-MM-DD_kontrahent_typ.rozszerzenie` (rozszerzenie małymi literami).
