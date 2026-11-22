"""Diagnostyka jednego pliku: co Maya robi z dokumentem krok po kroku (tylko odczyt, nic nie zapisuje).

Służy do oceny, jak radzi sobie model i reguły na konkretnym dokumencie (np. prawdziwym PDF-ie): odczyt
tekstu, polecenia w treści, reguły, **osobno wynik modelu**, pola, tagi, werdykt potoku i (opcjonalnie)
werdykt potoku. Pytania zadaje się dopiero po wgraniu i otagowaniu dokumentu (nie ma pytań do pliku spoza archiwum). Podgląd tekstu maskuje identyfikatory osobiste (PESEL, NIP, konta, e-maile, telefony). Tryb `bez_tresci` ukrywa treść i wartości (zostają struktura,
etykiety i liczby), żeby wynik dało się bezpiecznie wkleić poza komputer.
Uruchamianie: `/check PLIK` w Mayi albo `python -m maya.diagnoza PLIK`.
"""

import argparse
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from maya import fields
from maya.cards import Card
from maya.classify import Classification, looks_like_injection, model_classify, rule_matches
from maya.config import load_llm_config
from maya.extract import PdfText, UnsupportedFormat, extract_text, looks_garbled, read_pdf
from maya.ingest import Item, plan_item, sha256_of
from maya.llm import LLMClient
from maya.profile import load_profile
from maya.text import clean

NO_ARCHIVE = Path("/nieistniejace-archiwum-diagnoza")  # Korzeń "zerowy": plan bez archiwum (nic nie istnieje, nic się nie zapisze).
HIDDEN = "<ukryte>"  # Zamiennik wartości w trybie bez treści.


@dataclass
class Diagnosis:
    """Wynik diagnostyki jednego pliku (surowe dane; wyświetlanie: `render`)."""

    path: Path  # badany plik
    size: int  # rozmiar w bajtach
    sha256: str  # hash pliku
    text: str = ""  # wyciągnięty tekst (pusty przy błędzie albo skanie)
    pdf: PdfText | None = None  # szczegóły czytania PDF (strony, pominięcia, szyfrowanie)
    extract_error: str = ""  # powód, dla którego tekstu nie ma albo jest nieużyteczny
    injection: bool = False  # polecenie do asystenta w treści
    rules: list[tuple[str, str | None]] = field(default_factory=list)  # pasujące reguły (etykieta, podtyp)
    model: Classification | None = None  # sam model, niezależnie od reguł
    model_seconds: float = 0.0  # czas klasyfikacji modelem
    item: Item | None = None  # werdykt całego potoku (plan bez archiwum)
    found: dict = field(default_factory=dict)  # pola znalezione w tekście (data, kontrahent, okres, koniec)


def diagnose(path: Path, llm: LLMClient | None) -> Diagnosis:
    """Diagnoza pliku. Model jest wołany osobno (nawet gdy reguły rozstrzygają), żeby było widać jego jakość."""
    raw = path.read_bytes()
    d = Diagnosis(path, len(raw), sha256_of(path))
    try:
        if path.suffix.lower() == ".pdf":
            d.pdf = read_pdf(raw)
            d.text = d.pdf.text
            if looks_garbled(d.text):
                d.extract_error = "tekst z PDF wygląda na nieczytelny (brak mapowania znaków): potrzebny OCR"
            elif not d.text.strip():
                d.extract_error = "PDF bez warstwy tekstowej (skan?): potrzebny OCR (M-029)"
        else:
            d.text = extract_text(path)
            if not d.text.strip():
                d.extract_error = "brak tekstu"
    except UnsupportedFormat as e:
        d.extract_error = str(e)
    usable = bool(d.text.strip()) and not d.extract_error
    if usable:
        d.injection = looks_like_injection(d.text)
        d.rules = rule_matches(d.text)
        if llm is not None and not d.injection:
            started = time.monotonic()
            d.model = model_classify(d.text, llm)
            d.model_seconds = time.monotonic() - started
        quarter = fields.find_quarter(d.text)
        d.found = {
            "data dokumentu": fields.find_document_date(d.text),
            "kontrahent": fields.find_counterparty(d.text, load_profile()),
            "koniec obowiązywania": fields.find_valid_until(d.text),
            "rok podatkowy": fields.find_tax_year(d.text),
            "kwartał": f"{quarter[0]}-Q{quarter[1]}" if quarter else None,
        }
    d.item = plan_item(NO_ARCHIVE, path, {}, {}, llm)
    return d


def _pl(value: float, digits: int = 2) -> str:
    """Liczba z przecinkiem dziesiętnym (polski zapis)."""
    return f"{value:.{digits}f}".replace(".", ",")


