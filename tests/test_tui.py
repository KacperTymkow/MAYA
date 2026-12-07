"""Widok pełnoekranowy (`maya --tui`, Textual): powitanie, pytania, dymki, źródła, menu `/` i `@`, komendy, wgrywanie
z oknem wyboru i planem, diagnoza pliku, motywy.

Aplikacja działa w trybie bez ekranu (`run_test`) z atrapą warstwy usług, więc testy nie potrzebują archiwum ani modelu.
"""

import asyncio
import io
from datetime import date
from pathlib import Path

from rich.text import Text
from textual.widgets import Button

from maya.ask import Answer
from maya.classify import Classification
from maya.index import Hit
from maya.ingest import Item
from maya.service import CommitReport, Status
from maya.tui import (MAYA_THEMES, THEMES, MayaApp, MayaBubble, SourceLink, UserBubble, boot_text, documents_label,
                      logo_pixels, search_frame, stage)
from maya.tui_screens import PickPathScreen, PlanScreen, SelectFilesScreen
from maya.tui_suggest import COMMANDS

POLISA = Hit("05_Ubezpieczenia/auto/p.pdf", "Polisa auto, PZU S.A., 2026-04-20", ["auto"], "polisa", "pzu", "2026-04-20", "", "",
             -3.0, "PZU S.A.", "2027-04-30", "auto")


class FakeMaya:
    """Atrapa warstwy usług: stały stan, odpowiedź, plan i zapis; zapamiętuje pytania, planowane pliki i zapisy."""

    def __init__(self, root: Path, answer: Answer | Exception = Answer([], "")):
        """`answer`: odpowiedź zwracana na każde pytanie albo wyjątek do rzucenia."""
        self.root, self.root_error, self.llm, self.answer = root, None, None, answer
        self.questions, self.planned, self.committed = [], [], []

    def status(self) -> Status:
        """Stały stan: archiwum, 3 dokumenty, model niedostępny."""
        return Status(self.root, None, 3, 0, "(bez modelu)", False)

    def ask_full(self, question: str) -> Answer:
        """Zwraca zadaną odpowiedź (albo rzuca zadany wyjątek)."""
        self.questions.append(question)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def plan(self, paths):
        """Plan: każdy plik jako nowy dokument w 08_Zakupy (kopia spoza archiwum)."""
        self.planned.append(list(paths))
        items = [Item(p, "nowy", sha256="a" * 64, cls=Classification("zakup", None, 1.0, "regula"),
                      target_rel=f"08_Zakupy/2025/{p.name}", copy_only=True) for p in paths]
        return items, []

    def commit(self, items):
        """Zapis: zapamiętuje pozycje, zwraca raport z zapisanymi ścieżkami."""
        self.committed.append(items)
        return CommitReport(written=[i.target_rel for i in items])


def run(app: MayaApp, scenario) -> None:
    """Uruchamia aplikację bez ekranu i wykonuje `scenario(app, pilot)` (korutynę)."""
    async def main():
        async with app.run_test(size=(110, 40)) as pilot:
            await pilot.pause(0.2)
            await app.workers.wait_for_complete()
            await scenario(app, pilot)
    asyncio.run(main())


async def settle(app, pilot) -> None:
    """Czeka na zakończenie pracy w wątkach i odświeżenie ekranu."""
    await pilot.pause(0.05)
    await app.workers.wait_for_complete()
    await pilot.pause(0.2)


def text_of(widget) -> str:
    """Tekst widżetu `Static` jako zwykły tekst (także tabele i grupy Rich), do asercji."""
    from rich.console import Console
    console = Console(width=200, record=True, file=io.StringIO())  # nie plik: na Windowsie miałby kodowanie cp1252
    console.print(widget.content)
    return console.export_text()


def last_maya(app) -> str:
    """Treść ostatniej wypowiedzi Mayi."""
    return text_of(app.query(MayaBubble).last().query_one(".body"))


def make(tmp_path, answer=Answer([], ""), opened=None) -> tuple[MayaApp, FakeMaya]:
    """Aplikacja z atrapą usług, stałą datą, katalogiem domowym w tmp i rejestrem otwartych plików."""
    home = tmp_path / "dom"
    (home / "Pobrane").mkdir(parents=True)
    maya = FakeMaya(tmp_path / "archiwum", answer)
    app = MayaApp(maya, today=lambda: date(2026, 11, 5), opener=(opened.append if opened is not None else lambda p: None),
                  home=home)
    return app, maya


async def type_text(pilot, text: str) -> None:
    """Wpisuje tekst w pole pytania (znak po znaku, jak użytkownik)."""
    await pilot.click("#prompt")
    await pilot.press(*text)


def test_welcome_screen_with_suggestions_and_maya_theme(tmp_path):
    """Start: motyw "maya", ekran powitalny z przykładowymi pytaniami, pasek stanu z liczbą dokumentów, fokus w polu pytania."""
    async def scenario(app, pilot):
        assert app.theme == "maya" and app.query("#welcome") and len(app.query("#suggestions Button")) == 4
        assert "3 dok." in text_of(app.query_one("#state")) and app.focused.id == "prompt"
    run(make(tmp_path)[0], scenario)


def test_five_maya_themes_on_graphite_with_mint_default(tmp_path):
    """D-49, D-55: pięć motywów Mayi na wspólnej grafitowej bazie, domyślny "maya" z miętą; Ctrl+T przechodzi tylko po nich,
    a ekran powitalny pokazuje logo ze znaków (cztery romby), a nie napis MAYA."""
    async def scenario(app, pilot):
        assert THEMES == tuple(MAYA_THEMES) and len(THEMES) == 5
        assert app.current_theme.primary.upper() == "#A6E8C2" and app.current_theme.background.upper() == "#111214"
        assert {app.get_theme(name).background.upper() for name in THEMES} == {"#111214"}
        assert "▀" in text_of(app.query_one("#logo")) and text_of(app.query_one("#logo-name")).strip() == "maya"
        boot = text_of(app.query_one("#boot"))
        assert "Sprawdzam archiwum i model" in boot and "✓ archiwum: archiwum · 3 dokumenty" in boot and "bez modelu" in boot
    run(make(tmp_path)[0], scenario)


