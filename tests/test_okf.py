"""OKF v0.2 w archiwum: walidator zgodności (§11), index.md (§8), log.md (§9), aktualizacja po zapisie."""

import shutil
from pathlib import Path

import pytest

from maya import index, okf
from maya.init_archive import apply_plan, plan_init
from maya.service import Maya

FIX = Path(__file__).parent / "fixtures" / "wplyw"


@pytest.fixture
def archive(tmp_path):
    """Archiwum z fixtures zapisanymi przez prawdziwy ingest i /wgraj (jak w CLI), bez modelu."""
    root = tmp_path / "arch"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    for f in FIX.iterdir():
        shutil.copy2(f, root / "_wplyw" / f.name)
    m = Maya(root, index.connect(tmp_path / "i.sqlite"), None)
    items, _ = m.plan()
    m.commit(items)
    return root


def levels(issues, level):
    """Komunikaty o danym poziomie."""
    return [f"{i.path}: {i.message}" for i in issues if i.level == level]


def test_fresh_archive_is_conformant_without_warnings(archive):
    """Archiwum po zwykłym zapisie jest zgodne z OKF i nie ma nawet ostrzeżeń (tagi ze słownika, linki żywe)."""
    issues = okf.validate_bundle(archive)
    assert okf.is_conformant(issues) and issues == [], issues


def test_init_creates_okf_root_index_and_zasady_with_type(tmp_path):
    """Nowe archiwum: ZASADY.md ma `type`, korzeń ma index.md z `okf_version`; całość jest zgodna."""
    root = tmp_path / "a"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    assert 'okf_version: "0.2"' in (root / "index.md").read_text(encoding="utf-8")
    assert "[Zasady archiwum](./ZASADY.md)" in (root / "index.md").read_text(encoding="utf-8")
    assert okf.is_conformant(okf.validate_bundle(root))


def test_commit_writes_index_per_directory_and_log(archive):
    """Zapis tworzy index.md w katalogach z kartami i w korzeniu oraz log.md z wpisami "Creation"."""
    assert (archive / "05_Ubezpieczenia/auto/index.md").exists() and (archive / "index.md").exists()
    auto = (archive / "05_Ubezpieczenia/auto/index.md").read_text(encoding="utf-8")
    assert "* [Polisa auto, PZU S.A., 2026-04-20](./2026-04-20_pzu_polisa.txt.md) - " in auto
    root_index = (archive / "index.md").read_text(encoding="utf-8")
    assert "* [05_Ubezpieczenia/](./05_Ubezpieczenia/) - 1 pozycji" in root_index and "_wplyw" not in root_index
    log = (archive / "log.md").read_text(encoding="utf-8")
    assert log.startswith("# Dziennik zmian archiwum") and "* **Creation** Dodano [Polisa auto" in log
    assert "(/05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt.md)" in log


def test_log_groups_are_newest_first_and_entries_accumulate(tmp_path, archive):
    """log.md: grupy z datą ISO, najnowsza data na górze; kolejne zapisy tego samego dnia dopisują na górę grupy."""
    from maya.cards import Card
    card = Card("polisa", "x.txt", "ab", "t", "regula", title="Nowa")
    okf.record_log(archive, [(archive / "x.txt.md", card)], day="2099-01-01")
    okf.record_log(archive, [(archive / "y.txt.md", Card("polisa", "y.txt", "cd", "t", "regula", title="Druga"))], day="2099-01-01")
    log = (archive / "log.md").read_text(encoding="utf-8")
    groups = [l for l in log.splitlines() if l.startswith("## ")]
    assert groups[0] == "## 2099-01-01" and groups == sorted(groups, reverse=True)
    assert log.index("Druga") < log.index("Nowa")  # w grupie najnowszy wpis pierwszy
    assert okf.validate_log(archive, archive / "log.md") == []


def test_reserved_names_are_not_concepts_and_inbox_is_outside_bundle(archive):
    """index.md i log.md nie są konceptami; pliki z `_wplyw/` nie należą do bundla."""
    (archive / "_wplyw" / "luzny.md").write_text("bez nagłówka", encoding="utf-8")
    names = {p.name for p in okf.concept_files(archive)}
    assert "index.md" not in names and "log.md" not in names and "luzny.md" not in names


@pytest.mark.parametrize("mutation, expected", [
    (lambda p: p.write_text("brak nagłówka", encoding="utf-8"), "brak parsowalnego nagłówka"),
    (lambda p: p.write_text("---\ntitle: bez type\n---\n", encoding="utf-8"), "brak niepustego pola `type`"),
    (lambda p: p.write_text("---\ntype: ''\n---\n", encoding="utf-8"), "brak niepustego pola `type`"),
])
def test_validator_reports_conformance_errors(archive, mutation, expected):
    """Karta bez nagłówka albo bez/z pustym `type` to BŁĄD zgodności (§11)."""
    mutation(archive / "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt.md")
    issues = okf.validate_bundle(archive)
    assert not okf.is_conformant(issues) and any(expected in m for m in levels(issues, "błąd"))


