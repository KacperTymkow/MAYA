"""Migracja v1 -> OKF v0.2: dry-run, kopie zapasowe, idempotencja, dokumenty nietknięte, zgodność po migracji."""

from pathlib import Path

import pytest

from maya import migrate, okf
from maya.migrate import apply_migration, plan_migration

LEGACY_CARD = """---
type: polisa
plik: 05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt
sha256: ab12
zrodlo: 'wpływ: polisa_auto.txt'
pewnosc_ekstrakcji: regula
kontrahent: '[[pzu]]'
kategoria: auto
data_dokumentu: '2026-04-20'
status: aktywna
podpis_cyfrowy: nieznane
pewnosc_tagowania: 1.0
---
Polisa OC/AC. Okres ubezpieczenia: od 2026-05-01 do 2027-04-30. Składka 1 850 zł.
"""
DOC = "POLISA OC/AC\nUbezpieczyciel: PZU S.A.\nOkres ubezpieczenia: od 2026-05-01 do 2027-04-30\nDo zapłaty: 1 850 zł\n"


@pytest.fixture
def legacy(tmp_path):
    """Archiwum w starym formacie: karta v1, karta kontrahenta v1, ZASADY.md bez nagłówka i sam dokument."""
    root = tmp_path / "a"
    (root / "05_Ubezpieczenia/auto").mkdir(parents=True)
    (root / "_kontrahenci").mkdir()
    doc = root / "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt"
    doc.write_text(DOC, encoding="utf-8")
    (doc.with_name(doc.name + ".md")).write_text(LEGACY_CARD, encoding="utf-8")
    (root / "_kontrahenci" / "pzu.md").write_text("---\ntype: kontrahent\nnazwa: pzu\n---\nKarta kontrahenta (szkic).\n", encoding="utf-8")
    (root / "ZASADY.md").write_text("# ZASADY\nreguły\n", encoding="utf-8")
    return root


def snapshot(root):
    """Ścieżki i zawartość wszystkich plików (do porównań przed/po)."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_legacy_archive_is_reported_then_plan_lists_three_changes(legacy):
    """Przed migracją: ZASADY.md to błąd zgodności; plan wskazuje kartę, kontrahenta i ZASADY."""
    assert not okf.is_conformant(okf.validate_bundle(legacy))
    assert sorted(c.kind for c in plan_migration(legacy)) == ["karta", "kontrahent", "zasady"]


def test_dry_run_changes_nothing(legacy, capsys):
    """Bez --apply nic się nie zmienia na dysku."""
    before = snapshot(legacy)
    assert migrate.main(["--root", str(legacy)]) == 0
    assert snapshot(legacy) == before and "dry-run" in capsys.readouterr().out


def test_declined_confirmation_changes_nothing(legacy, monkeypatch):
    """Odpowiedź inna niż "tak": kod 1 i brak zmian."""
    monkeypatch.setattr("builtins.input", lambda _: "nie")
    before = snapshot(legacy)
    assert migrate.main(["--root", str(legacy), "--apply"]) == 1
    assert snapshot(legacy) == before


def test_apply_makes_archive_conformant_with_backups_and_untouched_document(legacy):
    """Po migracji: zgodne z OKF, kopie `.v1.bak` ze starą treścią, dokument bez zmian, wpis w log.md i index.md."""
    before = snapshot(legacy)
    assert migrate.main(["--root", str(legacy), "--apply", "--yes"]) == 0
    assert okf.is_conformant(okf.validate_bundle(legacy))
    doc = "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt"
    assert (legacy / doc).read_bytes() == before[doc]  # dokument nietknięty
    for name in (doc + ".md", "_kontrahenci/pzu.md", "ZASADY.md"):
        assert (legacy / (name + ".v1.bak")).read_bytes() == before[name]  # stara treść w kopii
    log = (legacy / "log.md").read_text(encoding="utf-8")
    assert "**Update** Migracja do OKF v0.2: 3 plików" in log and (legacy / "index.md").exists()


def test_migrated_card_has_tags_dates_and_provenance(legacy):
    """Zmigrowana karta: tagi ze słownika (także z treści), koniec obowiązywania z zakresu 'od…do', `draft`, aktor procesu."""
    from maya.cards import read_card
    migrate.main(["--root", str(legacy), "--apply", "--yes"])
    card = read_card(legacy / "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt.md")
    assert card.tags == ["ubezpieczenia", "auto", "2026", "do-zaplaty", "wygasa"]
    assert card.obowiazuje_do == "2027-04-30" and card.stale_after.startswith("2027-04-30T23:59:59")
    assert card.generated["by"] == migrate.ACTOR and card.status == "draft" and card.title.startswith("Polisa auto, pzu")
    assert card.kontrahent == "pzu" and card.streszczenie.startswith("Polisa OC/AC")


def test_migration_is_idempotent_and_backups_are_never_overwritten(legacy):
    """Drugi przebieg nic nie znajduje; nowa zmiana tego samego pliku dostaje kopię z kolejnym numerem."""
    migrate.main(["--root", str(legacy), "--apply", "--yes"])
    assert plan_migration(legacy) == []
    card = legacy / "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt.md"
    card.write_text(LEGACY_CARD, encoding="utf-8")  # znów stary format
    apply_migration(legacy, plan_migration(legacy))
    assert (card.with_name(card.name + ".v1.bak")).exists() and (card.with_name(card.name + ".v2.bak")).exists()


def test_backups_are_not_concepts_or_indexed(legacy, tmp_path):
    """Pliki `.v1.bak` nie są konceptami OKF (nie kończą się na .md) i nie trafiają do walidacji ani indeksu."""
    migrate.main(["--root", str(legacy), "--apply", "--yes"])
    assert not any(p.name.endswith(".bak") for p in okf.concept_files(legacy))
