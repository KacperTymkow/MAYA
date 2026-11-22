<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.prompts`

Plik: [`maya/prompts.py`](../../maya/prompts.py)

Budowa system promptu. Fakty o asystentce wstrzykujemy programowo, nie liczymy na pamięć modelu.

Prompt jest celowo krótki: dłuższy wariant (zakazy, rodzaj żeński, cudzysłowy typograficzne)
powodował u Bielika 1,5B rozpad języka i kopiowanie fraz z promptu.

**Importuje:** —  
**Używany przez:** [`maya.service`](maya.service.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ASSISTANT_NAME` | `"Maya"` | Imię asystentki (Maya, jak Maja/Majka, przez y). |

## Funkcje

### `build_system_prompt(model: str) -> str`

System prompt trybu rozmowy: imię, rola, nazwa modelu z konfiguracji, polski, "Nie wiem".
