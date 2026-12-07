"""Interfejs Mayi: pełny ekran w terminalu (TUI, Textual). Czat z zaokrąglonymi dymkami, komendy po `/`, pliki po `@`,
wgrywanie z oknem wyboru i planem, przegląd niepewnych plików, profil `/me`, diagnoza pliku, tryb rozmowy z odpowiedzią
pisaną na żywo, motywy kolorów, paleta komend, klikalne źródła.

Uruchamianie: `maya` (D-52; klasyczny widok usunięty). Interfejs stoi nad warstwą usług (`maya.service.Maya`).
Długie operacje (pytanie, plan, zapis, diagnoza) idą w wątku roboczym, a pole pytania jest wtedy zablokowane, więc
indeks otwarty z `threads=True` używa naraz jeden wątek. Zapis do archiwum tylko po "Zapisz" w oknie planu.
Tekst z dokumentów i nazwy plików są wyświetlane dosłownie (`Text`, po `clean()`), nigdy jako znaczniki.
Podpowiedzi `/` i `@`: `maya.tui_suggest`; okna dialogowe: `maya.tui_screens`.
"""

import math
import os
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from rich.console import Group
from rich.table import Table
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Center, Grid, Horizontal, Vertical, VerticalScroll
from textual.theme import Theme
from textual.widgets import Button, Footer, Input, OptionList, Static
from textual.widgets.option_list import Option

from maya.archive import from_relative
from maya.ask import Answer
from maya.classify import review_guess
from maya.extract import SUPPORTED
from maya.fields import find_counterparty, find_document_date, find_tax_year
from maya.ingest import INBOX, Item
from maya.profile import load_profile, same_name, save_profile
from maya.routing import DOCTYPES, ROUTABLE, SUBTYPES
from maya.service import Conversation, Maya, Status, list_folder
from maya.text import clean
from maya.tui_screens import (PickPathScreen, PlanScreen, ReviewScreen, SelectFilesScreen, ThemeScreen, compact_rows,
                              start_folder)
from maya.tui_suggest import COMMANDS, Command, Suggestion, parse_ref, split_command, suggest
from maya.validity import validity_note

DIAMOND = "◆"  # Znak Mayi (logo A): podpis jej wypowiedzi i górny pasek.
# Logo Mayi (logo B: cztery zaokrąglone romby w romb) rysowane półblokami ▀▄: komórka terminala to dwa kwadratowe piksele,
# więc kształt i gradient są takie jak w SVG na stronie (web/favicon.svg). Wymiary w jednostkach SVG (pole 64 x 64).
LOGO_PX = 26  # szerokość logo w komórkach i w pikselach (wysokość: ok. 10 linii)
LOGO_TILE, LOGO_GAP, LOGO_RADIUS = 16.5, 2.5, 3.0  # bok kafelka, przerwa między kafelkami, promień zaokrąglenia
LOGO_FROM, LOGO_TO = (180, 237, 203), (31, 107, 82)  # gradient marki: jasna mięta -> zieleń archiwum (#B4EDCB -> #1F6B52)
# Wspólna baza motywów Mayi (D-49): grafit, neutralny, bez zabarwienia; zmienia się tylko kolor akcentu.
BASE = {"foreground": "#E6E6E9", "background": "#111214", "surface": "#1A1B1F", "panel": "#24262B",
        "success": "#4ADE80", "warning": "#FBBF24", "error": "#F87171", "dark": True}
# Motywy Mayi (kolejność Ctrl+T): nazwa motywu -> (akcent, drugi kolor, nazwa po polsku w powiadomieniu).
MAYA_THEMES = {
    "maya": ("#A6E8C2", "#4CC79A", "zieleń Mayi"),
    "maya-ocean": ("#5CC8EC", "#2FA3D6", "lazurowy ocean"),
    "maya-fiolet": ("#B79CF7", "#8E6CF0", "fiołkowy fiolet"),
    "maya-piach": ("#E3C78A", "#C9A15A", "pustynny piach"),
    "maya-roza": ("#F0485A", "#F58A95", "kwitnąca róża"),
}


def maya_theme(name: str) -> Theme:
    """Motyw Mayi: grafitowa baza (`BASE`) i akcent z `MAYA_THEMES` (ramki, romb, podpowiedzi, zaznaczenie)."""
    primary, secondary, _ = MAYA_THEMES[name]
    return Theme(name=name, primary=primary, secondary=secondary, accent=secondary, **BASE,
                 variables={"footer-key-foreground": primary, "input-selection-background": f"{primary} 35%"})


THEMES = tuple(MAYA_THEMES)  # Kolejność Ctrl+T: tylko motywy Mayi (wbudowane motywy Textual są w palecie, Ctrl+P).
SUGGESTIONS = (  # Przykładowe pytania na ekranie powitalnym (klik = zadaj).
    "Kiedy kończy się moja umowa na telefon?",
    "Czy polisa na auto jest jeszcze ważna?",
    "Czy lodówka ma jeszcze gwarancję?",
    "Pokaż rachunki, które wystawiłem w 2025",
)
STAGES = ((0.0, "Szukam w archiwum"), (1.5, "Czytam dokumenty"), (4.0, "Pytam model"))  # Etapy pytania od sekundy.
PLAN_STAGES = ((0.0, "Czytam pliki"), (2.0, "Rozpoznaję typy"), (6.0, "Pytam model o niepewne"))  # Etapy planu wgrania.
CHECK_STAGES = ((0.0, "Czytam plik"), (1.0, "Sprawdzam reguły"), (2.0, "Pytam model"))  # Etapy diagnozy pliku.
CHAT_STAGES = ((0.0, "Model myśli"),)  # Etap w trybie rozmowy, do pierwszego słowa odpowiedzi.
TYPE_LABELS = DOCTYPES.ui_names()  # Czytelne nazwy typów dokumentów (pole `nazwa_ui` w mapie typów).
REVIEW_BUTTONS = 12  # Ile plików z przeglądu jest na liście do kliknięcia w rozmowie (reszta: /review @plik).
BUTTON_LIMIT = 2  # Do tylu akcji pod wypowiedzią: przyciski obok siebie; więcej: lista do kliknięcia (nic nie ucieka w prawo).
OKF_ROWS = 40  # Ile uwag walidatora OKF pokazujemy w rozmowie (pełna lista: python -m maya.okf check).
PLACEHOLDER = "Zapytaj o dokument albo wpisz /"  # Podpowiedź w polu w trybie pytań (jak na stronie).
CHAT_PLACEHOLDER = "Rozmowa z modelem (nie widzi archiwum)… /mode wraca do pytań"  # Podpowiedź w trybie rozmowy.
QUIET_COMMANDS = ("/theme", "/clear", "/exit")  # Komendy-akcje bez śladu w rozmowie (wystarczy efekt albo powiadomienie).
NARROW = 90  # Poniżej tylu kolumn opis komendy jest pod listą, a nie obok niej.
MENU_HINT = "↑↓ select · Enter run · Tab insert into the field (to add an argument) · Esc close"  # Stopka panelu komend.
LIST_LIMIT = 500  # Najwięcej plików z jednego folderu na liście wyboru (jak w klasycznym widoku).
SEARCH_TILES = 4  # Kafelki animacji "szukam" (◆ ◇ ◇ ◇): światło wędruje po nich, jak po dokumentach w stosie.


def open_file(path: Path) -> None:
    """Otwiera plik w domyślnym programie systemu (Linux: xdg-open, macOS: open, Windows: startfile); bez powłoki."""
    if sys.platform.startswith("win"):
        os.startfile(path)  # noqa: S606 (tylko ścieżka z archiwum, bez powłoki)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def too_wide(content, width: int) -> bool:
    """Czy treść dymka nie zmieści się w jednej linii szerokości `width` (wtedy dymek ma stałą szerokość i tekst się
    zawija); tabele i grupy Rich zawsze dostają stałą szerokość, bo dopasowanie do treści by je zwinęło."""
    if not isinstance(content, Text):
        return True
    return max((Text(line).cell_len for line in content.plain.split("\n")), default=0) > width


def seconds(value: float) -> str:
    """Czas po polsku z jedną cyfrą po przecinku: `3,4 s`."""
    return f"{value:.1f} s".replace(".", ",")


def stage(elapsed: float, stages=STAGES) -> str:
    """Nazwa etapu dla upływającego czasu (np. od "Szukam w archiwum" do "Pytam model")."""
    return [name for start, name in stages if elapsed >= start][-1]


def logo_pixels(px: int = LOGO_PX) -> list[list[float | None]]:
    """Piksele logo B: dla każdego piksela położenie w gradiencie (0..1) albo None (tło); bez pustych wierszy, parzysta
    liczba wierszy (dwa piksele na linię). Piksel należy do logo, gdy po obrocie o -45° leży w zaokrąglonym kafelku."""
    lo, hi = 32 - LOGO_TILE - LOGO_GAP / 2, 32 + LOGO_GAP / 2  # początki kafelków w obróconym układzie
    tiles = [(x, y) for y in (lo, hi) for x in (lo, hi)]
    rows = []
    for j in range(px):
        row: list[float | None] = []
        for i in range(px):
            x, y = (i + .5) / px * 64 - 32, (j + .5) / px * 64 - 32
            u, v = 32 + (x + y) / math.sqrt(2), 32 + (y - x) / math.sqrt(2)
            hit = False
            for tx, ty in tiles:
                if tx <= u <= tx + LOGO_TILE and ty <= v <= ty + LOGO_TILE:
                    cx = min(max(u, tx + LOGO_RADIUS), tx + LOGO_TILE - LOGO_RADIUS)
                    cy = min(max(v, ty + LOGO_RADIUS), ty + LOGO_TILE - LOGO_RADIUS)
                    hit = hit or math.hypot(u - cx, v - cy) <= LOGO_RADIUS
            row.append(min(max((u + v - 20) / 88, 0.0), 1.0) if hit else None)  # gradient jak w SVG (10,10) -> (54,54)
        rows.append(row)
    rows = [r for r in rows if any(p is not None for p in r)]
    return rows + ([[None] * px] if len(rows) % 2 else [])


