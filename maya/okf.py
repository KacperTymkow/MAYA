"""OKF v0.2 dla archiwum: walidator zgodności, `index.md` w katalogach i `log.md` z dziennikiem zmian.

Archiwum jest "bundlem" OKF: katalogiem plików `.md`, z których każdy (poza zarezerwowanymi `index.md`
i `log.md`) jest konceptem z nagłówkiem YAML i niepustym `type`. Reguły zgodności to §11 specyfikacji:
błędy to naruszenia tych reguł, ostrzeżenia to braki pól zalecanych i niespójności, których konsument
OKF nie może odrzucać. Pliki `index.md`/`log.md` są generowane przez Mayę (atomowo, przez plik tymczasowy).
"""

import argparse
import os
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from maya.archive import ArchiveUnavailable, find_archive_root
from maya.cards import FRONT, OKF_STATUSES, OKF_VERSION, Card
from maya.tags import VocabularyError, load_vocabulary, unknown_tags

RESERVED = ("index.md", "log.md")  # Zarezerwowane nazwy plików OKF (§3.1): nie mogą być konceptami.
SKIP_DIRS = ("_wplyw",)  # Katalogi poza bundlem: skrzynka odbiorcza z plikami do przetworzenia.
LOG_TITLE = "# Dziennik zmian archiwum"  # Nagłówek najwyższego poziomu w `log.md`.
# Wpis listy w index.md (§8): `* [Tytuł](adres) - opis`.
_ENTRY = re.compile(r"^[*-] \[[^\]]+\]\([^)\s]+\)( - .+)?$")
_TZ = re.compile(r"(Z|[+-]\d{2}:\d{2})$")  # Czas ISO 8601 musi mieć jawne przesunięcie strefy (§5).
_LINK = re.compile(r"\]\((/[^)\s]*)\)")  # Linki względem korzenia bundla (zaczynające się od `/`).


@dataclass(frozen=True)
class Issue:
    """Jedna uwaga walidatora: ścieżka względna, poziom (`błąd` albo `ostrzeżenie`) i opis."""

    path: str  # ścieżka pliku względem korzenia archiwum
    level: str  # "błąd" = naruszenie zgodności OKF; "ostrzeżenie" = brak zalecanego pola lub niespójność
    message: str  # co jest nie tak


def concept_files(root: Path) -> list[Path]:
    """Wszystkie pliki `.md` bundla poza zarezerwowanymi i katalogami z `SKIP_DIRS` (posortowane)."""
    out = []
    for dirpath, dirnames, names in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not (Path(dirpath) == root and d in SKIP_DIRS))
        out += [Path(dirpath, n) for n in sorted(names) if n.endswith(".md") and n not in RESERVED]
    return out


def split_front(text: str) -> tuple[dict | None, str]:
    """Nagłówek YAML i treść; `(None, tekst)`, gdy brak nagłówka lub jest nieparsowalny."""
    if not text.startswith(FRONT):
        return None, text
    parts = text.split(FRONT, 2)
    if len(parts) < 3:
        return None, text
    try:
        meta = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return None, text
    return (meta if isinstance(meta, dict) else None), parts[2]


def validate_concept(root: Path, path: Path, vocab=None) -> list[Issue]:
    """Zgodność jednego konceptu: nagłówek, `type` (błędy) oraz zalecane pola i spójność (ostrzeżenia)."""
    rel = path.relative_to(root).as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return [Issue(rel, "błąd", f"nie można odczytać pliku: {e}")]
    meta, body = split_front(text)
    if meta is None:
        return [Issue(rel, "błąd", "brak parsowalnego nagłówka YAML (wymagany dla każdego konceptu)")]
    if not str(meta.get("type") or "").strip():
        return [Issue(rel, "błąd", "brak niepustego pola `type` (jedyne obowiązkowe pole OKF)")]
    issues = []
    for key in ("title", "description", "tags"):
        if not meta.get(key):
            issues.append(Issue(rel, "ostrzeżenie", f"brak zalecanego pola `{key}`"))
    if meta.get("status") is not None and str(meta["status"]) not in OKF_STATUSES:
        issues.append(Issue(rel, "ostrzeżenie", f"`status: {meta['status']}` spoza {OKF_STATUSES}"))
    for key, value in (("stale_after", meta.get("stale_after")), ("generated.at", (meta.get("generated") or {}).get("at"))):
        if value is not None and not _TZ.search(str(value)):
            issues.append(Issue(rel, "ostrzeżenie", f"`{key}` bez przesunięcia strefy: {value}"))
    if "plik" in meta:
        issues.append(Issue(rel, "ostrzeżenie", "stary format karty (`plik`, nie `resource`)"))
    resource = str(meta.get("resource") or meta.get("plik") or "")
    if resource and meta["type"] not in ("kontrahent",) and not (root / resource.lstrip("/")).exists():
        issues.append(Issue(rel, "ostrzeżenie", f"dokument z `resource` nie istnieje: {resource}"))
    if vocab is not None and meta.get("tags"):
        bad = unknown_tags(vocab, [str(t) for t in meta["tags"]])
        if bad:
            issues.append(Issue(rel, "ostrzeżenie", f"tagi spoza słownika: {', '.join(bad)}"))
    for target in _LINK.findall(body):
        if not (root / target.lstrip("/")).exists():
            issues.append(Issue(rel, "ostrzeżenie", f"martwy link w treści: {target}"))
    return issues