def test_logo_is_four_tiles_like_the_website_logo():
    """Logo B z półbloków: symetryczne w poziomie i pionie, przerwa w środku, cztery osobne kafelki (jak SVG na stronie),
    gradient od jasnej mięty u góry do zieleni archiwum na dole."""
    px = logo_pixels()
    filled = [[p is not None for p in row] for row in px]
    assert filled == [row[::-1] for row in filled] and filled == filled[::-1] and len(px) % 2 == 0
    mid_r, mid_c = len(px) // 2, len(px[0]) // 2
    assert not filled[mid_r][mid_c] and not filled[mid_r - 1][mid_c - 1]
    seen, parts = set(), 0
    for r, row in enumerate(filled):  # spójne składowe (sąsiedztwo 4-kierunkowe)
        for c, on in enumerate(row):
            if on and (r, c) not in seen:
                parts += 1
                stack = [(r, c)]
                while stack:
                    y, x = stack.pop()
                    if (y, x) in seen or not (0 <= y < len(px) and 0 <= x < len(row)) or not filled[y][x]:
                        continue
                    seen.add((y, x))
                    stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    assert parts == 4
    top = min(p for p in px[0] if p is not None)
    bottom = max(p for p in px[-1] if p is not None) if any(px[-1]) else max(p for p in px[-2] if p is not None)
    assert top < bottom


def test_boot_lines_and_document_count_in_polish():
    """Linie startowe: przed sprawdzeniem samo "Sprawdzam…"; potem ✓ archiwum z liczbą dokumentów i ✓/✗ model; polska
    odmiana liczby dokumentów."""
    assert boot_text(None).plain == "Sprawdzam archiwum i model…"
    up = boot_text(Status(Path("/a/arch"), None, 22, 0, "bielik", True)).plain
    assert "✓ archiwum: arch · 22 dokumenty" in up and "✓ model lokalny gotowy" in up
    down = boot_text(Status(None, "brak dysku", 0, 0, "bielik", False)).plain
    assert "✗ Nie widzę Twojego archiwum. Sprawdź, gdzie wskazuje /path" in down
    assert "✗ model nie odpowiada: uruchom ollama serve" in down
    assert [documents_label(n) for n in (1, 3, 5, 12, 22, 112)] == [
        "1 dokument", "3 dokumenty", "5 dokumentów", "12 dokumentów", "22 dokumenty", "112 dokumentów"]


def test_search_animation_moves_one_lit_tile():
    """Animacja "szukam": cztery kafelki, świeci dokładnie jeden, a światło przesuwa się z każdą klatką i wraca na początek."""
    frames = [search_frame(n).plain for n in range(5)]
    assert frames[0] == "◆ ◇ ◇ ◇" and frames[1] == "◇ ◆ ◇ ◇" and frames[3] == "◇ ◇ ◇ ◆" and frames[4] == frames[0]
    assert all(f.count("◆") == 1 for f in frames)


def test_question_shows_rounded_bubbles_answer_and_one_clickable_source(tmp_path):
    """Pytanie: zaokrąglone dymki z podpisami "Ty" i "◆ Maya", odpowiedź z kodu i jedno źródło; klik otwiera plik z archiwum."""
    opened = []
    app, maya = make(tmp_path, Answer([POLISA], "Tak, twoja polisa na auto (PZU S.A.) jest ważna do 30 kwietnia 2027 r.",
                                      None, by_code=True), opened)

    async def scenario(app, pilot):
        await type_text(pilot, "Czy polisa OC jest ważna?")
        await pilot.press("enter")
        await settle(app, pilot)
        assert maya.questions == ["Czy polisa OC jest ważna?"] and not app.query("#welcome")
        user = app.query_one(UserBubble)
        assert "Czy polisa OC jest ważna?" in text_of(user.query_one(".fill")) and user.border_title == "Ty"
        bubble = app.query_one(MayaBubble)
        assert bubble.border_title == "◆ Maya" and "ważna do 30 kwietnia 2027" in last_maya(app)
        assert app.screen.get_style_at  # ekran działa
        links = app.query(SourceLink)
        assert len(links) == 1 and links[0].path == tmp_path / "archiwum/05_Ubezpieczenia/auto/p.pdf"
        await pilot.click(SourceLink)
        assert opened == [tmp_path / "archiwum/05_Ubezpieczenia/auto/p.pdf"]
        assert any("Otwieram p.pdf" in str(n.message) for n in app._notifications)
        assert app.query_one("#prompt").value == "" and not app.query_one("#prompt").disabled
    run(app, scenario)


def test_slash_opens_command_menu_and_tab_inserts_the_command(tmp_path):
    """`/` pokazuje menu komend; strzałka w dół i Tab wstawiają drugą komendę do pola."""
    async def scenario(app, pilot):
        await type_text(pilot, "/")
        box = app.query_one("#menu-box")
        assert box.has_class("visible") and box.has_class("commands") and len(app.menu_items) == len(COMMANDS)
        await pilot.press("down", "tab")
        assert app.query_one("#prompt").value == "/check "
    run(make(tmp_path)[0], scenario)


def test_command_panel_explains_highlighted_command_and_enter_runs_it(tmp_path):
    """D-53: panel obok listy objaśnia podświetloną komendę (opis, przykład, stan "teraz"); Enter uruchamia ją od razu,
    w rozmowie zostaje mała linia `› /komenda` zamiast dymka; komendy-akcje (/theme) nie zostawiają śladu."""
    async def scenario(app, pilot):
        await type_text(pilot, "/counterparty")
        await pilot.pause(0.1)
        detail = text_of(app.query_one("#menu-detail"))
        assert "/me" in detail and "example" in detail and "/me Jan Kowalski" in detail and "not set" in detail
        await pilot.press("enter")
        await settle(app, pilot)
        assert app.query_one("#prompt").value == "" and not app.query(UserBubble)
        assert any("› /me" in text_of(e) for e in app.query(".command-echo"))
        echoes = len(app.query(".command-echo"))
        app._run_typed("/clear")
        await settle(app, pilot)
        assert not app.query(".command-echo") or len(app.query(".command-echo")) <= echoes
    run(make(tmp_path)[0], scenario)


