"""Workflowy GitHub Actions (`.github/workflows/`): poprawny YAML i to, że każdy PR jest testowany przed scaleniem."""

from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"  # Katalog z definicjami CI.


def _load(name: str) -> dict:
    """Wczytuje workflow; w YAML klucz `on` parsuje się jako `True`, więc zwracamy go pod nazwą "on"."""
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    data["on"] = data.pop(True, data.get("on"))
    return data


@pytest.mark.parametrize("name", sorted(p.name for p in WORKFLOWS.glob("*.yml")))
def test_every_workflow_runs_on_pull_requests_with_least_privilege(name):
    """Każdy workflow uruchamia się na pull requeście (kod jest sprawdzany przed scaleniem) i ma tylko prawo odczytu."""
    wf = _load(name)
    assert "pull_request" in wf["on"], f"{name}: brak wyzwalacza pull_request"
    assert wf["permissions"] == {"contents": "read"}
    assert all("timeout-minutes" in job for job in wf["jobs"].values()), f"{name}: zadanie bez limitu czasu"


def test_installer_workflow_runs_the_script_piped_and_twice():
    """Instalator Linuksa jest sprawdzany tak, jak używa go człowiek ze strony (`cat … | sh`), z kodu z PR-a, i drugi raz
    (aktualizacja)."""
    text = (WORKFLOWS / "installer-linux.yml").read_text(encoding="utf-8")
    assert text.count("cat web/install.sh | sh") == 2 and "MAYA_SOURCE_URL" in text and "git archive" in text
