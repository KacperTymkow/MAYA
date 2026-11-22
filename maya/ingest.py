"""Ingest: `_wplyw/` -> hash, duplikaty, tagowanie, nazwa, katalog, karta. Domyślnie dry-run.

Oryginał nigdy nie jest modyfikowany. Plik z `_wplyw/` jest przenoszony, plik spoza archiwum
kopiowany (oryginał zostaje u użytkownika); w obu przypadkach hash jest sprawdzany po zapisie.
Niczego nie kasujemy ani nie nadpisujemy: duplikaty i niepewne dokumenty zostają we wpływie.
"""

import argparse
import hashlib
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import yaml

from maya import fields, index, okf
from maya.archive import ArchiveUnavailable, find_archive_root
from maya.cards import KONTRAHENCI_DIR, Card, end_of_day, human_actor, now_iso, producer
from maya.classify import Classification, classify, review_reason
from maya.config import load_llm_config
from maya.extract import UnsupportedFormat, extract_text
from maya.llm import LLMClient
from maya.profile import load_profile
from maya.routing import TYPE_NAMES, canonical_name, target_dir
from maya.tags import Vocabulary, derive_tags, load_vocabulary

INBOX = "_wplyw"  # Skrzynka odbiorcza archiwum: nowe pliki do przetworzenia.
FAT32_MAX = 4 * 1024**3 - 1  # Największy plik, który zmieści się na FAT32 (4 GiB - 1 B).


