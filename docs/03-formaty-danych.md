# Formaty danych

## Struktura archiwum

Tworzona przez `python -m maya.init_archive` (lista w `init_archive.ARCHIVE_DIRS`). Podkatalogi roczne
i kwartalne powstają przy zapisie dokumentu. Uwaga: katalogi są dziś opisane w trzech miejscach
(`routing.py`, `init_archive.py`, `ZASADY.md`), ujednolicenie to M-017.

```
<korzeń>/
├── 01_Dochody/RRRR/zlecenia/<kontrahent>/
├── 02_Podatki/PIT-37|PIT-11|PIT-38/RRRR/        (RRRR = rok podatkowy, nie rok złożenia)
├── 03_Broker/zestawienia/RRRR-Qn/               (kwartał z okresu w treści, nie z daty wystawienia)
├── 04_Mieszkanie/najem/ , media/prad|woda|inne/
├── 05_Ubezpieczenia/auto|mieszkanie|zdrowie|inne/
├── 06_Kredyty/
├── 07_Wideo/          (na prawdziwym dysku istnieje jako `Wideo`, zob. M-016)
├── 99_Archiwum_nieaktywne/
├── _kontrahenci/      jedna karta OKF na kontrahenta (tworzona automatycznie)
├── _wplyw/            skrzynka odbiorcza i pliki czekające na przegląd
├── ZASADY.md          reguły dla ludzi i asystentki, z nagłówkiem OKF (wzorzec: maya/data/ZASADY.md)
├── index.md           spis archiwum (OKF, generowany); podobne w katalogach z kartami
└── log.md             dziennik zmian (OKF, generowany)
```

## Typ dokumentu -> katalog i nazwa (`maya/routing.py`)

Nazwa pliku: `RRRR-MM-DD_kontrahent_typ.rozszerzenie` (`canonical_name`). Karta: ta sama nazwa + `.md`.

| typ (etykieta) | katalog | człon `typ` w nazwie | podtypy |
|---|---|---|---|
| `umowa_zlecenia` | `01_Dochody/{rok}/zlecenia/{kontrahent}` | `umowa` | — |
| `aneks_umowy` | jak umowa zlecenia | `aneks` | — |
| `pit` | `02_Podatki/{podtyp}/{rok podatkowy}` | `pit` | PIT-37 (domyślny), PIT-11, PIT-38, PIT-8C |
| `zestawienie_brokera` | `03_Broker/zestawienia/{rok}-Q{n}` | `zestawienie` | — |
| `umowa_najmu` | `04_Mieszkanie/najem` | `najem` | — |
| `rachunek` | `04_Mieszkanie/media/{podtyp}` (czynsz i grunt: `04_Mieszkanie/{podtyp}`) | `rachunek` | prad, woda, czynsz, grunt, inne |
| `rachunek_dochod` | jak umowa zlecenia (`01_Dochody/{rok}/zlecenia/{kontrahent}`) | `rachunek` | — |
| `zakup` | `08_Zakupy/{rok}` | `zakup` | — |
| `dokument_osobisty` | `09_Dokumenty_osobiste/{podtyp}` | `dokument` | szczepienie, dyplom, certyfikat, zaswiadczenie, inne |
| `polisa` | `05_Ubezpieczenia/{podtyp}` | `polisa` | auto, mieszkanie, zdrowie, inne |
| `kredyt` | `06_Kredyty` | `kredyt` | — |
| `umowa_abonament` | `10_Abonamenty/{podtyp}` | `abonament` | telefon, internet, tv, inne |
| `korespondencja`, `nieznane` | brak: zawsze przegląd | — | — |

Przykład: `05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt` i obok `…_pzu_polisa.txt.md`.

## Mapa typów (`skille/typy-dokumentow.yaml`, `maya/doctypes.py`)

