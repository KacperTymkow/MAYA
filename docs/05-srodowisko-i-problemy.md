# Środowisko i typowe problemy

## Sprzęt i ograniczenia

Laptop z Intel Whiskey Lake, Fedora, 4 rdzenie, **15 GB RAM, bez GPU** (inferencja tylko na CPU). Zwykle większość RAM-u
zajmują inne programy (przeglądarka ok. 9 GB w pomiarze 2026-10-08). Zakładaj ok. 3 GB wolnego.

## Instalacja od zera

```bash
git clone git@github.com:KacperTymkow/MAYA.git ~/MAYA && cd ~/MAYA
uv sync                                        # Python >= 3.12, zależności z uv.lock
cp .env.example .env                           # i ustaw ARCHIWUM_ROOT / MAYA_INDEX_DB
ollama serve &                                 # Ollama jest w /usr/local/sbin/ollama, bez usługi systemd
ollama pull SpeakLeash/bielik-1.5b-v3.0-instruct:Q8_0
ollama create maya-bielik-1.5b -f modelfiles/bielik-1.5b.Modelfile
uv run pytest && uv run pytest -m integration
uv tool install --editable .                   # polecenie `maya` z każdego katalogu (na własnych dokumentach: docs/07, dwie Mayi)
```

Archiwum deweloperskie (lokalne, w `.gitignore`):

```bash
uv run python -m maya.init_archive --root dev-archiwum --apply --yes
cp tests/fixtures/wplyw/* dev-archiwum/_wplyw/      # opcjonalnie: dane syntetyczne
uv run maya                                         # potem /upload
```

## Dysk archiwum

Archiwum to zwykły folder: na dysku laptopa, pendrivie, dysku USB albo dysku sieciowym zamontowanym w systemie.
Maya bierze go z `/path` (`ARCHIWUM_ROOT`). Jeśli ten sam dysk bywa podłączany na dwa sposoby (np. przez router
i kablem), wpisz oba miejsca w `ARCHIWUM_KANDYDACI` w kolejności sprawdzania; wygrywa pierwsze niepuste.

| Sytuacja | Co się dzieje |
|---|---|
| dysk sieciowy z automountem | pierwszy dostęp trwa kilka sekund (to nie awaria) |
| dysk niepodłączony | Maya startuje, pytania działają z lokalnego indeksu |