def _shade(t: float) -> str:
    """Kolor gradientu marki dla położenia `t` (0..1)."""
    r, g, b = (round(a + (z - a) * t) for a, z in zip(LOGO_FROM, LOGO_TO))
    return f"#{r:02x}{g:02x}{b:02x}"


def logo() -> Text:
    """Logo B z półbloków: górny piksel to kolor znaku `▀`, dolny to jego tło (albo sam `▄`), puste = spacja."""
    px = logo_pixels()
    out = Text(justify="center")
    for j in range(0, len(px), 2):
        for top, bottom in zip(px[j], px[j + 1]):
            if top is not None and bottom is not None:
                out.append("▀", f"{_shade(top)} on {_shade(bottom)}")
            elif top is not None:
                out.append("▀", _shade(top))
            elif bottom is not None:
                out.append("▄", _shade(bottom))
            else:
                out.append("\u00a0")  # twarda spacja: Textual nie przycina jej na brzegu linii
        if j + 2 < len(px):
            out.append("\n")
    return out


def documents_label(n: int) -> str:
    """Liczba dokumentów po polsku: 1 dokument, 2 dokumenty, 5 dokumentów, 22 dokumenty."""
    if n == 1:
        return "1 dokument"
    return f"{n} dokumenty" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else f"{n} dokumentów"


ARCHIVE_FOLDER = "Maya-archiwum"  # Nazwa folderu archiwum proponowana przy pierwszym uruchomieniu.
PRIVACY_NOTE = (  # Obietnica prywatności z powitania (pierwsze uruchomienie); pilnuje jej tests/test_privacy.py.
    "Wszystko zostaje na tym komputerze: dokumenty, opis i model językowy działają lokalnie, Maya niczego nie wysyła do internetu.")


def documents_folder(home: Path) -> Path:
    """Folder dokumentów użytkownika: `XDG_DOCUMENTS_DIR` z `~/.config/user-dirs.dirs` (Linux), potem `Dokumenty`
    albo `Documents` (Windows, macOS, Linux po angielsku); gdy żadnego nie ma, katalog domowy."""
    dirs = home / ".config" / "user-dirs.dirs"
    if dirs.is_file():
        for line in dirs.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("XDG_DOCUMENTS_DIR="):
                value = line.split("=", 1)[1].strip().strip('"').replace("$HOME", str(home))
                if value and Path(value).is_dir() and Path(value) != home:
                    return Path(value)
    for name in ("Dokumenty", "Documents"):
        if (home / name).is_dir():
            return home / name
    return home


def boot_text(st: Status | None, with_model: bool = True, accent: str = "green") -> Text:
    """Linie startowe pod logo (jak ekran startowy na stronie): sprawdzanie, potem ✓ (w kolorze motywu `accent`) albo ✗
    dla archiwum i modelu."""
    out = Text("Sprawdzam archiwum i model…", style="dim", justify="center")
    if st is None:
        return out
    if st.root:
        out.append_text(Text.assemble(("\n✓ ", accent), (f"archiwum: {clean(st.root.name)} · {documents_label(st.docs)}", "")))
    elif st.setup:
        out.append_text(Text.assemble(("\n– ", "dim"), ("archiwum jeszcze nie założone: zaczynamy poniżej", "dim")))
    else:
        out.append_text(Text.assemble(("\n✗ ", "red"), ("Nie widzę Twojego archiwum. Sprawdź, gdzie wskazuje /path", "")))
    if not with_model:
        out.append_text(Text.assemble(("\n– ", "dim"), ("bez modelu (--no-model): pytania wskazują dokumenty", "dim")))
    elif st.model_up:
        out.append_text(Text.assemble(("\n✓ ", accent), ("model lokalny gotowy", "")))
    else:
        out.append_text(Text.assemble(("\n✗ ", "red"), ("model nie odpowiada: uruchom ollama serve", "")))
    return out


def search_frame(n: int) -> Text:
    """Klatka animacji "szukam": `SEARCH_TILES` kafelków, świeci kafelek `n % SEARCH_TILES` (◆), reszta przygaszona (◇).

    Kolor daje motyw (`$primary` w CSS), więc animacja pasuje do każdego motywu; przygaszenie to styl `dim`.
    """
    lit = n % SEARCH_TILES
    out = Text()
    for i in range(SEARCH_TILES):
        out.append("◆" if i == lit else "◇", "bold" if i == lit else "dim")
        if i < SEARCH_TILES - 1:
            out.append(" ")
    return out


def size_label(path: Path) -> str:
    """Rozmiar pliku po polsku (B, KB, MB); `?`, gdy nie da się odczytać."""
    try:
        n = path.stat().st_size
    except OSError:
        return "?"
    for unit in ("B", "KB", "MB"):
        if n < 1024 or unit == "MB":
            return f"{n} {unit}" if unit == "B" else f"{n:.1f} {unit}".replace(".", ",")
        n /= 1024
    return "?"


class UserBubble(Vertical):
    """Dymek użytkownika (po prawej): zaokrąglona ramka z podpisem "Ty" i wypełnione wnętrze."""

    def __init__(self, text: str) -> None:
        """`text`: wiadomość (pokazywana dosłownie)."""
        super().__init__()
        self.text = text  # treść wiadomości

    def compose(self) -> ComposeResult:
        """Wypełnione wnętrze dymka."""
        yield Static(Text(clean(self.text)), classes="fill")

    def on_mount(self) -> None:
        """Podpis w ramce; długie pytanie: stała szerokość z zawijaniem zamiast uciętej linii."""
        self.border_title = "Ty"
        self.set_class(too_wide(Text(clean(self.text)), max(int(self.app.size.width * 0.7) - 6, 20)), "wide")



class SourceLink(Horizontal):
    """Klikalne źródło pod odpowiedzią: znak `⎿` w wąskiej kolumnie, obok tytuł (zawija się w swojej kolumnie);
    kliknięcie otwiera dokument (ścieżka bezwzględna w archiwum)."""

    def __init__(self, lead: str, label: Text, path: Path | None) -> None:
        """`lead`: znak przed pierwszym źródłem (albo pusty), `label`: tytuł i dopisek, `path`: plik (None = tylko tekst)."""
        super().__init__()
        self.lead, self.label = lead, label  # znak `⎿` (albo pusty) i treść linii
        self.path = path  # plik w archiwum otwierany kliknięciem

    def compose(self) -> ComposeResult:
        """Wąska kolumna ze znakiem i szeroka z tytułem."""
        yield Static(Text(self.lead, style="dim"), classes="lead")
        yield Static(self.label, classes="title")

    def on_click(self) -> None:
        """Otwiera dokument w domyślnym programie i pokazuje krótkie powiadomienie."""
        if self.path is not None:
            self.app.open_document(self.path)