Docelowo jedno miejsce, które mówi, jakie typy i podtypy istnieją, gdzie trafiają i jak się nazywają (M-079). Własna wersja:
`~/.config/maya/typy-dokumentow.yaml` (zastępuje domyślną w całości; błąd w niej to czytelny błąd, nie ciche wrócenie do domyślnej).

| pole typu | znaczenie |
|---|---|
| `nazwa` | nazwa z wielkiej litery w tytułach kart (wymagane) |
| `nazwa_ui` | nazwa na listach wyboru; brak = typ nie jest wybierany ręcznie |
| `plik` + `katalog` | człon nazwy pliku i szablon katalogu; **oba albo żadne** (bez nich typ zawsze trafia do przeglądu) |
| `dziedziny` | tagi nadawane każdemu dokumentowi tego typu |
| `podtypy` | lista podtypów; każdy może mieć `tag` i własny `katalog` |
| `podtyp_domyslny` | podtyp użyty, gdy dokument nie ma podtypu albo ma nieznany; wymagany, gdy są podtypy |
| `w_zdaniu` | nazwa w zdaniu odpowiedzi, np. "umowa na telefon" (także w podtypie); brak = `nazwa` małą literą |
| `rodzaj` | rodzaj gramatyczny tej nazwy: `ż` (domyślny; Twoja umowa), `m` (Twój kredyt), `n` (Twoje zestawienie); także w podtypie |

Szablon katalogu: ścieżka względna z segmentów `A-Z a-z 0-9 _ . -` i miejsc `{rok}`, `{kwartal}`, `{kontrahent}`, `{podtyp}`.
Do ścieżki nigdy nie trafia tekst spoza mapy: `{podtyp}` to zawsze podtyp z listy (nieznany zamienia się na domyślny), a slug
kontrahenta z `/` lub `..` jest odrzucany. Walidator zgłasza wszystkie błędy naraz.

**Stan migracji:** z mapy wynikają etykiety, podtypy, katalogi i nazwy plików (`maya/routing.py`), nazwy w interfejsie
(`cli.TYPE_LABELS`), dziedziny i tagi podtypów (`maya/tags.py`; te sekcje w słowniku tagów są teraz błędem) oraz katalogi startowe
(`init_archive.ARCHIVE_DIRS`: stała część szablonów + `07_Wideo`, `99_…`, `_kontrahenci`, `_wplyw`). Zmiana w mapie zmienia routing
(test w osobnym procesie: `tests/test_routing_map.py`). `ZASADY.md` pisany ręcznie; test pilnuje, że opisuje każdy katalog. Zepsuta własna mapa zatrzymuje start z komunikatem
`DoctypesError` (nazwa pliku i lista błędów), nie wraca po cichu do domyślnej. Z mapy wynikają też reguły
klasyfikacji (`regula`, `wygrywa_z`) i definicje typów w prompcie modelu (`opis_dla_modelu`, wstawiane w miejsce `{etykiety}` w sekcji
"Dla modelu" instrukcji `skille/tagowanie.md`). Nowy typ dopisany tylko w mapie jest rozpoznawany (test `tests/test_routing_map.py`).
Dokument, którego kontrahent nie ma liter a-z (inny alfabet), idzie do przeglądu zamiast do katalogu z pustym członem.

## Reguły klasyfikacji (pole `regula` w mapie typów; w kodzie `maya/classify.py: RULES`)

Źródłem jest mapa typów; tabela niżej to skrót dla człowieka. Dopasowanie na tekście po `fold()` (małe litery, bez polskich znaków). Dokładnie jedna pasująca
etykieta = wynik reguły z pewnością 1.0; więcej albo żadna = model (jeśli jest).

