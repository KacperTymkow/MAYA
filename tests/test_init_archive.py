"""Tworzenie struktury archiwum (`init_archive`): dry-run, idempotencja, brak nadpisywania."""
from maya.init_archive import ARCHIVE_DIRS, ZASADY_NAME, main, plan_init


def snapshot(root):
    """Lista wszystkich ścieżek pod korzeniem (do porównań przed/po)."""
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def test_plan_on_empty_root_creates_everything(tmp_path):
    """Puste archiwum: plan zawiera tylko tworzenie katalogów i ZASADY.md."""
    kinds = {a.kind for a in plan_init(tmp_path)}
    assert kinds == {"mkdir", "write"}


def test_dry_run_is_default_and_changes_nothing(tmp_path, capsys):
    """Bez --apply nic się nie zmienia (dry-run to domyślny tryb)."""
    (tmp_path / "Wideo").mkdir()
    before = snapshot(tmp_path)
    assert main(["--root", str(tmp_path)]) == 0
    assert snapshot(tmp_path) == before
    assert "dry-run" in capsys.readouterr().out


def test_apply_creates_structure_and_zasady(tmp_path):
    """--apply tworzy wszystkie katalogi z ARCHIVE_DIRS i ZASADY.md."""
    assert main(["--root", str(tmp_path), "--apply", "--yes"]) == 0
    for rel in ARCHIVE_DIRS:
        assert (tmp_path / rel).is_dir()
    assert "ZASADY" in (tmp_path / ZASADY_NAME).read_text(encoding="utf-8")


def test_apply_is_idempotent_and_never_overwrites(tmp_path):
    """Drugie uruchomienie nie nadpisuje zmienionego ręcznie ZASADY.md."""
    main(["--root", str(tmp_path), "--apply", "--yes"])
    (tmp_path / ZASADY_NAME).write_text("moje zmiany", encoding="utf-8")
    assert main(["--root", str(tmp_path), "--apply", "--yes"]) == 0
    assert (tmp_path / ZASADY_NAME).read_text(encoding="utf-8") == "moje zmiany"


def test_legacy_wideo_dir_is_not_duplicated(tmp_path):
    """Istniejący katalog `Wideo` blokuje tworzenie `07_Wideo` (decyzja o nazwie należy do Kacpra)."""
    (tmp_path / "Wideo").mkdir()
    (tmp_path / "Wideo" / "film.mp4").write_text("x")
    main(["--root", str(tmp_path), "--apply", "--yes"])
    assert not (tmp_path / "07_Wideo").exists()
    assert (tmp_path / "Wideo" / "film.mp4").exists()


def test_confirmation_declined_changes_nothing(tmp_path, monkeypatch):
    """Odpowiedź inna niż "tak" przy potwierdzeniu: kod 1 i brak zmian."""
    monkeypatch.setattr("builtins.input", lambda _: "nie")
    before = snapshot(tmp_path)
    assert main(["--root", str(tmp_path), "--apply"]) == 1
    assert snapshot(tmp_path) == before


def test_unavailable_archive_gives_exit_code_2(tmp_path, monkeypatch, capsys):
    """Niedostępne archiwum: kod 2 i komunikat na stderr."""
    monkeypatch.setenv("ARCHIWUM_ROOT", str(tmp_path / "nie_ma"))
    assert main([]) == 2
    assert "archiwum niedostępne" in capsys.readouterr().err


def test_every_archive_dir_is_described_in_zasady():
    """Każdy katalog startowy (z mapy typów i stałych) jest opisany w szablonie ZASADY.md: jego ostatni człon występuje w tekście.

    ZASADY.md jest pisany dla ludzi (opisy, których mapa nie zna), więc nie jest generowany; ten test pilnuje, żeby nowy typ albo
    podtyp w mapie nie został bez opisu.
    """
    from maya.init_archive import ZASADY_SOURCE
    text = ZASADY_SOURCE.read_text(encoding="utf-8")
    missing = [d for d in ARCHIVE_DIRS if d.split("/")[-1] not in text]
    assert not missing, f"opisz w maya/data/ZASADY.md: {missing}"
