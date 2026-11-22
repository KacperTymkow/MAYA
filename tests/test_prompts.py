"""System prompt trybu rozmowy (`build_system_prompt`)."""
from maya.prompts import build_system_prompt


def test_prompt_contains_name_and_configured_model():
    """Imię Maya i nazwa modelu z konfiguracji są w prompcie (model nie musi ich zgadywać)."""
    p = build_system_prompt("maya-bielik-1.5b")
    assert "Maya" in p
    assert "maya-bielik-1.5b" in p


def test_prompt_tells_model_to_admit_ignorance_in_polish():
    """Prompt każe odpowiadać po polsku i mówić "Nie wiem"."""
    p = build_system_prompt("x")
    assert "Nie wiem" in p
    assert "po polsku" in p
