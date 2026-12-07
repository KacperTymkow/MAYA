<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.tui_screens`

Plik: [`maya/tui_screens.py`](../../maya/tui_screens.py)

Okna dialogowe widoku pełnoekranowego (Textual): wybór pliku lub folderu, zaznaczanie plików z folderu, plan wgrania,
ręczny opis pliku z przeglądu.

Każde okno zwraca wynik przez `dismiss` (wzorzec Textual `push_screen(okno, callback)`) i niczego samo nie zapisuje:
zapis do archiwum robi aplikacja dopiero po "Zapisz" w oknie planu (zasada: zapis tylko po potwierdzeniu, z pokazaniem
dokładnie, co się stanie). Nazwy plików są wyświetlane dosłownie (`Text`), nie jako znaczniki.

**Importuje:** [`maya.text`](maya.text.md)  
**Używany przez:** [`maya.tui`](maya.tui.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `PLACES` | `(("Pobrane", "Pobrane"), ("Downloads", "Pobrane"), ("Dokumenty", "Dokumenty"), ("Documents", "Dokumenty"), ("…` | Skróty w oknie wyboru: (folder w katalogu domowym, napis na przycisku). |
| `DIALOG_CSS` | `""" PickPathScreen, SelectFilesScreen, PlanScreen, ReviewScreen, ThemeScreen { align: center middle; backgrou…` | Wspólny wygląd okien: wyśrodkowana karta z zaokrągloną ramką w kolorze motywu, tytuł w ramce. Okno nie jest wyższe niż ekran: pasek `.actions` (podpowiedź lub błąd i przyciski) jest przypięty na dole, a treść (drzewo, lista, tabela, formularz) kurczy się i przewija, więc przyciski są widoczne w każdym rozmiarze terminala (M-117). |

## Klasy

### `PathTree(DirectoryTree)`


Drzewo katalogów bez plików i folderów ukrytych (z kropką).

#### `PathTree.filter_paths(self, paths)`

Pomija ukryte.

### `PickPathScreen(ModalScreen[Path | None])`


Wybór pliku (Enter albo klik na pliku) lub, gdy `folders`, także folderu (przycisk "Wybierz ten folder").

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `BINDINGS` | `` | `[Binding("escape", "cancel", "Anuluj")]` | Esc zamyka okno bez wyboru |
| `CSS` | `` | `DIALOG_CSS` | wspólny wygląd okien |

#### `PickPathScreen.__init__(self, title: str, start: Path, folders: bool, home: Path | None=None) -> None`

`title`: nagłówek, `start`: folder na starcie, `folders`: czy można wybrać folder, `home`: katalog skrótów.

#### `PickPathScreen.compose(self) -> ComposeResult`

Skróty folderów, drzewo, podpowiedź i przyciski.

#### `PickPathScreen.on_mount(self) -> None`

Fokus na drzewie.

#### `@on(Button.Pressed, '.places Button') PickPathScreen.place(self, event: Button.Pressed) -> None`

Skrót: drzewo zaczyna się od wskazanego folderu.

#### `@on(Tree.NodeHighlighted) PickPathScreen.highlighted(self, event: Tree.NodeHighlighted) -> None`

Zapamiętuje folder pod kursorem (dla pliku: jego folder).

#### `@on(DirectoryTree.FileSelected) PickPathScreen.file_selected(self, event: DirectoryTree.FileSelected) -> None`

Wybrany plik zamyka okno z wynikiem.

#### `@on(Button.Pressed, '#pick-folder') PickPathScreen.pick_folder(self, event: Button.Pressed) -> None`

Zwraca folder pod kursorem.

#### `@on(Button.Pressed, '#cancel') PickPathScreen.cancel_button(self, event: Button.Pressed) -> None`

Anuluj (przycisk).

#### `PickPathScreen.action_cancel(self) -> None`

Anuluj (Esc).

### `SelectFilesScreen(ModalScreen[list[Path] | None])`


Pliki z folderu z polami wyboru (Spacja przełącza); zwraca zaznaczone albo None (anulowano).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `BINDINGS` | `` | `[Binding("escape", "cancel", "Anuluj")]` | Esc zamyka okno bez wyboru |
| `CSS` | `` | `DIALOG_CSS` | wspólny wygląd okien |

#### `SelectFilesScreen.__init__(self, title: str, items: list[tuple[str, Path, bool]], note: str='') -> None`

`items`: (opis, plik, zaznaczony na starcie); `note`: uwaga pod listą (np. pominięte formaty).

#### `SelectFilesScreen.compose(self) -> ComposeResult`

Lista z polami wyboru, uwaga i przyciski.

#### `SelectFilesScreen.on_mount(self) -> None`

Fokus na liście.

#### `@on(Button.Pressed, '#next') SelectFilesScreen.next_step(self, event: Button.Pressed) -> None`

Zwraca zaznaczone pliki.

#### `@on(Button.Pressed, '#cancel') SelectFilesScreen.cancel_button(self, event: Button.Pressed) -> None`

Anuluj (przycisk).

#### `SelectFilesScreen.action_cancel(self) -> None`

Anuluj (Esc).

### `PlanScreen(ModalScreen[bool])`


Plan wgrania przed zapisem: tabela (plik, status, co się stanie) i "Zapisz" albo "Anuluj". Nic nie zapisuje samo.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `BINDINGS` | `` | `[Binding("escape", "cancel", "Anuluj")]` | Esc = Anuluj (nic nie zostaje zapisane) |
| `CSS` | `` | `DIALOG_CSS` | wspólny wygląd okien |

#### `PlanScreen.__init__(self, rows: list[tuple[str, str, str]], new: int, parked: int) -> None`

`rows`: wiersze planu, `new`: ile trafi do archiwum, `parked`: ile spoza archiwum trafi do przeglądu.

#### `PlanScreen.compose(self) -> ComposeResult`

Tabela planu, podsumowanie i przyciski.

#### `PlanScreen.on_mount(self) -> None`

Wypełnia tabelę (tekst dosłownie) i ustawia fokus na "Zapisz".

#### `@on(Button.Pressed, '#save') PlanScreen.save(self, event: Button.Pressed) -> None`

Zgoda na zapis.

#### `@on(Button.Pressed, '#cancel') PlanScreen.cancel_button(self, event: Button.Pressed) -> None`

Anuluj (przycisk).

#### `PlanScreen.action_cancel(self) -> None`

Anuluj (Esc).

### `ReviewScreen(ModalScreen[dict | None])`


Ręczny opis pliku z przeglądu: podgląd, typ (start na podpowiedzi Mayi), podtyp, kontrahent, data, opis (gdy plik nie
ma tekstu). Zwraca słownik z polami albo None ("Zostaw na później", Esc). Niczego nie zapisuje: zapis idzie przez plan
i "Zapisz", jak przy wgrywaniu. Błędy (brak typu, zła data, kontrahent = właściciel) pokazuje w oknie, bez zamykania.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `BINDINGS` | `` | `[Binding("escape", "cancel", "Zostaw na później")]` | Esc = plik zostaje w przeglądzie |
| `CSS` | `` | `DIALOG_CSS` | wspólny wygląd okien |

#### `ReviewScreen.__init__(self, name: str, reason: str, preview: str, types: list[tuple[str, str]], subtypes: dict[str, tuple[str, ...]], guess: str | None, party: str, day: str, needs_note: bool, is_me=lambda name: False, subtype: str | None=None, year: int | None=None, title: str='Przegląd', cancel: str='Zostaw na później') -> None`

`types`: (etykieta, nazwa w interfejsie); `subtypes`: podtypy typów, które je mają; `guess`: podpowiedź typu;
`party`, `day`: podpowiedzi kontrahenta i daty z treści; `needs_note`: plik bez tekstu (opis pomaga w szukaniu);
`is_me`: czy nazwa to właściciel archiwum (profil `/me`); `subtype`, `year`: podpowiedź podtypu i roku podatkowego;
`title`: nagłówek okna ("Przegląd" albo "Popraw przed wgraniem"); `cancel`: napis przycisku rezygnacji;
`reason`: zdanie nad podglądem (wyświetlane tak, jak podane).

#### `ReviewScreen.compose(self) -> ComposeResult`

Podgląd i formularz w przewijanym polu, komunikat błędu i przyciski.

#### `ReviewScreen.on_mount(self) -> None`

Podtypy dla podpowiedzianego typu i fokus na wyborze typu.

#### `ReviewScreen._show_subtypes(self, typ) -> None`

Lista podtypów wybranego typu; typ bez podtypów chowa to pole.

#### `@on(Select.Changed, '#typ') ReviewScreen.typ_changed(self, event: Select.Changed) -> None`

Zmiana typu odświeża podtypy.

#### `ReviewScreen.values(self) -> dict | str`

Pola formularza albo opis błędu (tekst), gdy czegoś brakuje lub jest niepoprawne.

#### `@on(Button.Pressed, '#next') ReviewScreen.next_step(self, event: Button.Pressed) -> None`

Zwraca pola albo pokazuje błąd w oknie (okno zostaje otwarte).

#### `@on(Button.Pressed, '#cancel') ReviewScreen.cancel_button(self, event: Button.Pressed) -> None`

Zostaw na później (przycisk).

#### `ReviewScreen.action_cancel(self) -> None`

Zostaw na później (Esc).

### `ThemeScreen(ModalScreen[str | None])`


Wybór motywu z podglądem na żywo (D-54): strzałki od razu przełączają kolory całej Mayi (`preview`), obok przykładowa
rozmowa; Enter zostawia wybrany motyw (zwraca jego nazwę), Esc zwraca None (aplikacja przywraca poprzedni).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `BINDINGS` | `` | `[Binding("escape", "cancel", "Wróć do poprzedniego")]` | Esc = bez zmiany motywu |
| `CSS` | `` | `DIALOG_CSS` | wspólny wygląd okien |

#### `ThemeScreen.__init__(self, themes: list[tuple[str, str, str]], current: str, preview=lambda name: None) -> None`

`themes`: (nazwa motywu, nazwa po polsku, kolor akcentu); `current`: motyw na starcie; `preview`: przełącza motyw
aplikacji (wołane przy każdej zmianie podświetlenia).

#### `ThemeScreen.compose(self) -> ComposeResult`

Lista motywów z próbką koloru i przykładowa rozmowa obok.

#### `ThemeScreen.on_mount(self) -> None`

Kursor na obecnym motywie i fokus na liście.

#### `@on(OptionList.OptionHighlighted) ThemeScreen.highlighted(self, event: OptionList.OptionHighlighted) -> None`

Podświetlony motyw od razu staje się motywem aplikacji (podgląd).

#### `@on(OptionList.OptionSelected) ThemeScreen.selected(self, event: OptionList.OptionSelected) -> None`

Enter albo klik: wybór motywu.

#### `ThemeScreen.action_cancel(self) -> None`

Esc: bez zmiany (aplikacja przywraca motyw sprzed otwarcia okna).

## Funkcje

### `compact_rows(items) -> list[tuple[str, str, str]]`

Wiersze planu do okna (plik, status, dokąd albo dlaczego): krótki status, żeby mieścił się folder docelowy.

### `start_folder(home: Path | None=None) -> Path`

Folder startowy okna wyboru: Pobrane (albo Downloads), w ostateczności katalog domowy.