class MayaBubble(Vertical):
    """Wypowiedź Mayi (po lewej): zaokrąglona ramka z podpisem "◆ Maya", treść, źródła, przyciski akcji; podczas
    pracy animacja z nazwą etapu i licznikiem sekund."""

    def __init__(self, text=None, stages=STAGES) -> None:
        """Bez `text`: wypowiedź w stanie "pracuję" (treść później); z `text` (tekst albo obiekt Rich): gotowa."""
        super().__init__()
        self.text, self.stages = text, stages  # gotowa treść albo None; etapy do animacji
        if text is not None and not isinstance(text, Text):
            self.add_class("wide")  # tabela albo grupa: stała szerokość (dopasowanie do treści by ją zwinęło)
        self.started = time.monotonic()  # początek pracy (do licznika sekund)
        self.timer = None  # odświeżanie licznika (tylko w stanie "pracuję")
        self.frame = 0  # numer klatki animacji "szukam"

    def fit(self, content, extra: int = 0) -> None:
        """Dymek dopasowany do treści, a gdy treść (albo dodatkowe linie o długości `extra`) nie mieści się w jednej
        linii: stała szerokość z zawijaniem."""
        room = max(int(self.app.size.width * 0.85) - 8, 20)  # miejsce na tekst w szerokim dymku
        self.set_class(too_wide(content, room) or extra > room, "wide")

    def compose(self) -> ComposeResult:
        """Animacja pracy (gdy nie ma jeszcze treści) i miejsce na treść."""
        if self.text is None:
            with Horizontal(classes="thinking"):
                yield Static(search_frame(0), classes="tiles")
                yield Static("", classes="stage")
        yield Static(self.text if self.text is not None else "", classes="body" if self.text is not None else "body waiting")

    def on_mount(self) -> None:
        """Podpis w ramce; animacja i licznik etapu odświeżane ok. 7 razy na sekundę, dopóki trwa praca."""
        self.border_title = f"{DIAMOND} Maya"
        if self.text is None:
            self.timer = self.set_interval(0.15, self.tick)
        else:
            self.fit(self.text)

    def tick(self) -> None:
        """Następna klatka kafelków i "Szukam w archiwum… 1,2 s"."""
        elapsed = time.monotonic() - self.started
        self.frame += 1
        self.query_one(".tiles", Static).update(search_frame(self.frame))
        self.query_one(".stage", Static).update(Text(f"{stage(elapsed, self.stages)}… {seconds(elapsed)}", style="italic"))

    def finish(self) -> float:
        """Kończy stan pracy (chowa animację, zatrzymuje licznik); zwraca czas pracy w sekundach."""
        if self.timer is not None:
            self.timer.stop()
        for thinking in self.query(".thinking"):
            thinking.display = False
        self.query_one(".body").remove_class("waiting")
        return time.monotonic() - self.started

    def show(self, content) -> None:
        """Gotowa treść (tekst albo obiekt Rich) zamiast animacji; tabela, grupa albo długi tekst: stała szerokość dymka."""
        self.fit(content)
        self.finish()
        self.query_one(".body", Static).update(content)

    def show_answer(self, ans: Answer, root: Path | None, today: date) -> None:
        """Treść odpowiedzi i źródła: przy odpowiedzi z karty jedno źródło, przy odpowiedzi modelu krótka lista z ważnością."""
        took = self.finish()
        body = Text(clean(ans.text) if ans.text else "Oto dokumenty, które pasują:")
        self.fit(body, extra=max((len(h.tytul or h.plik) + 20 for h in ans.hits), default=0))
        if not ans.by_code and ans.result is not None:
            body.append(f"  {seconds(took)}", style="dim")
        self.query_one(".body", Static).update(body)
        for i, hit in enumerate(ans.hits[:1] if ans.by_code else ans.hits):
            path = from_relative(hit.plik, root) if root else None
            note = "" if ans.by_code else validity_note(hit.obowiazuje_do, today)
            label = Text.assemble((clean(hit.tytul or hit.plik), "underline" if path else ""),
                                  (f"  · {note}" if note else "", "dim"))
            self.mount(SourceLink("⎿" if i == 0 else "", label, path))

    def stream(self, piece: str) -> None:
        """Kolejny fragment odpowiedzi modelu: przy pierwszym chowa animację; podpis "◆ Maya" oddycha, a na końcu tekstu
        stoi kursor w kolorze motywu (D-49), dopóki model pisze."""
        if not hasattr(self, "streamed"):
            self.finish()
            self.streamed = ""  # tekst odpowiedzi zebrany z fragmentów
            self.breath = self.set_interval(0.5, lambda: self.toggle_class("breath"))  # oddychający podpis
        self.streamed += piece
        body = Text(clean(self.streamed))
        self.fit(body)
        body.append("▌", style=self.app.current_theme.primary)
        self.query_one(".body", Static).update(body)

    def end_stream(self, took: float) -> None:
        """Koniec pisania: bez kursora, podpis w stałym kolorze, czas odpowiedzi na końcu."""
        if hasattr(self, "breath"):
            self.breath.stop()
        self.remove_class("breath")
        body = Text(clean(getattr(self, "streamed", "")))
        body.append(f"  {seconds(took)}", style="dim")
        self.query_one(".body", Static).update(body)

    def show_error(self, message: str) -> None:
        """Błąd zamiast odpowiedzi (np. model niedostępny), czytelnie i bez śladu stosu."""
        self.show(Text(clean(message), style="bold red"))

    def add_actions(self, actions: list[tuple[str, str]], hints: list[str] | None = None, listing: bool = False) -> None:
        """Akcje pod treścią: (napis, komenda do wykonania, np. "/check @plik"). Jedna lub dwie: przyciski obok siebie;
        więcej: krótka lista do kliknięcia (strzałki i Enter też działają), żeby nic nie uciekało w prawo. `hints`: szary
        dopisek przy pozycjach listy (np. powód przeglądu); `listing`: zawsze lista, także dla jednej pozycji."""
        if len(actions) <= BUTTON_LIMIT and not listing:
            self.mount(Horizontal(*(Button(Text(label), name=command, classes="action") for label, command in actions),
                                  classes="actions"))
            return
        width = min(max(len(clean(label)) for label, _ in actions), 40) + 2  # powody w równej kolumnie
        options = [Option(Text.assemble((clean(label).ljust(width, "\u00a0"), "bold"), (clean(hint) if hint else "", "dim")),
                          id=command)
                   for (label, command), hint in zip(actions, hints or [""] * len(actions))]
        listing = OptionList(*options, classes="action-list")
        self.mount(listing)
        self.call_after_refresh(listing.focus)


class PromptInput(Input):
    """Pole pytania: strzałki, Tab i Esc sterują menu podpowiedzi, gdy jest otwarte (inaczej działają zwyczajnie)."""

    BINDINGS = [  # klawisze menu podpowiedzi (nie pokazywane w stopce)
        Binding("down", "menu(1)", show=False),
        Binding("up", "menu(-1)", show=False),
        Binding("tab", "menu_accept", show=False),
        Binding("escape", "menu_close", show=False),
    ]

    def action_menu(self, step: int) -> None:
        """Ruch po menu podpowiedzi."""
        self.app.menu_move(step)

    def action_menu_accept(self) -> None:
        """Tab: wstawia podpowiedź; bez menu przechodzi do następnego elementu."""
        if not self.app.menu_accept():
            self.screen.focus_next()

    def action_menu_close(self) -> None:
        """Esc zamyka menu podpowiedzi."""
        self.app.menu_hide()


