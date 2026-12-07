"""Okna dialogowe widoku pełnoekranowego (Textual): wybór pliku lub folderu, zaznaczanie plików z folderu, plan wgrania,
ręczny opis pliku z przeglądu.

Każde okno zwraca wynik przez `dismiss` (wzorzec Textual `push_screen(okno, callback)`) i niczego samo nie zapisuje:
zapis do archiwum robi aplikacja dopiero po "Zapisz" w oknie planu (zasada: zapis tylko po potwierdzeniu, z pokazaniem
dokładnie, co się stanie). Nazwy plików są wyświetlane dosłownie (`Text`), nie jako znaczniki.
"""

from datetime import date
from pathlib import Path

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, DirectoryTree, Input, Label, OptionList, Select, SelectionList, Static, Tree
from textual.widgets.option_list import Option

from maya.text import clean

# Skróty w oknie wyboru: (folder w katalogu domowym, napis na przycisku).
PLACES = (("Pobrane", "Pobrane"), ("Downloads", "Pobrane"), ("Dokumenty", "Dokumenty"), ("Documents", "Dokumenty"),
          ("Pulpit", "Pulpit"), ("Desktop", "Pulpit"))
# Wspólny wygląd okien: wyśrodkowana karta z zaokrągloną ramką w kolorze motywu, tytuł w ramce. Okno nie jest wyższe niż
# ekran: pasek `.actions` (podpowiedź lub błąd i przyciski) jest przypięty na dole, a treść (drzewo, lista, tabela, formularz)
# kurczy się i przewija, więc przyciski są widoczne w każdym rozmiarze terminala (M-117).
DIALOG_CSS = """
PickPathScreen, SelectFilesScreen, PlanScreen, ReviewScreen, ThemeScreen { align: center middle; background: $background 70%; }
.dialog { width: 90; max-width: 95%; height: auto; max-height: 100%; padding: 1 2; background: $surface;
          border: round $primary; border-title-color: $primary; border-title-style: bold; }
.dialog .hint { color: $text-muted; padding: 1 0 0 0; }
.dialog .places { height: auto; padding: 0 0 1 0; }
.dialog .places Button { min-width: 12; margin: 0 1 0 0; height: 3; border: round $primary 35%; background: $surface; }
.dialog .actions { dock: bottom; height: auto; }
.dialog .buttons { height: auto; align-horizontal: right; padding: 1 0 0 0; }
.dialog .buttons Button { margin: 0 0 0 2; }
.dialog DirectoryTree { height: 1fr; min-height: 3; background: $background; border: round $panel; }
.dialog SelectionList { height: auto; max-height: 100%; background: $background; border: round $panel; }
.dialog DataTable { height: auto; max-height: 100%; background: $background; }
PickPathScreen .dialog { height: 30; }  /* drzewo wypełnia resztę; w niższym terminalu okno się zmniejsza */
PlanScreen .dialog { width: 120; }
ReviewScreen .dialog { width: 100; }
ThemeScreen .dialog { width: 96; }
ThemeScreen .row { height: auto; max-height: 100%; }
ThemeScreen OptionList { width: 34; height: auto; max-height: 100%; border: none; background: $surface; }
ThemeScreen .preview { width: 1fr; height: auto; padding: 0 0 0 2; border-left: solid $primary 30%; }
ThemeScreen .sample-user { width: auto; height: auto; background: $panel; border: tall $panel; padding: 0 1; margin: 0 0 1 8;
                           border-title-align: right; border-title-color: $text-muted; }
ThemeScreen .sample-maya { width: auto; height: auto; border: round $primary 70%; padding: 0 1;
                           border-title-color: $primary; border-title-style: bold; }
ThemeScreen .sample-tiles { color: $primary; }
ReviewScreen .form { height: auto; max-height: 100%; }
ReviewScreen .preview { color: $text-muted; padding: 0 0 1 0; }
ReviewScreen Label { padding: 1 0 0 0; color: $foreground; text-style: bold; }
ReviewScreen .error { color: $error; padding: 1 0 0 0; }
"""


