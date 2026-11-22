"""Walidacja i podsumowanie BACKLOG.md.

Użycie:
    uv run python scripts/backlog.py            # podsumowanie: co w trakcie, co zablokowane, co dalej
    uv run python scripts/backlog.py --check    # tylko walidacja formatu (kod 1 przy błędach; używa tego test)

Format BACKLOG.md (opis dla ludzi jest na początku samego pliku):
- sekcja `## <Status>` to status zadania (przeniesienie zadania = przeniesienie bloku),
- zadanie zaczyna nagłówek `### M-NNN · Tytuł`,
- pola to linie `- **Pole:** wartość` (wartość może ciągnąć się w kolejnych wciętych liniach).
"""

import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # Katalog repozytorium.
BACKLOG = ROOT / "BACKLOG.md"  # Plik backlogu.
# Statusy = nagłówki sekcji `##`, w kolejności wyświetlania.
STATUSES = ("W trakcie", "Następne", "Zablokowane", "Odłożone", "Pomysły", "Zrobione")
PRIORITIES = ("P0", "P1", "P2", "P3")  # P0 blokuje wszystko, P1 następny krok, P2 ważne, P3 kiedyś.
# Pola dozwolone w zadaniu; wymagalność zależy od statusu (REQUIRED).
FIELDS = ("Priorytet", "Obszar", "Zależy od", "Opis", "Gotowe, gdy", "Problemy", "Blokada",
          "Dlaczego odłożone", "Wrócić, gdy", "Zakończono", "Commit", "Notatki")
REQUIRED = {  # pola wymagane w danym statusie
    "W trakcie": ("Priorytet", "Obszar", "Opis", "Gotowe, gdy"),
    "Następne": ("Priorytet", "Obszar", "Opis", "Gotowe, gdy"),
    "Zablokowane": ("Priorytet", "Obszar", "Opis", "Gotowe, gdy", "Blokada"),
    "Odłożone": ("Priorytet", "Obszar", "Opis", "Dlaczego odłożone", "Wrócić, gdy"),
    "Pomysły": ("Opis",),
    "Zrobione": ("Opis", "Zakończono"),
}
WIP_LIMIT = 3  # więcej zadań "W trakcie" to sygnał, że coś utknęło
_ITEM = re.compile(r"^### (M-\d{3}) · (.+)$")
_FIELD = re.compile(r"^- \*\*(.+?):\*\* ?(.*)$")
_IDREF = re.compile(r"M-\d{3}")


@dataclass
class Task:
    """Jedno zadanie z backlogu."""

    id: str  # M-NNN
    title: str
    status: str  # nazwa sekcji
    line: int  # numer linii nagłówka (do komunikatów)
    fields: dict[str, str] = field(default_factory=dict)

    @property
    def priority(self) -> str:
        """Priorytet albo `-` (pomysły i zrobione mogą go nie mieć)."""
        return self.fields.get("Priorytet", "-").split()[0] if self.fields.get("Priorytet") else "-"


def parse(text: str) -> tuple[list[Task], list[str]]:
    """Tekst BACKLOG.md -> (zadania, błędy składni)."""
    tasks: list[Task] = []
    errors: list[str] = []
    status: str | None = None
    current: Task | None = None
    last_field: str | None = None
    for n, raw in enumerate(text.split("\n"), 1):
        line = raw.rstrip()
        if line.startswith("## "):
            name = line[3:].strip()
            status = name if name in STATUSES else None
            current, last_field = None, None
            continue
        if m := _ITEM.match(line):
            if status is None:
                errors.append(f"linia {n}: zadanie {m[1]} poza sekcją statusu ({', '.join(STATUSES)})")
                current = None
                continue
            current = Task(m[1], m[2].strip(), status, n)
            tasks.append(current)
            last_field = None
            continue
        if current is None:
            continue
        if m := _FIELD.match(line):
            name, value = m[1].strip(), m[2].strip()
            if name not in FIELDS:
                errors.append(f"linia {n}: {current.id}: nieznane pole '{name}' (dozwolone: {', '.join(FIELDS)})")
            current.fields[name] = value
            last_field = name
        elif line.startswith("  ") and last_field:  # kontynuacja wartości pola
            current.fields[last_field] += " " + line.strip()
        elif line.strip() and not line.startswith("<!--"):
            last_field = None
    return tasks, errors


def check(tasks: list[Task]) -> list[str]:
    """Reguły treści: unikalne ID, wymagane pola, poprawne priorytety, daty i zależności."""
    errors: list[str] = []
    ids: dict[str, Task] = {}
    for t in tasks:
        if t.id in ids:
            errors.append(f"{t.id}: zduplikowane ID (linie {ids[t.id].line} i {t.line})")
        ids[t.id] = t
    for t in tasks:
        for req in REQUIRED[t.status]:
            if not t.fields.get(req):
                errors.append(f"{t.id} ({t.status}): brak pola '{req}'")
        if t.fields.get("Priorytet") and t.priority not in PRIORITIES:
            errors.append(f"{t.id}: priorytet '{t.fields['Priorytet']}' spoza {PRIORITIES}")
        if t.status == "Zrobione" and t.fields.get("Zakończono"):
            try:
                date.fromisoformat(t.fields["Zakończono"][:10])
            except ValueError:
                errors.append(f"{t.id}: 'Zakończono' musi zaczynać się datą RRRR-MM-DD")
        for dep in _IDREF.findall(t.fields.get("Zależy od", "")):
            if dep not in ids:
                errors.append(f"{t.id}: zależność {dep} nie istnieje")
            elif dep == t.id:
                errors.append(f"{t.id}: zależy od samego siebie")
    return errors


def next_free_id(tasks: list[Task]) -> str:
    """Pierwsze wolne ID po największym użytym."""
    used = [int(t.id[2:]) for t in tasks]
    return f"M-{(max(used) + 1 if used else 1):03d}"


def summary(tasks: list[Task]) -> str:
    """Krótki obraz stanu: liczby, co w trakcie, co zablokowane, co następne (wg priorytetu)."""
    by = {s: [t for t in tasks if t.status == s] for s in STATUSES}
    out = ["Backlog: " + " · ".join(f"{s}: {len(by[s])}" for s in STATUSES)]
    if len(by["W trakcie"]) > WIP_LIMIT:
        out.append(f"UWAGA: w trakcie {len(by['W trakcie'])} zadań (limit {WIP_LIMIT}). Coś utknęło?")
    for s in ("W trakcie", "Zablokowane", "Następne"):
        if by[s]:
            out.append(f"\n{s}:")
            for t in sorted(by[s], key=lambda t: (t.priority, t.id)):
                extra = f"  [blokada: {t.fields['Blokada']}]" if s == "Zablokowane" else ""
                out.append(f"  {t.id} {t.priority} {t.title}{extra}")
    out.append(f"\nNastępne wolne ID: {next_free_id(tasks)}")
    return "\n".join(out)


def main() -> int:
    """Wypisuje podsumowanie albo (z --check) tylko błędy formatu."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="tylko walidacja (kod 1 przy błędach)")
    ap.add_argument("--file", type=Path, default=BACKLOG, help="inny plik backlogu (np. w testach)")
    args = ap.parse_args()
    tasks, errors = parse(args.file.read_text(encoding="utf-8"))
    errors += check(tasks)
    for e in errors:
        print("BŁĄD:", e)
    if args.check:
        return 1 if errors else 0
    print(summary(tasks))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