Dysk FAT32: limit 4 GB na plik, brak uprawnień (`rsync -rt`, nie `-a`), brak dziennika. Na dysku archiwum nie
trzymamy Gita, SQLite ani plików otwartych do długiego zapisu. Przed odłączeniem: `sync` i odmontowanie.
Zasady bezpieczeństwa wbudowane w kod: [01-architektura.md](01-architektura.md#zasady-wbudowane-w-kod).

## Typowe problemy

| Objaw | Przyczyna | Co zrobić |
|---|---|---|
| `model: … (NIEDOSTĘPNY)` w banerze, "Nie można połączyć z http://localhost:11434" | `ollama serve` nie działa (ginie z sesją, w której go uruchomiono) | `ollama serve &`; trwałe rozwiązanie: M-009 |
| `archiwum niedostępne: ARCHIWUM_ROOT=… nie istnieje albo jest puste` | zła ścieżka w `.env` albo nowy pusty katalog | popraw `.env`; dla nowego archiwum `init_archive --root … --apply` |
| `archiwum niedostępne (sprawdzono: …)` | dysk niepodłączony, dysk sieciowy się budzi, inna sieć | sprawdź sieć / kabel; jedna próba wystarczy, kod nie ponawia w pętli |
| `archiwum niedostępne: nie wskazano, gdzie leży` | brak `ARCHIWUM_ROOT` i `ARCHIWUM_KANDYDACI` | wskaż folder komendą `/path` |
| Bielik powtarza pytanie albo pisze bełkot | użyty oryginalny model `SpeakLeash/…` ze złym szablonem (Llama-3 zamiast ChatML) | `LLM_MODEL=maya-bielik-1.5b` (własny szablon czatu, zob. "Model w Ollamie" w [02-komendy.md](02-komendy.md)) |
| Model odpowiada "Nie wiem", choć dane są w dokumencie | parafraza ("zapłaciłem" vs "do zapłaty") albo za długi prompt | M-006; nie wydłużaj promptu bez ewaluacji |
| Model zmyśla o sobie (imię, "GPT-3.5") | mały model; w trybie rozmowa to oczekiwane | traktuj tryb rozmowa jako niewiarygodną; fakty tylko z archiwum |
| Przygaszone albo inne kolory w Mayi | terminal bez truecolor (Textual obniża kolory) | terminal z truecolor (GNOME Terminal, Konsole, kitty, Windows Terminal, iTerm2) |
| `maya: command not found` | polecenie niezainstalowane albo `~/.local/bin` poza `PATH` | w repo: `uv tool install --editable .`; `uv tool update-shell` dodaje katalog do `PATH` |
| `maya` z innego katalogu widzi inne archiwum / model | wczytany inny plik konfiguracji albo zmienna w środowisku | `/status` -> wiersz "konfiguracja"; kolejność w [03-formaty-danych.md](03-formaty-danych.md#zmienne-środowiskowe) |
| `ModuleNotFoundError` po dodaniu biblioteki | zainstalowane narzędzie ma stare zależności | w repo ponownie `uv tool install --editable .` |
| Dokument z dwiema stronami idzie do przeglądu z powodem "nie wie, kim jesteś" | brak profilu właściciela, więc Maya nie wybiera kontrahenta (pierwsza strona mogłaby być Tobą) | `/me` i wpisz swoją nazwę; potem wgraj plik jeszcze raz |
| `Maya wymaga interaktywnego terminala` | `maya` uruchomione w potoku lub bez TTY | do skryptów użyj `python -m maya.ask` / `maya.ingest` |
| Test pokazuje stare zachowanie po edycji | cache bajtkodu: plik zmieniony 2x w tej samej sekundzie bez zmiany rozmiaru | usuń `__pycache__` (polecenie w [04-testy-i-ewaluacja.md](04-testy-i-ewaluacja.md#gdy-test-nie-przechodzi)) |
| `test_reference_is_up_to_date` nie przechodzi | zmieniony kod, nieodświeżona referencja | `uv run python scripts/gen_docs.py` i commit |
| Mało RAM-u, system zwalnia przy modelu | inne programy zajmują pamięć | `ollama ps`; model zwalnia się sam po 5 min bezczynności |

## Strona internetowa (Vercel)

Statyczna strona Mayi po angielsku leży w [web/](../web/) (czysty HTML; jedyny kod serwera to `web/api/github.mjs` z
gwiazdkami, forkami i kontrybutorami z GitHuba, D-61). Projekt `maya` (plan Hobby), adres
https://maya-si.vercel.app. Wdrożenie z CLI (bez folderu `.vercel` w repo), tylko za zgodą Kacpra:

```bash
VERCEL_ORG_ID=<team-id> VERCEL_PROJECT_ID=<project-id> vercel deploy web --prod --yes
```

Roadmapa, changelog i kontrybutorzy na stronie pochodzą z [ROADMAP.md](../ROADMAP.md), [CHANGELOG.md](../CHANGELOG.md) i
historii git: `uv run python scripts/site.py --apply`. Instalator danego systemu włącza flaga `READY` w `web/index.html`,
gdy obok leży przetestowany `install.sh` / `install.ps1` (pilnuje tego `tests/test_web.py`). D-47, D-48, D-61.
Obrazki README (`docs/img/`) generuje `uv run python scripts/readme_art.py --apply` z pomiarów i wyników ewaluacji.

## Pomiary modeli

Surowe wyniki: [pomiary.md](pomiary.md). Skrót (2026-10-08, CPU): Bielik 1.5B Q8_0 ok. 7–10 tok/s,
czas do pierwszego tokenu 0,1–1,4 s po załadowaniu, ok. 1,9 GB RAM (Ollama + runner).
Bielik 4.5B Q8_0 waży 5,1 GB i się nie mieści (M-018).