def test_command_panel_moves_below_the_list_in_a_narrow_window(tmp_path):
    """W wąskim oknie (poniżej 90 kolumn) objaśnienie jest pod listą, nie obok."""
    async def scenario(app, pilot):
        await type_text(pilot, "/")
        assert app.query_one("#menu-box").has_class("narrow")
    app, _ = make(tmp_path)

    async def main():
        async with app.run_test(size=(80, 40)) as pilot:
            await pilot.pause(0.2)
            await scenario(app, pilot)
    asyncio.run(main())


def test_at_suggests_folders_and_enter_goes_into_a_folder(tmp_path):
    """`@` podpowiada Pobrane i katalog domowy; Enter na folderze wchodzi do niego (zamiast wysyłać)."""
    app, _ = make(tmp_path)
    (tmp_path / "dom" / "Pobrane" / "faktura.pdf").write_text("x")

    async def scenario(app, pilot):
        await type_text(pilot, "/upload @")
        assert [s.label for s in app.menu_items] == ["~/Pobrane/", "~/"]
        await pilot.press("enter")
        assert app.query_one("#prompt").value == "/upload @~/Pobrane/"
        assert [s.label for s in app.menu_items] == ["faktura.pdf"]
        await pilot.press("escape")
        assert not app.query_one("#menu").has_class("visible")
    run(app, scenario)


def test_unknown_command_and_help(tmp_path):
    """Nieznana komenda: podpowiedź; /help: lista komend w rozmowie."""
    async def scenario(app, pilot):
        app.run_command("/zrobcos")
        await settle(app, pilot)
        assert "Nie znam komendy /zrobcos" in last_maya(app)
        app.run_command("/help")
        await settle(app, pilot)
        assert "/upload" in last_maya(app) and "/check" in last_maya(app)
    run(make(tmp_path)[0], scenario)


def test_status_command_shows_archive_documents_and_model(tmp_path):
    """/status: archiwum, liczba dokumentów i stan modelu w wypowiedzi Mayi."""
    async def scenario(app, pilot):
        app.run_command("/status")
        await settle(app, pilot)
        shown = last_maya(app)
        assert "archiwum" in shown and "3" in shown and "nie odpowiada" in shown
    run(make(tmp_path)[0], scenario)


def test_upload_file_shows_plan_and_saves_only_after_confirmation(tmp_path):
    """/upload @plik: plan w oknie; "Anuluj" niczego nie zapisuje, "Zapisz" zapisuje i pokazuje ścieżki."""
    app, maya = make(tmp_path)
    doc = tmp_path / "dom" / "Pobrane" / "faktura.pdf"
    doc.write_text("x")

    async def scenario(app, pilot):
        app.run_command(f"/upload @{doc}")
        await settle(app, pilot)
        assert isinstance(app.screen, PlanScreen) and maya.planned == [[doc]]
        await pilot.click("#cancel")
        await settle(app, pilot)
        assert maya.committed == [] and "Nic nie zostało zmienione" in last_maya(app)
        app.run_command(f"/upload @{doc}")
        await settle(app, pilot)
        await pilot.click("#save")
        await settle(app, pilot)
        assert len(maya.committed) == 1 and "Zapisano w archiwum: 1" in last_maya(app)
    run(app, scenario)


def test_upload_folder_lets_you_pick_files_first(tmp_path):
    """/upload @folder: okno z listą plików (obsługiwane zaznaczone, inne nie); "Dalej" planuje tylko zaznaczone."""
    app, maya = make(tmp_path)
    folder = tmp_path / "dom" / "Pobrane"
    (folder / "a.pdf").write_text("x")
    (folder / "zdjecie.jpg").write_text("x")

    async def scenario(app, pilot):
        app.run_command(f"/upload @{folder}")
        await settle(app, pilot)
        assert isinstance(app.screen, SelectFilesScreen)
        await pilot.click("#next")
        await settle(app, pilot)
        assert maya.planned == [[folder / "a.pdf"]] and isinstance(app.screen, PlanScreen)
    run(app, scenario)


def test_upload_without_path_opens_picker_and_escape_cancels(tmp_path):
    """/upload bez ścieżki otwiera okno wyboru (drzewo folderów); Esc anuluje bez planowania."""
    app, maya = make(tmp_path)

    async def scenario(app, pilot):
        app.run_command("/upload")
        await pilot.pause(0.5)  # nie `settle`: drzewo katalogów trzyma stały wątek wczytujący
        assert isinstance(app.screen, PickPathScreen)
        await pilot.press("escape")
        await pilot.pause(0.3)
        assert maya.planned == [] and "Anulowano" in last_maya(app)
    run(app, scenario)


def test_check_command_shows_diagnosis_and_offers_upload(tmp_path):
    """/check @plik: tabela kroków (nic nie zapisuje) i przycisk "Wgraj ten plik"."""
    app, _ = make(tmp_path)
    doc = tmp_path / "dom" / "Pobrane" / "polisa.txt"
    doc.write_text("POLISA UBEZPIECZENIA OC/AC\nUbezpieczyciel: PZU S.A.\nData wystawienia: 2026-04-20\n", encoding="utf-8")

    async def scenario(app, pilot):
        app.run_command(f"/check @{doc}")
        await settle(app, pilot)
        shown = last_maya(app)
        assert "nic nie zostało zapisane" in shown and "polisa" in shown
        assert app.query(".action")
    run(app, scenario)


def test_bare_file_mention_asks_what_to_do(tmp_path):
    """Samo `@plik` (bez komendy): Maya pyta, co z nim zrobić (Sprawdź / Wgraj), zamiast szukać słów ze ścieżki."""
    app, maya = make(tmp_path)
    doc = tmp_path / "dom" / "Pobrane" / "umowa.pdf"
    doc.write_text("x")

    async def scenario(app, pilot):
        app.query_one("#prompt").value = f"@{doc}"
        await pilot.press("escape", "enter")
        await settle(app, pilot)
        assert maya.questions == [] and "Co zrobić z: umowa.pdf?" in last_maya(app)
        assert [str(b.label) for b in app.query(".action")] == ["Sprawdź", "Wgraj"]
    run(app, scenario)