class MayaApp(App):
    """Pełnoekranowa Maya: górny pasek stanu, przewijana rozmowa, menu podpowiedzi, pole pytania i stopka ze skrótami."""

    TITLE = "Maya"  # tytuł okna terminala
    ENABLE_COMMAND_PALETTE = False  # bez palety Textual: Ctrl+P otwiera menu komend Mayi (to samo co `/`, D-56)
    BINDINGS = [  # skróty widoczne w stopce
        Binding("ctrl+p", "open_commands", "Komendy"),  # to samo menu co po wpisaniu `/`
        Binding("ctrl+t", "next_theme", "Motyw"),
        Binding("ctrl+l", "clear", "Wyczyść"),
        Binding("ctrl+q", "quit", "Wyjście"),
    ]
    # Wygląd: tło, pasek stanu, ekran powitalny, zaokrąglone dymki (Ty po prawej, Maya po lewej), źródła, menu, pole.
    CSS = """
    Screen { background: $background; }
    #topbar { height: 1; padding: 0 2; background: $panel; }
    #brand { width: auto; text-style: bold; color: $primary; }
    #state { width: 1fr; content-align: right middle; color: $text-muted; }
    #chat { padding: 1 2 0 2; scrollbar-size-vertical: 1; }
    #welcome { height: auto; align-horizontal: center; padding: 1 0 1 0; }
    #logo, #logo-name, #boot, #hint { width: 100%; content-align: center middle; text-align: center; }
    #logo-name { color: $foreground; text-style: bold; padding: 1 0 1 0; }
    #hint { color: $text-muted; padding: 1 0 1 0; }
    #suggestions { grid-size: 2; grid-columns: 1fr 1fr; grid-gutter: 1 2; width: 92; height: auto; }
    #suggestions Button { width: 100%; height: 3; border: round $primary 35%; background: $surface;
                          color: $foreground; text-style: none; }
    #suggestions Button:hover, #suggestions Button:focus { border: round $primary; background: $primary 18%; }
    .from-user { height: auto; align-horizontal: right; margin: 1 0 0 0; }
    UserBubble { width: auto; max-width: 70%; height: auto; background: $panel; border: tall $panel;
                 border-title-align: right; border-title-color: $text-muted; padding: 0 1; }
    UserBubble .fill { width: auto; color: $foreground; }
    UserBubble.wide { width: 70%; }
    UserBubble.wide .fill { width: 1fr; }
    .command-echo { width: 100%; height: 1; margin: 1 0 0 0; content-align: right middle; color: $text-muted; }
    MayaBubble { height: auto; width: auto; max-width: 85%; margin: 1 0 0 0; padding: 0 1; border: round $primary 70%;
                 border-title-color: $primary; border-title-style: bold; }
    MayaBubble.breath { border-title-color: $primary 35%; }
    MayaBubble.wide { width: 85%; }
    MayaBubble.wide .body { width: 1fr; }
    MayaBubble .thinking { height: 1; width: auto; }
    MayaBubble .tiles { width: 9; height: 1; color: $primary; }
    MayaBubble .stage { color: $text-muted; width: auto; }
    MayaBubble .body { padding: 0 0 0 1; width: auto; }
    MayaBubble .body.waiting { display: none; }
    MayaBubble .actions { height: auto; padding: 1 0 0 1; }
    MayaBubble .action-list { height: auto; max-height: 12; margin: 1 0 0 1; border: none; background: $surface;
                              width: 1fr; }
    MayaBubble .action-list:focus { background: $panel; }
    MayaBubble .actions Button { margin: 0 2 0 0; min-width: 14; height: 3; border: round $primary 50%;
                                 background: $surface; }
    SourceLink { height: auto; width: auto; padding: 0 0 0 1; color: $secondary; }
    SourceLink .lead { width: 3; color: $text-muted; }
    SourceLink .title { width: auto; }
    SourceLink:hover { color: $accent; background: $panel; }
    #menu-box { display: none; height: auto; max-height: 16; margin: 0 2; border: round $primary 60%; background: $surface; }
    #menu-box.visible { display: block; }
    #menu-row { height: auto; max-height: 13; }
    #menu { height: auto; max-height: 13; width: 1fr; border: none; background: $surface; }
    #menu-box.commands #menu { width: 34; }
    #menu-detail { display: none; width: 1fr; height: auto; padding: 0 2; border-left: solid $primary 30%; }
    #menu-box.commands #menu-detail { display: block; }
    #menu-box.narrow { max-height: 26; }
    #menu-box.narrow #menu-row { layout: vertical; max-height: 22; }
    #menu-box.narrow.commands #menu { width: 1fr; max-height: 6; }
    #menu-box.narrow #menu-detail { border-left: none; border-top: solid $primary 30%; padding: 1 1 0 1; }
    #menu-hint { display: none; height: 1; padding: 0 1; color: $text-muted; }
    #menu-box.commands #menu-hint { display: block; }
    #prompt-row { height: 3; margin: 1 2 1 2; border: round $primary 50%; background: $surface; }
    #prompt-row:focus-within { border: round $primary; }
    #prompt-mark { width: 3; padding: 0 0 0 1; color: $primary; }
    #prompt { border: none; background: $surface; height: 1; padding: 0 1 0 0; }
    #prompt:focus { border: none; }
    """

    def __init__(self, maya: Maya, today=date.today, opener=open_file, home: Path | None = None) -> None:
        """`maya`: warstwa usług, `today`: dzisiejsza data (ważność), `opener`: otwieranie plików, `home`: katalog domowy
        (podpowiedzi `@` i okno wyboru); wszystkie podmienialne w testach."""
        super().__init__()
        self.maya, self.today, self.opener = maya, today, opener  # usługi, dzisiejsza data, otwieranie plików
        self.home = home or Path.home()  # katalog domowy (skróty Pobrane, Dokumenty)
        self.menu_items: list[Suggestion] = []  # aktualne podpowiedzi w menu nad polem
        self.chat_mode = False  # tryb rozmowy z modelem (bez archiwum) zamiast pytań do archiwum
        self.last_status: Status | None = None  # ostatni sprawdzony stan (linie startowe na ekranie powitalnym)
        self.diagnoses: dict[Path, object] = {}  # ostatnie diagnozy z /check (podpowiedzi do "Popraw i wgraj")
        self.conversation = Conversation(maya.llm) if maya.llm else None  # pamięć rozmowy (tylko w RAM, tylko ta sesja)
        self.onboarding_shown = False  # powitanie pierwszego uruchomienia pokazane w tej sesji (tylko raz)
        for name in MAYA_THEMES:
            self.register_theme(maya_theme(name))
        self.theme = "maya"

    def compose(self) -> ComposeResult:
        """Pasek stanu, rozmowa z ekranem powitalnym, menu podpowiedzi, pole pytania, stopka."""
        with Horizontal(id="topbar"):
            yield Static(Text.assemble(f"{DIAMOND} ", ("maya", "bold"), (" · asystentka dokumentów", "dim")), id="brand")
            yield Static("sprawdzam archiwum i model…", id="state")
        with VerticalScroll(id="chat"):
            yield self._welcome()
        with Vertical(id="menu-box"):
            with Horizontal(id="menu-row"):
                yield OptionList(id="menu")
                yield Static("", id="menu-detail")
            yield Static(Text(MENU_HINT), id="menu-hint")
        with Horizontal(id="prompt-row"):
            yield Static("›", id="prompt-mark")
            # Bez zaznaczania przy fokusie: tekst wpisany za użytkownika (np. "/me " po założeniu archiwum) nie może zniknąć
            # przy pierwszej literze, a po kliknięciu przycisku powrót do pola nie zaznacza pytania do skasowania.
            yield PromptInput(placeholder=PLACEHOLDER, id="prompt", select_on_focus=False)
        yield Footer(show_command_palette=False)  # Ctrl+P jest w BINDINGS z polskim opisem

    def _welcome(self) -> Vertical:
        """Ekran powitalny jak ekran startowy na stronie: logo, "maya", sprawdzenie archiwum i modelu, przykładowe pytania."""
        return Vertical(
            Static(logo(), id="logo"),
            Static("maya", id="logo-name"),
            Static(boot_text(self.last_status, self.maya.llm is not None, self.current_theme.primary), id="boot"),
            Static(Text("Kliknij przykład, wpisz pytanie, \"/\" pokaże komendy, \"@\" pliki.", style="dim"), id="hint"),
            Center(Grid(*(Button(q, name=q) for q in SUGGESTIONS), id="suggestions")),
            id="welcome",
        )

    def on_mount(self) -> None:
        """Fokus na polu pytania i stan archiwum oraz modelu w tle (sprawdzanie modelu trwa do 3 s)."""
        self.query_one("#prompt", Input).focus()
        self.refresh_state()

    @work(thread=True, exclusive=True, group="state")
    def refresh_state(self) -> None:
        """Pobiera `Status` w wątku i odświeża górny pasek."""
        self.call_from_thread(self._show_state, self.maya.status())

    def _show_state(self, st: Status) -> None:
        """Górny pasek (kropka modelu, liczba dokumentów, archiwum) i linie startowe na ekranie powitalnym."""
        self.last_status = st
        for boot in self.query("#boot"):
            boot.update(boot_text(st, self.maya.llm is not None, self.current_theme.primary))
        model = Text.assemble(("● ", "green" if st.model_up else "red"), (st.model, ""))
        where = st.root.name if st.root else "archiwum niedostępne"
        self.query_one("#state", Static).update(Text.assemble(model, (" │ ", "dim"), ("▣ ", "dim"), f"{where} · {st.docs} dok."))
        if st.setup and not self.onboarding_shown:
            self.onboarding_shown = True
            self.start_onboarding()

    # --- pierwsze uruchomienie ---
    def start_onboarding(self) -> None:
        """Pierwsze uruchomienie (nic nie wskazuje archiwum): powitanie, obietnica prywatności i wybór miejsca archiwum.

        "Załóż" tworzy folder i strukturę w proponowanym miejscu (`/path create`), "Wybierz inny folder" otwiera okno
        wyboru (`/path choose`). Po założeniu archiwum Maya pyta o profil (`ask_who_you_are`).
        """
        target = documents_folder(self.home) / ARCHIVE_FOLDER
        shown = f"~/{target.relative_to(self.home).as_posix()}" if target.is_relative_to(self.home) else str(target)
        bubble = self.maya_says(Group(
            Text("Cześć, jestem Maya. Zanim zaczniemy: gdzie założyć Twoje archiwum dokumentów?", style="bold"),
            Text(f"Proponuję {clean(shown)}. Powstaną tam foldery na dokumenty i plik ZASADY.md; nic nie zostanie usunięte."),
            Text(PRIVACY_NOTE, style="dim")))
        self.call_after_refresh(bubble.add_actions, [(f"Załóż w {clean(shown)}", f"/path create @{target}"),
                                                     ("Wybierz inny folder", "/path choose")])

    def ask_who_you_are(self) -> None:
        """Po założeniu archiwum, gdy profil jest pusty: pytanie, jak użytkownik nazywa się w dokumentach, i pole z `/me `."""
        self.maya_says(Group(
            Text("Jak nazywasz się w dokumentach?", style="bold"),
            Text("Wpisz imię i nazwisko (albo nazwę swojej firmy) i naciśnij Enter. Dzięki temu wiem, która strona umowy "
                 "czy rachunku to Ty. Zapisuję tylko nazwę i tylko na tym komputerze."),
            Text("Kolejne nazwy (np. nazwisko panieńskie, firma) dodasz później tą samą komendą /me.", style="dim")))
        prompt = self.query_one("#prompt", Input)
        prompt.value = "/me "
        prompt.cursor_position = len(prompt.value)
        prompt.focus()

    # --- rozmowa: dymki ---
    def _chat(self) -> VerticalScroll:
        """Przewijana rozmowa (bez ekranu powitalnego, gdy coś się w niej pojawia)."""
        chat = self.query_one("#chat", VerticalScroll)
        for welcome in self.query("#welcome"):
            welcome.remove()
        return chat

    def user_says(self, text: str) -> None:
        """Dymek użytkownika po prawej."""
        self._chat().mount(Horizontal(UserBubble(text), classes="from-user"))

    def command_says(self, text: str) -> None:
        """Ślad komendy w rozmowie: mała szara linia po prawej (`› /status`) zamiast pełnego dymka."""
        self._chat().mount(Static(Text(f"› {clean(text)}"), classes="command-echo"))

    def maya_says(self, content=None, stages=STAGES) -> MayaBubble:
        """Wypowiedź Mayi (gotowa albo w stanie "pracuję"); przewija na dół."""
        bubble = MayaBubble(content, stages)
        chat = self._chat()
        chat.mount(bubble)
        chat.scroll_end(animate=False)
        return bubble

    def busy(self, on: bool) -> None:
        """Blokuje pole pytania na czas pracy w wątku (naraz jedna operacja na indeksie); po pracy fokus wraca."""
        prompt = self.query_one("#prompt", Input)
        prompt.disabled = on
        if not on:
            prompt.focus()
            self.query_one("#chat", VerticalScroll).scroll_end(animate=False)

    # --- menu podpowiedzi (/ i @) ---
    @on(Input.Changed, "#prompt")
    def changed(self, event: Input.Changed) -> None:
        """Każda zmiana pola: odświeża menu podpowiedzi (komendy po `/`, pliki po `@`)."""
        self.menu_show(suggest(event.value, home=self.home))

    def menu_show(self, items: list[Suggestion]) -> None:
        """Pokazuje menu z podpowiedziami (pierwsza podświetlona) albo je chowa, gdy pusto. Komendy: lista nazw i panel z
        objaśnieniem podświetlonej (D-53); pliki: sama lista."""
        self.menu_items = items
        box = self.query_one("#menu-box")
        menu = self.query_one("#menu", OptionList)
        menu.clear_options()
        if not items:
            box.remove_class("visible")
            return
        commands = items[0].command is not None
        box.set_class(commands, "commands")
        box.set_class(self.size.width < NARROW, "narrow")
        if commands:
            menu.add_options([Option(self._command_label(s)) for s in items])
        else:
            width = min(max(len(s.label) for s in items) + 3, 40)  # nazwy w równej kolumnie, rodzaj obok
            menu.add_options([Option(Text.assemble((s.label.ljust(width), "bold"), (s.help, "dim"))) for s in items])
        menu.highlighted = 0
        box.add_class("visible")
        self._menu_detail(0)

    def _command_label(self, s: Suggestion) -> Text:
        """Wiersz listy komend: nazwa i licznik czekających plików przy /review."""
        label = Text(s.label, style="bold")
        waiting = self.last_status.inbox if self.last_status else 0
        if s.label == "/review" and waiting:
            label.append(f"\u00a0●{waiting}", style=self.current_theme.primary)
        return label

    def command_state(self, name: str) -> str:
        """Obecny stan ustawienia komendy do panelu ("teraz: …"); pusty, gdy komenda nie ma stanu."""
        if name == "/me":
            names = load_profile().names
            return ", ".join(names) if names else "not set"
        if name == "/mode":
            return "chat with the model" if self.chat_mode else "questions about documents"
        if name == "/theme":
            return MAYA_THEMES.get(self.theme, ("", "", self.theme))[2]
        if name == "/path":
            if self.maya.root:
                return str(self.maya.root)
            return "archive not visible"
        if name == "/review" and self.last_status:
            n = self.last_status.inbox
            return f"{n} files waiting" if n else "nothing waiting"
        return ""

    def _menu_detail(self, index: int | None) -> None:
        """Panel z objaśnieniem podświetlonej komendy: opis, przykład, stan, skrót."""
        if not self.menu_items or index is None or self.menu_items[index].command is None:
            return
        c: Command = self.menu_items[index].command
        title = Text.assemble((c.name, "bold"), (f"\u00a0<{c.arg}>" if c.arg else "", "dim"))
        rows = Table.grid(padding=(0, 3))
        rows.add_column(style="dim", no_wrap=True)
        rows.add_column()
        for label, value in (("example", c.example), ("now", self.command_state(c.name)), ("shortcut", c.key)):
            if value:
                rows.add_row(label, Text(clean(value)))
        self.query_one("#menu-detail", Static).update(Group(title, Text(""), Text(c.about), Text(""), rows))

    @on(OptionList.OptionHighlighted, "#menu")
    def menu_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        """Zmiana podświetlenia (strzałki, mysz) odświeża panel z objaśnieniem."""
        self._menu_detail(event.option_index)

    def on_resize(self, event) -> None:
        """Wąskie okno: objaśnienie komendy pod listą zamiast obok."""
        self.query_one("#menu-box").set_class(event.size.width < NARROW, "narrow")

    def menu_hide(self) -> None:
        """Chowa menu podpowiedzi."""
        self.menu_show([])

    def menu_move(self, step: int) -> None:
        """Strzałka w górę lub w dół po menu (gdy otwarte)."""
        menu = self.query_one("#menu", OptionList)
        if self.menu_items:
            menu.highlighted = ((menu.highlighted or 0) + step) % len(self.menu_items)

    def menu_accept(self, index: int | None = None) -> bool:
        """Wstawia podświetloną (albo wskazaną) podpowiedź do pola; folder od razu pokazuje swoją zawartość.

        Zwraca False, gdy menu było zamknięte (nic nie wstawiono).
        """
        if not self.menu_items:
            return False
        pick = self.menu_items[index if index is not None else (self.query_one("#menu", OptionList).highlighted or 0)]
        prompt = self.query_one("#prompt", Input)
        prompt.value = pick.value
        prompt.cursor_position = len(pick.value)
        prompt.focus()
        return True

    @on(OptionList.OptionSelected, "#menu")
    def menu_clicked(self, event: OptionList.OptionSelected) -> None:
        """Klik w podpowiedź myszą: komenda uruchamia się od razu, plik lub folder trafia do pola."""
        pick = self.menu_items[event.option_index] if event.option_index < len(self.menu_items) else None
        if pick is not None and pick.command is not None:
            self._run_typed(pick.command.name)
            return
        self.menu_accept(event.option_index)

    # --- wysłanie pola ---
    @on(Input.Submitted, "#prompt")
    def submit(self, event: Input.Submitted) -> None:
        """Enter: przy otwartym menu najpierw wstawia podpowiedź (jeśli różni się od wpisanego); potem komenda, `@plik`
        albo pytanie."""
        text = event.value.strip()
        if self.menu_items:
            highlighted = self.query_one("#menu", OptionList).highlighted or 0
            pick = self.menu_items[highlighted]
            if pick.command is not None:  # Enter na komendzie z listy: uruchamia ją od razu
                self._run_typed(pick.command.name)
                return
            if pick.value.strip() != text:
                self.menu_accept()
                return
        self.menu_hide()
        if not text:
            return
        event.input.value = ""
        if text.startswith("/"):
            self._run_typed(text)
        elif text.startswith("@"):
            self.command_says(text)
            self.file_actions(text)
        elif self.chat_mode:
            self.converse(text)
        else:
            self.ask(text)

    def _run_typed(self, text: str) -> None:
        """Komenda wpisana albo wybrana z listy: czyści pole, zostawia ślad w rozmowie (poza komendami-akcjami) i ją wykonuje."""
        self.menu_hide()
        self.query_one("#prompt", Input).value = ""
        if split_command(text)[0] not in QUIET_COMMANDS:
            self.command_says(text)
        self.run_command(text)

    @on(Button.Pressed, "#suggestions Button")
    def suggestion(self, event: Button.Pressed) -> None:
        """Kliknięcie przykładowego pytania zadaje je od razu."""
        self.ask(event.button.name or "")

    @on(OptionList.OptionSelected, ".action-list")
    def action_listed(self, event: OptionList.OptionSelected) -> None:
        """Wybór z listy akcji w wypowiedzi Mayi (klik albo Enter): jak przycisk akcji; fokus wraca do pola pytania."""
        event.stop()
        label = event.option.prompt.plain.split("\u00a0")[0] if isinstance(event.option.prompt, Text) else str(event.option.prompt)
        self.command_says(label)
        self.query_one("#prompt", Input).focus()
        self.run_command(event.option.id or "")

    @on(Button.Pressed, ".action")
    def action_button(self, event: Button.Pressed) -> None:
        """Przycisk akcji w wypowiedzi Mayi (np. "Sprawdź" dla wskazanego pliku) wykonuje swoją komendę."""
        self.command_says(str(event.button.label))
        self.run_command(event.button.name or "")

    def file_actions(self, text: str) -> None:
        """Samo `@plik`: pyta, co zrobić z plikiem (sprawdzić albo wgrać), zamiast szukać słów ze ścieżki."""
        path = parse_ref(text)
        if path is None or not path.exists():
            self.maya_says(Text(f"Nie ma takiego pliku ani folderu: {clean(str(path or text))}", style="red"))
            return
        bubble = self.maya_says(Text(f"Co zrobić z: {clean(path.name)}?"))
        actions = [("Wgraj", f"/upload @{path}")]
        if path.is_file():
            actions.insert(0, ("Sprawdź", f"/check @{path}"))
        self.call_after_refresh(bubble.add_actions, actions)

    # --- komendy ---
    def run_command(self, text: str) -> None:
        """Wykonuje komendę z pola, przycisku albo palety; nieznana komenda = podpowiedź, jak zobaczyć listę."""
        name, rest = split_command(text)
        handlers = {
            "/upload": lambda: self.cmd_upload(rest), "/check": lambda: self.cmd_check(rest),
            "/review": lambda: self.cmd_review(rest), "/me": lambda: self.cmd_me(rest),
            "/mode": lambda: self.cmd_mode(rest), "/index": self.cmd_index, "/okf": self.cmd_okf,
            "/path": lambda: self.cmd_path(rest), "/fix": lambda: self.cmd_fix(rest),
            "/status": self.cmd_status, "/help": self.action_help, "/theme": self.action_pick_theme,
            "/clear": self.action_clear, "/exit": self.exit,
        }
        handler = handlers.get(name)
        if handler is None:
            self.maya_says(Text(f"Nie znam komendy {clean(name)}. Wpisz \"/\", żeby zobaczyć listę."))
            return
        handler()

    def cmd_status(self) -> None:
        """/status: stan archiwum, liczba dokumentów i czy działa model (sprawdzane w wątku)."""
        bubble = self.maya_says(stages=((0.0, "Sprawdzam archiwum i model"),))
        self.busy(True)
        self._status(bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _status(self, bubble: MayaBubble) -> None:
        """Pobiera stan w wątku i pokazuje go w wypowiedzi Mayi."""
        st = self.maya.status()

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu (wołana przez `call_from_thread`)."""
            table = Table.grid(padding=(0, 2))
            table.add_column(style="dim")
            table.add_column()
            table.add_row("archiwum", Text(clean(str(st.root)) if st.root else clean(st.root_error or "niedostępne")))
            table.add_row("dokumenty", f"{st.docs}" + (f"  (w _wplyw/ czeka {st.inbox})" if st.inbox else ""))
            table.add_row("model", Text.assemble((st.model, ""), ("  działa" if st.model_up else "  nie odpowiada",
                                                                  "green" if st.model_up else "red")))
            bubble.show(table)
            self._show_state(st)
            self.busy(False)
        self.call_from_thread(show)

    def cmd_check(self, rest: str) -> None:
        """/check [@plik]: diagnoza jednego pliku krok po kroku (tylko odczyt); bez pliku okno wyboru."""
        path = parse_ref(rest)
        if path is None:
            self.push_screen(PickPathScreen("Wskaż plik do sprawdzenia", start_folder(self.home), folders=False, home=self.home),
                             self._check_path)
        else:
            self._check_path(path)

    def _check_path(self, path: Path | None) -> None:
        """Uruchamia diagnozę wskazanego pliku (None = anulowano)."""
        if path is None:
            self.maya_says(Text("Anulowano.", style="dim"))
            return
        if not path.is_file():
            self.maya_says(Text(f"Nie ma takiego pliku: {clean(str(path))}", style="red"))
            return
        bubble = self.maya_says(stages=CHECK_STAGES)
        self.busy(True)
        self._diagnose(path, bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _diagnose(self, path: Path, bubble: MayaBubble) -> None:
        """Diagnoza w wątku (`maya.diagnoza`), wynik jako tabela kroków z podglądem tekstu (identyfikatory zamaskowane)."""
        from maya.diagnoza import diagnose, excerpt, render

        try:
            d = diagnose(path, self.maya.llm)
        except Exception as e:  # błąd jednego pliku nie zamyka Mayi
            self.call_from_thread(self._failed, bubble, f"Nie udało się sprawdzić pliku: {type(e).__name__}: {e}")
            return
        table = Table(show_header=False, box=None, padding=(0, 2), expand=True)
        table.add_column(style="dim", no_wrap=True)
        table.add_column(ratio=1)
        for step, result in render(d):
            table.add_row(Text(clean(step)), Text(clean(result)))
        parts = [Text(f"Co Maya zrobi z {clean(path.name)} (nic nie zostało zapisane):", style="bold"), table]
        if preview := excerpt(d, 500):
            parts.append(Text.assemble(("\nPoczątek tekstu (identyfikatory zamaskowane): ", "dim"), (preview, "italic")))

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu (wołana przez `call_from_thread`)."""
            self.diagnoses[path] = d
            bubble.show(Group(*parts))
            bubble.add_actions([("Wgraj ten plik", f"/upload @{path}"), ("Popraw i wgraj", f"/fix @{path}")])
            self.busy(False)
        self.call_from_thread(show)

    def cmd_upload(self, rest: str) -> None:
        """/upload [@plik|@folder]: bez ścieżki okno wyboru (start w Pobranych); folder: lista plików do zaznaczenia."""
        path = parse_ref(rest)
        if path is None:
            self.push_screen(PickPathScreen("Wskaż plik albo folder do wgrania", start_folder(self.home), folders=True,
                                            home=self.home), self._upload_target)
        else:
            self._upload_target(path)

    def _upload_target(self, path: Path | None) -> None:
        """Plik od razu do planu; folder: okno z listą plików (obsługiwane formaty zaznaczone); None = anulowano."""
        if path is None:
            self.maya_says(Text("Anulowano.", style="dim"))
            return
        if path.is_file():
            self._plan([path])
            return
        if not path.is_dir():
            self.maya_says(Text(f"Nie ma takiego pliku ani folderu: {clean(str(path))}", style="red"))
            return
        files, truncated = list_folder(path, LIST_LIMIT)
        if not files:
            self.maya_says(Text(f"Folder {clean(path.name)} nie ma plików."))
            return
        items = [(f"{f.relative_to(path)}   {size_label(f)}" + ("" if f.suffix.lower() in SUPPORTED else "   (format bez odczytu)"),
                  f, f.suffix.lower() in SUPPORTED) for f in files]
        note = f"Pokazuję pierwsze {LIST_LIMIT} plików." if truncated else ""
        self.push_screen(SelectFilesScreen(f"Pliki w {clean(path.name)}", items, note), self._plan)

    def _plan(self, paths: list[Path] | None) -> None:
        """Plan wgrania w wątku (hash, rozpoznanie typu, nazwa); None albo pusto = anulowano."""
        if not paths:
            self.maya_says(Text("Anulowano: nic nie wybrano.", style="dim"))
            return
        bubble = self.maya_says(stages=PLAN_STAGES)
        self.busy(True)
        self._make_plan(paths, bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _make_plan(self, paths: list[Path], bubble: MayaBubble) -> None:
        """Planuje w wątku i otwiera okno planu w wątku interfejsu."""
        try:
            items, problems = self.maya.plan(paths)
        except Exception as e:  # np. archiwum niedostępne
            self.call_from_thread(self._failed, bubble, f"Nie udało się przygotować planu: {e}")
            return
        self.call_from_thread(self._show_plan, bubble, items, problems)

    def _show_plan(self, bubble: MayaBubble, items, problems: list[str]) -> None:
        """Podsumowanie planu w rozmowie i okno planu z "Zapisz" / "Anuluj"."""
        new = sum(1 for i in items if i.status == "nowy")
        review = sum(1 for i in items if i.status == "do_przegladu")
        dup = sum(1 for i in items if i.status == "duplikat")
        parked = sum(1 for i in items if i.status == "do_przegladu" and i.copy_only)
        summary = Text(f"Plan gotowy: {new} do archiwum, {review} do przeglądu, {dup} duplikatów."
                       + (f" Pominięte: {'; '.join(clean(p) for p in problems)}" if problems else ""))
        bubble.show(summary)
        self.busy(False)
        if not items:
            return
        self.push_screen(PlanScreen(compact_rows(items), new, parked), lambda ok: self._commit(ok, items))

    def _commit(self, ok: bool, items) -> None:
        """Zapis po "Zapisz" (w wątku); "Anuluj" niczego nie zmienia."""
        if not ok:
            self.maya_says(Text("Anulowano. Nic nie zostało zmienione.", style="dim"))
            return
        bubble = self.maya_says(stages=((0.0, "Zapisuję w archiwum"),))
        self.busy(True)
        self._do_commit(items, bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _do_commit(self, items, bubble: MayaBubble) -> None:
        """Zapisuje w wątku i pokazuje, co trafiło do archiwum i do przeglądu."""
        try:
            rep = self.maya.commit(items)
        except Exception as e:
            self.call_from_thread(self._failed, bubble, f"Zapis przerwany: {e}")
            return
        lines = [Text(f"Zapisano w archiwum: {len(rep.written)}.", style=f"bold {self.current_theme.primary}")]
        lines += [Text(f"  ⎿ {clean(p)}", style="dim") for p in rep.written[:12]]
        if rep.parked:
            lines.append(Text(f"Do przeglądu (kopia w _wplyw/): {len(rep.parked)}. Opisz je ręcznie: /review."))
        lines += [Text(f"Błąd: {clean(src.name)}: {clean(err)}", style="red") for src, err in rep.errors]

        try:
            waiting = len(self.maya.review_items()) if self.maya.root else 0  # ile jeszcze czeka na ręczny opis
        except Exception:  # liczenie nie może zepsuć raportu z zapisu
            waiting = 0

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu (wołana przez `call_from_thread`)."""
            bubble.show(Group(*lines))
            if waiting:
                bubble.add_actions([(f"Przejrzyj teraz ({waiting})", "/review")])
            self.busy(False)
            self.refresh_state()
        self.call_from_thread(show)

    def _failed(self, bubble: MayaBubble, message: str) -> None:
        """Błąd operacji w wątku: komunikat w wypowiedzi i odblokowane pole."""
        bubble.show_error(message)
        self.busy(False)

    # --- przegląd ---
    def cmd_review(self, rest: str) -> None:
        """/review [@plik]: lista plików z `_wplyw/`, które czekają na ręczny opis; z plikiem od razu okno opisu."""
        bubble = self.maya_says(stages=((0.0, "Sprawdzam, co czeka na przegląd"),))
        self.busy(True)
        self._review(parse_ref(rest), bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _review(self, target: Path | None, bubble: MayaBubble) -> None:
        """W wątku: pliki do przeglądu (bez modelu); dla wskazanego pliku także podgląd i podpowiedzi do okna opisu."""
        try:
            items = self.maya.review_items()
        except Exception as e:  # np. archiwum niedostępne
            self.call_from_thread(self._failed, bubble, f"Przegląd niedostępny: {e}")
            return
        if target is None:
            self.call_from_thread(self._review_list, bubble, items)
            return
        item = next((i for i in items if i.src == target), None)
        if item is None:
            self.call_from_thread(self._failed, bubble, f"Tego pliku nie ma w przeglądzie: {target.name}")
            return
        text = ""
        try:
            from maya.extract import extract_text
            text = extract_text(item.src)
        except Exception:  # plik bez tekstu (np. skan): opis ręczny
            pass
        profile = load_profile()
        guess = review_guess(text, profile) if text.strip() else None
        party = (find_counterparty(text, profile) or "") if text else ""
        screen = ReviewScreen(
            item.src.name, f"Dlaczego tutaj: {item.reason}", " ".join(text.split())[:600],
            [(t, TYPE_LABELS.get(t, t)) for t in ROUTABLE], dict(SUBTYPES), guess if guess in ROUTABLE else None,
            party or ("Urząd Skarbowy" if guess == "pit" else ""), (find_document_date(text) or "") if text else "",
            needs_note=not text.strip(), is_me=profile.is_me, year=find_tax_year(text) if text else None)

        def show() -> None:
            """Okno opisu (wątek interfejsu)."""
            bubble.show(Text(f"Opisz plik: {clean(item.src.name)}", style="bold"))
            self.busy(False)
            self.push_screen(screen, lambda got: self._review_done(item, got))
        self.call_from_thread(show)

    def _review_list(self, bubble: MayaBubble, items) -> None:
        """Lista plików do przeglądu z powodem i przyciskami "Opisz" (pierwsze `REVIEW_BUTTONS`)."""
        self.busy(False)
        if not items:
            bubble.show(Text("Nic nie czeka na przegląd.", style=self.current_theme.primary))
            return
        shown = items[:REVIEW_BUTTONS]
        bubble.show(Text.assemble((f"Czeka na ręczny opis: {len(items)}. ", "bold"),
                                  ("Kliknij plik albo wybierz strzałkami i Enter.", "dim")))
        bubble.add_actions([(clean(it.src.name), f"/review @{it.src}") for it in shown],
                           hints=[it.reason for it in shown], listing=True)
        if len(items) > REVIEW_BUTTONS:
            bubble.mount(Static(Text(f"… i {len(items) - REVIEW_BUTTONS} kolejnych: /review @plik", style="dim")))

    def _review_done(self, item, got: dict | None) -> None:
        """Po oknie opisu: plan zapisu (z "Zapisz" jak przy wgrywaniu) albo plik zostaje na później (przy poprawce przed
        wgraniem: nic nie zostało zapisane)."""
        if got is None:
            self.maya_says(Text(f"{clean(item.src.name)} zostaje w przeglądzie na później." if item.status == "do_przegladu"
                                else "Anulowano. Nic nie zostało zapisane.", style="dim"))
            return
        bubble = self.maya_says(stages=((0.0, "Przygotowuję plan"),))
        self.busy(True)
        self._review_plan(item, got, bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _review_plan(self, item, got: dict, bubble: MayaBubble) -> None:
        """Plan dla ręcznie opisanego pliku (w wątku), potem okno planu."""
        try:
            planned = self.maya.manual(item, got["typ"], got["podtyp"], got["name"], got["data"], got["note"],
                                       got.get("year"))
        except Exception as e:
            self.call_from_thread(self._failed, bubble, f"Nie udało się przygotować planu: {e}")
            return
        self.call_from_thread(self._show_plan, bubble, [planned], [])

    # --- poprawka przed wgraniem ---
    def cmd_fix(self, rest: str) -> None:
        """"Popraw i wgraj" po /check: okno opisu wypełnione tym, co Maya rozpoznała; poprawiasz błędne pola, potem plan
        i "Zapisz" (zapis tylko po zgodzie, oryginał spoza archiwum zostaje na miejscu)."""
        path = parse_ref(rest)
        if path is None or not path.is_file():
            self.maya_says(Text(f"Nie ma takiego pliku: {clean(rest)}", style="red"))
            return
        bubble = self.maya_says(stages=((0.0, "Przygotowuję pola do poprawki"),))
        self.busy(True)
        self._fix(path, bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _fix(self, path: Path, bubble: MayaBubble) -> None:
        """W wątku: diagnoza (z pamięci po /check albo szybka, bez modelu), duplikat?, podpowiedzi do okna."""
        from maya import index as idx
        from maya.diagnoza import diagnose
        try:
            root = self.maya.require_root()
            d = self.diagnoses.get(path) or diagnose(path, None)
            existing = idx.known_hashes(self.maya.con).get(d.sha256)
        except Exception as e:
            self.call_from_thread(self._failed, bubble, f"Nie da się poprawić tego pliku: {e}")
            return
        if existing:
            self.call_from_thread(self._failed, bubble, f"Ten plik już jest w archiwum: {existing}")
            return
        decided = d.item.cls if d.item is not None and d.item.cls is not None else None
        guess = decided.typ if decided and decided.typ in ROUTABLE else review_guess(d.text, load_profile())
        party = d.found.get("kontrahent") or (d.item.card.kontrahent_nazwa if d.item is not None and d.item.card else "")
        inbox = (root / INBOX).resolve()
        item = Item(path, "poprawka", "ręczna poprawka przed wgraniem", d.sha256,
                    copy_only=not path.resolve().is_relative_to(inbox))
        screen = ReviewScreen(
            path.name, "Popraw pola, które Maya odczytała źle. Zapis dopiero po planie i „Zapisz”.",
            " ".join(d.text.split())[:600], [(t, TYPE_LABELS.get(t, t)) for t in ROUTABLE], dict(SUBTYPES),
            guess if guess in ROUTABLE else None, party or "", d.found.get("data dokumentu") or "",
            needs_note=not d.text.strip(), is_me=load_profile().is_me, subtype=decided.podtyp if decided else None,
            year=d.found.get("rok podatkowy"), title="Popraw przed wgraniem", cancel="Anuluj")

        def show() -> None:
            """Okno poprawki (wątek interfejsu)."""
            bubble.show(Text(f"Popraw pola: {clean(path.name)}", style="bold"))
            self.busy(False)
            self.push_screen(screen, lambda got: self._review_done(item, got))
        self.call_from_thread(show)

    # --- profil, indeks, OKF ---
    def cmd_me(self, rest: str) -> None:
        """/me: kim jesteś w dokumentach. `/me Imię Nazwisko` dodaje nazwę, `/me remove NAZWA` usuwa; lista z przyciskami.

        Maya wybiera jako kontrahenta stronę dokumentu, która NIE jest Tobą. Zapis lokalny (`~/.config/maya/ja.yaml`),
        same nazwy: nigdy PESEL-u, NIP-u ani numerów kont.
        """
        names = list(load_profile().names)
        rest = rest.strip()
        note = None
        if rest.lower().startswith(("remove ", "usun ", "usuń ")):
            target = rest.split(" ", 1)[1].strip()
            kept = [n for n in names if not same_name(n, target)]
            if len(kept) == len(names):
                note = Text(f"Nie ma takiej nazwy: {clean(target)}", style="red")
            else:
                save_profile(kept)
                names, note = kept, Text(f"Usunięto: {clean(target)}", style=self.current_theme.primary)
        elif rest:
            if any(same_name(n, rest) for n in names):
                note = Text("Ta nazwa już jest w profilu.", style="dim")
            else:
                names.append(rest)
                path = save_profile(names)
                note = Text(f"Dodano: {clean(rest)}. Zapisano lokalnie w {path} (tylko nazwy).", style=self.current_theme.primary)
        parts = [note] if note else []
        if names:
            parts.append(Text("Kim jesteś w dokumentach: " + ", ".join(clean(n) for n in names), style="bold"))
        else:
            parts.append(Text("Maya nie wie jeszcze, kim jesteś w dokumentach, więc przy dokumencie z dwiema stronami "
                              "(np. wykonawca i zamawiający) nie wybierze kontrahenta."))
        parts.append(Text("Dopisz swoją nazwę tak, jak występuje w dokumentach: /me Imię Nazwisko (albo nazwa firmy).",
                          style="dim"))
        bubble = self.maya_says(Group(*parts))
        if names:
            self.call_after_refresh(bubble.add_actions, [(f"Usuń: {clean(n)[:24]}", f"/me remove {n}") for n in names])

    def cmd_index(self) -> None:
        """/index: przebudowa indeksu wyszukiwania z kart (w wątku) i raport kart uszkodzonych lub bez pliku."""
        bubble = self.maya_says(stages=((0.0, "Przebudowuję indeks z kart"),))
        self.busy(True)
        self._index(bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _index(self, bubble: MayaBubble) -> None:
        """Przebudowa indeksu w wątku."""
        try:
            rep = self.maya.rebuild_index()
        except Exception as e:
            self.call_from_thread(self._failed, bubble, f"Nie udało się przebudować indeksu: {e}")
            return
        lines = [Text(f"Zaindeksowano dokumentów: {rep.indexed}.", style=f"bold {self.current_theme.primary}")]
        for label, names in (("Uszkodzone karty", rep.broken_cards), ("Karty bez pliku", rep.orphans)):
            if names:
                lines.append(Text(f"{label}: {', '.join(clean(n) for n in names)}"))

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu."""
            bubble.show(Group(*lines))
            self.busy(False)
            self.refresh_state()
        self.call_from_thread(show)

    def cmd_okf(self) -> None:
        """/okf: zgodność archiwum z formatem OKF v0.2 (tylko odczyt, w wątku): uwagi i werdykt."""
        bubble = self.maya_says(stages=((0.0, "Sprawdzam archiwum"),))
        self.busy(True)
        self._okf(bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _okf(self, bubble: MayaBubble) -> None:
        """Walidacja OKF w wątku."""
        try:
            issues = self.maya.validate_okf()
        except Exception as e:
            self.call_from_thread(self._failed, bubble, f"Nie udało się sprawdzić archiwum: {e}")
            return
        errors = [i for i in issues if i.level == "błąd"]
        parts = []
        if issues:
            table = Table.grid(padding=(0, 2))
            table.add_column(style="bold")
            table.add_column(style="dim")
            table.add_column()
            for i in issues[:OKF_ROWS]:
                table.add_row(Text(i.level), Text(clean(i.path)), Text(clean(i.message)))
            parts += [Text(f"Uwagi: {len(errors)} błędów, {len(issues) - len(errors)} ostrzeżeń", style="bold"), table]
            if len(issues) > OKF_ROWS:
                parts.append(Text(f"… i {len(issues) - OKF_ROWS} kolejnych (pełna lista: python -m maya.okf check)", style="dim"))
        parts.append(Text("Archiwum jest zgodne z OKF v0.2." if not errors else f"Archiwum jest niezgodne z OKF: {len(errors)} błędów.",
                          style=f"bold {self.current_theme.primary}" if not errors else "bold red"))

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu."""
            bubble.show(Group(*parts))
            self.busy(False)
        self.call_from_thread(show)

    # --- ścieżka archiwum ---
    def cmd_path(self, rest: str) -> None:
        """/path: gdzie jest archiwum i czy Maya je widzi; `/path @folder` albo okno wyboru ustawia nowe miejsce;
        `/path create @folder` zakłada strukturę archiwum w pustym folderze (po kliknięciu, nic nie nadpisuje)."""
        words = rest.strip().split(" ", 1)
        if words[0].lower() in ("create", "zaloz", "załóż") and len(words) > 1:
            target = parse_ref(words[1])
            if target is not None:
                self._set_archive(target, create=True)
            return
        if words[0].lower() in ("choose", "wybierz"):
            self.push_screen(PickPathScreen("Wskaż folder archiwum", start_folder(self.home), folders=True, home=self.home),
                             lambda path: self._set_archive(path) if path else self.maya_says(Text("Anulowano.", style="dim")))
            return
        target = parse_ref(rest)
        if target is not None:
            self._set_archive(target)
            return
        if self.maya.root:
            docs = self.last_status.docs if self.last_status else 0
            info = Text.assemble(("✓ ", self.current_theme.primary), ("Archiwum: ", "bold"), (clean(str(self.maya.root)), ""),
                                 (f"  · {documents_label(docs)}", "dim"))
        else:
            info = Group(Text.assemble(("✗ ", "red"), ("Nie widzę Twojego archiwum.", "bold")),
                         Text(clean(self.maya.root_error or ""), style="dim"),
                         Text("Jeśli to pendrive albo dysk sieciowy, podłącz go. Możesz też wskazać inne miejsce."))
        bubble = self.maya_says(info)
        self.call_after_refresh(bubble.add_actions, [("Wskaż folder archiwum", "/path choose")])

    def _set_archive(self, path: Path, create: bool = False) -> None:
        """Nowe miejsce archiwum: sprawdzenie, (na życzenie) założenie struktury, przełączenie i zapis w konfiguracji."""
        path = path.expanduser()
        if create and not path.exists():
            path.mkdir(parents=True)  # tylko nowy, pusty folder (np. proponowany przy pierwszym uruchomieniu)
        if not path.is_dir():
            self.maya_says(Text(f"Nie ma takiego folderu: {clean(str(path))}", style="red"))
            return
        if not create and not (path / "ZASADY.md").is_file():
            bubble = self.maya_says(Group(
                Text(f"{clean(str(path))} nie wygląda na archiwum Mayi (brak ZASADY.md)."),
                Text("Mogę założyć tu archiwum: foldery na dokumenty i ZASADY.md. Nic nie zostanie usunięte ani nadpisane.",
                     style="dim")))
            self.call_after_refresh(bubble.add_actions, [("Załóż archiwum tutaj", f"/path create @{path}")])
            return
        bubble = self.maya_says(stages=((0.0, "Przełączam archiwum i przebudowuję indeks"),))
        self.busy(True)
        self._switch_archive(path, create, bubble)

    @work(thread=True, group="ops", exit_on_error=False)
    def _switch_archive(self, path: Path, create: bool, bubble: MayaBubble) -> None:
        """W wątku: (opcjonalnie) struktura archiwum, przełączenie, indeks, zapis ścieżki w konfiguracji."""
        from maya.config import save_archive_path
        from maya.init_archive import apply_plan, plan_init
        try:
            created = 0
            if create:
                actions = [a for a in plan_init(path) if a.kind != "skip"]
                apply_plan(path, actions)
                created = len(actions)
            docs = self.maya.use_archive(path)
            saved = save_archive_path(path)
        except Exception as e:
            self.call_from_thread(self._failed, bubble, f"Nie udało się przełączyć archiwum: {e}")
            return
        lines = [Text.assemble(("✓ ", self.current_theme.primary), ("Archiwum: ", "bold"), (clean(str(path)), ""), (f"  · {documents_label(docs)}", "dim"))]
        if created:
            lines.append(Text(f"Założono strukturę archiwum ({created} pozycji).", style=self.current_theme.primary))
        lines.append(Text(f"Zapamiętane na tym komputerze ({clean(str(saved))}).", style="dim"))

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu; w pierwszym uruchomieniu (pusty profil) od razu pytanie o imię."""
            bubble.show(Group(*lines))
            self.busy(False)
            self.refresh_state()
            if self.onboarding_shown and not load_profile().names:
                self.ask_who_you_are()
        self.call_from_thread(show)

    # --- tryb rozmowy ---
    def cmd_mode(self, rest: str) -> None:
        """/mode [rozmowa|zapytania]: przełącza między pytaniami do archiwum a rozmową z modelem (bez archiwum)."""
        pick = {"chat": "rozmowa", "documents": "zapytania", "docs": "zapytania"}.get(rest.strip().lower(), rest.strip().lower())
        pick = pick or ("zapytania" if self.chat_mode else "rozmowa")
        if pick not in ("rozmowa", "zapytania"):
            self.maya_says(Text(f"Nie znam trybu {clean(pick)}. Dostępne: chat, documents."))
            return
        if pick == "rozmowa" and self.conversation is None:
            self.maya_says(Text("Rozmowa wymaga modelu, a Maya działa bez niego (--no-model)."))
            return
        self.chat_mode = pick == "rozmowa"
        prompt = self.query_one("#prompt", Input)
        prompt.placeholder = CHAT_PLACEHOLDER if self.chat_mode else PLACEHOLDER
        brand = self.query_one("#brand", Static)
        brand.update(Text.assemble(f"{DIAMOND} ", ("maya", "bold"),
                                   (" · rozmowa z modelem" if self.chat_mode else " · asystentka dokumentów", "dim")))
        accent = self.current_theme.primary  # kolor motywu zamiast żółtego i zielonego
        if self.chat_mode:
            self.maya_says(Text.assemble(("Tryb rozmowy. ", f"bold {accent}"),
                                         "Model NIE widzi archiwum i może się mylić; nie traktuj jego odpowiedzi jak faktów. ",
                                         ("/mode wraca do pytań o dokumenty.", "dim")))
        else:
            if self.conversation:
                self.conversation.reset()
            self.maya_says(Text.assemble(("Tryb pytań. ", f"bold {accent}"),
                                         "Odpowiedzi tylko z kart archiwum, ze źródłem; gdy archiwum czegoś nie ma: nie wiem."))

    def converse(self, text: str) -> None:
        """Rozmowa: dymek użytkownika, wypowiedź Mayi z animacją do pierwszego słowa, potem tekst pisany na żywo."""
        self.user_says(text)
        bubble = self.maya_says(stages=CHAT_STAGES)
        self.busy(True)
        self._converse(text, bubble)

    @work(thread=True, exclusive=True, group="ask", exit_on_error=False)
    def _converse(self, text: str, bubble: MayaBubble) -> None:
        """Wysyła wiadomość z historią rozmowy; fragmenty odpowiedzi trafiają do dymka na bieżąco."""
        started = time.monotonic()
        try:
            self.conversation.send(text, on_text=lambda piece: self.call_from_thread(bubble.stream, piece))
        except Exception as e:  # błąd modelu nie zamyka Mayi
            self.call_from_thread(self._failed, bubble, f"Model nie odpowiedział: {e}")
            return

        def show() -> None:
            """Koniec pisania (wątek interfejsu)."""
            bubble.end_stream(time.monotonic() - started)
            self.busy(False)
        self.call_from_thread(show)

    # --- pytania ---
    def ask(self, question: str) -> None:
        """Dymek użytkownika, wypowiedź Mayi w stanie "myślę" i odpowiadanie w wątku (pole zablokowane do odpowiedzi)."""
        self.user_says(question)
        bubble = self.maya_says()
        self.busy(True)
        self.answer(question, bubble)

    @work(thread=True, exclusive=True, group="ask", exit_on_error=False)
    def answer(self, question: str, bubble: MayaBubble) -> None:
        """Pytanie do archiwum w wątku; wynik (albo błąd) wraca do wątku interfejsu."""
        try:
            ans = self.maya.ask_full(question)
        except Exception as e:  # błąd jednego pytania nie może zamknąć Mayi
            self.call_from_thread(self._failed, bubble, f"Coś poszło nie tak: {type(e).__name__}: {e}")
            return

        def show() -> None:
            """Aktualizacja ekranu w wątku interfejsu (wołana przez `call_from_thread`)."""
            bubble.show_answer(ans, self.maya.root, self.today())
            self.busy(False)
        self.call_from_thread(show)

    def open_document(self, path: Path) -> None:
        """Otwiera źródło w domyślnym programie systemu z powiadomieniem (błąd = powiadomienie, nie wyjątek)."""
        try:
            self.opener(path)
            self.notify(f"Otwieram {clean(path.name)}", title="Źródło", markup=False)  # nazwa pliku to dane, nie znaczniki
        except OSError as e:
            self.notify(f"Nie udało się otworzyć {clean(path.name)}: {e}", severity="error", markup=False)

    # --- akcje (skróty i paleta) ---
    def action_open_commands(self) -> None:
        """Ctrl+P: menu komend z objaśnieniami (wstawia `/` do pola)."""
        prompt = self.query_one("#prompt", Input)
        prompt.value = "/"
        prompt.cursor_position = 1
        prompt.focus()

    def action_pick_theme(self) -> None:
        """/theme: okno z listą motywów; strzałki od razu przełączają kolory, Enter zostawia, Esc przywraca poprzedni."""
        before = self.theme
        themes = [(name, label, primary) for name, (primary, _, label) in MAYA_THEMES.items()]

        def preview(name: str) -> None:
            """Podgląd: motyw całej aplikacji na żywo."""
            self.theme = name

        def done(name: str | None) -> None:
            """Po zamknięciu okna: wybrany motyw albo powrót do poprzedniego."""
            self.theme = name or before
            if name and name != before:
                self.notify(f"Motyw: {MAYA_THEMES[name][2]}", timeout=2)
        self.push_screen(ThemeScreen(themes, before, preview), done)

    def action_next_theme(self) -> None:
        """Następny motyw Mayi z `THEMES` (Ctrl+T, /theme), z powiadomieniem o polskiej nazwie."""
        current = THEMES.index(self.theme) if self.theme in THEMES else -1
        self.theme = THEMES[(current + 1) % len(THEMES)]
        self.notify(f"Motyw: {MAYA_THEMES[self.theme][2]}", timeout=2)

    def action_clear(self) -> None:
        """Czyści rozmowę i przywraca ekran powitalny (Ctrl+L, /clear); w trybie rozmowy model zapomina też jej historię."""
        if self.conversation:
            self.conversation.reset()
        chat = self.query_one("#chat", VerticalScroll)
        chat.remove_children()
        chat.mount(self._welcome())

    def action_help(self) -> None:
        """Pomoc w rozmowie (/help): o co pytać, komendy po `/`, pliki po `@` i skróty."""
        commands = Table.grid(padding=(0, 2))
        commands.add_column(style="bold")
        commands.add_column(style="dim")
        for c in COMMANDS:
            commands.add_row(c.name, c.short + (f" ({c.key})" if c.key else ""))
        self.maya_says(Group(
            Text.assemble(("Ask about your documents in plain words. ", "bold"),
                          "Maya points to the document and answers from its card; when the archive has no answer, it says "
                          "I don't know.\n"),
            Text("Commands (type \"/\", then arrows, Tab or Enter):", style="bold"), commands,
            Text.assemble(("\nFiles: ", "bold"), "type \"@\" and pick folders with the arrows; a bare @file asks what to do "
                          "with it.\n",
                          ("Shortcuts: ", "bold"), "Ctrl+P commands · Ctrl+T theme · Ctrl+L clear · Ctrl+Q exit · click a source "
                          "to open the file"),
        ))

def run_tui(maya: Maya) -> int:
    """Uruchamia interfejs Mayi i zwraca kod wyjścia 0."""
    MayaApp(maya).run()
    return 0