def compact_rows(items) -> list[tuple[str, str, str]]:
    """Wiersze planu do okna (plik, status, dokąd albo dlaczego): krótki status, żeby mieścił się folder docelowy."""
    rows = []
    for it in items:
        if it.status == "nowy":
            rows.append((it.src.name, "nowy", it.target_rel or ""))
        elif it.status == "duplikat":
            rows.append((it.src.name, "duplikat", it.reason))
        else:
            rows.append((it.src.name, "do przeglądu", it.reason))
    return rows


def start_folder(home: Path | None = None) -> Path:
    """Folder startowy okna wyboru: Pobrane (albo Downloads), w ostateczności katalog domowy."""
    home = home or Path.home()
    return next((home / name for name, _ in PLACES[:2] if (home / name).is_dir()), home)


class PathTree(DirectoryTree):
    """Drzewo katalogów bez plików i folderów ukrytych (z kropką)."""

    def filter_paths(self, paths):
        """Pomija ukryte."""
        return [p for p in paths if not p.name.startswith(".")]


class PickPathScreen(ModalScreen[Path | None]):
    """Wybór pliku (Enter albo klik na pliku) lub, gdy `folders`, także folderu (przycisk "Wybierz ten folder")."""

    BINDINGS = [Binding("escape", "cancel", "Anuluj")]  # Esc zamyka okno bez wyboru
    CSS = DIALOG_CSS  # wspólny wygląd okien

    def __init__(self, title: str, start: Path, folders: bool, home: Path | None = None) -> None:
        """`title`: nagłówek, `start`: folder na starcie, `folders`: czy można wybrać folder, `home`: katalog skrótów."""
        super().__init__()
        self.title_text, self.start, self.folders = title, start, folders  # nagłówek, start, czy folder dozwolony
        self.home = home or Path.home()  # katalog domowy (skróty Pobrane, Dokumenty, Pulpit)
        self.current = start  # folder, który wybierze przycisk "Wybierz ten folder"

    def compose(self) -> ComposeResult:
        """Skróty folderów, drzewo, podpowiedź i przyciski."""
        with Vertical(classes="dialog") as box:
            box.border_title = self.title_text
            with Horizontal(classes="places"):
                for name, label in PLACES:
                    if (self.home / name).is_dir():
                        yield Button(label, name=str(self.home / name))
                yield Button("Dom", name=str(self.home))
            yield PathTree(self.start)
            with Vertical(classes="actions"):
                hint = "Strzałki i Enter: rozwiń folder albo wybierz plik."
                yield Static(hint + (" Folder: zaznacz go i kliknij \"Wybierz ten folder\"." if self.folders else ""),
                             classes="hint")
                with Horizontal(classes="buttons"):
                    if self.folders:
                        yield Button("Wybierz ten folder", id="pick-folder", variant="primary")
                    yield Button("Anuluj", id="cancel")

    def on_mount(self) -> None:
        """Fokus na drzewie."""
        self.query_one(PathTree).focus()

    @on(Button.Pressed, ".places Button")
    def place(self, event: Button.Pressed) -> None:
        """Skrót: drzewo zaczyna się od wskazanego folderu."""
        event.stop()
        self.current = Path(event.button.name or str(self.home))
        self.query_one(PathTree).path = self.current

    @on(Tree.NodeHighlighted)
    def highlighted(self, event: Tree.NodeHighlighted) -> None:
        """Zapamiętuje folder pod kursorem (dla pliku: jego folder)."""
        path = getattr(event.node.data, "path", None)
        if path is not None:
            self.current = path if path.is_dir() else path.parent

    @on(DirectoryTree.FileSelected)
    def file_selected(self, event: DirectoryTree.FileSelected) -> None:
        """Wybrany plik zamyka okno z wynikiem."""
        event.stop()
        self.dismiss(event.path)

    @on(Button.Pressed, "#pick-folder")
    def pick_folder(self, event: Button.Pressed) -> None:
        """Zwraca folder pod kursorem."""
        event.stop()
        self.dismiss(self.current)

    @on(Button.Pressed, "#cancel")
    def cancel_button(self, event: Button.Pressed) -> None:
        """Anuluj (przycisk)."""
        event.stop()
        self.dismiss(None)

    def action_cancel(self) -> None:
        """Anuluj (Esc)."""
        self.dismiss(None)