def test_suggestion_click_asks_it(tmp_path):
    """Klik w przykładowe pytanie zadaje je od razu."""
    app, maya = make(tmp_path, Answer([], "Nie wiem: w kartach archiwum nie ma nic na ten temat."))

    async def scenario(app, pilot):
        await pilot.click("#suggestions Button")
        await settle(app, pilot)
        assert maya.questions == ["Kiedy kończy się moja umowa na telefon?"]
    run(app, scenario)


def test_error_in_one_question_is_shown_and_app_keeps_working(tmp_path):
    """Wyjątek przy odpowiadaniu: czytelny komunikat w dymku Mayi, pole pytania odblokowane, aplikacja działa dalej."""
    app, _ = make(tmp_path, RuntimeError("model padł"))

    async def scenario(app, pilot):
        app.ask("cokolwiek")
        await settle(app, pilot)
        assert "RuntimeError: model padł" in last_maya(app)
        assert not app.query_one("#prompt").disabled and app.is_running
    run(app, scenario)


def test_theme_cycles_and_clear_brings_back_welcome(tmp_path):
    """Ctrl+T przełącza motywy po kolei; Ctrl+L czyści rozmowę i przywraca powitanie."""
    async def scenario(app, pilot):
        await pilot.press("ctrl+t")
        assert app.theme == THEMES[1]
        app.ask("pytanie")
        await settle(app, pilot)
        await pilot.press("ctrl+l")
        await pilot.pause(0.1)
        assert app.query("#welcome") and not app.query(MayaBubble)
    run(make(tmp_path, Answer([], "x"))[0], scenario)


def test_text_from_documents_is_shown_literally_not_as_markup(tmp_path):
    """Tekst z dokumentu (np. "[link=…]", "[b]") jest pokazywany dosłownie: dokument nie zmieni wyglądu ani nie wstrzyknie linku."""
    async def scenario(app, pilot):
        app.ask("pytanie")
        await settle(app, pilot)
        assert "[link=https://zlo.example]kliknij[/link]" in last_maya(app)
    run(make(tmp_path, Answer([], "[b]pogrubione[/b] [link=https://zlo.example]kliknij[/link]"))[0], scenario)


def test_thinking_stage_names_follow_time():
    """Etap pracy zależy od czasu: najpierw szukanie, potem czytanie, potem model."""
    assert [stage(t) for t in (0.0, 2.0, 10.0)] == ["Szukam w archiwum", "Czytam dokumenty", "Pytam model"]


# --- przegląd, profil, indeks, OKF, tryb rozmowy (przeniesione z klasycznego widoku, D-52) ---
RACHUNEK = ("RACHUNEK NR 9/2025\nData wystawienia: 2025-09-30\nDane Wykonawcy: Jan Testowy\n"
            "Dane Zamawiającego: Studio Graficzne Piksel Sp. z o.o.\nDo zapłaty: 2 500,00 zł\n")  # trafia do przeglądu


def real_maya(tmp_path, inbox: dict[str, str] | None = None):
    """Prawdziwa warstwa usług na archiwum w tmp (bez modelu) i pliki tekstowe we wpływie."""
    from maya import index
    from maya.init_archive import apply_plan, plan_init
    from maya.service import Maya
    root = tmp_path / "arch"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    for name, text in (inbox or {}).items():
        (root / "_wplyw" / name).write_text(text, encoding="utf-8")
    maya = Maya(root, index.connect(tmp_path / "i.sqlite", threads=True), None)
    home = tmp_path / "dom"
    (home / "Pobrane").mkdir(parents=True)
    return MayaApp(maya, today=lambda: date(2026, 11, 6), opener=lambda p: None, home=home), maya, root


def snapshot(root: Path) -> list[str]:
    """Wszystkie ścieżki w archiwum: do sprawdzania, że nic się nie zmieniło."""
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def test_review_lists_waiting_files_with_reason_and_describe_buttons(tmp_path):
    """/review: klikalna lista plików z powodem po ludzku (fokus na liście: strzałki i Enter); pusty przegląd: "Nic nie
    czeka"."""
    app, _, root = real_maya(tmp_path, {"rachunek.txt": RACHUNEK})

    async def scenario(app, pilot):
        app.run_command("/review")
        await settle(app, pilot)
        listing = app.query(".action-list").last()
        option = listing.get_option_at_index(0)
        assert "rachunek.txt" in option.prompt.plain and "reguły nie rozpoznały typu" in option.prompt.plain
        assert option.id.startswith("/review @") and app.focused is listing
    run(app, scenario)
    empty, _, _ = real_maya(tmp_path / "pusto")

    async def none(app, pilot):
        app.run_command("/review")
        await settle(app, pilot)
        assert "Nic nie czeka na przegląd" in last_maya(app)
    run(empty, none)


def test_review_window_starts_on_guess_and_writes_only_after_plan_and_save(tmp_path):
    """Okno opisu: typ startuje na podpowiedzi ("rachunek"), zła data i właściciel jako kontrahent to błąd w oknie;
    poprawny opis daje plan, a plik trafia do archiwum dopiero po "Zapisz"."""
    import os
    os.environ["MAYA_WLASCICIEL"] = "Jan Testowy"
    app, _, root = real_maya(tmp_path, {"rachunek.txt": RACHUNEK.replace("RACHUNEK", "NOTA")})
    src = root / "_wplyw" / "rachunek.txt"

    async def scenario(app, pilot):
        from textual.widgets import Input, Select
        from maya.tui_screens import ReviewScreen
        app.run_command(f"/review @{src}")
        await settle(app, pilot)
        screen = app.screen
        assert isinstance(screen, ReviewScreen)
        screen.query_one("#typ", Select).value = "umowa_zlecenia"
        screen.query_one("#party", Input).value = "Jan Testowy"
        screen.query_one("#next").press()
        await settle(app, pilot)
        assert app.screen is screen and "to Ty (/me)" in text_of(screen.query_one("#error"))
        screen.query_one("#party", Input).value = "Studio Graficzne Piksel Sp. z o.o."
        screen.query_one("#day", Input).value = "30.09.2025"
        screen.query_one("#next").press()
        await settle(app, pilot)
        assert "RRRR-MM-DD" in text_of(screen.query_one("#error"))
        before = snapshot(root)
        screen.query_one("#day", Input).value = "2025-09-30"
        screen.query_one("#next").press()
        await settle(app, pilot)
        assert isinstance(app.screen, PlanScreen) and snapshot(root) == before
        app.screen.query_one("#save").press()
        await settle(app, pilot)
        assert not src.exists() and list(root.glob("01_Dochody/2025/zlecenia/*/2025-09-30_*_umowa.txt"))
    try:
        run(app, scenario)
    finally:
        del os.environ["MAYA_WLASCICIEL"]


