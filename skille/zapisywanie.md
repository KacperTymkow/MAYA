---
name: zapisywanie
opis: Jak bezpiecznie zapisać dokument i jego kartę w archiwum, krok po kroku (plan, zgoda, zapis, weryfikacja).
uzywany_w: []
---
# Zapisywanie dokumentów w archiwum

Zapis zawsze wykonuje kod po Twojej zgodzie. Model **nigdy** nie zapisuje sam i nie ma do tego
narzędzi. Ta instrukcja opisuje procedurę, której kod się trzyma; każda przyszła funkcja zapisująca
(np. wgrywanie załączników z maili) musi ją zachować.

## Procedura krok po kroku

0. **Wskazanie plików.** Pojedynczy plik jest brany od razu. Przy folderze `maya.service.list_folder` listuje wszystkie
   jego pliki, a Ty zaznaczasz i odznaczasz (Spacja); dalej idą tylko zaznaczone.
1. **Plan (tylko odczyt).** `maya.service.Maya.plan` zwraca dla każdego pliku status: `nowy` (jest
   ścieżka docelowa i karta), `duplikat` albo `do_przegladu` (z powodem).
2. **Pokaż dokładnie, co się stanie.** Tabela z docelową ścieżką dla każdego pliku oraz "Pokaż karty"
   (pełna treść zapisywanych kart). Nie opis słowny, tylko ścieżki i treść.
3. **Zgoda.** Wybór strzałkami: Tak / Pokaż karty / Nie. Domyślnie zaznaczone **Nie**; Ctrl-C = Nie.
   Bez wyraźnego "Tak" nic się nie zmienia.
4. **Plik.** `maya.ingest.apply_item`: plik spoza archiwum jest **kopiowany** (oryginał zostaje u
   Ciebie), plik z `_wplyw/` jest przenoszony. Istniejącego pliku nigdy nie nadpisujemy.
5. **Hash.** Po zapisie liczymy SHA-256 i porównujemy z planem. Niezgodność = błąd, kopia jest usuwana.
6. **Karta.** Plik `<dokument>.md` obok dokumentu, zapisywany w trybie wyłącznym (nie nadpisze).
7. **Kontrahent.** `maya.ingest._ensure_counterparty` tworzy kartę w `_kontrahenci/`, jeśli jej nie ma.
8. **Indeks.** `maya.index.add` dodaje dokument do lokalnego indeksu (nigdy na dysku archiwum).
9. **Spis i dziennik (OKF).** `maya.okf.refresh_indexes` odświeża `index.md` zmienionych katalogów,
   `maya.okf.record_log` dopisuje wpis do `log.md`. Błąd tych plików nie cofa zapisu dokumentów.
10. **Do przeglądu.** Pliki, których nie da się opisać automatycznie, a leżą poza archiwum, są
    kopiowane do `_wplyw/` (`maya.ingest.park_item`), z numerem, jeśli nazwa jest zajęta.

Zapis wykonuje `maya.service.Maya.commit`. Błąd jednego pliku nie przerywa pozostałych; raport mówi,
co się udało, a co nie.

## Zasady twarde

- Oryginały dokumentów są nietykalne: bez edycji, konwersji, kompresji (podpis cyfrowy PDF by się
  unieważnił). Wolno kopiować, przenosić (z potwierdzeniem) i dodawać nowe pliki.
- Nic nie kasujemy ani nie nadpisujemy. Nieaktywne dokumenty idą do `99_Archiwum_nieaktywne/`.
- W kartach i indeksach tylko ścieżki **względne** (względem korzenia archiwum).
- FAT32: plik do 4 GB, brak uprawnień, brak dziennika. Zapisujemy krótkimi operacjami; plików
  pomocniczych (`index.md`, `log.md`) przez plik tymczasowy i zamianę.
- Dysk niedostępny = czytelny komunikat "archiwum niedostępne", bez ponawiania w pętli.

## Sprawdzenie po zapisie

`/okf` (albo `python -m maya.okf check`) potwierdza zgodność archiwum z OKF v0.2. Gdy indeks
wyszukiwania się rozjedzie z kartami: `/index`.
