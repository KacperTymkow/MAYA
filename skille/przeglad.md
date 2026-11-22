---
name: przeglad
opis: Jak ręcznie opisać dokument, którego Maya nie rozpoznała (komenda /review), krok po kroku.
uzywany_w: []
---
# Ręczny przegląd dokumentów

Plik trafia do przeglądu, gdy automat nie ma pewności (zob. instrukcja `tagowanie`) albo nie umie
czytać formatu (PDF). Przegląd robisz Ty; model w nim nie uczestniczy.

## Procedura krok po kroku

1. Wpisz `/review`. Maya pokazuje listę plików z `_wplyw/` i powód, dla którego czekają
   (`maya.service.Maya.review_items`).
2. Wybierz plik strzałkami. Jeśli to tekst, zobaczysz podgląd; przy PDF otwórz plik w przeglądarce.
3. Wybierz **typ** dokumentu, a jeśli typ ma podtypy (PIT, rachunek, polisa), także **podtyp**. Kursor startuje na
   podpowiedzi Mayi z reguł (`maya.classify.review_guess`, widać ją w dolnym pasku); sprawdź ją, zanim wciśniesz Enter.
4. Wpisz **kontrahenta** (podpowiedź z treści, jeśli się udało) i **datę** w formacie `RRRR-MM-DD`.
   Zła data = komunikat i nic się nie zapisuje. Kontrahent to druga strona dokumentu: gdy wpiszesz siebie (`/me`), Maya
   ostrzeże i zostawi plik w przeglądzie.
5. Dla pliku bez tekstu wpisz krótki **opis** (np. "polisa OC/AC Skoda"): dzięki niemu dokument da się
   wyszukać po treści.
6. Maya składa plan (`maya.service.Maya.manual`): docelowa ścieżka i karta. Dalej jak przy wgrywaniu:
   instrukcja `zapisywanie`, zgoda strzałkami, domyślnie "Nie".

## Co dostaje karta z przeglądu

Tagi ze słownika (ten sam mechanizm co w automacie), `generated.by` i `verified` ustawione na
`human:<Ty>` (poziom zaufania "human-reviewed"), brak `status: draft`, `pewnosc_ekstrakcji: reczna`.
Dla PDF bez tekstu wyszukiwanie opiera się na metadanych i opisie.

## Czego nie robić

- Nie wpisuj kontrahenta ani daty "na oko": brak danych to powód, żeby zostawić plik na później
  ("Zostaw na później").