def test_review_guess_and_leave_for_later_changes_nothing(tmp_path):
    """Kursor typu stoi na podpowiedzi Mayi ("rachunek"); "Zostaw na później" (Esc) niczego nie zmienia."""
    app, _, root = real_maya(tmp_path, {"rachunek.txt": RACHUNEK})

    async def scenario(app, pilot):
        from textual.widgets import Select
        before = snapshot(root)
        app.run_command(f"/review @{root / '_wplyw' / 'rachunek.txt'}")
        await settle(app, pilot)
        assert app.screen.query_one("#typ", Select).value == "rachunek"
        await pilot.press("escape")
        await settle(app, pilot)
        assert "zostaje w przeglądzie" in last_maya(app) and snapshot(root) == before
    run(app, scenario)


def test_me_adds_lists_and_removes_names(tmp_path):
    """/me Imię Nazwisko dodaje nazwę (lokalnie, bez duplikatów), lista ma przyciski "Usuń", /me remove usuwa."""
    from maya.profile import load_profile
    app, _ = make(tmp_path)

    async def scenario(app, pilot):
        app.run_command("/me")
        await settle(app, pilot)
        assert "nie wie jeszcze, kim jesteś" in last_maya(app)
        app.run_command("/me Kacper Tymków")
        await settle(app, pilot)
        assert load_profile().names == ("Kacper Tymków",) and "tylko nazwy" in last_maya(app)
        app.run_command("/me tymkow kacper")
        await settle(app, pilot)
        assert "już jest" in last_maya(app) and load_profile().names == ("Kacper Tymków",)
        assert any(b.name == "/me remove Kacper Tymków" for b in app.query(".action"))
        app.run_command("/me remove Kacper Tymków")
        await settle(app, pilot)
        assert load_profile().names == ()
    run(app, scenario)


def test_index_and_okf_commands_report_in_chat(tmp_path):
    """/index przebudowuje indeks i podaje liczbę dokumentów; /okf podaje werdykt zgodności (świeże archiwum: zgodne)."""
    app, _, _ = real_maya(tmp_path)

    async def scenario(app, pilot):
        app.run_command("/index")
        await settle(app, pilot)
        assert "Zaindeksowano dokumentów: 0" in last_maya(app)
        app.run_command("/okf")
        await settle(app, pilot)
        assert "zgodne z OKF" in last_maya(app)
    run(app, scenario)


class FakeConversation:
    """Rozmowa z modelem na niby: odpowiedź w trzech fragmentach; zapamiętuje wiadomości i czyszczenie."""

    def __init__(self):
        """Pusta historia."""
        self.sent, self.resets = [], 0

    def send(self, text, on_text=None):
        """Wysyła fragmenty odpowiedzi przez `on_text`."""
        self.sent.append(text)
        for piece in ("Dzień ", "dobry", "!"):
            on_text(piece)

    def reset(self):
        """Liczy czyszczenia historii."""
        self.resets += 1


def test_chat_mode_streams_answer_and_switches_back(tmp_path):
    """/mode: rozmowa z ostrzeżeniem, odpowiedź pisana fragmentami (na końcu bez kursora i z czasem), pytania nie idą do
    archiwum; /mode wraca do pytań i czyści pamięć rozmowy. Bez modelu rozmowa jest niedostępna."""
    app, maya = make(tmp_path)

    async def scenario(app, pilot):
        app.run_command("/mode")
        await settle(app, pilot)
        assert "wymaga modelu" in last_maya(app) and not app.chat_mode
        app.conversation = FakeConversation()
        app.run_command("/mode rozmowa")
        await settle(app, pilot)
        assert app.chat_mode and "NIE widzi archiwum" in last_maya(app)
        await type_text(pilot, "Cześć")
        await pilot.press("enter")
        await settle(app, pilot)
        assert last_maya(app).startswith("Dzień dobry!") and "▌" not in last_maya(app) and maya.questions == []
        assert app.conversation.sent == ["Cześć"]
        app.run_command("/mode")
        await settle(app, pilot)
        assert not app.chat_mode and app.conversation.resets == 1
    run(app, scenario)


def test_theme_picker_previews_live_and_escape_restores(tmp_path):
    """D-54: /theme otwiera listę motywów; strzałka od razu zmienia kolory całej Mayi, Esc przywraca poprzedni motyw,
    Enter zostawia wybrany; komenda nie zostawia śladu w rozmowie."""
    from maya.tui_screens import ThemeScreen
    async def scenario(app, pilot):
        app._run_typed("/theme")
        await settle(app, pilot)
        assert isinstance(app.screen, ThemeScreen) and app.theme == "maya" and not app.query(".command-echo")
        await pilot.press("down")
        await pilot.pause(0.1)
        assert app.theme == THEMES[1]
        await pilot.press("escape")
        await settle(app, pilot)
        assert app.theme == "maya" and not isinstance(app.screen, ThemeScreen)
        app.run_command("/theme")
        await settle(app, pilot)
        await pilot.press("down", "down", "enter")
        await settle(app, pilot)
        assert app.theme == THEMES[2] and not isinstance(app.screen, ThemeScreen)
    run(make(tmp_path)[0], scenario)