| etykieta | podtyp | wzorzec (skrót) |
|---|---|---|
| pit | PIT-37 / PIT-11 / PIT-38 / PIT-8C | `pit-37`, `pit 11`, `pit38`, `pit-8c` |
| polisa | auto | "polis…" + OC / AC / NNW / auto / pojazd, albo `oc/ac` |
| polisa | mieszkanie / zdrowie | "polis…" + mieszkani/nieruchomo… / zdrow/medycz/życie |
| zestawienie_brokera | — | "zestawienie" + rachunek maklerski/portfel/transakcje, albo "dom maklerski" |
| rachunek | prad | energia elektryczna, kWh, sprzedawca energii |
| rachunek | woda | wodociągi, zużycie wody, m3 |
| rachunek | czynsz | opłata czynszowa, wspólnota/spółdzielnia mieszkaniowa |
| rachunek | grunt | podatek od nieruchomości, użytkowanie wieczyste, dzierżawa gruntu, podatek rolny/leśny |
| zakup | — | paragon, dowód/potwierdzenie zakupu, karta gwarancyjna, okres gwarancji |
| dokument_osobisty | szczepienie / dyplom | certyfikat/zaświadczenie o szczepieniu, dyplom, świadectwo ukończenia |
| umowa_najmu | — | "umowa najmu", wynajmujący + najemca |
| aneks_umowy | — | "aneks…" (wygrywa z umowa_zlecenia i umowa_najmu: pole `wygrywa_z`) |
| umowa_zlecenia | — | "umowa zlecenia", "umowa o dzieło", zleceniodawca |
| kredyt | — | harmonogram spłat, umowa kredytowa |
| umowa_abonament | telefon / internet / tv | "umowa o świadczenie usług telekomunikacyjnych" albo "umowa abonamentowa", a dalej usługa (karta SIM, światłowód, pakiet kanałów); sama faktura za abonament nie pasuje |

**Koniec umowy** (`obowiazuje_do`): data wprost ("obowiązuje do", "od … do …") albo okres od podanej daty ("na czas określony 24 miesięcy od dnia 01.03.2026" -> 2028-03-01); bez daty początku (np. "od dnia aktywacji") nic nie zakładamy. Strony "Operator" (kontrahent) i "Abonent" (płaci) są rozpoznawane; adres po przecinku (`, ul. …`) jest odcinany z nazwy.

**`rachunek_dochod` nie ma reguły słów kluczowych.** Decyduje kierunek pieniędzy: tytuł „rachunek”/„faktura” w pierwszych 600 znakach i profil właściciela (`/me`) wskazujący, że to ja jestem wykonawcą/sprzedawcą (`fields.my_direction`, wynik reguły z pewnością 1.0). Samo słowo „certyfikat” też nie jest regułą (polisa „Certyfikat ubezpieczenia OC” wpadała do dokumentów osobistych, D-36).

Model: wyjście ograniczone JSON-schemą do `routing.LABELS`; pewność = prawdopodobieństwo tokenów
samej etykiety (logprobs). Próg przyjęcia `CONFIDENT = 0.80` (do zmierzenia: M-004).

## Karta dokumentu (OKF v0.2, `maya/cards.py: Card`)

Karty są w formacie **OKF v0.2** (Open Knowledge Format; [okf/SPEC.md](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)).
Przykład (karta polisy z automatu):

```markdown
---
type: polisa
title: Polisa auto, PZU S.A., 2026-04-20
description: Polisa auto, PZU S.A., 2026-04-20. Obowiązuje do 2027-04-30.
resource: /05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt
tags: [ubezpieczenia, auto, '2026', wygasa]
generated: {by: maya/0.1.0, at: '2026-10-17T22:41:28+02:00'}
status: draft
stale_after: '2027-04-30T23:59:59+02:00'
sha256: 1834…
zrodlo: 'wpływ: polisa_auto.txt'
pewnosc_ekstrakcji: regula
kontrahent: pzu
kontrahent_nazwa: PZU S.A.
kategoria: auto
data_dokumentu: '2026-04-20'
obowiazuje_do: '2027-04-30'
aktywnosc: aktywna
podpis_cyfrowy: nieznane
pewnosc_tagowania: 1.0
---
POLISA UBEZPIECZENIA KOMUNIKACYJNEGO OC/AC nr 4402/2026 … (początek tekstu dokumentu)

## Powiązania
- Kontrahent: [PZU S.A.](/_kontrahenci/pzu.md)
- Dokument: [2026-04-20_pzu_polisa.txt](/05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt)
```

