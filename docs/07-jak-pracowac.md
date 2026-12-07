# Jak pracować nad projektem

## Rytuał sesji

Prywatne notatki maintainera (`BACKLOG.md`, `docs/DZIENNIK.md`, `docs/00-start-tutaj.md`, `docs/06-decyzje.md`, `CLAUDE.md`)
leżą na jego dysku, ale nie w repozytorium (D-64). W klonie repo ich nie ma i nie są potrzebne: bramka jakości przyjmuje wtedy
wpis w `CHANGELOG.md`.

**Na początku:** `git status -sb`, `uv sync`, `uv run pytest`; maintainer czyta swoje notatki (gdzie skończył, backlog).

**Na końcu**, zanim zamkniesz laptop albo otworzysz pull request:

1. `uv run python scripts/check.py --audit` przechodzi (bramka D-37: zależności i podatności, testy, docstringi,
   referencja, bezpieczeństwo, dane osobowe, wpis o zmianie; hak `.githooks/pre-commit` wymusza ją przy commicie).
2. Kod się zmienił? `uv run python scripts/gen_docs.py` (odświeża referencję).
3. Zmiana widoczna dla użytkownika? Wpis po angielsku w [CHANGELOG.md](../CHANGELOG.md) (Added, Changed, Fixed, Security,
   Removed); zmiana planów: [ROADMAP.md](../ROADMAP.md). Potem `uv run python scripts/site.py --apply` (strona w `web/`;
   test pilnuje, że roadmapa i changelog na stronie zgadzają się z plikami).
4. Maintainer: backlog (następne wolne ID: `uv run python scripts/backlog.py`), wpis w dzienniku, "Gdzie skończyłem",
   nowe decyzje w dzienniku decyzji.

## Używanie na własnych dokumentach i poprawki (dwie Mayi)

Kod jest jeden (to repo), a prywatne są tylko dane. Na jednym komputerze żyją obok siebie dwie Mayi, które nie dzielą
konfiguracji, archiwum ani indeksu:

| | Osobista Maya | Maya deweloperska |
|---|---|---|
| Uruchamianie | `maya` | `scripts/dev.sh` |
| Kod | `main` z GitHuba (instalacja nie `--editable`) | bieżąca gałąź w repo |
| Konfiguracja, profil `/me`, `/path` | `~/.config/maya/` | `.dev/config/maya/` |
| Archiwum | prawdziwe (wskazane przez `/path`) | `dev-archiwum/` (zmyślone dokumenty) |
| Indeks | `~/.local/share/maya/index.sqlite` | `dev-index.sqlite` |
| Aktualizacja | `scripts/aktualizuj.sh` po scaleniu PR | od razu (to kod roboczy) |

Nie uruchamiaj `uv run maya` w repo bez `scripts/dev.sh`: konfiguracja użytkownika ma pierwszeństwo przed `.env` repo,
więc taka Maya pracowałaby na prawdziwym archiwum.

Droga od problemu do poprawki:

1. **Używasz** osobistej Mayi na swoich dokumentach. Coś nie działa.
2. **Zgłaszasz** w prywatnych notatkach (poza repo): o co pytałeś albo co wgrywałeś, co Maya zrobiła, czego oczekiwałeś,
   którego dokumentu to dotyczy.
3. **Odtwarzasz** przypadek na zmyślonym dokumencie o tej samej budowie (w `dev-archiwum/` i w teście). Prawdziwy dokument
   można przeczytać lokalnie, żeby zrozumieć błąd, ale do repo trafia wyłącznie zmyślona kopia: inne nazwy, adresy,
   kwoty, numery, e-maile w domenach `.example`. Bramka (M-113) odrzuci PESEL i konta z poprawną sumą, obce e-maile i
   wartości z lokalnej listy `.dane-prywatne.txt`.
4. **Naprawiasz** na gałęzi, sprawdzasz przez `scripts/dev.sh` i testy, bramka, pull request, scalenie na GitHubie.
5. **Aktualizujesz** osobistą Mayę (`scripts/aktualizuj.sh`) i sprawdzasz zgłoszony przypadek na prawdziwym dokumencie.

## Konwencje

- Na GitHubie każdy pull request przechodzi te same kontrole (`.github/workflows/`): `tests.yml` (pytest na Pythonie 3.12 i
  3.14, bramka z audytem) i `installer-*.yml` (prawdziwy przebieg instalatora na czystym runnerze, z kodem z PR-a). Scalaj
  dopiero po zielonych kontrolach. Wymuszenie ich przez ochronę gałęzi `main` wymaga publicznego repozytorium albo planu płatnego.
- Po sklonowaniu repo: `git config core.hooksPath .githooks` (hak z bramką jakości jest w repo, ale Git go sam nie włącza).
- Język: kod i identyfikatory po angielsku, docstringi, komentarze, komunikaty i dokumentacja po polsku.
- Każda funkcja, klasa, metoda i moduł ma docstring; stałe mają komentarz (pilnuje `tests/test_docs.py`).
- Każdy skrypt zapisujący ma dry-run domyślnie i pokazuje dokładne ścieżki przed zapisem.
- Tekst z dokumentów jest niezaufany: do modelu tylko w bloku danych, do terminala przez `clean()`.
- Commity: krótki tytuł po polsku (co i po co), w treści szczegóły; ID zadania z backlogu, jeśli jest.
- Format kart i archiwum zmieniaj tylko po sprawdzeniu specyfikacji OKF (D-23) i z migracją (`maya.migrate`).
- Bez nowych zależności bez sprawdzenia dokumentacji (Context7) i wpisu w dzienniku decyzji.