class SelectFilesScreen(ModalScreen[list[Path] | None]):
    """Pliki z folderu z polami wyboru (Spacja przełącza); zwraca zaznaczone albo None (anulowano)."""

    BINDINGS = [Binding("escape", "cancel", "Anuluj")]  # Esc zamyka okno bez wyboru
    CSS = DIALOG_CSS  # wspólny wygląd okien

    def __init__(self, title: str, items: list[tuple[str, Path, bool]], note: str = "") -> None:
        """`items`: (opis, plik, zaznaczony na starcie); `note`: uwaga pod listą (np. pominięte formaty)."""
        super().__init__()
        self.title_text, self.items, self.note = title, items, note  # nagłówek, pozycje, uwaga

    def compose(self) -> ComposeResult:
        """Lista z polami wyboru, uwaga i przyciski."""
        with Vertical(classes="dialog") as box:
            box.border_title = self.title_text
            yield SelectionList[Path](*((Text(clean(label)), path, on) for label, path, on in self.items))
            with Vertical(classes="actions"):
                yield Static("Spacja: zaznacz lub odznacz. Analizowane i wgrywane są tylko zaznaczone." +
                             (f" {self.note}" if self.note else ""), classes="hint")
                with Horizontal(classes="buttons"):
                    yield Button("Dalej", id="next", variant="primary")
                    yield Button("Anuluj", id="cancel")

    def on_mount(self) -> None:
        """Fokus na liście."""
        self.query_one(SelectionList).focus()

    @on(Button.Pressed, "#next")
    def next_step(self, event: Button.Pressed) -> None:
        """Zwraca zaznaczone pliki."""
        event.stop()
        self.dismiss(list(self.query_one(SelectionList).selected))

    @on(Button.Pressed, "#cancel")
    def cancel_button(self, event: Button.Pressed) -> None:
        """Anuluj (przycisk)."""
        event.stop()
        self.dismiss(None)

    def action_cancel(self) -> None:
        """Anuluj (Esc)."""
        self.dismiss(None)


