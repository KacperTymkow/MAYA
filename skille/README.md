# Biblioteka instrukcji Mayi (`skille/`)

Instrukcje opisują **krok po kroku**, jak Maya (i Ty) tagujesz, zapisujesz i czytasz dokumenty, żeby
niczego nie trzeba było tłumaczyć od nowa. To własny mechanizm Mayi (nie skille Claude): pliki Markdown
wczytywane przez `maya/skills.py`.

| Plik | Do czego | Trafia do promptu modelu |
|---|---|---|
| `tagowanie.md` | rozpoznanie typu, pola, tagi, karta OKF | tak, w klasyfikacji (typy dokumentów) |
| `czytanie.md` | wyszukiwanie i odpowiadanie z archiwum | tak, jako zasady odpowiedzi |
| `zapisywanie.md` | bezpieczny zapis: plan, zgoda, zapis, weryfikacja | nie (kod wymusza procedurę) |
| `przeglad.md` | ręczny opis nierozpoznanych dokumentów | nie |
| `slownik-tagow.yaml` | zamknięty słownik tagów | używany przez kod, nie przez model |

## Format instrukcji

```markdown
---
name: tagowanie            # musi być taka jak nazwa pliku bez .md
opis: Jedno zdanie, o czym jest instrukcja.
uzywany_w: [klasyfikacja]  # zadania z listy: klasyfikacja, odpowiedzi; pusta lista = tylko dla człowieka
---
# Tytuł

## Dla modelu
Krótki tekst (maks. 700 znaków), który trafia do promptu. Tylko to, co model musi wiedzieć.

## Procedura krok po kroku
Pełny opis dla człowieka (nie trafia do promptu).
```

## Dlaczego sekcja "Dla modelu" jest krótka

Lokalny Bielik 1.5B psuje się przy długich promptach (rozpad polszczyzny, "Nie wiem" mimo odpowiedzi
w danych, zob. decyzja D-05). Dlatego do promptu trafia tylko sekcja "Dla modelu", a reszta to
dokumentacja dla człowieka. Limit pilnuje kod: za długa instrukcja jest pomijana (test
`test_model_sections_fit_the_limit_and_only_prompt_instructions_have_one` to wyłapie).

## Własne instrukcje i wyłączanie

- Własna instrukcja o tej samej nazwie w `~/.config/maya/skille/` zastępuje wersję z repo. Pliki są
  czytane na bieżąco, bez restartu.
- `MAYA_SKILLE=0` wyłącza wstrzykiwanie do promptów (do pomiarów: czy instrukcje pomagają).

## Dodawanie nowej instrukcji

1. Utwórz `skille/<nazwa>.md` według formatu wyżej.
2. Odwołania do kodu zapisuj jako `` `maya.modul.funkcja` ``: test sprawdza, że istnieją.
3. Jeśli instrukcja trafia do promptu, uruchom `uv run python scripts/eval.py` i
   `uv run python scripts/eval_classify.py` z `MAYA_SKILLE=0` i `=1` i porównaj wyniki.
4. `uv run python scripts/gen_docs.py` i `uv run pytest`.