def test_path_shows_switches_and_creates_archive_and_remembers_it(tmp_path, monkeypatch):
    """D-56: /path pokazuje archiwum; /path @folder z archiwum przełącza Mayę i zapisuje ścieżkę w konfiguracji
    użytkownika; pusty folder: pytanie i przycisk "Załóż archiwum tutaj", a po nim struktura, przełączenie i zapis."""
    from maya.config import user_config_path
    from maya.init_archive import apply_plan, plan_init
    monkeypatch.setenv("ARCHIWUM_ROOT", "")  # przywracane po teście (zapis ścieżki ustawia zmienną dla tej sesji)
    app, maya, root = real_maya(tmp_path)
    other = tmp_path / "drugie"
    apply_plan(other, [a for a in plan_init(other) if a.kind != "skip"])
    (tmp_path / "pusty").mkdir()

    async def scenario(app, pilot):
        app.run_command("/path")
        await settle(app, pilot)
        assert "Archiwum:" in last_maya(app) and str(root) in last_maya(app)
        assert any(b.name == "/path choose" for b in app.query(".action"))
        app.run_command(f"/path @{other}")
        await settle(app, pilot)
        assert maya.root == other and "Zapamiętane" in last_maya(app)
        assert f"ARCHIWUM_ROOT={other}" in user_config_path().read_text()
        app.run_command(f"/path @{tmp_path / 'pusty'}")
        await settle(app, pilot)
        assert "nie wygląda na archiwum" in last_maya(app) and maya.root == other
        app.run_command(f"/path create @{tmp_path / 'pusty'}")
        await settle(app, pilot)
        assert maya.root == tmp_path / "pusty" and (tmp_path / "pusty" / "ZASADY.md").is_file()
        assert "Założono strukturę" in last_maya(app)
    run(app, scenario)


def test_missing_archive_tells_to_check_path_and_ctrl_p_opens_command_menu(tmp_path):
    """Bez archiwum /path mówi "Nie widzę Twojego archiwum" i daje przycisk wyboru; Ctrl+P otwiera menu komend (to samo co `/`),
    bez palety z długimi opisami."""
    app, maya = make(tmp_path)
    maya.root, maya.root_error = None, "archiwum niedostępne: pendrive odłączony"

    async def scenario(app, pilot):
        app.run_command("/path")
        await settle(app, pilot)
        assert "Nie widzę Twojego archiwum" in last_maya(app) and "pendrive odłączony" in last_maya(app)
        await pilot.press("ctrl+p")
        await pilot.pause(0.1)
        assert app.query_one("#prompt").value == "/" and app.query_one("#menu-box").has_class("commands")
    run(app, scenario)


def test_tables_and_long_text_get_a_wide_bubble_short_text_fits(tmp_path):
    """Dymek dopasowany do treści nie może zwinąć tabeli ani uciąć długiego tekstu (Kacper: puste dymki po /help, /status,
    /index): /help i /status mają stałą szerokość i rzeczywisty rozmiar na ekranie, długi komunikat zawija się, krótki
    dymek zostaje wąski."""
    app, _ = make(tmp_path)

    async def scenario(app, pilot):
        app.run_command("/help")
        await settle(app, pilot)
        help_bubble = app.query(MayaBubble).last()
        assert help_bubble.has_class("wide") and "/upload" in last_maya(app)
        body = help_bubble.query_one(".body")
        assert body.size.width > 60 and body.size.height > 10  # treść naprawdę widać na ekranie, dymek nie jest zwinięty
        app.run_command("/status")
        await settle(app, pilot)
        status = app.query(MayaBubble).last()
        assert status.has_class("wide") and "dokumenty" in last_maya(app) and status.query_one(".body").size.height == 3
        app.conversation = FakeConversation()
        app.run_command("/mode rozmowa")
        await settle(app, pilot)
        bubble = app.query(MayaBubble).last()
        assert bubble.has_class("wide") and "/mode wraca do pytań" in last_maya(app)
        body = bubble.query_one(".body").content
        assert not any("yellow" in str(span.style) or "green" in str(span.style) for span in body.spans)
        short = app.maya_says(Text("Anulowano."))
        await pilot.pause(0.1)
        assert not short.has_class("wide")
    run(app, scenario)


PIT8C_LIST = ("BIURO MAKLERSKIE TESTOWE SA, Katowice, luty 2024 r.\nSzanowni Państwo, przekazujemy informację podatkową PIT-8C.\n"
              "Data urodzenia: 12.11.2003\n")  # wymyślony list do PIT-8C: rok podatkowy nieczytelny dla reguł, zła "pierwsza data"


def test_fix_and_upload_after_check_lets_you_correct_fields_including_tax_year(tmp_path):
    """Kacper: po /check z błędnymi polami ma być "Popraw i wgraj": okno wypełnione tym, co Maya rozpoznała; poprawione
    pola (typ, podtyp, kontrahent, data, rok podatkowy) idą do planu, zapis dopiero po "Zapisz", oryginał zostaje;
    drugi raz ten sam plik: "już jest w archiwum"."""
    app, maya, root = real_maya(tmp_path)
    src = tmp_path / "dom" / "Pobrane" / "pit8c.txt"
    src.write_text(PIT8C_LIST, encoding="utf-8")

    async def scenario(app, pilot):
        from textual.widgets import Input, Select
        from maya.tui_screens import ReviewScreen
        app.run_command(f"/check @{src}")
        await settle(app, pilot)
        assert any(b.name == f"/fix @{src}" for b in app.query(".action"))
        app.run_command(f"/fix @{src}")
        await settle(app, pilot)
        screen = app.screen
        assert isinstance(screen, ReviewScreen) and screen.query_one("#day", Input).value == "2003-11-12"
        screen.query_one("#typ", Select).value = "pit"
        await pilot.pause(0.1)
        screen.query_one("#podtyp", Select).value = "PIT-8C"
        screen.query_one("#party", Input).value = "Biuro Maklerskie Testowe SA"
        screen.query_one("#day", Input).value = "2024-02-26"
        screen.query_one("#year", Input).value = "23"
        screen.query_one("#next").press()
        await settle(app, pilot)
        assert "Rok podatkowy" in text_of(screen.query_one("#error"))
        screen.query_one("#year", Input).value = "2023"
        screen.query_one("#next").press()
        await settle(app, pilot)
        assert isinstance(app.screen, PlanScreen) and not list(root.glob("02_Podatki/PIT-8C/2023/*"))
        app.screen.query_one("#save").press()
        await settle(app, pilot)
        assert [p.name for p in root.glob("02_Podatki/PIT-8C/2023/*.txt")] == ["2024-02-26_biuro-maklerskie-testowe_pit.txt"]
        assert src.exists()
        app.run_command(f"/fix @{src}")
        await settle(app, pilot)
        assert "już jest w archiwum" in last_maya(app)
    run(app, scenario)