class PlanScreen(ModalScreen[bool]):
    """Plan wgrania przed zapisem: tabela (plik, status, co się stanie) i "Zapisz" albo "Anuluj". Nic nie zapisuje samo."""

    BINDINGS = [Binding("escape", "cancel", "Anuluj")]  # Esc = Anuluj (nic nie zostaje zapisane)
    CSS = DIALOG_CSS  # wspólny wygląd okien

    def __init__(self, rows: list[tuple[str, str, str]], new: int, parked: int) -> None:
        """`rows`: wiersze planu, `new`: ile trafi do archiwum, `parked`: ile spoza archiwum trafi do przeglądu."""
        super().__init__()
        self.rows, self.new, self.parked = rows, new, parked  # wiersze, liczby do przycisku

    def compose(self) -> ComposeResult:
        """Tabela planu, podsumowanie i przyciski."""
        with Vertical(classes="dialog") as box:
            box.border_title = "Plan wgrania (nic nie zostało jeszcze zmienione)"
            yield DataTable(zebra_stripes=True, cursor_type="row")
            parts = [f"{self.new} do archiwum"] + ([f"{self.parked} do przeglądu"] if self.parked else [])
            with Vertical(classes="actions"):
                yield Static("Po zapisie: " + ", ".join(parts) + ". Oryginały spoza archiwum zostają na miejscu (kopia).",
                             classes="hint")
                with Horizontal(classes="buttons"):
                    yield Button(f"Zapisz ({', '.join(parts)})", id="save", variant="primary",
                                 disabled=not (self.new or self.parked))
                    yield Button("Anuluj", id="cancel")

    def on_mount(self) -> None:
        """Wypełnia tabelę (tekst dosłownie) i ustawia fokus na "Zapisz"."""
        table = self.query_one(DataTable)
        table.add_columns("plik", "status", "dokąd trafi albo dlaczego nie")
        colors = {"nowy": "green", "duplikat": "dim", "do przeglądu": "yellow"}  # kolor statusu
        for name, status, where in self.rows:
            table.add_row(Text(clean(name)), Text(status, style=colors.get(status, "")), Text(clean(where)))
        self.query_one("#save", Button).focus()

    @on(Button.Pressed, "#save")
    def save(self, event: Button.Pressed) -> None:
        """Zgoda na zapis."""
        event.stop()
        self.dismiss(True)

    @on(Button.Pressed, "#cancel")
    def cancel_button(self, event: Button.Pressed) -> None:
        """Anuluj (przycisk)."""
        event.stop()
        self.dismiss(False)

    def action_cancel(self) -> None:
        """Anuluj (Esc)."""
        self.dismiss(False)