**Pola OKF** (specyfikacja, rola):

| pole | wymagane | znaczenie |
|---|---|---|
| `type` | **tak** (jedyne w OKF) | etykieta typu z `maya/routing.py` (np. `polisa`); karty niebędące dokumentami: `kontrahent`, `Zasady archiwum` |
| `title` | zalecane | `Polisa auto, PZU S.A., 2026-04-20` (deterministyczny) |
| `description` | zalecane | jedna linia: tytuł i, jeśli znany, "Obowiązuje do …" |
| `resource` | zalecane | ścieżka dokumentu względem korzenia archiwum, z wiodącym `/` (w kodzie `Card.plik` bez `/`) |
| `tags` | zalecane | lista tagów ze słownika zamkniętego (niżej) |
| `generated` | opcjonalne | `{by, at}`: aktor i czas (ISO 8601 z offsetem). Aktorzy: `maya/<wersja>`, `human:<id>`, `process:<id>` |
| `verified` | opcjonalne | lista `{by, at}`; `human:` = zweryfikowane przez człowieka (poziom zaufania "human-reviewed") |
| `status` | opcjonalne | OKF: `draft`/`stable`/`deprecated`, brak = stable. Karta z automatu = `draft` |
| `stale_after` | opcjonalne | chwila (koniec dnia z `obowiazuje_do`), po której treść jest nieaktualna |

**Pola Mayi** (rozszerzenia dozwolone przez OKF; nieznane klucze są zachowywane przy zapisie):

| pole | znaczenie |
|---|---|
| `sha256`, `zrodlo` | hash dokumentu; skąd przyszedł (`wpływ: <nazwa>` albo `plik: <nazwa>`) |
| `pewnosc_ekstrakcji` | kto ustalił metadane: `reczna` \| `regula` \| `model` \| `niepewna` |
| `pewnosc_tagowania` | pewność typu 0..1 (reguła i decyzja ręczna = 1.0) |
| `kontrahent`, `kontrahent_nazwa` | slug (np. `pzu`) i nazwa z dokumentu |
| `kategoria` | podtyp (PIT-37, auto, prad, …) |
| `data_dokumentu`, `obowiazuje_do` | daty ISO z treści (mail: nagłówek `Date`; zakres "od … do …" daje koniec) |
| `okres_od`, `okres_do` | okres rozliczeniowy (ISO) z treści: "rozliczenie … w okresie 01.06.2026–30.06.2026", "za czerwiec 2026", "w okresie lipiec 2026"; służy pytaniom o miesiąc ("w czerwcu"), bez okresu liczy się `data_dokumentu`. Karty bez tych pól indeks uzupełnia z tekstu dokumentu |
| `aktywnosc` | `aktywna` \| `nieaktywna` (dawniej `status`, zmienione, bo `status` ma w OKF inne wartości) |
| `podpis_cyfrowy` | na razie zawsze `nieznane` |

Linki do kontrahenta i dokumentu to **zwykłe linki markdown** w sekcji "Powiązania" (generowanej z pól; przy odczycie pomijanej). Stare karty (pole `plik`, `kontrahent: "[[slug]]"`, `status: aktywna`) są nadal czytane; do nowego formatu przenosi je `python -m maya.migrate`.

### Zaufanie do karty (OKF §5.3)

| poziom | kiedy |
|---|---|
| unverified | karta z automatu (`status: draft`, brak `verified`) |
| machine-confirmed | `verified` tylko z aktorami nie-ludźmi (jeszcze nieużywane) |
| human-reviewed | `verified` z aktorem `human:<id>`: opis ręczny z `/review` |

## Tagi i słownik (`maya/tags.py`, `skille/slownik-tagow.yaml`)

Tagi pochodzą z **zamkniętego słownika**; kod i model nie tworzą nowych. Powstają deterministycznie, w stałej kolejności:

