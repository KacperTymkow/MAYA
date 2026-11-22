# Wyniki ewaluacji

Historia wyników. Zestawy: `tests/eval/questions.yaml` (odpowiedzi, `scripts/eval.py`) i
`tests/eval/klasyfikacja.yaml` (klasyfikacja modelem, `scripts/eval_classify.py`). Opis: [04-testy-i-ewaluacja.md](04-testy-i-ewaluacja.md).

### Klasyfikacja modelem, 2026-10-17, model maya-bielik-1.5b

| instrukcje | poprawnie | fałszywe przyjęcia | średnia pewność poprawnych |
|---|---|---|---|
| wyłączone | 5/16 | 0 | 0.00 |
| włączone | 13/16 | 1 | 0.55 |
| cały potok | przyjęte poprawnie 2, do przeglądu 14 | 0 | - |

### Klasyfikacja modelem, 2026-10-18, model maya-bielik-1.5b

| instrukcje | poprawnie | fałszywe przyjęcia | średnia pewność poprawnych |
|---|---|---|---|
| wyłączone | 2/21 | 1 | 0.00 |
| włączone | 13/21 | 0 | 0.50 |
| cały potok | przyjęte poprawnie 2, do przeglądu 18 | 1 | - |

### Klasyfikacja modelem, 2026-10-28, model maya-bielik-1.5b

| instrukcje | poprawnie | fałszywe przyjęcia | średnia pewność poprawnych |
|---|---|---|---|
| wyłączone | 2/23 | 1 | 0.00 |
| włączone | 13/23 | 1 | 0.51 |
| cały potok | przyjęte poprawnie 2, do przeglądu 21 | 0 | - |
