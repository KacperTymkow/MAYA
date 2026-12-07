"""Obietnica prywatności (D-69): dane użytkownika nie opuszczają jego komputera.

Jedyne połączenie sieciowe Mayi to klient modelu językowego (`maya/llm.py`), a domyślny model działa lokalnie (Ollama na
localhost). Test pilnuje, żeby żaden inny moduł nie zaczął łączyć się z siecią, także po zmianach kontrybutorów.
"""

import ast
from pathlib import Path
from urllib.parse import urlparse

from maya.config import DEFAULT_BASE_URL

ROOT = Path(__file__).resolve().parent.parent
NETWORK_MODULES = {"httpx", "requests", "urllib.request", "http.client", "socket", "aiohttp", "websockets", "smtplib",
                   "ftplib", "ssl", "urllib3"}  # biblioteki, którymi da się wysłać dane w świat
ALLOWED = {"maya/llm.py"}  # klient modelu: jedyne miejsce z siecią (adres z LLM_BASE_URL, domyślnie localhost)


def imported_modules(path: Path) -> set[str]:
    """Pełne nazwy modułów importowanych w pliku (`import a.b`, `from a.b import c`)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module)
            names |= {f"{node.module}.{alias.name}" for alias in node.names}
    return names


def test_only_the_model_client_uses_the_network():
    """Żaden moduł Mayi poza `maya/llm.py` nie importuje bibliotek sieciowych."""
    offenders = {}
    for path in sorted((ROOT / "maya").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        used = {m for m in imported_modules(path) if m in NETWORK_MODULES or m.split(".")[0] in NETWORK_MODULES}
        if used and rel not in ALLOWED:
            offenders[rel] = sorted(used)
    assert offenders == {}


def test_default_model_runs_on_this_computer():
    """Domyślny adres modelu to localhost: bez własnej zmiany konfiguracji pytania i dokumenty nie wychodzą z komputera."""
    assert urlparse(DEFAULT_BASE_URL).hostname in ("localhost", "127.0.0.1")