def validate_index(root: Path, path: Path) -> list[Issue]:
    """`index.md` wg §8: bez nagłówka YAML (wyjątek: `okf_version` w korzeniu), sekcje `#`, wpisy `* [t](u) - opis`."""
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8")
    meta, body = split_front(text)
    issues = []
    if text.startswith(FRONT):
        extra = set(meta or {}) - {"okf_version"}
        if path.parent != root or meta is None or extra:
            issues.append(Issue(rel, "błąd", "index.md nie może mieć nagłówka YAML (poza `okf_version` w korzeniu)"))
    content = body if meta is not None else text
    if not any(line.startswith("#") for line in content.splitlines()):
        issues.append(Issue(rel, "błąd", "index.md bez sekcji (nagłówka `#`)"))
    for line in content.splitlines():
        if line.startswith(("*", "-")) and not _ENTRY.match(line):
            issues.append(Issue(rel, "błąd", f"wpis spoza formatu `* [Tytuł](adres) - opis`: {line[:60]}"))
    return issues


def validate_log(root: Path, path: Path) -> list[Issue]:
    """`log.md` wg §9: nagłówek najwyższego poziomu, grupy `## RRRR-MM-DD` (daty ISO)."""
    rel = path.relative_to(root).as_posix()
    lines = path.read_text(encoding="utf-8").splitlines()
    issues = []
    if not lines or not lines[0].startswith("# "):
        issues.append(Issue(rel, "błąd", "log.md powinien zaczynać się nagłówkiem najwyższego poziomu (`# …`)"))
    for line in lines:
        if line.startswith("## "):
            try:
                date.fromisoformat(line[3:].strip())
            except ValueError:
                issues.append(Issue(rel, "błąd", f"nagłówek grupy nie jest datą ISO RRRR-MM-DD: {line}"))
    return issues


def validate_bundle(root: Path) -> list[Issue]:
    """Pełna walidacja archiwum: koncepty, wszystkie `index.md` i `log.md`. Zbiór uwag posortowany po ścieżce."""
    try:
        vocab = load_vocabulary()
    except VocabularyError:
        vocab = None
    issues = []
    for path in concept_files(root):
        issues += validate_concept(root, path, vocab)
    for dirpath, dirnames, names in os.walk(root):
        dirnames[:] = [d for d in dirnames if not (Path(dirpath) == root and d in SKIP_DIRS)]
        for name in names:
            path = Path(dirpath, name)
            if name == "index.md":
                issues += validate_index(root, path)
            elif name == "log.md":
                issues += validate_log(root, path)
    return sorted(issues, key=lambda i: (i.path, i.level, i.message))


def is_conformant(issues: list[Issue]) -> bool:
    """Czy nie ma żadnego błędu (ostrzeżenia nie przesądzają o zgodności)."""
    return not any(i.level == "błąd" for i in issues)


