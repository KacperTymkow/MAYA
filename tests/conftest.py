"""Wspólna konfiguracja testów: izolacja od prawdziwej konfiguracji użytkownika (`~/.config/maya/`)."""

import pytest


@pytest.fixture(autouse=True)
def isolated_user_config(tmp_path_factory, monkeypatch):
    """Każdy test dostaje własny pusty katalog konfiguracji, więc `ja.yaml`, `hasla.txt`, `slownik-tagow.yaml`
    i `.env` z prawdziwego katalogu domowego nie zmieniają wyników testów. Testy mogą nadpisać `XDG_CONFIG_HOME`."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path_factory.mktemp("xdg")))
    monkeypatch.delenv("MAYA_WLASCICIEL", raising=False)
