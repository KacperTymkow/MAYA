# Architektura

Szczegóły każdej funkcji: [referencja/](referencja/README.md). Numery decyzji (np. D-49) w kodzie i dokumentacji odsyłają do
dziennika decyzji maintainera (prywatna notatka, poza repozytorium).

## Warstwy

```mermaid
flowchart TD
    K[Kacper w terminalu] --> CLI["maya/cli.py: main<br/>polecenie maya"]
    CLI --> TUI["maya/tui.py: MayaApp<br/>Textual: czat, komendy, wątki"]
    TUI --> SCR["maya/tui_screens.py<br/>okna: wybór, plan, przegląd"]
    TUI --> SUG["maya/tui_suggest.py<br/>podpowiedzi / i @"]
    TUI --> S["maya/service.py: Maya, Conversation<br/>warstwa usług, bez UI"]
    S --> ING["maya/ingest.py<br/>plan i zapis"]
    S --> ASK["maya/ask.py<br/>odpowiedź z kart"]
    S --> IDX["maya/index.py<br/>SQLite FTS5 (lokalnie)"]
    ING --> EXT[maya/extract.py] & CLS[maya/classify.py] & FLD[maya/fields.py] & RT[maya/routing.py] & CRD["maya/cards.py<br/>karty OKF v0.2"] & TAG["maya/tags.py<br/>słownik tagów"]
    S --> OKF["maya/okf.py<br/>walidator, index.md, log.md"]
    CLS --> SKL["maya/skills.py<br/>instrukcje z skille/"]
    ASK --> SKL
    CLS --> LLM["maya/llm.py<br/>API zgodne z OpenAI"]
    ASK --> LLM
    LLM --> OLL[(Ollama: maya-bielik-1.5b)]
    ING --> ARCH[("Archiwum<br/>find_archive_root()")]
    IDX -.odbudowa z kart.-> ARCH
```

- **Interfejs nic nie wie o plikach**, warstwa usług nic nie wie o terminalu. Testy interfejsu uruchamiają aplikację bez
  ekranu (`run_test`) z atrapą usług albo z prawdziwą warstwą usług na archiwum w katalogu tymczasowym.
- **Skrypty** `python -m maya.ingest|ask|index|init_archive` to te same funkcje bez interfejsu
  (dla automatyzacji i debugowania).
- **Model jest wymienny**: wszystko idzie przez `LLMClient` i `LLMConfig` (`.env`). Kod nie zakłada
  niczego o Bieliku poza tym, że mówi po polsku.

## Przepływ: wgranie dokumentu (`/upload`)

```mermaid
flowchart TD
    A[plik / katalog] --> B{pusty? > 4 GB?}
    B -- tak --> R[do przeglądu]
    B -- nie --> C{hash już w indeksie<br/>albo w tej paczce?}
    C -- tak --> D[DUPLIKAT: pomiń]
    C -- nie --> E{format czytelny?<br/>txt, md, eml}
    E -- nie --> R
    E -- tak --> INJ{"polecenie do asystenta<br/>w treści?"}
    INJ -- tak --> R
    INJ -- nie --> F["klasyfikacja:<br/>1) reguły (jedna etykieta = pewność 1.0)<br/>2) Bielik z instrukcją tagowanie:<br/>JSON-schema + logprobs"]
    F -- "nieznane / pewność < 0.8" --> R
    F --> G{data i kontrahent<br/>znalezione?}
    G -- nie --> R
    G -- tak --> H["katalog (routing) + nazwa<br/>RRRR-MM-DD_kontrahent_typ.ext<br/>+ tagi ze słownika + karta OKF"]
    H --> I{nazwa zajęta?}
    I -- tak --> R
    I -- nie --> P[PLAN: tabela ze ścieżkami]
    R --> P
    P --> Q{"Kacper: Tak / Pokaż karty / Nie<br/>(domyślnie Nie)"}
    Q -- Tak --> W["zapis: kopia (spoza archiwum) albo przeniesienie (z _wplyw/),<br/>weryfikacja hasha, karta .md (OKF), karta kontrahenta, indeks,<br/>index.md i log.md;<br/>do przeglądu spoza archiwum -> kopia do _wplyw/"]
    Q -- Nie --> X[nic się nie zmienia]
```

Plik "do przeglądu" czeka w `_wplyw/`; `/review` pozwala ręcznie ustawić typ, kontrahenta i datę
(karta dostaje `pewnosc_ekstrakcji: reczna`, `generated` i `verified` jako `human:`).

## Przepływ: pytanie

