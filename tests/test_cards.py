"""Karty OKF v0.2: pola, serializacja, stary format, zachowanie nieznanych pól, zaufanie, tagi i pochodzenie z ingestu."""

import shutil
from pathlib import Path

import pytest
import yaml

from maya.cards import Card, CardError, end_of_day, human_actor, now_iso, producer
from maya.ingest import apply_item, plan_ingest
from maya.init_archive import apply_plan, plan_init

FIX = Path(__file__).parent / "fixtures" / "wplyw"


def header(text):
    """Nagłówek YAML karty jako słownik."""
    return yaml.safe_load(text.split("---")[1])


def sample(**kw):
    """Karta testowa z kompletem pól OKF."""
    base = dict(type="polisa", plik="05_Ubezpieczenia/auto/x.txt", sha256="ab", zrodlo="plik: x.txt",
                pewnosc_ekstrakcji="regula", title="Polisa auto, PZU, 2026-04-20", description="Polisa.",
                tags=["ubezpieczenia", "auto", "2026"], kontrahent="pzu", kontrahent_nazwa="PZU S.A.",
                streszczenie="Treść.")
    base.update(kw)
    return Card(**base)


def test_header_uses_okf_keys_and_bundle_relative_resource():
    """Nagłówek ma `type`, `title`, `description`, `resource` (z `/`), `tags`; bez pustych pól."""
    h = header(sample().to_markdown())
    assert h["type"] == "polisa" and h["resource"] == "/05_Ubezpieczenia/auto/x.txt"
    assert h["tags"] == ["ubezpieczenia", "auto", "2026"] and "plik" not in h
    assert "generated" not in h and "verified" not in h  # puste pola pomijane


def test_body_has_summary_and_markdown_links_to_counterparty_and_document():
    """Powiązania to zwykłe linki markdown ze ścieżkami względem korzenia (OKF §6), nie `[[wiki]]`."""
    md = sample().to_markdown()
    assert "- Kontrahent: [PZU S.A.](/_kontrahenci/pzu.md)" in md
    assert "- Dokument: [x.txt](/05_Ubezpieczenia/auto/x.txt)" in md and "[[" not in md


def test_roundtrip_is_lossless_and_idempotent():
    """Karta -> Markdown -> karta daje to samo; ponowny zapis jest identyczny (sekcja Powiązania nie rośnie)."""
    c = sample(generated={"by": "maya/0.1.0", "at": "2026-10-17T20:10:00+02:00"},
               verified=[{"by": "human:kacper", "at": "2026-10-17T20:11:00+02:00"}], status="draft",
               stale_after="2027-04-30T23:59:59+02:00", data_dokumentu="2026-04-20")
    md = c.to_markdown()
    back = Card.from_markdown(md)
    assert back == c and back.streszczenie == "Treść." and back.to_markdown() == md


def test_unknown_keys_are_preserved_on_roundtrip():
    """OKF: konsument zachowuje nieznane klucze (np. `sources`) i nie odrzuca karty."""
    md = sample().to_markdown().replace("kontrahent: pzu", "kontrahent: pzu\nsources:\n- resource: /a.pdf\nmoje_pole: 7")
    back = Card.from_markdown(md)
    assert back.extra == {"sources": [{"resource": "/a.pdf"}], "moje_pole": 7}
    assert header(back.to_markdown())["moje_pole"] == 7


def test_legacy_v1_card_is_still_readable():
    """Stary format (plik, `[[kontrahent]]`, status aktywna) czyta się poprawnie."""
    old = ("---\ntype: polisa\nplik: 05/x.pdf\nsha256: ab\nzrodlo: t\npewnosc_ekstrakcji: regula\n"
           "kontrahent: '[[pzu]]'\nstatus: aktywna\ndata_dokumentu: 2026-04-20\n---\nTreść\n")
    c = Card.from_markdown(old)
    assert (c.plik, c.kontrahent, c.aktywnosc, c.status, c.data_dokumentu) == ("05/x.pdf", "pzu", "aktywna", None, "2026-04-20")


@pytest.mark.parametrize("text", ["brak nagłówka", "---\ntype: x\n---\nbez resource i sha", "---\nresource: /a\nsha256: b\n---\n",
                                  "---\n- lista\n---\n", "---\n: : zły yaml [\n---\n"])
def test_invalid_cards_raise_cardserror(text):
    """Brak nagłówka, `type`, ścieżki albo sha256 oraz zły YAML to `CardError`."""
    with pytest.raises(CardError):
        Card.from_markdown(text)


def test_yaml_dates_are_normalized_to_iso_text():
    """Niezacytowane daty YAML (obiekty date/datetime) są zamieniane na tekst ISO."""
    md = sample().to_markdown().replace("---\nBody", "---").replace(
        "pewnosc_ekstrakcji: regula", "pewnosc_ekstrakcji: regula\nstale_after: 2027-04-30\nverified:\n  by: human:kacper\n  at: 2026-10-17T20:11:00+02:00")
    c = Card.from_markdown(md)
    assert c.stale_after == "2027-04-30" and c.verified == [{"by": "human:kacper", "at": "2026-10-17T20:11:00+02:00"}]


def test_trust_tiers_follow_okf():
    """Zaufanie wg OKF §5.3: brak `verified` = unverified; aktor nie-człowiek = machine-confirmed; `human:` = human-reviewed."""
    assert sample().trust_tier() == "unverified"
    assert sample(verified=[{"by": "process:checks", "at": "x"}]).trust_tier() == "machine-confirmed"
    assert sample(verified=[{"by": "process:checks", "at": "x"}, {"by": "human:kacper", "at": "y"}]).trust_tier() == "human-reviewed"


