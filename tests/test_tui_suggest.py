"""Podpowiedzi w polu widoku pełnoekranowego (`maya/tui_suggest.py`): komendy po `/`, pliki i foldery po `@`."""

from pathlib import Path

import pytest

from maya.tui_suggest import COMMANDS, parse_ref, split_command, suggest


@pytest.fixture
def home(tmp_path):
    """Katalog domowy z Pobranymi (plik i podfolder), plikiem ukrytym i Dokumentami."""
    (tmp_path / "Pobrane" / "faktury").mkdir(parents=True)
    (tmp_path / "Pobrane" / "umowa telefon.pdf").write_text("x")
    (tmp_path / "Pobrane" / ".ukryty").write_text("x")
    (tmp_path / "Dokumenty").mkdir()
    return tmp_path


def test_slash_lists_all_commands_with_descriptions():
    """Samo `/` pokazuje wszystkie komendy z opisami; wybór wstawia nazwę ze spacją."""
    got = suggest("/")
    assert [s.label for s in got] == [c.name for c in COMMANDS] and all(s.help and s.command for s in got)
    assert got[0].value == "/upload "


def test_slash_filters_by_prefix_without_polish_letters():
    """`/cl` daje m.in. "clear", `/EX` "exit", `/CHE` (wielkie litery) "check"; po spacji podpowiedzi komend znikają."""
    assert "/clear" in {s.label for s in suggest("/cl")} and "/exit" in {s.label for s in suggest("/EX")}
    assert "/check" in [s.label for s in suggest("/CHE")]
    assert suggest("/check ") == [] and suggest("zwykłe pytanie") == []


def test_at_alone_offers_shortcut_folders(home):
    """Samo `@` podpowiada istniejące foldery-skróty (Pobrane, Dokumenty) i katalog domowy."""
    got = suggest("/upload @", home=home)
    assert [s.label for s in got] == ["~/Pobrane/", "~/Dokumenty/", "~/"] and all(s.is_dir for s in got)
    assert got[0].value == "/upload @~/Pobrane/"


def test_at_completes_inside_a_folder_dirs_first_without_hidden(home):
    """W folderze: najpierw foldery, potem pliki, bez ukrytych; `~` to katalog domowy aplikacji, a wartość zachowuje to,
    co wpisał użytkownik."""
    got = suggest("/check @~/Pobrane/", home=home)
    assert [(s.label, s.is_dir) for s in got] == [("faktury/", True), ("umowa telefon.pdf", False)]
    assert got[1].value == "/check @~/Pobrane/umowa telefon.pdf"
    assert [s.label for s in suggest("/check @~/Pobrane/um", home=home)] == ["umowa telefon.pdf"]
    assert [s.label for s in suggest("/check @~/Pobrane/.", home=home)] == [".ukryty"]


def test_at_with_missing_folder_gives_nothing(home):
    """Nieistniejący folder: brak podpowiedzi (bez błędu)."""
    assert suggest("@/nie/ma/takiego/", home=home) == []


def test_split_command_and_parse_ref():
    """Komenda z aliasem polskim; ścieżka po `@` ze spacjami, cudzysłowami i `~`."""
    assert split_command("/Wyczyść") == ("/clear", "")
    assert split_command("/check @~/Pobrane/umowa telefon.pdf") == ("/check", "@~/Pobrane/umowa telefon.pdf")
    assert parse_ref("@'/tmp/a b.pdf'") == Path("/tmp/a b.pdf")
    assert parse_ref("@~/x.pdf") == Path("~/x.pdf").expanduser()
    assert parse_ref("bez małpy") is None


def test_slash_finds_commands_by_what_they_do_in_a_fixed_order():
    """D-53: nie trzeba znać nazw: `/counterparty` znajduje `/me`, `/arch` komendy o archiwum; komendy są zawsze w tej samej
    kolejności (jak w `COMMANDS`), także po filtrowaniu (Kacper: "komendy zostają zawsze w tym samym miejscu")."""
    order = [c.name for c in COMMANDS]
    assert [s.label for s in suggest("/counterparty")] == ["/me"]
    arch = [s.label for s in suggest("/arch")]
    assert {"/review", "/index", "/okf", "/status"} <= set(arch) and arch == sorted(arch, key=order.index)
    assert [s.label for s in suggest("/")] == order and [s.label for s in suggest("/")] == [s.label for s in suggest("/")]


def test_every_command_has_explanation_and_example():
    """Panel objaśnia każdą komendę: krótki opis, dłuższe objaśnienie i przykład."""
    assert all(c.short and len(c.about) > 40 and c.example.startswith(c.name) for c in COMMANDS)
