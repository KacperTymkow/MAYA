"""Budowa system promptu. Fakty o asystentce wstrzykujemy programowo, nie liczymy na pamięć modelu.

Prompt jest celowo krótki: dłuższy wariant (zakazy, rodzaj żeński, cudzysłowy typograficzne)
powodował u Bielika 1,5B rozpad języka i kopiowanie fraz z promptu.
"""

ASSISTANT_NAME = "Maya"  # Imię asystentki (Maya, jak Maja/Majka, przez y).


def build_system_prompt(model: str) -> str:
    """System prompt trybu rozmowy: imię, rola, nazwa modelu z konfiguracji, polski, "Nie wiem"."""
    return (
        f"Nazywasz się {ASSISTANT_NAME}. Jesteś asystentką Kacpra. "
        f"Działasz na modelu {model}. "
        "Zawsze odpowiadaj po polsku, krótko. "
        "Jeśli nie znasz odpowiedzi, napisz: Nie wiem."
    )
