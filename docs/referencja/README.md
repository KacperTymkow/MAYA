<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# Referencja kodu

Generowana z kodu. Opis architektury i przepływów: [01-architektura.md](../01-architektura.md).

| moduł | do czego służy |
|---|---|
| [`maya.__init__`](maya.__init__.md) | Maya: lokalna asystentka i archiwum papierów. |
| [`maya.archive`](maya.archive.md) | Wykrywanie korzenia archiwum i bezpieczna praca na ścieżkach względnych. |
| [`maya.ask`](maya.ask.md) | Pytanie -> karty z indeksu -> wskazanie pliku i jego położenia (+ krótka odpowiedź modelu). |
| [`maya.cards`](maya.cards.md) | Karty dokumentów w formacie OKF v0.2 (Open Knowledge Format, Google Cloud). |
| [`maya.classify`](maya.classify.md) | Tagowanie dokumentów: najpierw reguły, model tylko dla reszty. |
| [`maya.cli`](maya.cli.md) | Polecenie `maya`: uruchamia interfejs Mayi w terminalu (pełny ekran, `maya.tui`). |
| [`maya.config`](maya.config.md) | Konfiguracja z zmiennych środowiskowych i plików `.env`. Żadnych sekretów w kodzie. |
| [`maya.diagnoza`](maya.diagnoza.md) | Diagnostyka jednego pliku: co Maya robi z dokumentem krok po kroku (tylko odczyt, nic nie zapisuje). |
| [`maya.doctypes`](maya.doctypes.md) | Mapa typów dokumentów: wczytanie `typy-dokumentow.yaml`, walidacja i wyliczanie z niej katalogów, nazw i tagów. |
| [`maya.extract`](maya.extract.md) | Ekstrakcja tekstu z plików wpływu (txt, md, eml, PDF). Pracuje na bajtach w pamięci, oryginału nie zmienia. |
| [`maya.fields`](maya.fields.md) | Heurystyczna ekstrakcja pól: data dokumentu, kontrahent, okres obowiązywania, okres rozliczeniowy. |
| [`maya.index`](maya.index.md) | Indeks wyszukiwania: SQLite FTS5, trzymany LOKALNIE (nie na FAT32), w pełni odtwarzalny z kart. |
| [`maya.ingest`](maya.ingest.md) | Ingest: `_wplyw/` -> hash, duplikaty, tagowanie, nazwa, katalog, karta. Domyślnie dry-run. |
| [`maya.init_archive`](maya.init_archive.md) | Tworzy strukturę katalogów archiwum i `ZASADY.md`. |
| [`maya.llm`](maya.llm.md) | Cienki klient API zgodnego z OpenAI (Ollama). Nic nie zakłada o konkretnym modelu. |
| [`maya.migrate`](maya.migrate.md) | Migracja kart i plików pomocniczych archiwum ze starego formatu (v1) do OKF v0.2. |
| [`maya.okf`](maya.okf.md) | OKF v0.2 dla archiwum: walidator zgodności, `index.md` w katalogach i `log.md` z dziennikiem zmian. |
| [`maya.period`](maya.period.md) | Zakres lat z pytania ("z ostatnich 5 lat", "w zeszłym roku", "od 2021 do 2025", "za 2025"), liczony regułami, bez modelu. |
| [`maya.profile`](maya.profile.md) | Profil właściciela: kim jestem w dokumentach (nazwy, pod którymi występuję), żeby kontrahentem była druga strona. |
| [`maya.prompts`](maya.prompts.md) | Budowa system promptu. Fakty o asystentce wstrzykujemy programowo, nie liczymy na pamięć modelu. |
| [`maya.routing`](maya.routing.md) | Typ dokumentu -> katalog docelowy i nazwa pliku. Cienka warstwa nad mapą typów (`maya.doctypes`). |
| [`maya.service`](maya.service.md) | Warstwa usług: wszystko, co robi Maya, bez kodu interfejsu. Korzysta z niej CLI (i kiedyś GUI). |
| [`maya.skills`](maya.skills.md) | Biblioteka instrukcji Mayi (`skille/`): wczytywanie, wybór dla zadania i wstrzykiwanie do promptów. |
| [`maya.tags`](maya.tags.md) | Tagi dokumentów (pole `tags` w karcie OKF): słownik zamknięty i deterministyczne nadawanie. |
| [`maya.text`](maya.text.md) | Normalizacja tekstu do wyszukiwania. SQLite `remove_diacritics` nie składa `ł`, więc robimy to sami. |
| [`maya.tui`](maya.tui.md) | Interfejs Mayi: pełny ekran w terminalu (TUI, Textual). Czat z zaokrąglonymi dymkami, komendy po `/`, pliki po `@`, |
| [`maya.tui_screens`](maya.tui_screens.md) | Okna dialogowe widoku pełnoekranowego (Textual): wybór pliku lub folderu, zaznaczanie plików z folderu, plan wgrania, |
| [`maya.tui_suggest`](maya.tui_suggest.md) | Podpowiedzi w polu pytania widoku pełnoekranowego: komendy po `/` i pliki lub foldery po `@` (czysta logika, bez Textual). |
| [`maya.validity`](maya.validity.md) | Ważność dokumentów liczona przez kod (nie przez model): ile dni zostało do końca umowy, polisy albo gwarancji. |
| [`scripts/backlog.py`](scripts_backlog.md) | Walidacja i podsumowanie BACKLOG.md. |
| [`scripts/benchmark.py`](scripts_benchmark.md) | Pomiar tokenów/s i RAM-u modelu przez API zgodne z OpenAI. |
| [`scripts/check.py`](scripts_check.md) | Bramka jakości przed commitem: zależności, testy, docstringi, bezpieczeństwo i dokumentacja. |
| [`scripts/eval.py`](scripts_eval.md) | Ewaluacja Mayi na syntetycznym archiwum: ingest fixtures -> indeks -> pytania z questions.yaml. |
| [`scripts/eval_classify.py`](scripts_eval_classify.md) | Ewaluacja klasyfikacji modelem na dokumentach bez słów kluczowych (tests/eval/klasyfikacja.yaml). |
| [`scripts/gen_docs.py`](scripts_gen_docs.md) | Generuje referencję kodu (`docs/referencja/`) z docstringów i AST. Nie edytuj tych plików ręcznie. |
| [`scripts/readme_art.py`](scripts_readme_art.md) | Grafiki do README (SVG w `docs/img/`, wersja jasna i ciemna): baner, zrzut z podpisami, szybkość, jakość odpowiedzi. |
| [`scripts/site.py`](scripts_site.md) | Strona Mayi (`web/index.html`): wstawia roadmapę, changelog i listę kontrybutorów między znaczniki w HTML. |
| [`scripts/snapshot_types.py`](scripts_snapshot_types.md) | Zdjęcie zachowania typów dokumentów: pilnuje, żeby refaktoryzacja (M-079) niczego nie zmieniła po cichu. |

Testy: [katalog testów](testy.md).