## Przepisy

### Nowy typ dokumentu (np. "faktura") albo nowy podtyp

1. `skille/typy-dokumentow.yaml`: wpis typu (nazwa, `nazwa_ui`, plik, szablon katalogu, dziedziny, `opis_dla_modelu`,
   `regula`, podtypy z tagami i regułami). Z mapy wynikają: etykiety i podtypy, reguły rozpoznawania, definicje w prompcie
   modelu, katalog i nazwa pliku, nazwa w interfejsie, dziedziny i tagi podtypów, katalogi startowe. Kod nie wymaga zmian.
2. `maya/data/ZASADY.md`: opisz nowy katalog (test `test_every_archive_dir_is_described_in_zasady` przypomni, jeśli zapomnisz).
3. Reguła wąsko (fałszywe przyjęcie z pewnością 1,0 jest gorsze niż przegląd); lista `opis_dla_modelu` ma limit 700 znaków
   (test `test_classification_prompt_lists_every_label_and_fits_the_limit`).
4. `uv run python scripts/snapshot_types.py`: obejrzyj różnice (powinny dotyczyć tylko nowego typu), potem `--write`.
5. Test na przykładowym dokumencie i pytanie w golden secie; `uv run python scripts/eval_classify.py`, gdy zmienia się lista
   etykiet modelu (więcej etykiet = więcej pomyłek małego modelu, D-36).
6. [03-formaty-danych.md](03-formaty-danych.md): tabele typów i reguł.

### Nowy tag

- Dziedzina typu albo tag podtypu: wpis w mapie typów (`dziedziny`, `tag` podtypu).
- Tag z treści (np. `do-zaplaty`): reguła w `z_tresci` w `skille/slownik-tagow.yaml` (regex na tekście po `fold()`, czyli bez
  polskich znaków, albo pole karty; `typy:` ogranicza do wybranych typów).

Dodaj test w `tests/test_tags.py` i opis w `skille/tagowanie.md` (sekcja "Zasady tagów"). Własny słownik i własna mapa użytkownika
zastępują domyślne w całości, więc zmiany w repo nie dotyczą osoby z własną kopią.

### Nowa instrukcja (skill)

1. `skille/<nazwa>.md` wg formatu z [skille/README.md](../skille/README.md): nagłówek (`name` = nazwa pliku,
   `opis`, `uzywany_w`), sekcja "Dla modelu" (maks. 700 znaków, tylko jeśli ma trafiać do promptu),
   procedura krok po kroku dla człowieka.
2. Odwołania do kodu jako `` `maya.modul.funkcja` `` (test sprawdza, że istnieją).
3. Jeśli trafia do promptu: `uv run python scripts/eval.py` i `scripts/eval_classify.py` z `MAYA_SKILLE=0`
   i `=1`; porównaj, zanim zostawisz. Zadanie nowego typu (poza `klasyfikacja`, `odpowiedzi`): dopisz je do
   `maya/skills.py: TASKS` i podepnij w kodzie promptu.

### Nowa komenda (np. `/raport`)

1. `maya/service.py`: logika jako metoda `Maya` (bez kodu UI).
2. `maya/tui.py`: metoda `MayaApp.cmd_raport` (długa praca w `@work(thread=True)`, wynik przez `call_from_thread`),
   wpis w słowniku w `MayaApp.run_command`.
3. `maya/tui_suggest.py`: wiersz w `COMMANDS` (menu po `/`, paleta Ctrl+P, `/help`).
4. Test w `tests/test_tui.py`; jeśli zapisuje: "Anuluj" niczego nie zmienia, zapis dopiero po "Zapisz".
5. [02-komendy.md](02-komendy.md): tabela komend i "co woła co".

### Nowe pytanie do golden setu

Dopisz wpis do `tests/eval/questions.yaml` (format w [03-formaty-danych.md](03-formaty-danych.md#pliki-testowe-i-ewaluacyjne)),
jeśli trzeba nowy dokument w `tests/fixtures/wplyw/`, uruchom `uv run python scripts/eval.py` i wpisz
wynik w [04-testy-i-ewaluacja.md](04-testy-i-ewaluacja.md#ewaluacja-golden-set).

### Zmiana modelu

1. Sprawdź tagi i szablon czatu w dokumentacji modelu (nie zgaduj); w razie potrzeby nowy plik
   w `modelfiles/` (zob. D-04).
2. `uv run python scripts/benchmark.py --model TAG` (RAM i tok/s).
3. `LLM_MODEL=TAG uv run python scripts/eval.py`; porównaj z poprzednim wynikiem.
4. Decyzja i wyniki do dziennika decyzji.

## Praca z Claude Code

Claude czyta `CLAUDE.md` (prywatne instrukcje maintainera, poza repozytorium) automatycznie, jeśli leży w katalogu repo.
Na koniec sesji poproś o kroki z "Rytuału sesji".
Nie podłączaj do tego projektu konektorów firmowych (Jira, poczta) (D-20).