def atomic_write(path: Path, text: str) -> None:
    """Zapis przez plik tymczasowy i zamianę: nigdy nie zostaje pół pliku (ważne na FAT32/SMB)."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _entry_for(root: Path, path: Path) -> str | None:
    """Wpis listy dla konceptu: `* [tytuł](./plik.md) - opis` (tytuł i opis z nagłówka, zastępczo z nazwy pliku)."""
    meta, _ = split_front(path.read_text(encoding="utf-8"))
    if meta is None:
        return None
    title = str(meta.get("title") or path.stem)
    desc = str(meta.get("description") or "").replace("\n", " ").strip()
    return f"* [{title}](./{path.name})" + (f" - {desc}" if desc else "")


def render_index(root: Path, directory: Path) -> str:
    """Treść `index.md` katalogu: podkatalogi (z liczbą pozycji) i koncepty; korzeń ma `okf_version`."""
    head = f"{FRONT}\nokf_version: \"{OKF_VERSION}\"\n{FRONT}\n" if directory == root else ""
    title = "Archiwum" if directory == root else directory.name
    subs, concepts = [], []
    for child in sorted(directory.iterdir()):
        if child.is_dir() and not (directory == root and child.name in SKIP_DIRS) and not child.name.startswith("."):
            count = len(concept_files(child))
            if count:
                subs.append(f"* [{child.name}/](./{child.name}/) - {count} pozycji")
        elif child.is_file() and child.suffix == ".md" and child.name not in RESERVED:
            entry = _entry_for(root, child)
            if entry:
                concepts.append(entry)
    parts = [head + f"# {title}\n"]
    if subs:
        parts.append("## Katalogi\n\n" + "\n".join(subs) + "\n")
    if concepts:
        parts.append("## Dokumenty\n\n" + "\n".join(concepts) + "\n")
    return "\n".join(parts)


def refresh_indexes(root: Path, changed: list[Path] | None = None) -> list[Path]:
    """Odtwarza `index.md` w korzeniu i w katalogach, które mają koncepty (bezpośrednio albo głębiej).

    `changed`: ścieżki plików zmienionych przy ostatnim zapisie; wtedy odświeżane są tylko ich katalogi
    i przodkowie (szybko, mało zapisów na dysku sieciowym). Bez argumentu: całe archiwum, łącznie z katalogami
    pośrednimi (np. `02_Podatki/`), żeby po usunięciu dokumentów nie zostały w nich stare liczniki i linki.
    Zwraca zapisane pliki.
    """
    sources = [*concept_files(root), *root.rglob("index.md")] if changed is None else changed
    dirs = {root}
    for p in sources:
        d = p.parent
        while d != root and root in d.parents:
            dirs.add(d)
            d = d.parent
    written = []
    for d in sorted(dirs):
        if d != root and not concept_files(d) and not (d / "index.md").exists():
            continue  # pusty katalog bez index.md: nic do odświeżania (stary index.md jest nadpisywany, nie zostaje)
        atomic_write(d / "index.md", render_index(root, d))
        written.append(d / "index.md")
    return written


def _parse_log(text: str) -> dict[str, list[str]]:
    """`log.md` -> {data: [wpisy]} w kolejności pliku (najnowsze pierwsze)."""
    groups: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            groups.setdefault(current, [])
        elif current and line.startswith("* "):
            groups[current].append(line)
    return groups


def append_log(root: Path, entries: list[str], day: str | None = None) -> Path:
    """Dopisuje gotowe wpisy (linie `* …`) do `log.md` w korzeniu: grupa `## RRRR-MM-DD`, najnowsze na górze."""
    day = day or date.today().isoformat()
    path = root / "log.md"
    groups = _parse_log(path.read_text(encoding="utf-8")) if path.exists() else {}
    groups[day] = list(entries) + groups.get(day, [])
    body = "\n\n".join(f"## {d}\n\n" + "\n".join(groups[d]) for d in sorted(groups, reverse=True))
    atomic_write(path, f"{LOG_TITLE}\n\n{body}\n")
    return path


def record_log(root: Path, cards: list[tuple[Path, Card]], day: str | None = None) -> Path:
    """Wpisy "Creation" w `log.md` dla zapisanych kart (z tytułem, typem i tagami, link do karty)."""
    entries = []
    for card_path, card in cards:
        rel = "/" + card_path.relative_to(root).as_posix()
        tags = f" (tagi: {', '.join(card.tags)})" if card.tags else ""
        entries.append(f"* **Creation** Dodano [{card.title or card.plik}]({rel}), typ: {card.type}{tags}.")
    return append_log(root, entries, day)


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.okf check|refresh [--root]`. `check`: kod 0 = zgodne, 1 = są błędy; 2 = brak archiwum."""
    ap = argparse.ArgumentParser(description="Zgodność archiwum z OKF v0.2.")
    ap.add_argument("command", choices=["check", "refresh"], help="check: walidacja; refresh: odtwórz index.md")
    ap.add_argument("--root", type=Path, help="korzeń archiwum (domyślnie find_archive_root())")
    args = ap.parse_args(argv)
    try:
        root = args.root or find_archive_root()
    except ArchiveUnavailable as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 2
    if args.command == "refresh":
        for p in refresh_indexes(root):
            print("zapisano", p.relative_to(root))
        return 0
    issues = validate_bundle(root)
    for i in issues:
        print(f"{i.level.upper():12} {i.path}: {i.message}")
    errors = sum(i.level == "błąd" for i in issues)
    print(f"\nKoncepty: {len(concept_files(root))} · błędy: {errors} · ostrzeżenia: {len(issues) - errors} · "
          f"{'ZGODNE z OKF v' + OKF_VERSION if errors == 0 else 'NIEZGODNE z OKF'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
