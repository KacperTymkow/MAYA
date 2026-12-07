<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.service`

Plik: [`maya/service.py`](../../maya/service.py)

Warstwa usług: wszystko, co robi Maya, bez kodu interfejsu. Korzysta z niej CLI (i kiedyś GUI).

Zasady (CLAUDE.md): zapisy tylko przez `commit()` po tym, jak interfejs pokazał plan i dostał
zgodę; plan (`plan()`) jest wyłącznie do odczytu; brak archiwum nie wyłącza pytań z lokalnego indeksu.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.ask`](maya.ask.md), [`maya.config`](maya.config.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.llm`](maya.llm.md), [`maya.okf`](maya.okf.md), [`maya.prompts`](maya.prompts.md)  
**Używany przez:** [`maya.cli`](maya.cli.md), [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `__all__` | `["Maya", "Conversation", "Status", "CommitReport", "expand_paths", "resolve_targets", "list_folder", "normali…` | Publiczne API warstwy usług. |

## Klasy

### `Status`

_@dataclass_

Stan do wyświetlenia: archiwum (albo błąd), dokumenty w indeksie, pliki we wpływie, model.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `root` | `Path \| None` | `—` | korzeń archiwum albo None |
| `root_error` | `str \| None` | `—` | powód niedostępności archiwum |
| `docs` | `int` | `—` | dokumenty w indeksie |
| `inbox` | `int` | `—` | pliki w _wplyw/ |
| `model` | `str` | `—` | nazwa modelu |
| `model_up` | `bool` | `—` | czy model odpowiada |
| `setup` | `bool` | `False` | nic nie wskazuje archiwum (pierwsze uruchomienie): Maya prowadzi przez jego założenie |

### `CommitReport`

_@dataclass_

Wynik zapisu: co trafiło do archiwum, co skopiowano do przeglądu i błędy.

Błąd jednego pliku nie przerywa zapisu pozostałych.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `written` | `list[str]` | `field(default_factory=list)` | ścieżki względne zapisane w archiwum |
| `parked` | `list[Path]` | `field(default_factory=list)` | skopiowane do _wplyw/ (do przeglądu) |
| `errors` | `list[tuple[Path, str]]` | `field(default_factory=list)` | (plik, opis błędu) |

### `Maya`


Fasada nad archiwum, indeksem i modelem.

Każda część może być niedostępna: brak archiwum blokuje tylko zapis i przegląd, brak modelu tylko
odpowiedzi i rozmowę. Pytania działają z lokalnego indeksu także bez dysku.

#### `Maya.__init__(self, root: Path | None, con, llm: LLMClient | None, root_error: str | None=None)`

`root=None` oznacza archiwum niedostępne (powód w `root_error`).

#### `@classmethod Maya.open(cls, root: Path | None=None, db: Path | None=None, no_model: bool=False, threads: bool=False) -> 'Maya'`

Fabryka: wykrywa archiwum, otwiera indeks, tworzy klienta modelu. Nie rzuca, gdy archiwum
niedostępne (zapamiętuje powód). Po zmianie schematu indeksu przebudowuje go z kart.
`threads=True`: indeks dostępny z wątku roboczego (zob. `index.connect`), dla interfejsu pełnoekranowego.

#### `Maya.require_root(self) -> Path`

Korzeń archiwum albo `ArchiveUnavailable` z czytelnym powodem i podpowiedzią `/path`.

#### `Maya.use_archive(self, root: Path) -> int`

Przełącza Mayę na archiwum w `root` (`/path`) i przebudowuje indeks z jego kart; zwraca liczbę dokumentów.

Indeks jest lokalny i odtwarzalny z kart, więc przebudowa niczego w archiwum nie zmienia.

#### `Maya.status(self) -> Status`

Zbiera `Status`. Sprawdza model z limitem 3 s.

#### `Maya.model_up(self) -> bool`

Czy endpoint `/models` modelu odpowiada w ciągu 3 s.

#### `Maya.ask(self, question: str) -> tuple[list[index.Hit], str]`

Pytanie do archiwum (zob. `maya.ask.answer`).

#### `Maya.ask_full(self, question: str) -> Answer`

Pytanie do archiwum z pełną informacją, kto odpowiedział (zob. `maya.ask.answer_full`).

#### `Maya.ask_with_usage(self, question: str) -> tuple[list[index.Hit], str, ChatResult | None]`

Jak `ask`, ale z wynikiem modelu (tokeny); None, gdy model nie był wołany.

#### `Maya.plan(self, paths: list[Path] | None=None) -> tuple[list[Item], list[str]]`

Plan wgrania (tylko odczyt). `None` = to, co leży w `_wplyw/`.

#### `Maya.review_items(self) -> list[Item]`

Pliki z `_wplyw/`, które wymagają decyzji. Bez modelu: szybko i deterministycznie.

#### `Maya.manual(self, item: Item, typ: str, podtyp: str | None, name: str, data: str, note: str='', year: int | None=None) -> Item`

Plan dla ręcznie opisanego pliku (przegląd albo poprawka przed wgraniem; zob. `ingest.plan_manual`).

#### `Maya.commit(self, items: list[Item]) -> CommitReport`

Wykonuje plan: `nowy` -> zapis w archiwum, `do_przegladu` spoza archiwum -> kopia do
`_wplyw/`, duplikaty pomijane. Wołać dopiero po zgodzie użytkownika.

#### `Maya._record_okf(self, root: Path, items: list[Item], rep: 'CommitReport') -> None`

Po udanym zapisie odświeża `index.md` zmienionych katalogów i dopisuje `log.md` (OKF §8, §9).

Błąd tych plików pomocniczych nie cofa zapisu dokumentów: trafia do raportu jako uwaga.

#### `Maya.validate_okf(self) -> list[okf.Issue]`

Walidacja zgodności archiwum z OKF v0.2 (tylko odczyt).

#### `Maya.rebuild_index(self) -> index.RebuildReport`

Przebudowa indeksu z kart (wymaga archiwum).

### `Conversation`


Swobodna rozmowa z modelem (bez archiwum). Historia przycinana do ostatnich tur.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `MAX_MESSAGES` | `` | `16` | Ile ostatnich wiadomości (user+assistant) trafia do modelu (kontekst 4096 tokenów). |

#### `Conversation.__init__(self, llm: LLMClient)`

Pusta historia; system prompt z nazwą modelu.

#### `Conversation.send(self, text: str, on_text=None) -> ChatResult`

Wysyła wiadomość z historią (ostatnie MAX_MESSAGES). Przy błędzie lub Ctrl-C pytanie
jest wycofywane z historii.

#### `Conversation.reset(self) -> None`

Czyści historię rozmowy.

## Funkcje

### `match_existing(args: list[str], start: int=0) -> tuple[Path | None, int]`

Najdłuższa ścieżka (plik albo katalog) powstała ze sklejenia kolejnych argumentów od `start`.

Ścieżki ze spacjami wklejone bez cudzysłowów (np. `rachunek (2) (1).pdf` skopiowane z menedżera plików)
rozpadają się na kilka argumentów; sklejamy je spacjami i bierzemy najdłuższe istniejące dopasowanie.
Zwraca (ścieżka, indeks za ostatnim zużytym argumentem) albo (None, start).

### `normalize_path_input(text: str) -> str`

Wpis użytkownika w polu "wskaż plik" -> czysta ścieżka (bez rozwijania `~`).

Usuwa spacje z brzegów, wiodące `@`, otaczające cudzysłowy (tak przeciąga plik część terminali) i znaki
ucieczki przed spacją i nawiasem (`\ `, tak wkleja menedżer plików). Cała linia jest jedną ścieżką, więc
spacje i nawiasy w nazwie nie wymagają niczego.

### `file_refs(args: list[str]) -> list[str] | None`

Odwołania do plików wskazane przez `@`: `@plik.pdf`, `@"ścieżka ze spacjami.pdf"`, `@/a/b (1).pdf`.

Każdy argument zaczynający się od `@` otwiera nowe odwołanie, a kolejne argumenty bez `@` należą do niego
(spacje w nazwie pliku nie wymagają cudzysłowów). Zwraca teksty ścieżek bez `@`, albo None, gdy w ogóle nie
użyto `@` (wtedy obowiązuje dawny zapis zwykłych ścieżek).

### `resolve_file_ref(ref: str) -> tuple[Path | None, str]`

Odwołanie z `@` -> (istniejąca ścieżka, nadmiarowy tekst po niej).

Bierze najdłuższy istniejący początek odwołania; to, co zostało po ścieżce, zwraca jako drugi element.

### `resolve_targets(raw: list[str]) -> tuple[list[Path], list[str]]`

Argumenty od użytkownika -> wskazane ścieżki (pliki i foldery, jeszcze nierozwinięte) i problemy.

Pliki wskazuje się przez `@` (zob. `file_refs`); zwykłe ścieżki bez `@` też działają, a ich kolejne kawałki są
sklejane w ścieżki ze spacjami (zob. `match_existing`), więc cudzysłowy nie są wymagane. Brakujący plik i tekst
po ścieżce trafiają do problemów z nazwą. Powtórzenia są zwijane.

### `list_folder(folder: Path, limit: int=500) -> tuple[list[Path], bool]`

Wszystkie pliki w folderze (rekurencyjnie, bez ukrytych i dowiązań do katalogów) w porządku drzewa.

Najpierw pliki samego folderu, potem podfoldery, wszystko alfabetycznie.

Zatrzymuje się po `limit` plikach (ochrona przed ogromnym folderem, np. katalogiem domowym); drugi element
to informacja, że lista została ucięta.

### `expand_paths(raw: list[str]) -> tuple[list[Path], list[str]]`

Argumenty od użytkownika -> lista wszystkich plików (foldery rekurencyjnie, bez ukrytych) i problemy.

Wersja bez wyboru plików (całe foldery); interfejs używa `resolve_targets` i `list_folder` z listą wyboru.
