"""README dla ludzi z zewnątrz (D-62): obrazki istnieją, są aktualne względem pomiarów i mają wersję jasną i ciemną."""

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]  # Korzeń repozytorium.
README = (ROOT / "README.md").read_text(encoding="utf-8")  # Treść README.


@pytest.fixture(scope="module")
def art():
    """Moduł `scripts/readme_art.py` (generator obrazków README)."""
    spec = importlib.util.spec_from_file_location("readme_art", ROOT / "scripts" / "readme_art.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_images_match_measurements(art):
    """Wykresy pokazują liczby z docs/pomiary.md i docs/eval-wyniki.md (inaczej: scripts/readme_art.py --apply)."""
    stale = [str(p.relative_to(ROOT)) for p in art.stale(art.build())]
    assert not stale, "nieaktualne obrazki README: uv run python scripts/readme_art.py --apply " + ", ".join(stale)


def test_every_image_in_readme_exists_and_has_dark_variant():
    """Każdy lokalny obrazek z README istnieje, a każdy wykres z wersją jasną ma ciemną w `<picture>`."""
    local = re.findall(r"""(?:src|srcset)="(docs/[^"]+)\"""", README)
    assert local and all((ROOT / p).is_file() for p in local), local
    for light in [p for p in local if p.endswith("-light.svg")]:
        assert light.replace("-light", "-dark") in local


def test_images_have_alt_text():
    """Każdy obrazek ma opis dla czytników ekranu."""
    imgs = re.findall(r"<img\b[^>]*>", README)
    assert imgs and all(re.search(r'alt="[^"]{3,}"', i) for i in imgs)


def test_speed_and_classification_are_read_from_docs(art):
    """Liczby na wykresach pochodzą z dokumentacji: średnia z prób w pomiarach i ostatni przebieg klasyfikacji."""
    sp = art.speed_data(art.POMIARY.read_text(encoding="utf-8"))
    cl = art.classify_data(art.EVAL.read_text(encoding="utf-8"))
    assert sp["runs"] and sp["ram_mb"] > 0 and sp["runs"][0][0] == "cold start"
    assert cl[-1]["total"] >= cl[0]["total"] and all(r["on"] <= r["total"] for r in cl)


def test_svg_text_is_escaped(art):
    """Tekst w SVG jest escapowany (cudzysłowy i znaki specjalne nie psują pliku)."""
    t = art.THEMES["light"]
    assert "&lt;b&gt;" in art.text(0, 0, "<b>", t=t)