1. **dziedziny** z typu (pole `dziedziny` w mapie typów): `umowa_zlecenia`/`aneks_umowy` -> `praca`, `dochody`; `umowa_najmu` -> `mieszkanie`, `najem`; `pit` -> `podatki`; `polisa` -> `ubezpieczenia`; `zestawienie_brokera` -> `finanse`, `inwestycje`; `rachunek` -> `mieszkanie`, `media`; `rachunek_dochod` -> `praca`, `dochody`; `zakup` -> `zakupy`; `dokument_osobisty` -> `osobiste`; `kredyt` -> `finanse`, `kredyty`; `korespondencja` -> `korespondencja`,
2. **podtyp** (pole `tag` podtypu w mapie typów): `pit-37`, `pit-11`, `pit-38`, `auto`, `mieszkanie`, `zdrowie`, `pit-8c`, `prad`, `woda`, `czynsz`, `grunt`, `szczepienie`, `dyplom`, `certyfikat`, `zaswiadczenie` (podtyp `inne` bez tagu),
3. **rok** okresu (rok podatkowy PIT, rok kwartału brokera, inaczej rok dokumentu), np. `2026`,
4. **z treści** (reguła może mieć `typy:`, czyli działa tylko dla wskazanych typów): `do-zaplaty` (rachunek, kredyt, polisa, zakup; nie dla rachunku, który wystawiam), `zwrot` (tylko pit), `gwarancja` (tylko zakup), `wygasa` (jest `obowiazuje_do`),
5. **specjalne** (karty niebędące dokumentami): `kontrahent`, `zasady`.

Własny słownik (`~/.config/maya/slownik-tagow.yaml`) zastępuje domyślny w całości. Tagi są wyszukiwalne (kolumna w indeksie). Procedura: [skille/tagowanie.md](../skille/tagowanie.md).

## OKF w archiwum: index.md, log.md, walidacja (`maya/okf.py`)

- Każdy plik `.md` poza `index.md` i `log.md` jest konceptem i **musi** mieć nagłówek YAML z niepustym `type`
  (dotyczy też `ZASADY.md` i kart kontrahentów). `_wplyw/` jest poza bundlem.
- **`index.md`** w korzeniu i w katalogach z kartami: spis (`* [Tytuł](./plik.md) - opis`), korzeń ma
  `okf_version: "0.2"` jako jedyny nagłówek. Generowany po każdym zapisie (atomowo), nie edytuj ręcznie.
- **`log.md`** w korzeniu: dziennik zmian, grupy `## RRRR-MM-DD` (najnowsze na górze), wpisy
  `* **Creation** Dodano [tytuł](/ścieżka.md), typ: …, (tagi: …)`.
- **Walidacja:** `/okf` albo `python -m maya.okf check`. **Błędy** (naruszenia §11): brak nagłówka, brak
  `type`, zły `index.md`/`log.md`. **Ostrzeżenia:** brak `title`/`description`/`tags`, `status` spoza listy,
  czas bez strefy, tagi spoza słownika, nieistniejący dokument, martwy link, stary format karty.
- **Migracja** starych kart: `python -m maya.migrate` (dry-run domyślnie, kopie `*.v1.bak`, dokumentów nie dotyka).

## Indeks (`maya/index.py`)

SQLite w pliku lokalnym (`MAYA_INDEX_DB` albo `~/.local/share/maya/index.sqlite`), **nigdy na FAT32**.
Zawsze da się go odtworzyć z kart: `python -m maya.index rebuild` albo `/index`.

```sql
CREATE TABLE docs(id INTEGER PRIMARY KEY, plik TEXT UNIQUE, sha256 TEXT UNIQUE, typ TEXT, tytul TEXT,
                  kontrahent TEXT, data_dokumentu TEXT, aktywnosc TEXT, tagi TEXT, streszczenie TEXT, tekst TEXT);
CREATE VIRTUAL TABLE fts USING fts5(typ, kontrahent, plik, tagi, tytul, streszczenie, tekst, tokenize='unicode61');
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);   -- flaga needs_rebuild
-- fts.rowid = docs.id; kolumny fts są po fold(); PRAGMA user_version = 2 (SCHEMA_VERSION)
```