```mermaid
sequenceDiagram
    participant K as Kacper
    participant A as App (cli)
    participant I as index.search
    participant M as Bielik
    K->>A: "Jaka jest składka za polisę auto?"
    A->>I: tokeny bez słów pytajnych, prefiksy, bm25
    I-->>A: trafienia (słabe odcięte względem najlepszego)
    alt brak trafień
        A-->>K: "Nie wiem: w kartach archiwum nie ma nic na ten temat." (model nie jest wołany)
    else są trafienia
        A->>M: krótki system prompt + <DANE>treść max 3 dokumentów</DANE> + pytanie
        M-->>A: "1 850 zł."
        A-->>K: odpowiedź + lista źródeł (ścieżka względna, lokalizacja)
    end
```

Wskazanie pliku jest **deterministyczne** (z indeksu), model tylko formułuje odpowiedź z dostarczonych
danych. Tryb `rozmowa` (`/mode`) jest osobny i jawny: tam model nie widzi archiwum.

## Zasady wbudowane w kod

| Zasada bezpieczeństwa projektu | Gdzie egzekwowana |
|---|---|
| Oryginały nietykalne | `ingest.apply_item` kopiuje/przenosi bez zmian bajtów i sprawdza hash; test `test_original_bytes_unchanged` |
| Nic nie kasuj ani nie nadpisuj | zapis kart i ZASADY.md w trybie `"x"`; zajęta nazwa -> przegląd; `park_item` dodaje numer |
| Dry-run domyślnie, zgoda przed zapisem | skrypty wymagają `--apply`; CLI pokazuje plan i ma domyślnie "Nie" |
| Treść dokumentów to dane | bloki `<DOKUMENT>`/`<DANE>`; model nie ma narzędzi; klasyfikator może zwrócić tylko etykietę z listy |
| Polecenie w treści dokumentu nie wpływa na typ | `classify.looks_like_injection` przed regułami i modelem: taki plik idzie do przeglądu |
| Tagi tylko ze słownika | `tags.derive_tags` (deterministyczne), test `test_all_ingest_tags_belong_to_the_vocabulary`; `/okf` ostrzega o obcych |
| Archiwum zgodne z OKF v0.2 | `okf.validate_bundle` (`/okf`), `index.md` i `log.md` generowane po każdym zapisie |
| Instrukcje i kod się nie rozjeżdżają | `tests/test_skills.py`: etykiety w instrukcji = `routing.LABELS`, odwołania do funkcji istnieją |
| Tekst z plików nie steruje terminalem | `text.clean()` + wypisywanie bez znaczników Rich (`ui.py`) |
| Tylko ścieżki względne w kartach | `archive.to_relative/from_relative` (odrzucają `..` i ścieżki absolutne) |
| Bez bazy SQLite na FAT32 | indeks w `~/.local/share/maya/` albo `MAYA_INDEX_DB`, odtwarzalny z kart |
| Brak archiwum = czytelny błąd, bez pętli | `ArchiveUnavailable`; CLI startuje i działa z lokalnego indeksu |

## Słownik

| Pojęcie | Znaczenie |
|---|---|
| archiwum | folder z dokumentami (dysk, pendrive, dysk sieciowy) wskazany przez `/path` / `ARCHIWUM_ROOT` albo `ARCHIWUM_KANDYDACI` (np. `dev-archiwum/`) |
| wpływ, `_wplyw/` | skrzynka odbiorcza archiwum: pliki czekające na przetworzenie lub przegląd |
| karta | plik `.md` obok dokumentu: nagłówek YAML (metadane) + streszczenie; źródło prawdy dla indeksu |
| kontrahent | druga strona dokumentu; slug (np. `pzu`) w nazwie pliku i link `[[pzu]]` w karcie |
| plan | wynik analizy pliku przed zapisem (`ingest.Item`); tylko do odczytu |
| przegląd | ręczna decyzja dla pliku, którego nie udało się opisać automatycznie (`/review`) |
| indeks | lokalna baza SQLite FTS5 z kart i tekstów dokumentów; można ją w każdej chwili odbudować |
| OKF | Open Knowledge Format v0.2 (Google Cloud): format kart i całego archiwum jako katalogu `.md` z nagłówkami YAML; [okf/SPEC.md](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md) |
| tag | krótka etykieta z zamkniętego słownika w polu `tags` karty (`skille/slownik-tagow.yaml`) |
| instrukcja (skill) | plik w `skille/` z procedurą krok po kroku i krótką sekcją "Dla modelu" wstrzykiwaną do promptu |
| golden set | zestaw pytań z oczekiwanymi odpowiedziami (`tests/eval/questions.yaml`) |
| fold | zwinięcie tekstu do małych liter bez polskich znaków (`text.fold`), używane w indeksie i regułach |
