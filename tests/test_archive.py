"""Wykrywanie korzenia archiwum (`find_archive_root`) i ścieżki względne.

Dysk sieciowy i USB są symulowane katalogami w `tmp_path`; prawdziwy dysk nie jest dotykany.
"""
from pathlib import Path

import pytest

import os

from maya.archive import ArchiveUnavailable, candidates_from_env, find_archive_root, from_relative, to_relative


@pytest.fixture
def modes(tmp_path):
    """Dwa kandydackie punkty montowania (dysk sieciowy, USB) w katalogu tymczasowym, jeszcze nieistniejące."""
    siec, usb = tmp_path / "mnt_archiwum", tmp_path / "usb_ARCHIWUM"
    return siec, usb, (siec, usb)


def fill(p: Path):
    """Tworzy katalog i jeden plik, żeby był "użyteczny" (niepusty)."""
    p.mkdir(parents=True, exist_ok=True)
    (p / "ZASADY.md").write_text("x")


def test_siec_mode(modes):
    """Dysk sieciowy dostępny: wybierany jest jego punkt montowania."""
    siec, usb, cands = modes
    fill(siec)
    assert find_archive_root(cands, env={}) == siec


def test_usb_mode(modes):
    """Dysk na USB: wybierany jest punkt montowania USB."""
    siec, usb, cands = modes
    fill(usb)
    assert find_archive_root(cands, env={}) == usb


def test_siec_has_priority_over_usb(modes):
    """Oba dostępne: wygrywa dysk sieciowy (pierwszy na liście)."""
    siec, usb, cands = modes
    fill(siec), fill(usb)
    assert find_archive_root(cands, env={}) == siec


def test_empty_mountpoint_is_not_available(modes):
    """Pusty katalog = niezamontowany dysk: pomijany, używany następny kandydat."""
    siec, usb, cands = modes
    siec.mkdir()  # pusty punkt montowania, dysk niezamontowany
    fill(usb)
    assert find_archive_root(cands, env={}) == usb


def test_unavailable_has_readable_message(modes):
    """Brak dysku: wyjątek z tekstem "archiwum niedostępne" (bez ponawiania w pętli)."""
    _, _, cands = modes
    with pytest.raises(ArchiveUnavailable, match="archiwum niedostępne"):
        find_archive_root(cands, env={})


def test_candidates_come_from_config(modes):
    """Bez listy w kodzie: kandydaci z `ARCHIWUM_KANDYDACI`, po kolei, rozdzieleni jak w PATH."""
    siec, usb, _ = modes
    fill(usb)
    env = {"ARCHIWUM_KANDYDACI": f"{siec}{os.pathsep} {usb} {os.pathsep}"}
    assert candidates_from_env(env) == (siec, usb)
    assert find_archive_root(env=env) == usb


def test_no_configuration_points_to_path_command():
    """Nic nie wskazano (nowy użytkownik): czytelny błąd z podpowiedzią `/path`, bez zgadywania ścieżek."""
    with pytest.raises(ArchiveUnavailable, match="/path"):
        find_archive_root(env={})


def test_env_override_wins(modes, tmp_path):
    """ARCHIWUM_ROOT ma pierwszeństwo przed wykrywaniem."""
    siec, _, cands = modes
    fill(siec)
    other = tmp_path / "inny"
    fill(other)
    assert find_archive_root(cands, env={"ARCHIWUM_ROOT": str(other)}) == other


def test_broken_env_override_does_not_fall_back(modes, tmp_path):
    """Zepsute ARCHIWUM_ROOT to błąd, a nie ciche przejście na inny dysk."""
    siec, _, cands = modes
    fill(siec)
    with pytest.raises(ArchiveUnavailable, match="ARCHIWUM_ROOT"):
        find_archive_root(cands, env={"ARCHIWUM_ROOT": str(tmp_path / "nie_ma")})


def test_relative_roundtrip(tmp_path):
    """Ścieżka bezwzględna -> względna -> bezwzględna daje to samo."""
    f = tmp_path / "01_Dochody" / "2026" / "a.pdf"
    rel = to_relative(f, tmp_path)
    assert rel == "01_Dochody/2026/a.pdf"
    assert from_relative(rel, tmp_path) == f


def test_relative_is_mode_independent(tmp_path):
    """Ta sama ścieżka względna działa w trybie dysk sieciowy i USB (dlatego karty trzymają względne)."""
    a, b = tmp_path / "siec", tmp_path / "usb"
    rel = "02_Podatki/PIT-37/2025/pit.pdf"
    assert from_relative(rel, a) != from_relative(rel, b)
    assert to_relative(from_relative(rel, a), a) == to_relative(from_relative(rel, b), b)


@pytest.mark.parametrize("bad", ["/etc/passwd", "../x", "a/../../x"])
def test_from_relative_rejects_escape(bad, tmp_path):
    """Ścieżki absolutne i z `..` z karty są odrzucane (nie da się wyjść poza archiwum)."""
    with pytest.raises(ValueError):
        from_relative(bad, tmp_path)


def test_to_relative_rejects_outside(tmp_path):
    """Plik spoza archiwum nie dostanie ścieżki względnej."""
    with pytest.raises(ValueError):
        to_relative("/etc/passwd", tmp_path)


def test_archive_configured_only_when_something_points_to_it():
    """Pierwsze uruchomienie = ani ARCHIWUM_ROOT, ani ARCHIWUM_KANDYDACI (puste wartości się nie liczą)."""
    from maya.archive import archive_configured
    assert not archive_configured({})
    assert not archive_configured({"ARCHIWUM_ROOT": "  ", "ARCHIWUM_KANDYDACI": ""})
    assert archive_configured({"ARCHIWUM_ROOT": "/nie/ma"})
    assert archive_configured({"ARCHIWUM_KANDYDACI": "/a"})