class ReviewScreen(ModalScreen[dict | None]):
    """Ręczny opis pliku z przeglądu: podgląd, typ (start na podpowiedzi Mayi), podtyp, kontrahent, data, opis (gdy plik nie
    ma tekstu). Zwraca słownik z polami albo None ("Zostaw na później", Esc). Niczego nie zapisuje: zapis idzie przez plan
    i "Zapisz", jak przy wgrywaniu. Błędy (brak typu, zła data, kontrahent = właściciel) pokazuje w oknie, bez zamykania."""

    BINDINGS = [Binding("escape", "cancel", "Zostaw na później")]  # Esc = plik zostaje w przeglądzie
    CSS = DIALOG_CSS  # wspólny wygląd okien

    def __init__(self, name: str, reason: str, preview: str, types: list[tuple[str, str]],
                 subtypes: dict[str, tuple[str, ...]], guess: str | None, party: str, day: str, needs_note: bool,
                 is_me=lambda name: False, subtype: str | None = None, year: int | None = None,
                 title: str = "Przegląd", cancel: str = "Zostaw na później") -> None:
        """`types`: (etykieta, nazwa w interfejsie); `subtypes`: podtypy typów, które je mają; `guess`: podpowiedź typu;
        `party`, `day`: podpowiedzi kontrahenta i daty z treści; `needs_note`: plik bez tekstu (opis pomaga w szukaniu);
        `is_me`: czy nazwa to właściciel archiwum (profil `/me`); `subtype`, `year`: podpowiedź podtypu i roku podatkowego;
        `title`: nagłówek okna ("Przegląd" albo "Popraw przed wgraniem"); `cancel`: napis przycisku rezygnacji;
        `reason`: zdanie nad podglądem (wyświetlane tak, jak podane)."""
        super().__init__()
        self.subtype, self.year, self.title_text = subtype, year, title  # podpowiedzi podtypu i roku, nagłówek okna
        self.cancel_label = cancel  # napis przycisku rezygnacji
        self.file_name, self.reason, self.preview = name, reason, preview  # plik, powód przeglądu, podgląd treści
        self.types, self.subtypes, self.guess = types, subtypes, guess  # lista typów, podtypy, podpowiedź typu
        self.party, self.day, self.needs_note, self.is_me = party, day, needs_note, is_me  # podpowiedzi i sprawdzenie

    def compose(self) -> ComposeResult:
        """Podgląd i formularz w przewijanym polu, komunikat błędu i przyciski."""
        with Vertical(classes="dialog") as box:
            box.border_title = f"{self.title_text}: {clean(self.file_name)}"
            with VerticalScroll(classes="form"):
                yield Static(Text(clean(self.reason)), classes="hint")
                yield Static(Text(clean(self.preview)) if self.preview else
                             Text("Brak podglądu tekstu: otwórz plik i wpisz dane ręcznie."), classes="preview")
                yield Label("Typ dokumentu")
                start = {"value": self.guess} if self.guess else {}  # kursor na podpowiedzi Mayi (bez niej: pusty wybór)
                yield Select([(label, key) for key, label in self.types], prompt="wybierz typ", id="typ", **start)
                yield Label("Podtyp", id="subtype-label")
                yield Select([], prompt="wybierz podtyp", id="podtyp")
                yield Label("Kontrahent (druga strona dokumentu, nie Ty)")
                yield Input(value=self.party, id="party")
                yield Label("Data dokumentu (RRRR-MM-DD)")
                yield Input(value=self.day, placeholder="2026-03-12", id="day")
                yield Label("Rok podatkowy (folder PIT-u; pusty = rok z daty)", id="year-label")
                yield Input(value=str(self.year or ""), placeholder="2025", id="year")
                if self.needs_note:
                    yield Label("Krótki opis (ułatwia wyszukiwanie)")
                    yield Input(id="note")
            with Vertical(classes="actions"):
                yield Static("", classes="error", id="error")
                with Horizontal(classes="buttons"):
                    yield Button("Dalej: pokaż plan", id="next", variant="primary")
                    yield Button(self.cancel_label, id="cancel")

    def on_mount(self) -> None:
        """Podtypy dla podpowiedzianego typu i fokus na wyborze typu."""
        self._show_subtypes(self.guess)
        self.query_one("#typ", Select).focus()

    def _show_subtypes(self, typ) -> None:
        """Lista podtypów wybranego typu; typ bez podtypów chowa to pole."""
        options = self.subtypes.get(typ, ()) if isinstance(typ, str) else ()
        sub = self.query_one("#podtyp", Select)
        sub.set_options([(o, o) for o in options])
        if self.subtype in options:
            sub.value = self.subtype
        sub.display = self.query_one("#subtype-label").display = bool(options)
        self.query_one("#year").display = self.query_one("#year-label").display = typ == "pit"

    @on(Select.Changed, "#typ")
    def typ_changed(self, event: Select.Changed) -> None:
        """Zmiana typu odświeża podtypy."""
        self._show_subtypes(event.value)

    def values(self) -> dict | str:
        """Pola formularza albo opis błędu (tekst), gdy czegoś brakuje lub jest niepoprawne."""
        typ = self.query_one("#typ", Select).value
        if not isinstance(typ, str):
            return "Wybierz typ dokumentu."
        podtyp = None
        if self.subtypes.get(typ):
            podtyp = self.query_one("#podtyp", Select).value
            if not isinstance(podtyp, str):
                return "Wybierz podtyp."
        party = self.query_one("#party", Input).value.strip()
        if not party:
            return "Wpisz kontrahenta (drugą stronę dokumentu)."
        if self.is_me(party):
            return f"„{party}” to Ty (/me). Kontrahent to druga strona dokumentu, np. zamawiający przy Twoim rachunku."
        try:
            day = date.fromisoformat(self.query_one("#day", Input).value.strip()).isoformat()
        except ValueError:
            return "Data musi mieć postać RRRR-MM-DD (np. 2026-03-12)."
        note = self.query_one("#note", Input).value.strip() if self.needs_note else ""
        year = None
        raw_year = self.query_one("#year", Input).value.strip() if typ == "pit" else ""
        if raw_year:
            if not (raw_year.isdigit() and 1990 <= int(raw_year) <= 2100):
                return "Rok podatkowy to cztery cyfry, np. 2025 (albo zostaw puste)."
            year = int(raw_year)
        return {"typ": typ, "podtyp": podtyp, "name": party, "data": day, "note": note, "year": year}

    @on(Button.Pressed, "#next")
    def next_step(self, event: Button.Pressed) -> None:
        """Zwraca pola albo pokazuje błąd w oknie (okno zostaje otwarte)."""
        event.stop()
        got = self.values()
        if isinstance(got, str):
            self.query_one("#error", Static).update(Text(got))
            return
        self.dismiss(got)

    @on(Button.Pressed, "#cancel")
    def cancel_button(self, event: Button.Pressed) -> None:
        """Zostaw na później (przycisk)."""
        event.stop()
        self.dismiss(None)

    def action_cancel(self) -> None:
        """Zostaw na później (Esc)."""
        self.dismiss(None)