def test_validator_warns_about_recommended_fields_status_time_tags_and_links(archive):
    """Braki zalecanych pól i niespójności to OSTRZEŻENIA (konsument OKF nie może przez nie odrzucać bundla)."""
    card = archive / "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt.md"
    card.write_text("---\ntype: polisa\nstatus: aktywna\nstale_after: 2027-04-30T10:00:00\ntags: [wymyslony]\n"
                    "resource: /nie/ma.pdf\n---\n[x](/martwy.md)\n", encoding="utf-8")
    issues = okf.validate_bundle(archive)
    warns = "\n".join(levels(issues, "ostrzeżenie"))
    assert okf.is_conformant(issues)
    for expected in ("brak zalecanego pola `title`", "brak zalecanego pola `description`", "spoza ('draft'",
                     "bez przesunięcia strefy", "tagi spoza słownika: wymyslony", "nie istnieje: /nie/ma.pdf",
                     "martwy link w treści: /martwy.md"):
        assert expected in warns, expected


def test_validator_flags_malformed_index_and_log(archive):
    """index.md z nagłówkiem YAML poza korzeniem, zły wpis albo log.md z datą nie-ISO to błędy (§8, §9)."""
    (archive / "05_Ubezpieczenia/auto/index.md").write_text("---\ntitle: x\n---\n# A\n* zły wpis\n", encoding="utf-8")
    (archive / "log.md").write_text("# Log\n\n## wczoraj\n", encoding="utf-8")
    errs = "\n".join(levels(okf.validate_bundle(archive), "błąd"))
    assert "index.md nie może mieć nagłówka YAML" in errs and "wpis spoza formatu" in errs and "nie jest datą ISO" in errs


def test_legacy_zasady_without_frontmatter_is_reported(tmp_path):
    """Stary ZASADY.md bez nagłówka to błąd zgodności z wyraźnym komunikatem (zob. /okf)."""
    root = tmp_path / "a"
    root.mkdir()
    (root / "ZASADY.md").write_text("# ZASADY\nbez nagłówka\n", encoding="utf-8")
    assert any("brak parsowalnego nagłówka" in m for m in levels(okf.validate_bundle(root), "błąd"))


def test_index_is_regenerable_and_idempotent(archive):
    """Ponowne odświeżenie daje identyczne pliki; zapis jest atomowy (bez plików .tmp)."""
    before = {p: p.read_text(encoding="utf-8") for p in archive.rglob("index.md")}
    okf.refresh_indexes(archive)
    assert {p: p.read_text(encoding="utf-8") for p in archive.rglob("index.md")} == before
    assert not list(archive.rglob("*.tmp"))


def test_full_refresh_updates_intermediate_directories(archive):
    """Pełne odświeżenie po usunięciu dokumentu poprawia też katalogi pośrednie: licznik w rodzicu i brak linku
    do katalogu, w którym nie ma już kart (błąd M-111: zostawały stare `index.md` w np. `05_Ubezpieczenia/`)."""
    auto = archive / "05_Ubezpieczenia/auto"
    for card in auto.glob("*.md"):
        if card.name != "index.md":
            card.unlink()
    okf.refresh_indexes(archive)
    parent = (archive / "05_Ubezpieczenia/index.md").read_text(encoding="utf-8")
    assert "auto/" not in parent
    assert "05_Ubezpieczenia/" not in (archive / "index.md").read_text(encoding="utf-8")
    for idx in archive.rglob("index.md"):  # każdy licznik w każdym index.md = prawdziwa liczba kart
        for line in idx.read_text(encoding="utf-8").splitlines():
            if line.endswith(" pozycji"):
                name = line.split("](./", 1)[1].split("/)", 1)[0]
                assert f"- {len(okf.concept_files(idx.parent / name))} pozycji" in line, (idx, line)


def test_rebuild_ignores_index_and_log(archive, tmp_path):
    """Przebudowa indeksu wyszukiwania pomija index.md i log.md (to nie karty dokumentów)."""
    con = index.connect(tmp_path / "x.sqlite")
    rep = index.rebuild(archive, con)
    assert rep.indexed == 9 and not rep.broken_cards and not rep.orphans




def test_scripted_ingest_also_writes_index_and_log(tmp_path):
    """`python -m maya.ingest --apply` (skrypt) robi to samo co CLI: index.md i log.md po zapisie."""
    from maya import ingest
    root = tmp_path / "a"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    shutil.copy2(FIX / "polisa_auto.txt", root / "_wplyw" / "polisa_auto.txt")
    assert ingest.main(["--root", str(root), "--db", str(tmp_path / "i.sqlite"), "--no-model", "--apply", "--yes"]) == 0
    assert (root / "05_Ubezpieczenia/auto/index.md").exists() and "Creation" in (root / "log.md").read_text(encoding="utf-8")
    assert okf.is_conformant(okf.validate_bundle(root))