def test_actor_and_time_helpers(monkeypatch):
    """Aktorzy zgodni z konwencją OKF (`maya/<wersja>`, `human:<id>`); czas z offsetem; koniec dnia dla `stale_after`."""
    monkeypatch.setenv("MAYA_USER", "kacper")
    assert producer().startswith("maya/") and human_actor() == "human:kacper"
    assert now_iso()[-6] in "+-" and "T" in now_iso()
    assert end_of_day("2027-04-30").startswith("2027-04-30T23:59:59") and end_of_day("zły") is None and end_of_day(None) is None


# --- karty tworzone przez ingest ---
@pytest.fixture
def archive(tmp_path):
    """Archiwum z fixtures we wpływie."""
    root = tmp_path / "arch"
    apply_plan(root, [a for a in plan_init(root) if a.kind != "skip"])
    for f in FIX.iterdir():
        shutil.copy2(f, root / "_wplyw" / f.name)
    return root


def cards_of(archive, tmp_path):
    """Plan z wpływu (bez modelu) jako słownik nazwa źródła -> karta."""
    from maya import index
    con = index.connect(tmp_path / "i.sqlite")
    return {i.src.name: i.card for i in plan_ingest(archive, con, None) if i.card}


def test_ingest_cards_have_tags_title_description_and_provenance(archive, tmp_path):
    """Karta z automatu: tagi ze słownika, tytuł i opis, `generated` (producent), `status: draft`, bez `verified`."""
    cards = cards_of(archive, tmp_path)
    polisa = cards["polisa_auto.txt"]
    assert polisa.tags[:3] == ["ubezpieczenia", "auto", "2026"] and polisa.title.startswith("Polisa auto, PZU")
    assert polisa.generated["by"].startswith("maya/") and polisa.status == "draft" and polisa.verified is None
    assert polisa.trust_tier() == "unverified" and polisa.kontrahent == "pzu" and polisa.kontrahent_nazwa == "PZU S.A."
    assert "do-zaplaty" in cards["rachunek_prad.txt"].tags and "zwrot" in cards["PIT37_final.txt"].tags
    assert cards["PIT37_final.txt"].tags[:3] == ["podatki", "pit-37", "2025"]  # rok podatkowy, nie rok złożenia


def test_expiry_becomes_tag_and_stale_after(archive, tmp_path):
    """Umowa z końcem obowiązywania dostaje tag `wygasa` i `stale_after` na koniec tego dnia."""
    umowa = cards_of(archive, tmp_path)["scan_0012.txt"]
    assert "wygasa" in umowa.tags and umowa.obowiazuje_do == "2026-12-31"
    assert umowa.stale_after.startswith("2026-12-31T23:59:59") and "Obowiązuje do 2026-12-31" in umowa.description


def test_all_ingest_tags_belong_to_the_vocabulary(archive, tmp_path):
    """Żadna karta z automatu nie ma tagu spoza słownika zamkniętego."""
    from maya.tags import load_vocabulary, unknown_tags
    vocab = load_vocabulary()
    for card in cards_of(archive, tmp_path).values():
        assert unknown_tags(vocab, card.tags) == [], card.plik


def test_written_card_and_counterparty_are_okf_and_indexed_with_tags(archive, tmp_path):
    """Zapis tworzy kartę OKF i kartę kontrahenta; tagi są wyszukiwalne (np. "ubezpieczenia")."""
    from maya import index
    con = index.connect(tmp_path / "i.sqlite")
    for it in plan_ingest(archive, con, None):
        if it.status == "nowy":
            apply_item(archive, it, con)
    card_md = (archive / "05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt.md").read_text(encoding="utf-8")
    assert header(card_md)["resource"] == "/05_Ubezpieczenia/auto/2026-04-20_pzu_polisa.txt"
    kontrahent = header((archive / "_kontrahenci" / "pzu.md").read_text(encoding="utf-8"))
    assert kontrahent["type"] == "kontrahent" and kontrahent["title"] == "PZU S.A." and kontrahent["tags"] == ["kontrahent"]
    hits = index.search(con, "ubezpieczenia", k=3)
    assert hits and hits[0].plik.endswith("pzu_polisa.txt") and "auto" in hits[0].tagi


def test_manual_review_is_authored_and_verified_by_human(archive, tmp_path, monkeypatch):
    """Ręczny opis z /przeglad: `generated.by` i `verified` to `human:`, brak `draft` (poziom human-reviewed)."""
    from maya import index
    from maya.ingest import plan_manual
    monkeypatch.setenv("MAYA_USER", "kacper")
    con = index.connect(tmp_path / "i.sqlite")
    (archive / "_wplyw" / "skan.pdf").write_bytes(b"%PDF-1.4 udawany")
    item = next(i for i in plan_ingest(archive, con, None) if i.src.name == "skan.pdf")
    card = plan_manual(archive, item, "polisa", "auto", "PZU", "2026-04-20", "Polisa OC").card
    assert card.generated["by"] == "human:kacper" and card.verified[0]["by"] == "human:kacper"
    assert card.status is None and card.trust_tier() == "human-reviewed" and card.tags[:2] == ["ubezpieczenia", "auto"]