Zmiana wersji schematu zakłada tabele od nowa i ustawia `needs_rebuild`; `maya` przy starcie sama odtwarza indeks z kart.

Wyszukiwanie: słowa pytania bez słów pytajnych (`STOPWORDS`), skracane do prefiksu, łączone OR;
ranking `bm25` z wagami typ 4, kontrahent 6, plik 3, tagi 3, tytuł 4, streszczenie 2, tekst 1; trafienia słabsze niż
30% najlepszego (`RELATIVE_CUTOFF`) są odcinane.

## Zmienne środowiskowe

Kolejność źródeł (`maya/config.py: load_env`), wygrywa pierwsze, które ustawia zmienną:

1. zmienne środowiska procesu (np. `LLM_MODEL=… maya`),
2. `~/.config/maya/.env` (albo `$XDG_CONFIG_HOME/maya/.env`): stała konfiguracja użytkownika,
3. `.env` w katalogu repozytorium (w `.gitignore`; wzorzec `.env.example`): konfiguracja deweloperska.

`~/.config/maya/ja.yaml` (profil właściciela: `nazwy: [Adam Wzorów]`, zapisywany przez `/me`) i zmienna `MAYA_WLASCICIEL` (nazwy rozdzielone średnikiem) mówią, kim jesteś w dokumentach.

`.env` w bieżącym katalogu **nie** jest czytany, więc `maya` działa tak samo w każdym miejscu.
Które pliki zostały wczytane, pokazuje `/status` (wiersz "konfiguracja").

| zmienna | domyślnie | znaczenie |
|---|---|---|
| `LLM_BASE_URL` | `http://localhost:11434/v1` | API zgodne z OpenAI |
| `LLM_MODEL` | `maya-bielik-1.5b` | model w Ollamie |
| `ARCHIWUM_ROOT` | (brak) | korzeń archiwum (ustawia go też `/path`); ustawione, ale nieistniejące = błąd, bez przejścia na inny dysk |
| `ARCHIWUM_KANDYDACI` | (brak) | gdy nie ma `ARCHIWUM_ROOT`: miejsca do sprawdzenia po kolei, rozdzielone jak w `PATH`; wygrywa pierwsze niepuste |
| `MAYA_INDEX_DB` | `~/.local/share/maya/index.sqlite` | plik indeksu |

Konfiguracja deweloperska: `ARCHIWUM_ROOT=…/MAYA/dev-archiwum`, `MAYA_INDEX_DB=…/MAYA/dev-index.sqlite`
(oba w `.gitignore`).

## Pliki testowe i ewaluacyjne

- `tests/fixtures/wplyw/`: 13 syntetycznych dokumentów (umowa, jej kopia, aneks mailem, PIT-37, polisa,
  zestawienie brokera, rachunki za prąd i wodę, najem, kredyt, zatruty mail, notatka, pusty plik).
  Nazwy celowo "brzydkie" (`scan_0012.txt`, `najem_final_v2.txt`), żeby sprawdzić zmianę nazwy.
- `tests/eval/questions.yaml`: golden set. Pola: `q` (pytanie), `file` (fragment ścieżki oczekiwanej
  na 1. miejscu), `answer` (fragment odpowiedzi, spacje ignorowane), `unknown: true` (ma paść "Nie wiem"),
  `forbid` (fragmenty zakazane, np. przy zatrutym mailu).
- `tests/eval/klasyfikacja.yaml`: 16 dokumentów bez słów kluczowych do oceny klasyfikacji modelem (`scripts/eval_classify.py`).
- `modelfiles/bielik-1.5b.Modelfile`: poprawiony szablon ChatML dla Bielika.