def sha256_of(path: Path) -> str:
    """SHA-256 pliku czytanego blokami po 1 MB."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class Item:
    """Plan dla jednego pliku.

    `status`: `nowy` (ma `target_rel` i `card`), `duplikat` albo `do_przegladu` (`reason` mówi dlaczego).
    `text` to wyciągnięta treść (trafia do indeksu), `copy_only` mówi, czy plik spoza `_wplyw/`.
    """
    src: Path  # plik źródłowy (w _wplyw/ albo spoza archiwum)
    status: str  # nowy | duplikat | do_przegladu
    reason: str = ""  # dla duplikat / do_przegladu: dlaczego
    sha256: str = ""  # hash pliku (pusty, gdy plik odrzucony przed liczeniem: pusty lub > 4 GB)
    cls: Classification | None = None  # wynik klasyfikacji (jeśli doszło do klasyfikacji)
    target_rel: str | None = None  # katalog + nazwa, względnie
    card: Card | None = None  # karta do zapisu (tylko status nowy)
    text: str = field(default="", repr=False)  # tekst dokumentu do indeksu
    copy_only: bool = False  # plik spoza _wplyw/: kopiujemy, oryginał zostaje na miejscu


def _review(src: Path, sha: str, reason: str, cls=None, copy_only: bool = False) -> Item:
    """Skrót: plan ze statusem `do_przegladu`."""
    return Item(src, "do_przegladu", reason, sha, cls, copy_only=copy_only)


def in_inbox(root: Path, src: Path) -> bool:
    """Czy plik leży w `_wplyw/` danego archiwum (po rozwiązaniu dowiązań i `..`)."""
    try:
        return src.resolve().is_relative_to((root / INBOX).resolve())
    except OSError:
        return False


def plan_item(root: Path, src: Path, known: dict[str, str], seen: dict[str, Path],
              llm: LLMClient | None, taken: set[str] | None = None) -> Item:
    """Plan dla jednego pliku (tylko odczyt).

    Kolejność kontroli: pusty, > 4 GB, duplikat (archiwum, potem paczka), format, tekst, klasyfikacja
    (pewność >= 0.8), data, kontrahent (PIT: Urząd Skarbowy), katalog, wolna nazwa (z numerem, gdy zajęta).
    `seen` jest uzupełniany o przyjęte pliki, żeby wykryć duplikaty w obrębie jednej paczki; `taken` o zaplanowane
    ścieżki, żeby dwa różne dokumenty z jednej paczki nie dostały tej samej nazwy.
    """
    copy_only = not in_inbox(root, src)
    size = src.stat().st_size
    if size == 0:
        return _review(src, "", "pusty plik", copy_only=copy_only)
    if size > FAT32_MAX:
        return _review(src, "", "plik > 4 GB: nie zmieści się na FAT32", copy_only=copy_only)
    sha = sha256_of(src)
    if sha in known:
        return Item(src, "duplikat", f"już w archiwum jako {known[sha]}", sha)
    if sha in seen:
        return Item(src, "duplikat", f"taki sam jak {seen[sha].name} w tej paczce", sha)
    try:
        text = extract_text(src)
    except UnsupportedFormat as e:
        return _review(src, sha, str(e), copy_only=copy_only)
    if not text.strip():
        reason = ("PDF bez warstwy tekstowej (skan?): potrzebny OCR (M-029), opisz ręcznie w /review"
                  if src.suffix.lower() == ".pdf" else "brak tekstu")
        return _review(src, sha, reason, copy_only=copy_only)
    profile = load_profile()
    cls = classify(text, llm, profile)
    if cls.method == "podejrzane":
        return _review(src, sha, "treść zawiera polecenie skierowane do asystenta (możliwy prompt injection): "
                                 "sprawdź dokument ręcznie", cls, copy_only)
    if cls.typ in ("nieznane", "korespondencja") or cls.confidence < 0.8:
        return _review(src, sha, review_reason(cls, text), cls, copy_only)
    data = fields.find_document_date(text)
    if not data:
        return _review(src, sha, "nie znaleziono daty dokumentu", cls, copy_only)
    name = fields.find_counterparty(text, profile)
    if not name and fields.needs_profile(text, profile):
        return _review(src, sha, "dokument ma dwie strony, a Maya nie wie, kim jesteś: wpisz swoją nazwę poleceniem /me",
                       cls, copy_only)
    if not name and cls.typ == "pit":
        name = "Urząd Skarbowy"  # PIT nie ma kontrahenta; stały odbiorca
    if not name:
        return _review(src, sha, "nie znaleziono kontrahenta", cls, copy_only)
    item = build_item(root, src, sha, text, cls, data, name, copy_only, taken=taken)
    if item.status == "nowy":
        seen[sha] = src
    return item


def free_name(root: Path, rel: str, taken: set[str] | None = None) -> str:
    """Wolna ścieżka względna: `rel`, a gdy zajęta na dysku albo w tej samej paczce (`taken`), kolejny numer przed
    rozszerzeniem: `…_zakup.pdf` -> `…_zakup-2.pdf`. Zapisuje wybraną ścieżkę w `taken`. Nic nie jest nadpisywane.

    Ta sama nazwa dla INNEGO dokumentu jest normalna (faktura i karta gwarancyjna z tego samego dnia od tego samego
    sprzedawcy); identyczne pliki odpadają wcześniej jako duplikaty (hash).
    """
    path = PurePosixPath(rel)
    candidate, n = rel, 2
    while (root / candidate).exists() or (taken is not None and candidate in taken):
        candidate = str(path.with_name(f"{path.stem}-{n}{path.suffix}"))
        n += 1
    if taken is not None:
        taken.add(candidate)
    return candidate


def build_item(root: Path, src: Path, sha: str, text: str, cls: Classification, data: str,
               name: str, copy_only: bool = False, vocab: Vocabulary | None = None, taken: set[str] | None = None,
               year: int | None = None) -> Item:
    """Składa plan (ścieżka docelowa + karta OKF z tagami) z ustalonych pól.

    Wspólne dla automatu i ręcznego przeglądu. `vocab`: słownik tagów (domyślnie wczytywany z pliku). `taken`: ścieżki
    zaplanowane już w tej paczce (zob. `free_name`). `year`: rok podatkowy albo okresu podany ręcznie (wygrywa z odczytanym
    z tekstu; np. PIT, którego rok reguły nie znalazły).
    """
    slug = fields.counterparty_slug(name)
    if not slug:
        return _review(src, sha, "nazwa kontrahenta nie ma liter a-z (np. inny alfabet): nie da się z niej zbudować nazwy pliku", cls, copy_only)
    quarter = fields.find_quarter(text)
    period_year = year or (fields.find_tax_year(text) if cls.typ == "pit" else (quarter[0] if quarter else None))
    directory = target_dir(
        cls.typ, cls.podtyp, data, slug, period_year, quarter[1] if quarter else None
    )
    if directory is None:
        return _review(src, sha, f"brak katalogu dla typu {cls.typ}", cls, copy_only)
    rel = free_name(root, f"{directory}/{canonical_name(data, slug, cls.typ, src.suffix)}", taken)
    valid_until = fields.find_warranty_end(text, data) if cls.typ == "zakup" else fields.find_valid_until(text)
    year = period_year or int(data[:4])
    billing = fields.find_billing_period(text)
    manual = cls.method == "reczna"
    actor = human_actor() if manual else producer()
    now = now_iso()
    card = Card(
        type=cls.typ,
        plik=rel,
        sha256=sha,
        zrodlo=f"{'plik' if copy_only else 'wpływ'}: {src.name}",
        pewnosc_ekstrakcji={"regula": "regula", "reczna": "reczna"}.get(cls.method, "model"),
        title=make_title(cls.typ, cls.podtyp, name, data),
        description=make_description(cls.typ, cls.podtyp, name, data, valid_until),
        tags=derive_tags(vocab or load_vocabulary(), cls.typ, cls.podtyp, year, text, {"obowiazuje_do": valid_until}),
        generated={"by": actor, "at": now},
        # Człowiek, który sam opisał dokument, jest jego weryfikatorem (OKF: aktor `human:`); karta
        # z automatu jest roboczym szkicem, dopóki człowiek jej nie zatwierdzi.
        verified=[{"by": actor, "at": now}] if manual else None,
        status=None if manual else "draft",
        stale_after=end_of_day(valid_until),
        kontrahent=slug,
        kontrahent_nazwa=name,
        kategoria=cls.podtyp,
        data_dokumentu=data,
        obowiazuje_do=valid_until,
        okres_od=billing[0] if billing else None,
        okres_do=billing[1] if billing else None,
        pewnosc_tagowania=round(cls.confidence, 3),
        streszczenie=_summary(text),
    )
    return Item(src, "nowy", "", sha, cls, rel, card, text, copy_only)


def make_title(typ: str, podtyp: str | None, name: str, data: str) -> str:
    """Tytuł karty, deterministyczny: `Polisa auto, PZU S.A., 2026-04-20`."""
    kind = TYPE_NAMES.get(typ, typ) + (f" {podtyp}" if podtyp and podtyp != "inne" else "")
    return f"{kind}, {name}, {data}"


def make_description(typ: str, podtyp: str | None, name: str, data: str, valid_until: str | None) -> str:
    """Opis jednolinijkowy (OKF `description`): tytuł i, jeśli znana, data końca obowiązywania."""
    return make_title(typ, podtyp, name, data) + (f". Obowiązuje do {valid_until}." if valid_until else ".")


def plan_manual(root: Path, item: Item, typ: str, podtyp: str | None, name: str, data: str,
                note: str = "", year: int | None = None) -> Item:
    """Ręcznie ustalone pola dla pliku z przeglądu albo poprawianego przed wgraniem. Pewność: 100%, ekstrakcja: `reczna`.
    `year`: rok podatkowy podany ręcznie (folder PIT-u).

    Działa też dla formatów, z których nie umiemy jeszcze czytać tekstu (np. PDF): wtedy karta
    nie ma treści, a streszczenie to `note` od użytkownika. Wyszukiwanie opiera się na metadanych.
    """
    try:
        text = extract_text(item.src)
    except UnsupportedFormat:
        text = ""
    cls = Classification(typ, podtyp, 1.0, "reczna")
    built = build_item(root, item.src, item.sha256 or sha256_of(item.src), text, cls, data, name,
                       item.copy_only, year=year)
    if built.status == "nowy" and not text.strip() and note.strip():
        built.card.streszczenie = note.strip()
    return built


def _summary(text: str, n: int = 280) -> str:
    """Streszczenie deterministyczne (początek tekstu). Model nie generuje liczb ani dat."""
    flat = " ".join(text.split())
    return flat[:n] + ("…" if len(flat) > n else "")


def plan_ingest(root: Path, con, llm: LLMClient | None) -> list[Item]:
    """Plan dla wszystkich (nieukrytych) plików z `_wplyw/`; krótsza nazwa pierwsza."""
    inbox = root / INBOX
    if not inbox.is_dir():
        return []
    # Krótsza nazwa pierwsza: oryginał wygrywa z "kopią" przy duplikatach w paczce.
    files = sorted(
        (p for p in inbox.iterdir() if p.is_file() and not p.name.startswith(".")),
        key=lambda p: (len(p.name), p.name),
    )
    return plan_files(root, con, llm, files)


def plan_files(root: Path, con, llm: LLMClient | None, files: list[Path]) -> list[Item]:
    """Plan dla podanych plików (z `_wplyw/` albo spoza archiwum). Tylko odczyt."""
    known, seen, taken = index.known_hashes(con), {}, set()
    return [plan_item(root, p, known, seen, llm, taken=taken) for p in files]


def apply_item(root: Path, item: Item, con) -> None:
    """Zapisuje plik w archiwum i kartę (tryb wyłączny: nie nadpisze).

    Plik z `_wplyw/` jest przenoszony, plik spoza archiwum (`copy_only`) kopiowany: oryginał
    użytkownika zostaje na miejscu. Po zapisie hash jest weryfikowany.
    """
    assert item.status == "nowy" and item.card and item.target_rel
    dest = root / item.target_rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise FileExistsError(dest)
    if item.copy_only:
        _copy_verified(item.src, dest, item.sha256)
    else:
        try:
            os.rename(item.src, dest)
        except OSError:  # inny system plików: kopia + weryfikacja, dopiero potem usunięcie źródła
            _copy_verified(item.src, dest, item.sha256)
            item.src.unlink()
        if sha256_of(dest) != item.sha256:
            raise OSError(f"hash po przeniesieniu się nie zgadza: {dest}")
    card_path = dest.with_name(dest.name + ".md")
    with open(card_path, "x", encoding="utf-8") as fh:
        fh.write(item.card.to_markdown())
    _ensure_counterparty(root, item.card)
    index.add(con, item.card, item.text)


def _copy_verified(src: Path, dest: Path, sha: str) -> None:
    """Kopiuje plik i sprawdza hash kopii; przy niezgodności usuwa kopię i rzuca `OSError`."""
    shutil.copy2(src, dest)
    if sha256_of(dest) != sha:
        dest.unlink()
        raise OSError(f"hash po kopiowaniu się nie zgadza: {src}")


def park_item(root: Path, item: Item) -> Path:
    """Kopiuje plik spoza archiwum do `_wplyw/` (do późniejszego przeglądu). Nie nadpisuje:
    przy kolizji nazwy dodaje numer."""
    inbox = root / INBOX
    inbox.mkdir(parents=True, exist_ok=True)
    dest = inbox / item.src.name
    n = 2
    while dest.exists():
        dest = inbox / f"{item.src.stem} ({n}){item.src.suffix}"
        n += 1
    _copy_verified(item.src, dest, item.sha256 or sha256_of(item.src))
    return dest


def record_okf(root: Path, saved: list[Item]) -> None:
    """Po zapisie dokumentów odświeża `index.md` zmienionych katalogów i dopisuje `log.md` (OKF §8, §9).

    Wspólne dla CLI (`Maya.commit`) i skryptu `python -m maya.ingest`. Rzuca `OSError`, gdy zapis
    plików pomocniczych się nie uda (dokumenty i karty są wtedy już zapisane).
    """
    if not saved:
        return
    cards = [(root / (it.target_rel + ".md"), it.card) for it in saved]
    counterparts = [root / KONTRAHENCI_DIR / f"{it.card.kontrahent}.md" for it in saved if it.card.kontrahent]
    okf.refresh_indexes(root, [p for p, _ in cards] + counterparts)
    okf.record_log(root, cards)


def _ensure_counterparty(root: Path, card: Card) -> None:
    """Tworzy kartę kontrahenta (OKF, `type: kontrahent`) w `_kontrahenci/`, jeśli jeszcze jej nie ma."""
    if not card.kontrahent:
        return
    path = root / KONTRAHENCI_DIR / f"{card.kontrahent}.md"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "type": "kontrahent",
        "title": card.kontrahent_nazwa or card.kontrahent,
        "description": f"Kontrahent {card.kontrahent_nazwa or card.kontrahent}",
        "tags": ["kontrahent"],
        "generated": {"by": producer(), "at": now_iso()},
        "status": "draft",
        "slug": card.kontrahent,
    }
    head = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False).strip()
    with open(path, "x", encoding="utf-8") as fh:
        fh.write(f"---\n{head}\n---\nSzkic karty kontrahenta. Dokumenty tego kontrahenta znajdziesz wyszukując jego nazwę.\n")


def show(items: list[Item]) -> None:
    """Wydruk planu w trybie skryptowym (`python -m maya.ingest`)."""
    for it in items:
        print(f"\n• {it.src.name}  [{it.status.upper()}]")
        if it.status == "nowy":
            print(f"    typ: {it.cls.typ} ({it.cls.method}, pewność {it.cls.confidence:.2f})")
            print(f"    -> {it.target_rel}")
            print("    karta:")
            for line in it.card.to_markdown().splitlines():
                print("      " + line)
        else:
            print(f"    {it.reason}")


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.ingest [--apply] [--yes] [--no-model] [--root] [--db]`.

    Domyślnie dry-run. Kod 1 = odmowa przy potwierdzeniu, 2 = archiwum niedostępne.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, help="korzeń archiwum (domyślnie find_archive_root())")
    ap.add_argument("--db", type=Path, help="plik indeksu (domyślnie lokalny)")
    ap.add_argument("--apply", action="store_true", help="wykonaj (domyślnie tylko pokaż)")
    ap.add_argument("--yes", action="store_true", help="pomiń pytanie o potwierdzenie")
    ap.add_argument("--no-model", action="store_true", help="tylko reguły, bez Bielika")
    args = ap.parse_args(argv)
    try:
        root = args.root or find_archive_root()
    except ArchiveUnavailable as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 2
    con = index.connect(args.db)
    llm = None if args.no_model else LLMClient(load_llm_config())
    items = plan_ingest(root, con, llm)
    print(f"Korzeń: {root} | tryb: {'ZAPIS' if args.apply else 'dry-run'} | plików: {len(items)}")
    show(items)
    new = [i for i in items if i.status == "nowy"]
    print(f"\nPodsumowanie: {len(new)} do przeniesienia, "
          f"{sum(i.status == 'duplikat' for i in items)} duplikatów, "
          f"{sum(i.status == 'do_przegladu' for i in items)} do przeglądu (zostają w {INBOX}/).")
    if not args.apply or not new:
        if new and not args.apply:
            print("Dodaj --apply, aby przenieść i zapisać karty.")
        return 0
    if not args.yes and input(f"\nPrzenieść {len(new)} plików? Wpisz 'tak': ").strip() != "tak":
        print("Przerwano. Nic nie zmieniono.")
        return 1
    for it in new:
        apply_item(root, it, con)
        print(f"  przeniesiono: {it.target_rel}")
    try:
        record_okf(root, new)
    except OSError as e:
        print(f"[uwaga] dokumenty zapisane, ale index.md / log.md nie: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
