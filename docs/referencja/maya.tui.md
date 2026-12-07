<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.tui`

Plik: [`maya/tui.py`](../../maya/tui.py)

Interfejs Mayi: pełny ekran w terminalu (TUI, Textual). Czat z zaokrąglonymi dymkami, komendy po `/`, pliki po `@`,
wgrywanie z oknem wyboru i planem, przegląd niepewnych plików, profil `/me`, diagnoza pliku, tryb rozmowy z odpowiedzią
pisaną na żywo, motywy kolorów, paleta komend, klikalne źródła.

Uruchamianie: `maya` (D-52; klasyczny widok usunięty). Interfejs stoi nad warstwą usług (`maya.service.Maya`).
Długie operacje (pytanie, plan, zapis, diagnoza) idą w wątku roboczym, a pole pytania jest wtedy zablokowane, więc
indeks otwarty z `threads=True` używa naraz jeden wątek. Zapis do archiwum tylko po "Zapisz" w oknie planu.
Tekst z dokumentów i nazwy plików są wyświetlane dosłownie (`Text`, po `clean()`), nigdy jako znaczniki.
Podpowiedzi `/` i `@`: `maya.tui_suggest`; okna dialogowe: `maya.tui_screens`.

**Importuje:** [`maya.archive`](maya.archive.md), [`maya.ask`](maya.ask.md), [`maya.classify`](maya.classify.md), [`maya.config`](maya.config.md), [`maya.diagnoza`](maya.diagnoza.md), [`maya.extract`](maya.extract.md), [`maya.fields`](maya.fields.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.init_archive`](maya.init_archive.md), [`maya.profile`](maya.profile.md), [`maya.routing`](maya.routing.md), [`maya.service`](maya.service.md), [`maya.text`](maya.text.md), [`maya.tui_screens`](maya.tui_screens.md), [`maya.tui_suggest`](maya.tui_suggest.md), [`maya.validity`](maya.validity.md)  
**Używany przez:** [`maya.cli`](maya.cli.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `DIAMOND` | `"◆"` | Znak Mayi (logo A): podpis jej wypowiedzi i górny pasek. |
| `LOGO_PX` | `26` | szerokość logo w komórkach i w pikselach (wysokość: ok. 10 linii) |
| `(LOGO_TILE, LOGO_GAP, LOGO_RADIUS)` | `16.5, 2.5, 3.0` | bok kafelka, przerwa między kafelkami, promień zaokrąglenia |
| `(LOGO_FROM, LOGO_TO)` | `(180, 237, 203), (31, 107, 82)` | gradient marki: jasna mięta -> zieleń archiwum (#B4EDCB -> #1F6B52) |
| `BASE` | `{"foreground": "#E6E6E9", "background": "#111214", "surface": "#1A1B1F", "panel": "#24262B", "success": "#4AD…` | Wspólna baza motywów Mayi (D-49): grafit, neutralny, bez zabarwienia; zmienia się tylko kolor akcentu. |
| `MAYA_THEMES` | `{ "maya": ("#A6E8C2", "#4CC79A", "zieleń Mayi"), "maya-ocean": ("#5CC8EC", "#2FA3D6", "lazurowy ocean"), "may…` | Motywy Mayi (kolejność Ctrl+T): nazwa motywu -> (akcent, drugi kolor, nazwa po polsku w powiadomieniu). |
| `THEMES` | `tuple(MAYA_THEMES)` | Kolejność Ctrl+T: tylko motywy Mayi (wbudowane motywy Textual są w palecie, Ctrl+P). |
| `SUGGESTIONS` | `( # Przykładowe pytania na ekranie powitalnym (klik = zadaj). "Kiedy kończy się moja umowa na telefon?", "Czy…` | Przykładowe pytania na ekranie powitalnym (klik = zadaj). |
| `STAGES` | `((0.0, "Szukam w archiwum"), (1.5, "Czytam dokumenty"), (4.0, "Pytam model"))` | Etapy pytania od sekundy. |
| `PLAN_STAGES` | `((0.0, "Czytam pliki"), (2.0, "Rozpoznaję typy"), (6.0, "Pytam model o niepewne"))` | Etapy planu wgrania. |
| `CHECK_STAGES` | `((0.0, "Czytam plik"), (1.0, "Sprawdzam reguły"), (2.0, "Pytam model"))` | Etapy diagnozy pliku. |
| `CHAT_STAGES` | `((0.0, "Model myśli"),)` | Etap w trybie rozmowy, do pierwszego słowa odpowiedzi. |
| `TYPE_LABELS` | `DOCTYPES.ui_names()` | Czytelne nazwy typów dokumentów (pole `nazwa_ui` w mapie typów). |
| `REVIEW_BUTTONS` | `12` | Ile plików z przeglądu jest na liście do kliknięcia w rozmowie (reszta: /review @plik). |
| `BUTTON_LIMIT` | `2` | Do tylu akcji pod wypowiedzią: przyciski obok siebie; więcej: lista do kliknięcia (nic nie ucieka w prawo). |
| `OKF_ROWS` | `40` | Ile uwag walidatora OKF pokazujemy w rozmowie (pełna lista: python -m maya.okf check). |
| `PLACEHOLDER` | `"Zapytaj o dokument albo wpisz /"` | Podpowiedź w polu w trybie pytań (jak na stronie). |
| `CHAT_PLACEHOLDER` | `"Rozmowa z modelem (nie widzi archiwum)… /mode wraca do pytań"` | Podpowiedź w trybie rozmowy. |
| `QUIET_COMMANDS` | `("/theme", "/clear", "/exit")` | Komendy-akcje bez śladu w rozmowie (wystarczy efekt albo powiadomienie). |
| `NARROW` | `90` | Poniżej tylu kolumn opis komendy jest pod listą, a nie obok niej. |
| `MENU_HINT` | `"↑↓ select · Enter run · Tab insert into the field (to add an argument) · Esc close"` | Stopka panelu komend. |
| `LIST_LIMIT` | `500` | Najwięcej plików z jednego folderu na liście wyboru (jak w klasycznym widoku). |
| `SEARCH_TILES` | `4` | Kafelki animacji "szukam" (◆ ◇ ◇ ◇): światło wędruje po nich, jak po dokumentach w stosie. |
| `ARCHIVE_FOLDER` | `"Maya-archiwum"` | Nazwa folderu archiwum proponowana przy pierwszym uruchomieniu. |
| `PRIVACY_NOTE` | `"Wszystko zostaje na tym komputerze: dokumenty, opis i model językowy działają lokalnie, Maya niczego nie wys…` | Obietnica prywatności z powitania (pierwsze uruchomienie); pilnuje jej tests/test_privacy.py. |

## Klasy

### `UserBubble(Vertical)`


Dymek użytkownika (po prawej): zaokrąglona ramka z podpisem "Ty" i wypełnione wnętrze.

#### `UserBubble.__init__(self, text: str) -> None`

`text`: wiadomość (pokazywana dosłownie).

#### `UserBubble.compose(self) -> ComposeResult`

Wypełnione wnętrze dymka.

#### `UserBubble.on_mount(self) -> None`

Podpis w ramce; długie pytanie: stała szerokość z zawijaniem zamiast uciętej linii.

### `SourceLink(Horizontal)`


Klikalne źródło pod odpowiedzią: znak `⎿` w wąskiej kolumnie, obok tytuł (zawija się w swojej kolumnie);
kliknięcie otwiera dokument (ścieżka bezwzględna w archiwum).

#### `SourceLink.__init__(self, lead: str, label: Text, path: Path | None) -> None`

`lead`: znak przed pierwszym źródłem (albo pusty), `label`: tytuł i dopisek, `path`: plik (None = tylko tekst).

#### `SourceLink.compose(self) -> ComposeResult`

Wąska kolumna ze znakiem i szeroka z tytułem.

#### `SourceLink.on_click(self) -> None`

Otwiera dokument w domyślnym programie i pokazuje krótkie powiadomienie.

### `MayaBubble(Vertical)`


Wypowiedź Mayi (po lewej): zaokrąglona ramka z podpisem "◆ Maya", treść, źródła, przyciski akcji; podczas
pracy animacja z nazwą etapu i licznikiem sekund.

#### `MayaBubble.__init__(self, text=None, stages=STAGES) -> None`

Bez `text`: wypowiedź w stanie "pracuję" (treść później); z `text` (tekst albo obiekt Rich): gotowa.

#### `MayaBubble.fit(self, content, extra: int=0) -> None`

Dymek dopasowany do treści, a gdy treść (albo dodatkowe linie o długości `extra`) nie mieści się w jednej
linii: stała szerokość z zawijaniem.

#### `MayaBubble.compose(self) -> ComposeResult`

Animacja pracy (gdy nie ma jeszcze treści) i miejsce na treść.

#### `MayaBubble.on_mount(self) -> None`

Podpis w ramce; animacja i licznik etapu odświeżane ok. 7 razy na sekundę, dopóki trwa praca.

#### `MayaBubble.tick(self) -> None`

Następna klatka kafelków i "Szukam w archiwum… 1,2 s".

#### `MayaBubble.finish(self) -> float`

Kończy stan pracy (chowa animację, zatrzymuje licznik); zwraca czas pracy w sekundach.

#### `MayaBubble.show(self, content) -> None`

Gotowa treść (tekst albo obiekt Rich) zamiast animacji; tabela, grupa albo długi tekst: stała szerokość dymka.

#### `MayaBubble.show_answer(self, ans: Answer, root: Path | None, today: date) -> None`

Treść odpowiedzi i źródła: przy odpowiedzi z karty jedno źródło, przy odpowiedzi modelu krótka lista z ważnością.

#### `MayaBubble.stream(self, piece: str) -> None`

Kolejny fragment odpowiedzi modelu: przy pierwszym chowa animację; podpis "◆ Maya" oddycha, a na końcu tekstu
stoi kursor w kolorze motywu (D-49), dopóki model pisze.

#### `MayaBubble.end_stream(self, took: float) -> None`

Koniec pisania: bez kursora, podpis w stałym kolorze, czas odpowiedzi na końcu.

#### `MayaBubble.show_error(self, message: str) -> None`

Błąd zamiast odpowiedzi (np. model niedostępny), czytelnie i bez śladu stosu.

#### `MayaBubble.add_actions(self, actions: list[tuple[str, str]], hints: list[str] | None=None, listing: bool=False) -> None`

Akcje pod treścią: (napis, komenda do wykonania, np. "/check @plik"). Jedna lub dwie: przyciski obok siebie;
więcej: krótka lista do kliknięcia (strzałki i Enter też działają), żeby nic nie uciekało w prawo. `hints`: szary
dopisek przy pozycjach listy (np. powód przeglądu); `listing`: zawsze lista, także dla jednej pozycji.

### `PromptInput(Input)`


Pole pytania: strzałki, Tab i Esc sterują menu podpowiedzi, gdy jest otwarte (inaczej działają zwyczajnie).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `BINDINGS` | `` | `[ # klawisze menu podpowiedzi (nie pokazywane w stopce) Bin…` | klawisze menu podpowiedzi (nie pokazywane w stopce) |

#### `PromptInput.action_menu(self, step: int) -> None`

Ruch po menu podpowiedzi.

#### `PromptInput.action_menu_accept(self) -> None`

Tab: wstawia podpowiedź; bez menu przechodzi do następnego elementu.

#### `PromptInput.action_menu_close(self) -> None`

Esc zamyka menu podpowiedzi.

### `MayaApp(App)`


Pełnoekranowa Maya: górny pasek stanu, przewijana rozmowa, menu podpowiedzi, pole pytania i stopka ze skrótami.

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `TITLE` | `` | `"Maya"` | tytuł okna terminala |
| `ENABLE_COMMAND_PALETTE` | `` | `False` | bez palety Textual: Ctrl+P otwiera menu komend Mayi (to samo co `/`, D-56) |
| `BINDINGS` | `` | `[ # skróty widoczne w stopce Binding("ctrl+p", "open_comman…` | skróty widoczne w stopce |
| `CSS` | `` | `""" Screen { background: $background; } #topbar { height: 1…` | Wygląd: tło, pasek stanu, ekran powitalny, zaokrąglone dymki (Ty po prawej, Maya po lewej), źródła, menu, pole. |

#### `MayaApp.__init__(self, maya: Maya, today=date.today, opener=open_file, home: Path | None=None) -> None`

`maya`: warstwa usług, `today`: dzisiejsza data (ważność), `opener`: otwieranie plików, `home`: katalog domowy
(podpowiedzi `@` i okno wyboru); wszystkie podmienialne w testach.

#### `MayaApp.compose(self) -> ComposeResult`

Pasek stanu, rozmowa z ekranem powitalnym, menu podpowiedzi, pole pytania, stopka.

#### `MayaApp._welcome(self) -> Vertical`

Ekran powitalny jak ekran startowy na stronie: logo, "maya", sprawdzenie archiwum i modelu, przykładowe pytania.

#### `MayaApp.on_mount(self) -> None`

Fokus na polu pytania i stan archiwum oraz modelu w tle (sprawdzanie modelu trwa do 3 s).

#### `@work(thread=True, exclusive=True, group='state') MayaApp.refresh_state(self) -> None`

Pobiera `Status` w wątku i odświeża górny pasek.

#### `MayaApp._show_state(self, st: Status) -> None`

Górny pasek (kropka modelu, liczba dokumentów, archiwum) i linie startowe na ekranie powitalnym.

#### `MayaApp.start_onboarding(self) -> None`

Pierwsze uruchomienie (nic nie wskazuje archiwum): powitanie, obietnica prywatności i wybór miejsca archiwum.

"Załóż" tworzy folder i strukturę w proponowanym miejscu (`/path create`), "Wybierz inny folder" otwiera okno
wyboru (`/path choose`). Po założeniu archiwum Maya pyta o profil (`ask_who_you_are`).

#### `MayaApp.ask_who_you_are(self) -> None`

Po założeniu archiwum, gdy profil jest pusty: pytanie, jak użytkownik nazywa się w dokumentach, i pole z `/me `.

#### `MayaApp._chat(self) -> VerticalScroll`

Przewijana rozmowa (bez ekranu powitalnego, gdy coś się w niej pojawia).

#### `MayaApp.user_says(self, text: str) -> None`

Dymek użytkownika po prawej.

#### `MayaApp.command_says(self, text: str) -> None`

Ślad komendy w rozmowie: mała szara linia po prawej (`› /status`) zamiast pełnego dymka.

#### `MayaApp.maya_says(self, content=None, stages=STAGES) -> MayaBubble`

Wypowiedź Mayi (gotowa albo w stanie "pracuję"); przewija na dół.

#### `MayaApp.busy(self, on: bool) -> None`

Blokuje pole pytania na czas pracy w wątku (naraz jedna operacja na indeksie); po pracy fokus wraca.

#### `@on(Input.Changed, '#prompt') MayaApp.changed(self, event: Input.Changed) -> None`

Każda zmiana pola: odświeża menu podpowiedzi (komendy po `/`, pliki po `@`).

#### `MayaApp.menu_show(self, items: list[Suggestion]) -> None`

Pokazuje menu z podpowiedziami (pierwsza podświetlona) albo je chowa, gdy pusto. Komendy: lista nazw i panel z
objaśnieniem podświetlonej (D-53); pliki: sama lista.

#### `MayaApp._command_label(self, s: Suggestion) -> Text`

Wiersz listy komend: nazwa i licznik czekających plików przy /review.

#### `MayaApp.command_state(self, name: str) -> str`

Obecny stan ustawienia komendy do panelu ("teraz: …"); pusty, gdy komenda nie ma stanu.

#### `MayaApp._menu_detail(self, index: int | None) -> None`

Panel z objaśnieniem podświetlonej komendy: opis, przykład, stan, skrót.

#### `@on(OptionList.OptionHighlighted, '#menu') MayaApp.menu_highlighted(self, event: OptionList.OptionHighlighted) -> None`

Zmiana podświetlenia (strzałki, mysz) odświeża panel z objaśnieniem.

#### `MayaApp.on_resize(self, event) -> None`

Wąskie okno: objaśnienie komendy pod listą zamiast obok.

#### `MayaApp.menu_hide(self) -> None`

Chowa menu podpowiedzi.

#### `MayaApp.menu_move(self, step: int) -> None`

Strzałka w górę lub w dół po menu (gdy otwarte).

#### `MayaApp.menu_accept(self, index: int | None=None) -> bool`

Wstawia podświetloną (albo wskazaną) podpowiedź do pola; folder od razu pokazuje swoją zawartość.

Zwraca False, gdy menu było zamknięte (nic nie wstawiono).

#### `@on(OptionList.OptionSelected, '#menu') MayaApp.menu_clicked(self, event: OptionList.OptionSelected) -> None`

Klik w podpowiedź myszą: komenda uruchamia się od razu, plik lub folder trafia do pola.

#### `@on(Input.Submitted, '#prompt') MayaApp.submit(self, event: Input.Submitted) -> None`

Enter: przy otwartym menu najpierw wstawia podpowiedź (jeśli różni się od wpisanego); potem komenda, `@plik`
albo pytanie.

#### `MayaApp._run_typed(self, text: str) -> None`

Komenda wpisana albo wybrana z listy: czyści pole, zostawia ślad w rozmowie (poza komendami-akcjami) i ją wykonuje.

#### `@on(Button.Pressed, '#suggestions Button') MayaApp.suggestion(self, event: Button.Pressed) -> None`

Kliknięcie przykładowego pytania zadaje je od razu.

#### `@on(OptionList.OptionSelected, '.action-list') MayaApp.action_listed(self, event: OptionList.OptionSelected) -> None`

Wybór z listy akcji w wypowiedzi Mayi (klik albo Enter): jak przycisk akcji; fokus wraca do pola pytania.

#### `@on(Button.Pressed, '.action') MayaApp.action_button(self, event: Button.Pressed) -> None`

Przycisk akcji w wypowiedzi Mayi (np. "Sprawdź" dla wskazanego pliku) wykonuje swoją komendę.

#### `MayaApp.file_actions(self, text: str) -> None`

Samo `@plik`: pyta, co zrobić z plikiem (sprawdzić albo wgrać), zamiast szukać słów ze ścieżki.

#### `MayaApp.run_command(self, text: str) -> None`

Wykonuje komendę z pola, przycisku albo palety; nieznana komenda = podpowiedź, jak zobaczyć listę.

#### `MayaApp.cmd_status(self) -> None`

/status: stan archiwum, liczba dokumentów i czy działa model (sprawdzane w wątku).

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._status(self, bubble: MayaBubble) -> None`

Pobiera stan w wątku i pokazuje go w wypowiedzi Mayi.

#### `MayaApp.cmd_check(self, rest: str) -> None`

/check [@plik]: diagnoza jednego pliku krok po kroku (tylko odczyt); bez pliku okno wyboru.

#### `MayaApp._check_path(self, path: Path | None) -> None`

Uruchamia diagnozę wskazanego pliku (None = anulowano).

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._diagnose(self, path: Path, bubble: MayaBubble) -> None`

Diagnoza w wątku (`maya.diagnoza`), wynik jako tabela kroków z podglądem tekstu (identyfikatory zamaskowane).

#### `MayaApp.cmd_upload(self, rest: str) -> None`

/upload [@plik|@folder]: bez ścieżki okno wyboru (start w Pobranych); folder: lista plików do zaznaczenia.

#### `MayaApp._upload_target(self, path: Path | None) -> None`

Plik od razu do planu; folder: okno z listą plików (obsługiwane formaty zaznaczone); None = anulowano.

#### `MayaApp._plan(self, paths: list[Path] | None) -> None`

Plan wgrania w wątku (hash, rozpoznanie typu, nazwa); None albo pusto = anulowano.

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._make_plan(self, paths: list[Path], bubble: MayaBubble) -> None`

Planuje w wątku i otwiera okno planu w wątku interfejsu.

#### `MayaApp._show_plan(self, bubble: MayaBubble, items, problems: list[str]) -> None`

Podsumowanie planu w rozmowie i okno planu z "Zapisz" / "Anuluj".

#### `MayaApp._commit(self, ok: bool, items) -> None`

Zapis po "Zapisz" (w wątku); "Anuluj" niczego nie zmienia.

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._do_commit(self, items, bubble: MayaBubble) -> None`

Zapisuje w wątku i pokazuje, co trafiło do archiwum i do przeglądu.

#### `MayaApp._failed(self, bubble: MayaBubble, message: str) -> None`

Błąd operacji w wątku: komunikat w wypowiedzi i odblokowane pole.

#### `MayaApp.cmd_review(self, rest: str) -> None`

/review [@plik]: lista plików z `_wplyw/`, które czekają na ręczny opis; z plikiem od razu okno opisu.

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._review(self, target: Path | None, bubble: MayaBubble) -> None`

W wątku: pliki do przeglądu (bez modelu); dla wskazanego pliku także podgląd i podpowiedzi do okna opisu.

#### `MayaApp._review_list(self, bubble: MayaBubble, items) -> None`

Lista plików do przeglądu z powodem i przyciskami "Opisz" (pierwsze `REVIEW_BUTTONS`).

#### `MayaApp._review_done(self, item, got: dict | None) -> None`

Po oknie opisu: plan zapisu (z "Zapisz" jak przy wgrywaniu) albo plik zostaje na później (przy poprawce przed
wgraniem: nic nie zostało zapisane).

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._review_plan(self, item, got: dict, bubble: MayaBubble) -> None`

Plan dla ręcznie opisanego pliku (w wątku), potem okno planu.

#### `MayaApp.cmd_fix(self, rest: str) -> None`

"Popraw i wgraj" po /check: okno opisu wypełnione tym, co Maya rozpoznała; poprawiasz błędne pola, potem plan
i "Zapisz" (zapis tylko po zgodzie, oryginał spoza archiwum zostaje na miejscu).

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._fix(self, path: Path, bubble: MayaBubble) -> None`

W wątku: diagnoza (z pamięci po /check albo szybka, bez modelu), duplikat?, podpowiedzi do okna.

#### `MayaApp.cmd_me(self, rest: str) -> None`

/me: kim jesteś w dokumentach. `/me Imię Nazwisko` dodaje nazwę, `/me remove NAZWA` usuwa; lista z przyciskami.

Maya wybiera jako kontrahenta stronę dokumentu, która NIE jest Tobą. Zapis lokalny (`~/.config/maya/ja.yaml`),
same nazwy: nigdy PESEL-u, NIP-u ani numerów kont.

#### `MayaApp.cmd_index(self) -> None`

/index: przebudowa indeksu wyszukiwania z kart (w wątku) i raport kart uszkodzonych lub bez pliku.

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._index(self, bubble: MayaBubble) -> None`

Przebudowa indeksu w wątku.

#### `MayaApp.cmd_okf(self) -> None`

/okf: zgodność archiwum z formatem OKF v0.2 (tylko odczyt, w wątku): uwagi i werdykt.

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._okf(self, bubble: MayaBubble) -> None`

Walidacja OKF w wątku.

#### `MayaApp.cmd_path(self, rest: str) -> None`

/path: gdzie jest archiwum i czy Maya je widzi; `/path @folder` albo okno wyboru ustawia nowe miejsce;
`/path create @folder` zakłada strukturę archiwum w pustym folderze (po kliknięciu, nic nie nadpisuje).

#### `MayaApp._set_archive(self, path: Path, create: bool=False) -> None`

Nowe miejsce archiwum: sprawdzenie, (na życzenie) założenie struktury, przełączenie i zapis w konfiguracji.

#### `@work(thread=True, group='ops', exit_on_error=False) MayaApp._switch_archive(self, path: Path, create: bool, bubble: MayaBubble) -> None`

W wątku: (opcjonalnie) struktura archiwum, przełączenie, indeks, zapis ścieżki w konfiguracji.

#### `MayaApp.cmd_mode(self, rest: str) -> None`

/mode [rozmowa|zapytania]: przełącza między pytaniami do archiwum a rozmową z modelem (bez archiwum).

#### `MayaApp.converse(self, text: str) -> None`

Rozmowa: dymek użytkownika, wypowiedź Mayi z animacją do pierwszego słowa, potem tekst pisany na żywo.

#### `@work(thread=True, exclusive=True, group='ask', exit_on_error=False) MayaApp._converse(self, text: str, bubble: MayaBubble) -> None`

Wysyła wiadomość z historią rozmowy; fragmenty odpowiedzi trafiają do dymka na bieżąco.

#### `MayaApp.ask(self, question: str) -> None`

Dymek użytkownika, wypowiedź Mayi w stanie "myślę" i odpowiadanie w wątku (pole zablokowane do odpowiedzi).

#### `@work(thread=True, exclusive=True, group='ask', exit_on_error=False) MayaApp.answer(self, question: str, bubble: MayaBubble) -> None`

Pytanie do archiwum w wątku; wynik (albo błąd) wraca do wątku interfejsu.

#### `MayaApp.open_document(self, path: Path) -> None`

Otwiera źródło w domyślnym programie systemu z powiadomieniem (błąd = powiadomienie, nie wyjątek).

#### `MayaApp.action_open_commands(self) -> None`

Ctrl+P: menu komend z objaśnieniami (wstawia `/` do pola).

#### `MayaApp.action_pick_theme(self) -> None`

/theme: okno z listą motywów; strzałki od razu przełączają kolory, Enter zostawia, Esc przywraca poprzedni.

#### `MayaApp.action_next_theme(self) -> None`

Następny motyw Mayi z `THEMES` (Ctrl+T, /theme), z powiadomieniem o polskiej nazwie.

#### `MayaApp.action_clear(self) -> None`

Czyści rozmowę i przywraca ekran powitalny (Ctrl+L, /clear); w trybie rozmowy model zapomina też jej historię.

#### `MayaApp.action_help(self) -> None`

Pomoc w rozmowie (/help): o co pytać, komendy po `/`, pliki po `@` i skróty.

## Funkcje

### `maya_theme(name: str) -> Theme`

Motyw Mayi: grafitowa baza (`BASE`) i akcent z `MAYA_THEMES` (ramki, romb, podpowiedzi, zaznaczenie).

### `open_file(path: Path) -> None`

Otwiera plik w domyślnym programie systemu (Linux: xdg-open, macOS: open, Windows: startfile); bez powłoki.

### `too_wide(content, width: int) -> bool`

Czy treść dymka nie zmieści się w jednej linii szerokości `width` (wtedy dymek ma stałą szerokość i tekst się
zawija); tabele i grupy Rich zawsze dostają stałą szerokość, bo dopasowanie do treści by je zwinęło.

### `seconds(value: float) -> str`

Czas po polsku z jedną cyfrą po przecinku: `3,4 s`.

### `stage(elapsed: float, stages=STAGES) -> str`

Nazwa etapu dla upływającego czasu (np. od "Szukam w archiwum" do "Pytam model").

### `logo_pixels(px: int=LOGO_PX) -> list[list[float | None]]`

Piksele logo B: dla każdego piksela położenie w gradiencie (0..1) albo None (tło); bez pustych wierszy, parzysta
liczba wierszy (dwa piksele na linię). Piksel należy do logo, gdy po obrocie o -45° leży w zaokrąglonym kafelku.

### `_shade(t: float) -> str` _(wewnętrzna)_

Kolor gradientu marki dla położenia `t` (0..1).

### `logo() -> Text`

Logo B z półbloków: górny piksel to kolor znaku `▀`, dolny to jego tło (albo sam `▄`), puste = spacja.

### `documents_label(n: int) -> str`

Liczba dokumentów po polsku: 1 dokument, 2 dokumenty, 5 dokumentów, 22 dokumenty.

### `documents_folder(home: Path) -> Path`

Folder dokumentów użytkownika: `XDG_DOCUMENTS_DIR` z `~/.config/user-dirs.dirs` (Linux), potem `Dokumenty`
albo `Documents` (Windows, macOS, Linux po angielsku); gdy żadnego nie ma, katalog domowy.

### `boot_text(st: Status | None, with_model: bool=True, accent: str='green') -> Text`

Linie startowe pod logo (jak ekran startowy na stronie): sprawdzanie, potem ✓ (w kolorze motywu `accent`) albo ✗
dla archiwum i modelu.

### `search_frame(n: int) -> Text`

Klatka animacji "szukam": `SEARCH_TILES` kafelków, świeci kafelek `n % SEARCH_TILES` (◆), reszta przygaszona (◇).

Kolor daje motyw (`$primary` w CSS), więc animacja pasuje do każdego motywu; przygaszenie to styl `dim`.

### `size_label(path: Path) -> str`

Rozmiar pliku po polsku (B, KB, MB); `?`, gdy nie da się odczytać.

### `run_tui(maya: Maya) -> int`

Uruchamia interfejs Mayi i zwraca kod wyjścia 0.
