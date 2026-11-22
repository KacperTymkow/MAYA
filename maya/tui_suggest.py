"""Podpowiedzi w polu pytania widoku pełnoekranowego: komendy po `/` i pliki lub foldery po `@` (czysta logika, bez Textual).

`suggest(tekst)` zwraca listę `Suggestion`: co pokazać w menu nad polem i jaką wartość wstawić do pola po wyborze.
Ścieżki są podpowiadane od skrótów (Pobrane, Dokumenty, Pulpit, katalog domowy), a potem folder po folderze. Pliki i
foldery ukryte (z kropką) są pomijane, chyba że użytkownik sam zaczął nazwę od kropki.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from maya.text import fold

@dataclass(frozen=True)
class Command:
    """Komenda Mayi do menu po `/` (panel z opisem, D-53): nazwa, krótki opis na liście, objaśnienie w panelu, przykład,
    podpowiedź argumentu i skrót klawiszowy."""

    name: str  # np. "/me"
    short: str  # krótki opis na liście (i w palecie Ctrl+P)
    about: str  # objaśnienie w panelu obok listy, dla kogoś, kto nie zna Mayi
    example: str = ""  # przykład użycia
    arg: str = ""  # podpowiedź argumentu, np. "imię nazwisko"
    key: str = ""  # skrót klawiszowy, np. "Ctrl+T"


COMMANDS = (  # Maya's commands in menu order (names and descriptions in English, D-59).
    Command("/upload", "add a file or folder to the archive",
            "Pick a file or a whole folder in a window with the folder tree. Maya recognises the document type, the other "
            "party and the date, gives the file a clear name and proposes a folder. Before anything is saved you see the "
            "plan; nothing is written until you press Save, and your originals stay where they are.",
            "/upload @~/Downloads/invoice.pdf", "@file or @folder"),
    Command("/check", "see what Maya would do with a file (saves nothing)",
            "Shows step by step how Maya reads and recognises a file: text, rules, model, fields, tags and the folder it "
            "would go to. Nothing is added to the archive. Useful before uploading; from there you can also fix the "
            "recognised fields and upload.", "/check @~/Downloads/contract.pdf", "@file"),
    Command("/review", "files to describe by hand",
            "Files Maya was not sure about, or could not read (for example scans), wait in the archive inbox. Here you "
            "describe them yourself: type, other party, date. Maya suggests the type; nothing is saved until you press "
            "Save.", "/review"),
    Command("/me", "who you are in your documents",
            "Tells Maya who you are in your documents: your name or company, as it appears in them. On invoices and "
            "contracts Maya then picks the other side as the counterparty and recognises your own bills as income. "
            "Stored only on this computer.", "/me Jan Kowalski", "your name"),
    Command("/mode", "documents ⇄ chat with the model",
            "Switches between questions about your documents (answers only from the archive, with the source) and a free "
            "chat with the model, which does NOT see the archive and can be wrong.", "/mode chat", "chat | documents"),
    Command("/path", "where your archive is",
            "Shows where Maya looks for your archive and whether it can see it. If the archive is on a USB drive or a "
            "network disk that is not connected, Maya cannot see it: connect it or point Maya to another place. The chosen "
            "path is remembered on this computer; in an empty folder Maya can set up a new archive.",
            "/path @~/Documents/Archive", "@folder"),
    Command("/status", "archive, documents, model",
            "Where the archive is, how many documents it has, how many files wait in the inbox and whether the local "
            "model is running.", "/status"),
    Command("/help", "what to ask, commands and shortcuts",
            "In short: what you can ask Maya, which commands there are and the keyboard shortcuts.", "/help"),
    Command("/theme", "choose colours with a live preview",
            "Opens the list of Maya's colour themes. Moving through the list shows right away how the chat looks in each "
            "theme; Enter keeps the one you chose, Esc goes back. Ctrl+T switches themes one by one without the list.",
            "/theme", key="Ctrl+T"),
    Command("/clear", "clean chat",
            "Clears the chat and goes back to the start screen. In chat mode the model also forgets earlier messages. "
            "Your archive and documents stay untouched.", "/clear", key="Ctrl+L"),
    Command("/index", "rebuild the search index",
            "Rebuilds the local search index from the document cards in your archive. Useful when results look out of "
            "date or cards were edited by hand. Documents are not changed.", "/index"),
    Command("/okf", "check cards against the OKF format",
            "Checks whether the document cards in your archive follow the OKF v0.2 format (Open Knowledge Format). Read "
            "only: shows errors and warnings.", "/okf"),
    Command("/exit", "close Maya", "Closes Maya. Nothing is written on exit; your archive and documents stay as they are.",
            "/exit", key="Ctrl+Q"),
)
# Other spellings of commands -> command name: the earlier Polish names (with and without Polish letters) keep working.
ALIASES = {"/wgraj": "/upload", "/sprawdz": "/check", "/sprawdź": "/check", "/przeglad": "/review", "/przegląd": "/review",
           "/ja": "/me", "/tryb": "/mode", "/pomoc": "/help", "/motyw": "/theme", "/wyczysc": "/clear", "/wyczyść": "/clear",
           "/indeks": "/index", "/wyjdz": "/exit", "/wyjdź": "/exit", "/popraw": "/fix", "/quit": "/exit",
           "/sciezka": "/path", "/ścieżka": "/path"}
SHORTCUTS = ("Pobrane", "Downloads", "Dokumenty", "Documents", "Pulpit", "Desktop")  # Foldery podpowiadane po samym `@`.
_MENTION = re.compile(r"@([^@]*)$")  # Ostatnie `@…` w tekście (to, co użytkownik właśnie wpisuje).


@dataclass(frozen=True)
class Suggestion:
    """Pozycja menu podpowiedzi: `value` trafia do pola po wyborze, `label` i `help` są pokazywane."""

    value: str  # pełna nowa zawartość pola po wyborze
    label: str  # co widać w menu (nazwa komendy albo pliku)
    help: str = ""  # opis (komendy) albo rodzaj (folder, plik)
    is_dir: bool = False  # folder: po wyborze menu podpowiada jego zawartość
    command: Command | None = None  # komenda (panel z opisem); None dla plików i folderów


def split_command(text: str) -> tuple[str, str]:
    """`/check @plik` -> ("/check", "@plik"); nazwa małymi literami, inne pisownie zamienione (`ALIASES`)."""
    name, _, rest = text.strip().partition(" ")
    name = name.lower()
    return ALIASES.get(name, name), rest.strip()


def parse_ref(rest: str) -> Path | None:
    """Ścieżka z `@…` w argumentach komendy (wszystko po `@` do końca, bez cudzysłowów, z `~`); None bez `@`."""
    m = re.search(r"@(.+)$", rest)
    if not m:
        return None
    return Path(m.group(1).strip().strip("'\"")).expanduser()


def _commands(text: str) -> list[Suggestion]:
    """Komendy pasujące do wpisanego tekstu po nazwie albo po opisie (wpisujesz, co chcesz zrobić, np. "/arch"), bez
    polskich znaków i wielkości liter. Kolejność zawsze ta sama co w `COMMANDS` (komendy nie przeskakują)."""
    typed = fold(text).lstrip("/")
    return [Suggestion(f"{c.name} ", c.name, c.short, command=c) for c in COMMANDS
            if fold(c.name).lstrip("/").startswith(typed) or typed in fold(f"{c.short} {c.about}")]


def _paths(before: str, partial: str, home: Path, limit: int) -> list[Suggestion]:
    """Pliki i foldery pasujące do `partial` (to, co po `@`); `before` to tekst przed `@`."""
    if not partial:
        dirs = [home / name for name in SHORTCUTS if (home / name).is_dir()] + [home]
        return [Suggestion(f"{before}@~/{d.relative_to(home).as_posix() + '/' if d != home else ''}",
                           f"~/{d.relative_to(home).as_posix()}/" if d != home else "~/", "folder", True) for d in dirs]
    cut = partial.rfind("/") + 1  # podział na surowym tekście: `Path` zjadłby końcowe "." ("Pobrane/." -> "Pobrane")
    shown, prefix = partial[:cut], partial[cut:]  # folder tak, jak go wpisał użytkownik (np. z `~`), i początek nazwy
    folder = Path(str(home) + shown[1:] if shown.startswith("~") else (shown or "."))  # `~` = katalog domowy aplikacji
    if not folder.is_dir():
        return []
    try:
        entries = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), fold(p.name)))
    except OSError:
        return []
    out = []
    for entry in entries:
        if entry.name.startswith(".") and not prefix.startswith("."):
            continue
        if not fold(entry.name).startswith(fold(prefix)):
            continue
        is_dir = entry.is_dir()
        name = entry.name + ("/" if is_dir else "")
        out.append(Suggestion(f"{before}@{shown}{name}", name, "folder" if is_dir else "plik", is_dir))
        if len(out) >= limit:
            break
    return out


def suggest(text: str, home: Path | None = None, limit: int = 30) -> list[Suggestion]:
    """Podpowiedzi dla aktualnej zawartości pola: komendy (tekst zaczyna się od `/`, bez spacji) albo ścieżki (po `@`)."""
    if text.startswith("/") and " " not in text:
        return _commands(text)
    m = _MENTION.search(text)
    if m:
        return _paths(text[: m.start()], m.group(1), home or Path.home(), limit)
    return []