def test_many_actions_are_a_clickable_list_not_a_row_that_runs_off_screen(tmp_path):
    """Kacper: przyciski uciekały w prawo. Więcej niż dwie akcje to lista w dymku; Enter na pozycji wykonuje jej komendę,
    a fokus wraca do pola pytania."""
    app, maya = make(tmp_path)

    async def scenario(app, pilot):
        bubble = app.maya_says(Text("Wybierz:"))
        await pilot.pause(0.1)
        bubble.add_actions([("Status", "/status"), ("Pomoc", "/help"), ("Motyw", "/theme")])
        await pilot.pause(0.2)
        assert not bubble.query(".actions") and app.focused is bubble.query_one(".action-list")
        await pilot.press("enter")
        await settle(app, pilot)
        assert "dokumenty" in last_maya(app) and app.focused.id == "prompt"
    run(app, scenario)


def test_success_messages_use_the_theme_colour_not_hard_coded_green(tmp_path):
    """Kacper: zieleń i żółć na sztywno "nie pasują kompletnie": komunikat sukcesu (/okf) jest w kolorze motywu, także po
    zmianie motywu."""
    app, _, _ = real_maya(tmp_path)

    async def scenario(app, pilot):
        app.theme = "maya-fiolet"
        app.run_command("/okf")
        await settle(app, pilot)
        body = app.query(MayaBubble).last().query_one(".body").content
        texts = list(body.renderables) if hasattr(body, "renderables") else [body]
        styles = " ".join(str(t.style) + " " + " ".join(str(sp.style) for sp in t.spans)
                          for t in texts if isinstance(t, Text)).lower()
        assert app.current_theme.primary.lower() in styles and "green" not in styles and "yellow" not in styles
    run(app, scenario)


def first_run_maya(tmp_path, monkeypatch, configured: str = ""):
    """Prawdziwa warstwa usług bez archiwum, jak u nowego użytkownika (`configured`: wartość ARCHIWUM_ROOT, "" = nic)."""
    from maya import index
    from maya.service import Maya
    monkeypatch.setenv("ARCHIWUM_ROOT", configured)  # "" też blokuje wczytanie wartości z .env repozytorium
    monkeypatch.setenv("ARCHIWUM_KANDYDACI", "")
    maya = Maya(None, index.connect(tmp_path / "i.sqlite", threads=True), None, root_error="archiwum niedostępne")
    home = tmp_path / "dom"
    (home / "Dokumenty").mkdir(parents=True)
    return MayaApp(maya, today=lambda: date(2026, 12, 7), opener=lambda p: None, home=home), maya, home


def test_first_run_creates_archive_in_documents_and_asks_who_you_are(tmp_path, monkeypatch):
    """D-69: nowy użytkownik (nic nie wskazuje archiwum) widzi powitanie z obietnicą prywatności i dwa przyciski; "Załóż"
    tworzy ~/Dokumenty/Maya-archiwum ze strukturą i zapamiętuje je lokalnie, potem Maya pyta o imię i wpisuje `/me `,
    a Enter zapisuje profil tylko w konfiguracji użytkownika."""
    from maya.config import user_config_path
    from maya.profile import load_profile, profile_path
    app, maya, home = first_run_maya(tmp_path, monkeypatch)
    target = home / "Dokumenty" / "Maya-archiwum"

    async def scenario(app, pilot):
        await settle(app, pilot)
        said = last_maya(app)
        assert "gdzie założyć Twoje archiwum" in said and "~/Dokumenty/Maya-archiwum" in said
        assert "niczego nie wysyła" in said
        assert [b.name for b in app.query(".action")] == [f"/path create @{target}", "/path choose"]
        app.query(".action").first().press()
        await settle(app, pilot)
        assert maya.root == target and (target / "ZASADY.md").is_file() and (target / "_wplyw").is_dir()
        assert f"ARCHIWUM_ROOT={target}" in user_config_path().read_text()
        assert "Jak nazywasz się w dokumentach?" in last_maya(app)
        assert app.query_one("#prompt").value == "/me " and app.focused is app.query_one("#prompt")
        await pilot.press(*"Jan Testowy", "enter")
        await settle(app, pilot)
        assert load_profile().names == ("Jan Testowy",)
        assert profile_path().parent == user_config_path().parent  # profil leży w konfiguracji użytkownika, nie w repo
        assert len([b for b in app.query(MayaBubble) if "gdzie założyć" in text_of(b.query_one(".body"))]) == 1
    run(app, scenario)


def test_first_run_other_folder_opens_picker(tmp_path, monkeypatch):
    """Przycisk "Wybierz inny folder" przy pierwszym uruchomieniu otwiera okno wyboru folderu."""
    app, _, _ = first_run_maya(tmp_path, monkeypatch)

    async def scenario(app, pilot):
        await settle(app, pilot)
        app.query(".action").last().press()
        # Nie `settle` przy otwartym oknie: drzewo katalogów ma stały wątek wczytujący, więc czekanie na koniec wszystkich
        # wątków trwałoby wiecznie (na wolnym runnerze CI zawsze, na szybkim laptopie rzadko).
        await pilot.pause(0.5)
        assert isinstance(app.screen, PickPathScreen)
        await pilot.press("escape")
        await pilot.pause(0.3)
        assert not isinstance(app.screen, PickPathScreen) and "Anulowano" in last_maya(app)
    run(app, scenario)


def test_configured_but_missing_archive_is_not_a_first_run(tmp_path, monkeypatch):
    """Wskazane, ale niedostępne archiwum (np. odłączony pendrive) to nie pierwsze uruchomienie: Maya niczego nie proponuje
    założyć, tylko mówi, że go nie widzi."""
    app, maya, _ = first_run_maya(tmp_path, monkeypatch, configured=str(tmp_path / "pendrive"))

    async def scenario(app, pilot):
        await settle(app, pilot)
        assert not app.query(MayaBubble) and maya.root is None
        assert "Nie widzę Twojego archiwum" in text_of(app.query_one("#boot"))
    run(app, scenario)


