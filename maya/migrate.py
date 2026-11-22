"""Migracja kart i plików pomocniczych archiwum ze starego formatu (v1) do OKF v0.2.

Domyślnie tylko pokazuje plan (dry-run). Każdy zmieniany plik dostaje kopię zapasową obok siebie
(`<plik>.v1.bak`, nigdy nie nadpisywaną), dokumentów (PDF, maile…) nie dotykamy. Migracja jest
idempotentna: karta w nowym formacie nie jest zmieniana. Uruchamianie: `python -m maya.migrate`.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from maya import fields, okf
from maya.archive import ArchiveUnavailable, find_archive_root
from maya.cards import Card, CardError, end_of_day, now_iso, read_card
from maya.extract import UnsupportedFormat, extract_text
from maya.ingest import make_description, make_title
from maya.tags import derive_tags, load_vocabulary

ACTOR = "process:migrate-okf/0.2"  # Aktor wpisywany jako autor zmigrowanych kart (konwencja OKF: process:<id>).
_YEAR_DIR = re.compile(r"^(20\d{2})(?:-Q[1-4])?$")  # Katalog z rokiem w ścieżce: `2025` albo `2026-Q2`.


@dataclass(frozen=True)
class Change:
    """Jedna zmiana planu migracji: plik, rodzaj (`karta`, `kontrahent`, `zasady`) i opis."""

    path: Path  # plik do zmiany
    kind: str  # karta | kontrahent | zasady
    note: str  # co zostanie zrobione


def plan_migration(root: Path) -> list[Change]:
    """Pliki wymagające migracji (tylko odczyt): stare karty, stare karty kontrahentów, ZASADY.md bez nagłówka."""
    changes = []
    for path in okf.concept_files(root):
        meta, _ = okf.split_front(path.read_text(encoding="utf-8"))
        if meta is None and path.name == "ZASADY.md":
            changes.append(Change(path, "zasady", "dodać nagłówek OKF (treść bez zmian)"))
        elif meta is not None and meta.get("type") == "kontrahent" and not meta.get("title"):
            changes.append(Change(path, "kontrahent", "karta kontrahenta w formacie OKF"))
        elif meta is not None and ("plik" in meta or meta.get("status") in ("aktywna", "nieaktywna")):
            changes.append(Change(path, "karta", "dodać title, description, tags, generated, resource"))
    return changes


def _year_for(card: Card) -> int | None:
    """Rok z katalogu w ścieżce (rok podatkowy, rok umowy, kwartał brokera), zastępczo rok z daty dokumentu."""
    for part in Path(card.plik).parts:
        if m := _YEAR_DIR.match(part):
            return int(m[1])
    return int(card.data_dokumentu[:4]) if card.data_dokumentu else None


def migrated_text(root: Path, change: Change) -> str:
    """Nowa treść pliku dla zmiany (bez zapisu)."""
    old = change.path.read_text(encoding="utf-8")
    if change.kind == "zasady":
        header = ("---\ntype: Zasady archiwum\ntitle: Zasady archiwum\ndescription: Co gdzie trafia, jak nazywać "
                  "pliki i jak oznaczać dokumenty tagami (dla Kacpra i asystentki Mayi).\ntags: [zasady]\n"
                  "status: stable\n---\n")
        return header + old
    if change.kind == "kontrahent":
        meta, body = okf.split_front(old)
        slug = str(meta.get("nazwa") or meta.get("slug") or change.path.stem)
        new = {"type": "kontrahent", "title": slug, "description": f"Kontrahent {slug}", "tags": ["kontrahent"],
               "generated": {"by": ACTOR, "at": now_iso()}, "status": "draft", "slug": slug}
        return f"---\n{yaml.safe_dump(new, allow_unicode=True, sort_keys=False).strip()}\n---\n{body.lstrip()}"
    card = read_card(change.path)
    try:
        text = extract_text(root / card.plik)
    except (UnsupportedFormat, OSError):
        text = ""
    valid_until = card.obowiazuje_do or fields.find_valid_until(text)
    name = card.kontrahent_nazwa or card.kontrahent or "(brak kontrahenta)"
    day = card.data_dokumentu or "bez daty"
    card.obowiazuje_do = valid_until
    card.title = card.title or make_title(card.type, card.kategoria, name, day)
    card.description = card.description or make_description(card.type, card.kategoria, name, day, valid_until)
    card.tags = card.tags or derive_tags(load_vocabulary(), card.type, card.kategoria, _year_for(card), text,
                                         {"obowiazuje_do": valid_until})
    card.generated = card.generated or {"by": ACTOR, "at": now_iso()}
    card.status = card.status or "draft"
    card.stale_after = card.stale_after or end_of_day(valid_until)
    return card.to_markdown()


def apply_migration(root: Path, changes: list[Change]) -> list[Path]:
    """Zapisuje zmiany: kopia `.v1.bak` (z numerem, gdy już istnieje), potem atomowy zapis nowej treści.

    Potem odświeża `index.md` i dopisuje wpis do `log.md`. Zwraca pliki zapisane.
    """
    done = []
    for change in changes:
        new = migrated_text(root, change)
        backup = change.path.with_name(change.path.name + ".v1.bak")
        n = 2
        while backup.exists():
            backup = change.path.with_name(f"{change.path.name}.v{n}.bak")
            n += 1
        with open(backup, "x", encoding="utf-8") as fh:  # tryb wyłączny: nigdy nie nadpisze kopii
            fh.write(change.path.read_text(encoding="utf-8"))
        okf.atomic_write(change.path, new)
        done.append(change.path)
    if done:
        okf.refresh_indexes(root)
        okf.append_log(root, [f"* **Update** Migracja do OKF v0.2: {len(done)} plików (kopie: *.v1.bak)."])
    return done


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.migrate [--root] [--apply] [--yes]`. Domyślnie dry-run. Kody: 0 ok, 1 odmowa, 2 brak archiwum."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, help="korzeń archiwum (domyślnie find_archive_root())")
    ap.add_argument("--apply", action="store_true", help="wykonaj (domyślnie tylko pokaż)")
    ap.add_argument("--yes", action="store_true", help="pomiń pytanie o potwierdzenie")
    args = ap.parse_args(argv)
    try:
        root = args.root or find_archive_root()
    except ArchiveUnavailable as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 2
    changes = plan_migration(root)
    print(f"Korzeń: {root} | tryb: {'ZAPIS' if args.apply else 'dry-run (nic nie zostanie zmienione)'}")
    for c in changes:
        print(f"  MIGRUJ [{c.kind}] {c.path.relative_to(root).as_posix()}  ({c.note})")
    if not changes:
        print("Nic do migracji: wszystko jest w formacie OKF v0.2.")
        return 0
    if not args.apply:
        print(f"\n{len(changes)} plików do migracji. Dodaj --apply (kopie zapasowe: *.v1.bak, dokumenty bez zmian).")
        return 0
    if not args.yes and input(f"\nZmigrować {len(changes)} plików? Wpisz 'tak': ").strip() != "tak":
        print("Przerwano. Nic nie zmieniono.")
        return 1
    try:
        done = apply_migration(root, changes)
    except (OSError, CardError) as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 1
    print(f"Gotowe: {len(done)} plików. Odśwież indeks wyszukiwania: /index w Mayi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