class ThemeScreen(ModalScreen[str | None]):
    """Wybór motywu z podglądem na żywo (D-54): strzałki od razu przełączają kolory całej Mayi (`preview`), obok przykładowa
    rozmowa; Enter zostawia wybrany motyw (zwraca jego nazwę), Esc zwraca None (aplikacja przywraca poprzedni)."""

    BINDINGS = [Binding("escape", "cancel", "Wróć do poprzedniego")]  # Esc = bez zmiany motywu
    CSS = DIALOG_CSS  # wspólny wygląd okien

    def __init__(self, themes: list[tuple[str, str, str]], current: str, preview=lambda name: None) -> None:
        """`themes`: (nazwa motywu, nazwa po polsku, kolor akcentu); `current`: motyw na starcie; `preview`: przełącza motyw
        aplikacji (wołane przy każdej zmianie podświetlenia)."""
        super().__init__()
        self.themes, self.current, self.preview = themes, current, preview  # lista, start, podgląd na żywo

    def compose(self) -> ComposeResult:
        """Lista motywów z próbką koloru i przykładowa rozmowa obok."""
        with Vertical(classes="dialog") as box:
            box.border_title = "Motyw kolorów"
            with Horizontal(classes="row"):
                yield OptionList(*(Option(Text.assemble(("■■ ", color), (label, "")), id=name)
                                   for name, label, color in self.themes))
                with Vertical(classes="preview"):
                    user = Static(Text("Czy polisa na auto jest ważna?"), classes="sample-user")
                    user.border_title = "Ty"
                    yield user
                    maya = Static(Text.assemble(("Tak, do 31 stycznia 2027 r.\n", ""), ("⎿ ", "dim"),
                                                ("05_Ubezpieczenia/auto/polisa.pdf", "underline")), classes="sample-maya")
                    maya.border_title = "◆ Maya"
                    yield maya
                    yield Static(Text.assemble(("◆ ", "bold"), ("◇ ◇ ◇", "dim"), ("  Szukam w archiwum… 1,2 s", "dim italic")),
                                 classes="sample-tiles")
            with Vertical(classes="actions"):
                yield Static("↑↓ podgląd na żywo · Enter wybierz · Esc wróć do poprzedniego", classes="hint")

    def on_mount(self) -> None:
        """Kursor na obecnym motywie i fokus na liście."""
        names = [name for name, _, _ in self.themes]
        menu = self.query_one(OptionList)
        menu.highlighted = names.index(self.current) if self.current in names else 0
        menu.focus()

    @on(OptionList.OptionHighlighted)
    def highlighted(self, event: OptionList.OptionHighlighted) -> None:
        """Podświetlony motyw od razu staje się motywem aplikacji (podgląd)."""
        self.preview(event.option.id)

    @on(OptionList.OptionSelected)
    def selected(self, event: OptionList.OptionSelected) -> None:
        """Enter albo klik: wybór motywu."""
        self.dismiss(event.option.id)

    def action_cancel(self) -> None:
        """Esc: bez zmiany (aplikacja przywraca motyw sprzed otwarcia okna)."""
        self.dismiss(None)