def test_documents_folder_follows_user_dirs_then_common_names(tmp_path):
    """Folder dokumentów: XDG_DOCUMENTS_DIR z user-dirs.dirs, potem Dokumenty/Documents, a bez nich katalog domowy."""
    from maya.tui import documents_folder
    home = tmp_path / "dom"
    home.mkdir()
    assert documents_folder(home) == home
    (home / "Documents").mkdir()
    assert documents_folder(home) == home / "Documents"
    (home / "Moje papiery").mkdir()
    (home / ".config").mkdir()
    (home / ".config" / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/Moje papiery"\n', encoding="utf-8")
    assert documents_folder(home) == home / "Moje papiery"


def test_boot_line_on_first_run_is_calm_not_an_error():
    """Pierwsze uruchomienie to nie awaria: pod logo "archiwum jeszcze nie założone" zamiast czerwonego ✗."""
    first = boot_text(Status(None, "archiwum niedostępne", 0, 0, "m", True, setup=True)).plain
    assert "archiwum jeszcze nie założone" in first and "Nie widzę" not in first
    assert "Nie widzę Twojego archiwum" in boot_text(Status(None, "x", 0, 0, "m", True)).plain


# Okna w niskim terminalu (M-117): przyciski zawsze widoczne, treść się przewija.
LONG_PREVIEW = " ".join(["Firma Przykładowa Sp. z o.o. ul. Testowa 1 00-001 Warszawa NIP: 0000000000"] * 8)  # zmyślony podgląd


def dialog_factories(tmp_path: Path) -> dict:
    """Każde okno Mayi z danymi zmyślonymi, zbudowane od zera (nazwa -> funkcja tworząca ekran)."""
    from maya.tui_screens import ReviewScreen, ThemeScreen
    files = [(f"faktura_{i:02}.pdf", tmp_path / f"faktura_{i:02}.pdf", True) for i in range(40)]
    rows = [(f"faktura_{i:02}.pdf", "nowy", f"08_Zakupy/2026/faktura_{i:02}.pdf") for i in range(40)]
    return {
        "wybór folderu": lambda: PickPathScreen("Gdzie założyć archiwum?", tmp_path, True, home=tmp_path),
        "wybór plików": lambda: SelectFilesScreen("Pliki z folderu", files),
        "plan": lambda: PlanScreen(rows, 40, 0),
        "przegląd": lambda: ReviewScreen("Faktura.pdf", "reguły nie rozpoznały typu", LONG_PREVIEW,
                                         [("zakup", "zakup (paragon, faktura, gwarancja)")], {}, "zakup", "", "", True),
        "motyw": lambda: ThemeScreen([(name, name, "#00ff00") for name in THEMES], "maya"),
    }


def open_dialog(make, size: tuple[int, int], check) -> None:
    """Otwiera okno w terminalu o rozmiarze `size` i wykonuje `check(screen, pilot)` (korutynę). Bez czekania na wątki:
    drzewo folderów ma stały wątek (M-115)."""
    from textual.app import App

    class Host(App):
        """Pusta aplikacja, która tylko pokazuje okno."""

        def on_mount(self) -> None:
            """Pokazuje badane okno."""
            self.push_screen(make())

    async def main():
        app = Host()
        async with app.run_test(size=size) as pilot:
            await pilot.pause(0.3)
            await check(app.screen, pilot)
    asyncio.run(main())


def visible(widget, height: int) -> bool:
    """Czy widżet jest w całości na ekranie o wysokości `height`."""
    r = widget.region
    return r.height > 0 and r.y >= 0 and r.bottom <= height


def test_every_dialog_keeps_its_buttons_on_screen_in_a_small_terminal(tmp_path):
    """Okno przeglądu w terminalu niższym niż ok. 35 wierszy chowało "Dalej" i komunikat błędu, więc nie dało się przejść
    dalej (zgłoszenie z prawdziwego użycia). Ta sama sztywna wysokość dotyczyła wszystkich okien, także wyboru folderu przy
    pierwszym starcie. Teraz przyciski i podpowiedź są przypięte na dole w każdym oknie."""
    for name, make in dialog_factories(tmp_path).items():
        for size in ((80, 24), (80, 20)):
            async def check(screen, pilot, name=name, size=size):
                # podpowiedzi poza przewijanym formularzem (powód przeglądu jest w formularzu i przewija się z nim)
                hints = [h for h in screen.query(".hint") if not any(a.has_class("form") for a in h.ancestors)]
                assert all(visible(h, size[1]) for h in hints), f"{name} {size}: podpowiedź poza ekranem"
                for button in screen.query(".buttons Button"):
                    assert visible(button, size[1]), f"{name} {size}: przycisk {button.label} poza ekranem"
                top = min(w.region.y for w in [*screen.query(".buttons Button"), *hints])
                for part in screen.query_one(".dialog").children:  # treść okna nie wchodzi pod przyciski
                    if not part.has_class("actions") and part.display:
                        assert part.region.bottom <= top, f"{name} {size}: {part} zachodzi na przyciski"
            open_dialog(make, size, check)


def test_review_form_scrolls_to_the_last_field_and_stays_compact_on_a_tall_terminal(tmp_path):
    """Przegląd w niskim terminalu: formularz się przewija, ostatnie pole da się zobaczyć i nie chowa się pod przyciskami.
    W wysokim terminalu okno nie rozciąga się na cały ekran."""
    make = dialog_factories(tmp_path)["przegląd"]

    async def small(screen, pilot):
        form, note = screen.query_one(".form"), screen.query_one("#note")
        assert form.virtual_size.height > form.region.height  # treść dłuższa niż okno: przewijana
        form.scroll_end(animate=False)
        await pilot.pause(0.2)
        assert form.region.y <= note.region.y and note.region.bottom <= form.region.bottom
        assert note.region.bottom <= screen.query_one(".actions").region.y  # nie pod paskiem przycisków
    open_dialog(make, (80, 24), small)

    async def tall(screen, pilot):
        assert screen.query_one(".dialog").region.height < 45
    open_dialog(make, (120, 60), tall)
