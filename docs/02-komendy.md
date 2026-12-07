# Komendy

Wszystko uruchamiasz z katalogu repo przez `uv run …`. Opcje każdego polecenia: `--help`.
Konfiguracja przez `.env` (zob. [03-formaty-danych.md](03-formaty-danych.md#zmienne-środowiskowe)).

## `maya` (interfejs na co dzień)

```
maya [--root ŚCIEŻKA] [--db PLIK] [--no-model]
```

Pełny ekran w terminalu (TUI, Textual; D-45, D-49, D-52). Polecenie działa z każdego katalogu po jednorazowej instalacji
`uv tool install --editable .` (w katalogu repo; trafia do `~/.local/bin/maya`). Instalacja jest edytowalna: zmiany w kodzie
działają od razu. **Po zmianie zależności w `pyproject.toml` powtórz to samo polecenie.** W repo zawsze działa też
`uv run maya`. Usunięcie: `uv tool uninstall maya`. Kto używa Mayi na własnych dokumentach i jednocześnie ją rozwija,
instaluje osobistą Mayę z `main` (`scripts/aktualizuj.sh`, bez `--editable`), a kod roboczy uruchamia przez
`scripts/dev.sh`: zob. [07-jak-pracowac.md](07-jak-pracowac.md#używanie-na-własnych-dokumentach-i-poprawki-dwie-mayi). Klasyczny widok linia po linii został usunięty (D-52).

| Opcja | Znaczenie |
|---|---|
| `--root` | korzeń archiwum; domyślnie `ARCHIWUM_ROOT` (`/path`), potem pierwsze niepuste z `ARCHIWUM_KANDYDACI` |
| `--db` | plik indeksu; domyślnie `MAYA_INDEX_DB` albo `~/.local/share/maya/index.sqlite` |
| `--no-model` | bez Bielika: pytania tylko wskazują pliki, tagowanie tylko regułami, bez trybu rozmowy |

Kod wyjścia: 0 normalnie, 2 gdy uruchomione bez interaktywnego terminala.

**Pierwsze uruchomienie (D-69).** Gdy nic nie wskazuje archiwum (ani `ARCHIWUM_ROOT`, ani `ARCHIWUM_KANDYDACI`), Maya wita
się, mówi, że wszystko zostaje na komputerze, i proponuje `<Dokumenty>/Maya-archiwum` (folder dokumentów z
`user-dirs.dirs`, potem `Dokumenty` albo `Documents`) albo "Wybierz inny folder". Po założeniu archiwum pyta o imię
i nazwisko w dokumentach i wpisuje w pole `/me `. Wskazane, ale niedostępne archiwum (odłączony pendrive) to nie
pierwsze uruchomienie: wtedy Maya tylko mówi, że go nie widzi.

### Ekran i wygląd

Górny pasek: `◆ maya` i tryb, po prawej model (zielona albo czerwona kropka), archiwum i liczba dokumentów. Ekran
powitalny jak ekran startowy na stronie: logo z czterech rombów (półbloki, gradient marki), "maya", linie ✓/✗ dla
archiwum i modelu, cztery przykładowe pytania do kliknięcia. Wypowiedzi to zaokrąglone dymki:
"Ty" po prawej, "◆ Maya" po lewej; źródło pod odpowiedzią po `⎿` (klik otwiera dokument). Podczas pracy w dymku Mayi
`◆ ◇ ◇ ◇` (światło wędruje po kafelkach), nazwa etapu i licznik sekund. Pięć motywów Mayi (Ctrl+T, `/theme` z podglądem): zieleń Mayi
(domyślna), lazurowy ocean, fiołkowy fiolet, pustynny piach, kwitnąca róża; wbudowane motywy Textual w palecie (Ctrl+P).

### Komendy (wpisz `/` albo Ctrl+P)

Po `/` pojawia się lista komend, a obok panel z objaśnieniem podświetlonej: co robi (dla kogoś, kto nie zna Mayi), przykład,
stan "teraz" i skrót (D-53). Pisanie po `/` filtruje po nazwie i po opisie ("/kim" znajdzie `/me`, "/arch" komendy o
archiwum); kolejność komend jest zawsze ta sama, przy `/review` licznik czekających plików. Strzałki wybierają, Enter uruchamia,
Tab wstawia komendę do pola (żeby dopisać argument), Esc zamyka. W oknie węższym niż 90 kolumn objaśnienie jest pod listą.
W rozmowie komenda zostawia małą szarą linię `› /komenda` (bez śladu: `/theme`, `/clear`, `/exit`).

| Wpisujesz | Co się dzieje | Zapisuje? |
|---|---|---|
| zwykły tekst | pytanie do archiwum: odpowiedź z kart i źródło; "gdzie jest…"/"pokaż…" = lista dokumentów; brak trafień = "Nie wiem" | nie |
| `/upload` | okno z drzewem folderów (skróty Pobrane, Dokumenty, Pulpit, Dom); folder: lista plików z polami wyboru; potem okno planu z "Zapisz" / "Anuluj". `/upload @plik` i `/upload @folder` bez okna wyboru | po "Zapisz" |
| `/check [@plik]` | co Maya zrobi z plikiem, krok po kroku (odczyt, polecenie w treści, reguły, osobno model, pola, tagi, werdykt); przyciski "Wgraj ten plik" i "Popraw i wgraj" (okno z polami rozpoznanymi przez Mayę do poprawienia, z rokiem podatkowym dla PIT-u; potem plan i "Zapisz") | nie (zapis dopiero po "Zapisz") |
| `/review` | pliki z `_wplyw/`, których Maya nie była pewna: klikalna lista z powodem (strzałki i Enter też działają); okno opisu: podgląd, typ (start na podpowiedzi Mayi), podtyp, kontrahent, data (RRRR-MM-DD), opis dla plików bez tekstu; zła data albo Ty jako kontrahent = błąd w oknie; dalej plan z "Zapisz" jak przy wgrywaniu. `/review @plik` od razu otwiera okno | po "Zapisz" |
| `/me`, `/me Imię Nazwisko`, `/me remove NAZWA` | kim jesteś w dokumentach: lista nazw z przyciskami "Usuń", dopisanie, usunięcie; zapis lokalny w `~/.config/maya/ja.yaml` (tylko nazwy) | zapis lokalnej konfiguracji |
| `/mode`, `/mode chat`, `/mode documents` | przełącza pytania o dokumenty i rozmowę z modelem (model NIE widzi archiwum); w rozmowie odpowiedź pisana na żywo (oddychający podpis "◆ Maya", kursor w kolorze motywu); powrót czyści pamięć rozmowy | nie |
| `/path`, `/path @folder` | gdzie jest archiwum i czy Maya je widzi (np. odłączony pendrive: "Nie widzę Twojego archiwum"); przycisk "Wskaż folder archiwum"; nowe miejsce przełącza Mayę, przebudowuje indeks i zostaje zapamiętane w `~/.config/maya/.env`; w folderze bez archiwum przycisk "Załóż archiwum tutaj" | zapis lokalnej konfiguracji; struktura archiwum tylko po kliknięciu |
| `/status` | archiwum, dokumenty, pliki czekające we wpływie, model | nie |
| `/index` | przebudowa indeksu z kart; zgłasza karty uszkodzone i bez pliku | tylko indeks lokalny |
| `/okf` | zgodność archiwum z OKF v0.2: uwagi (do 40) i werdykt | nie |
| `/help` | co umie Maya, komendy, skróty | nie |
| `/theme` | lista motywów z podglądem na żywo: strzałki od razu zmieniają kolory, Enter zostawia, Esc wraca do poprzedniego; Ctrl+T przełącza po kolei bez listy | nie |
| `/clear` (Ctrl+L) | czysta rozmowa z ekranem powitalnym; w trybie rozmowy model zapomina historię | nie |
| `/exit` (Ctrl+Q) | koniec | nie |
| `@plik` | menu ścieżek folder po folderze; samo `@plik` pyta: "Sprawdź" albo "Wgraj" | nie |

Długie operacje (pytanie, plan, zapis, diagnoza, przegląd, indeks, OKF, rozmowa) idą w wątku roboczym; pole pytania jest
wtedy zablokowane. Pliki spoza archiwum są kopiowane (oryginał zostaje), pliki z `_wplyw/` przenoszone, duplikaty nigdy nie
są zapisywane.

### Co woła co (dla debugowania)

| Akcja | Ścieżka wywołań |
|---|---|
| pytanie | `MayaApp.ask` -> `MayaApp.answer` (wątek) -> `Maya.ask_full` -> `ask.answer_full` -> `index.search` (+ `LLMClient.chat`) -> `MayaBubble.show_answer` |
| `/upload` | `MayaApp.cmd_upload` -> `PickPathScreen` -> `service.list_folder` -> `SelectFilesScreen` -> `Maya.plan` (wątek) -> `PlanScreen` -> `Maya.commit` (wątek) -> `ingest.apply_item` / `park_item` -> `index.add` |
| `/review` | `MayaApp.cmd_review` -> `Maya.review_items` (wątek) -> `ReviewScreen` (`classify.review_guess`, `fields.*`) -> `Maya.manual` -> `ingest.plan_manual` -> `PlanScreen` -> `Maya.commit` |
| `/mode` + tekst | `MayaApp.converse` -> `Conversation.send` (wątek, strumień) -> `MayaBubble.stream` -> `MayaBubble.end_stream` |
| `/index` | `MayaApp.cmd_index` -> `Maya.rebuild_index` -> `index.rebuild` |
| `/check` | `MayaApp.cmd_check` -> `diagnoza.diagnose` (wątek) -> `diagnoza.render` / `excerpt` |

## Skrypty (te same funkcje bez interfejsu)

| Polecenie | Do czego | Kody wyjścia |
|---|---|---|
| `uv run python -m maya.ingest [--apply] [--yes] [--no-model] [--root] [--db]` | przetwarza `_wplyw/`; bez `--apply` tylko pokazuje plan i karty | 0 ok, 1 odmowa, 2 brak archiwum |
| `uv run python -m maya.ask PYTANIE… [--no-model] [--root] [--db]` | jedno pytanie, odpowiedź + pliki | 0, 2 brak archiwum |
| `uv run python -m maya.index rebuild [--root] [--db]` | indeks od zera z kart | 0, 2 |
| `uv run python -m maya.diagnoza PLIK [--bez-tresci] [--no-model]` | to samo co `/check`, bez interfejsu; kod 2 = brak pliku | 0, 2 |
| `uv run python -m maya.okf check\|refresh [--root]` | `check`: walidacja OKF (kod 1 = są błędy); `refresh`: odtwórz `index.md` | 0, 1, 2 |
| `uv run python -m maya.migrate [--root] [--apply] [--yes]` | migracja kart v1 -> OKF v0.2; dry-run domyślnie, kopie `*.v1.bak`, dokumenty bez zmian | 0, 1 odmowa, 2 |
| `uv run python -m maya.init_archive [--root] [--apply] [--yes]` | struktura katalogów + ZASADY.md; bez `--apply` dry-run | 0, 1 odmowa, 2 |

Uwaga: nowy, pusty katalog jest dla `find_archive_root()` "niedostępny" (pusty punkt montowania), więc
pierwsze `init_archive` dla nowego archiwum uruchamiaj z jawnym `--root`.

## Narzędzia deweloperskie

| Polecenie | Do czego |
|---|---|
| `uv run pytest` | testy bez modelu (domyślnie pomija `integration`) |
| `uv run pytest -m integration` | test z prawdziwą Ollamą |
| `uv run python scripts/eval.py [--no-model]` | golden set na syntetycznym archiwum w katalogu tymczasowym; kod 0 tylko przy komplecie |
| `uv run python scripts/eval_classify.py [--out docs/eval-wyniki.md]` | klasyfikacja modelem na 16 dokumentach bez słów kluczowych: instrukcje wyłączone vs włączone vs cały potok; liczy fałszywe przyjęcia |
| `MAYA_SKILLE=0 maya` | wyłącza wstrzykiwanie instrukcji do promptów (do pomiarów) |
| `uv run python scripts/benchmark.py [--model TAG] [--runs N] [--out PLIK]` | tok/s i RAM modelu; dopisuje do `docs/pomiary.md` |
| `uv run python scripts/gen_docs.py [--check]` | generuje `docs/referencja/` z kodu; `--check` = czy aktualne |
| `uv run python scripts/backlog.py [--check]` | podsumowanie backlogu; `--check` = walidacja formatu |
| `uv run python scripts/site.py [--apply \| --check]` | strona `web/index.html`: wstawia roadmapę (`ROADMAP.md`), changelog (`CHANGELOG.md`) i kontrybutorów (git, bez e-maili); domyślnie dry-run; `--check` = czy roadmapa i changelog na stronie są aktualne |

## Model w Ollamie

```bash
ollama serve                                                    # jeśli nie działa (zob. M-009)
ollama pull SpeakLeash/bielik-1.5b-v3.0-instruct:Q8_0           # oryginał (zły szablon czatu)
ollama create maya-bielik-1.5b -f modelfiles/bielik-1.5b.Modelfile   # wariant z poprawnym ChatML
ollama ps                                                       # co jest załadowane i ile zajmuje
```