def render(d: Diagnosis, mask: bool = False) -> list[tuple[str, str]]:
    """Diagnoza jako wiersze (krok, wynik) do tabeli. `mask`: bez treści i wartości (struktura i liczby zostają)."""
    rows = [("1. plik", f"{HIDDEN if mask else clean(d.path.name)} ({d.size} B, {d.path.suffix.lower() or '?'}, "
                        f"sha256 {d.sha256[:12]}…)")]
    if d.pdf is not None:
        extra = f", pominięte strony: {d.pdf.pages_skipped}" if d.pdf.pages_skipped else ""
        extra += ", był zaszyfrowany (otwarty pustym hasłem)" if d.pdf.encrypted else ""
        info = f"strony {d.pdf.pages_read}/{d.pdf.pages}{extra}; "
    else:
        info = ""
    if d.extract_error:
        rows.append(("2. odczyt tekstu", f"PROBLEM: {d.extract_error} ({info}{len(d.text)} znaków)"))
        rows.append(("werdykt", f"DO PRZEGLĄDU: {d.item.reason}" if d.item else "DO PRZEGLĄDU"))
        return rows
    rows.append(("2. odczyt tekstu", f"OK: {info}{len(d.text)} znaków"))
    rows.append(("3. polecenie do asystenta w treści", "TAK, plik idzie do przeglądu" if d.injection else "nie"))
    rows.append(("4. reguły (słowa kluczowe)", ", ".join(f"{t}{':' + s if s else ''}" for t, s in d.rules)
                 or "żadna nie pasuje"))
    if d.model is not None:
        rows.append(("5. model (osobno, niezależnie od reguł)",
                     f"{d.model.typ}, pewność {_pl(d.model.confidence)} ({_pl(d.model_seconds, 1)} s)"))
    else:
        rows.append(("5. model", "pominięty (polecenie w treści albo tryb bez modelu)"))
    if d.item is not None and d.item.cls is not None:
        c = d.item.cls
        rows.append(("6. decyzja potoku", f"{c.typ}{':' + c.podtyp if c.podtyp else ''}, metoda {c.method}, "
                                          f"pewność {_pl(c.confidence)}"))
    found = [(k, v) for k, v in d.found.items()]
    rows.append(("7. pola z tekstu", "; ".join(f"{k}: {HIDDEN if mask and v else (v or 'brak')}" for k, v in found)))
    card: Card | None = d.item.card if d.item else None
    rows.append(("8. tagi", ", ".join(card.tags) if card else "brak (plik nie zostałby przyjęty automatycznie)"))
    if d.item is not None and d.item.status == "nowy":
        rows.append(("9. werdykt", f"NOWY (przyjęty automatycznie) -> {HIDDEN if mask else d.item.target_rel}"))
    elif d.item is not None:
        rows.append(("9. werdykt", f"DO PRZEGLĄDU: {d.item.reason}"))
    return rows


# Identyfikatory osobiste maskowane w podglądzie tekstu: (wzorzec, zamiennik). Kolejność ma znaczenie.
_PII = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<e-mail>"),
    (re.compile(r"\b(?:PL)?\s?\d{2}(?:[ -]?\d{4}){6}\b"), "<konto>"),
    (re.compile(r"(?i)\bNIP\s*:?\s*[A-Z]{0,2}[\d -]{8,}\d"), "NIP <ukryty>"),
    (re.compile(r"(?i)\bPESEL\s*:?\s*\d{11}\b"), "PESEL <ukryty>"),
    (re.compile(r"\b\d{11}\b"), "<11 cyfr>"),
    (re.compile(r"(?<!\d)(?:\+\d{2}[ -]?)?(?:\d{3}[ -]?){2}\d{3}(?!\d)"), "<telefon>"),
)


def redact_identifiers(text: str) -> str:
    """Maskuje PESEL, NIP, numery kont, e-maile i telefony (podgląd tekstu nie powinien ich ujawniać)."""
    for pattern, replacement in _PII:
        text = pattern.sub(replacement, text)
    return text


def excerpt(d: Diagnosis, n: int = 700, full: bool = False) -> str:
    """Początek tekstu (spłaszczony, bez znaków sterujących, z zamaskowanymi identyfikatorami) do podglądu.

    `full=True` pokazuje wszystko (bez maskowania). Pusty, gdy tekstu brak.
    """
    flat = " ".join(clean(d.text).split())
    return (flat if full else redact_identifiers(flat))[:n]


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.diagnoza PLIK [--bez-tresci] [--no-model]`. Kod 2: brak pliku."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plik", type=Path, help="badany plik (tylko odczyt)")
    ap.add_argument("--bez-tresci", action="store_true", help="ukryj treść i wartości (struktura i liczby zostają)")
    ap.add_argument("--no-model", action="store_true", help="bez modelu")
    ap.add_argument("--pelny-tekst", action="store_true", help="podgląd bez maskowania PESEL, NIP, kont, e-maili i telefonów")
    args = ap.parse_args(argv)
    if not args.plik.is_file():
        print(f"[błąd] nie ma pliku: {args.plik}", file=sys.stderr)
        return 2
    llm = None if args.no_model else LLMClient(load_llm_config())
    d = diagnose(args.plik, llm)
    width = max(len(k) for k, _ in render(d, args.bez_tresci))
    for step, result in render(d, args.bez_tresci):
        print(f"{step:<{width}}  {result}")
    if not args.bez_tresci and excerpt(d):
        print(f"\nPoczątek tekstu{'' if args.pelny_tekst else ' (identyfikatory zamaskowane)'}:\n"
              f"{excerpt(d, 1500, args.pelny_tekst)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
