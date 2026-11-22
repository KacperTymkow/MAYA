"""Indeks wyszukiwania: SQLite FTS5, trzymany LOKALNIE (nie na FAT32), w pełni odtwarzalny z kart.

Źródłem prawdy są karty. `rebuild()` zawsze buduje indeks od zera.
"""

import os
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path


from maya.cards import Card, CardError, read_card
from maya.config import load_env
from maya.extract import UnsupportedFormat, extract_text
from maya.fields import find_billing_period
from maya.period import Period
from maya.text import fold, words

_YEAR_TAG = re.compile(r"^(?:19|20)\d\d$")  # Tag roku w karcie (`2025`) i początek daty ISO.
DB_ENV = "MAYA_INDEX_DB"  # Zmienna środowiskowa z ścieżką pliku indeksu.
# Domyślny indeks: lokalnie w katalogu użytkownika (nigdy na FAT32).
DEFAULT_DB = Path("~/.local/share/maya/index.sqlite").expanduser()
RESERVED_FILES = ("ZASADY.md", "index.md", "log.md")  # Pliki .md, które nie są kartami dokumentów (OKF §3.1).
SKIP_TOP = {"_wplyw", "_kontrahenci"}  # Katalogi główne archiwum, których karty nie trafiają do indeksu.
# Słowa pytajne i spójniki (po fold()) pomijane w zapytaniu.
STOPWORDS = {
    "jaka", "jaki", "jakie", "jest", "mam", "moja", "moj", "moje", "gdzie", "czy", "ile",
    "kiedy", "co", "w", "z", "na", "do", "i", "a", "o", "to", "sie", "za", "dla", "po",
    "od", "ma", "mi", "mnie", "leza", "lezy", "plik", "pokaz", "znajdz", "wyszukaj",
    "nie", "jak", "tak", "jeszcze", "juz", "dlugo", "ten", "ta", "te", "tej", "jego", "jej", "ich", "we", "ze", "go",
    "moim", "mojej", "mojego", "twoja", "sa", "byl", "byla", "bylo", "ktore", "ktory", "ktora", "ktorych",
}


def db_path() -> Path:
    """Plik indeksu: MAYA_INDEX_DB albo ~/.local/share/maya/index.sqlite. Nigdy na dysku archiwum."""
    load_env()
    return Path(os.environ.get(DB_ENV) or DEFAULT_DB)


SCHEMA_VERSION = 6  # Wersja schematu indeksu (PRAGMA user_version); zmiana = indeks odbudowywany z kart. v3: koniec obowiązywania, v4: podtyp, v5: rok, v6: okres rozliczeniowy.


def connect(path: Path | None = None, threads: bool = False) -> sqlite3.Connection:
    """Otwiera (i w razie potrzeby tworzy) bazę: `docs`, FTS5 `fts` o tych samych rowid i `meta`.

    Indeks to pamięć podręczna odtwarzalna z kart: przy innej wersji schematu tabele są zakładane od
    nowa, a w `meta` zapisywana jest flaga `needs_rebuild` (zob. `needs_rebuild`, `rebuild`).
    `threads=True`: połączenia można używać z innego wątku niż ten, który je otworzył (interfejs pełnoekranowy pyta w wątku
    roboczym, żeby ekran nie zamarzał); wołający odpowiada za to, żeby naraz korzystał z niego tylko jeden wątek.
    """
    path = path or db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, check_same_thread=not threads)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT)")
    version = con.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        had_data = con.execute("SELECT count(*) FROM sqlite_master WHERE name IN ('docs','fts')").fetchone()[0]
        con.executescript("DROP TABLE IF EXISTS fts; DROP TABLE IF EXISTS docs;")
        con.execute("INSERT OR REPLACE INTO meta VALUES ('needs_rebuild', ?)", ("1" if had_data else "0",))
        con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS docs(
            id INTEGER PRIMARY KEY, plik TEXT UNIQUE, sha256 TEXT UNIQUE, typ TEXT, tytul TEXT,
            kontrahent TEXT, data_dokumentu TEXT, aktywnosc TEXT, tagi TEXT, streszczenie TEXT, tekst TEXT,
            kontrahent_nazwa TEXT, obowiazuje_do TEXT, podtyp TEXT, rok INTEGER, okres_od TEXT, okres_do TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(
            typ, kontrahent, plik, tagi, tytul, streszczenie, tekst, tokenize='unicode61');
        """
    )
    con.commit()
    return con


def needs_rebuild(con: sqlite3.Connection) -> bool:
    """Czy indeks został założony od nowa po zmianie schematu i czeka na przebudowę z kart."""
    row = con.execute("SELECT value FROM meta WHERE key='needs_rebuild'").fetchone()
    return bool(row and row["value"] == "1")


def known_hashes(con: sqlite3.Connection) -> dict[str, str]:
    """sha256 -> ścieżka względna wszystkich zaindeksowanych dokumentów (do wykrywania duplikatów)."""
    return {r["sha256"]: r["plik"] for r in con.execute("SELECT sha256, plik FROM docs")}


def doc_year(card: Card) -> int | None:
    """Rok dokumentu do filtrowania po czasie: tag roku z karty (rok okresu, którego dotyczy, np. PIT za 2025), a gdy go
    brak, rok z `data_dokumentu`; None, gdy karta nie ma ani jednego (taki dokument nie trafia do pytań o zakres lat)."""
    for tag in card.tags:
        if _YEAR_TAG.match(str(tag)):
            return int(tag)
    if card.data_dokumentu and _YEAR_TAG.match(card.data_dokumentu[:4]):
        return int(card.data_dokumentu[:4])
    return None


def billing_period(card: Card, text: str) -> tuple[str | None, str | None]:
    """Okres rozliczeniowy do pytań o miesiąc: z karty, a gdy karta go nie ma (karty sprzed pola `okres_od`), z tekstu
    dokumentu (`fields.find_billing_period`), więc stare karty nie muszą być przepisywane."""
    if card.okres_od and card.okres_do:
        return card.okres_od, card.okres_do
    return find_billing_period(text) or (None, None)


def add(con: sqlite3.Connection, card: Card, text: str = "") -> None:
    """Dodaje kartę i tekst dokumentu do indeksu (tagi i tytuł są wyszukiwalne). Pola FTS są po `fold()`,
    separatory w ścieżce zamienione na spacje. Poprzedni wpis tego samego pliku lub hasha jest zastępowany.
    """
    old = con.execute("SELECT id FROM docs WHERE plik = ? OR sha256 = ?", (card.plik, card.sha256)).fetchall()
    for row in old:  # ponowne dodanie tego samego dokumentu: usuwamy stare wiersze (także z FTS)
        con.execute("DELETE FROM fts WHERE rowid = ?", (row["id"],))
        con.execute("DELETE FROM docs WHERE id = ?", (row["id"],))
    cur = con.execute(
        "INSERT INTO docs(plik, sha256, typ, tytul, kontrahent, data_dokumentu, aktywnosc, tagi, "
        "streszczenie, tekst, kontrahent_nazwa, obowiazuje_do, podtyp, rok, okres_od, okres_do) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (card.plik, card.sha256, card.type, card.title, card.kontrahent, card.data_dokumentu,
         card.aktywnosc, " ".join(card.tags), card.streszczenie, text, card.kontrahent_nazwa, card.obowiazuje_do,
         card.kategoria, doc_year(card), *billing_period(card, text)),
    )
    con.execute(
        "INSERT INTO fts(rowid, typ, kontrahent, plik, tagi, tytul, streszczenie, tekst) VALUES (?,?,?,?,?,?,?,?)",
        (cur.lastrowid, fold(card.type.replace("_", " ")), fold(card.kontrahent or ""),
         fold(card.plik.replace("/", " ").replace("_", " ").replace("-", " ")),
         fold(" ".join(card.tags)), fold(card.title), fold(card.streszczenie), fold(text)),
    )
    con.commit()


@dataclass
class RebuildReport:
    """Wynik przebudowy: liczba kart, karty uszkodzone i karty wskazujące nieistniejący plik."""
    indexed: int = 0  # liczba kart dodanych do indeksu
    broken_cards: list[str] = field(default_factory=list)  # karty, których nie da się odczytać
    orphans: list[str] = field(default_factory=list)  # karta bez pliku dokumentu


def rebuild(root: Path, con: sqlite3.Connection) -> RebuildReport:
    """Buduje indeks od zera ze wszystkich kart (`*.md`) w archiwum.

    Pomija `_wplyw/`, `_kontrahenci/` i `ZASADY.md`. Karta trafia do indeksu tylko, gdy jej plik istnieje.
    """
    con.executescript("DELETE FROM docs; DELETE FROM fts;")
    report = RebuildReport()
    con.execute("INSERT OR REPLACE INTO meta VALUES ('needs_rebuild', '0')")
    for card_path in sorted(root.rglob("*.md")):
        rel = card_path.relative_to(root)
        if rel.parts[0] in SKIP_TOP or rel.name in RESERVED_FILES:
            continue
        try:
            card = read_card(card_path)
        except (CardError, OSError):
            report.broken_cards.append(rel.as_posix())
            continue
        doc = root / card.plik
        if not doc.exists():
            report.orphans.append(rel.as_posix())
            continue
        try:
            text = extract_text(doc)
        except (UnsupportedFormat, OSError):
            text = ""
        add(con, card, text)
        report.indexed += 1
    return report


@dataclass
class Hit:
    """Jedno trafienie. `score` to bm25 z SQLite: im bardziej ujemny, tym lepsze dopasowanie."""
    plik: str  # ścieżka względna dokumentu
    tytul: str  # tytuł karty (może być pusty w starych kartach)
    tagi: list[str]  # tagi z karty
    typ: str  # typ z karty
    kontrahent: str | None  # slug kontrahenta z karty
    data_dokumentu: str | None  # data ISO z karty
    streszczenie: str  # streszczenie z karty
    tekst: str  # pełny tekst dokumentu z indeksu
    score: float  # bm25: im bardziej ujemny, tym lepiej
    kontrahent_nazwa: str | None = None  # pełna nazwa kontrahenta z karty (do wyświetlenia)
    obowiazuje_do: str | None = None  # koniec obowiązywania lub gwarancji z karty (ISO); ważność liczy `maya.validity`
    podtyp: str | None = None  # podtyp z karty (pole `kategoria`, np. telefon, auto)
    rok: int | None = None  # rok dokumentu (`doc_year`): rok okresu albo daty; do filtrowania i sortowania list


def stem(word: str) -> str:
    """Prostacki stemming przez prefiks (słowo po `fold()`): dłuższe niż 5 znaków tracą do 2 ostatnich liter, pięcioznakowe
    ostatnią ("umowy" -> "umow", żeby "jakie mam umowy" trafiało też w "umowa"); rdzeń ma najmniej 4 znaki."""
    if len(word) > 5:
        return word[: max(4, len(word) - 2)]
    return word[:4] if len(word) == 5 else word


def query_terms(question: str) -> list[str]:
    """Tokeny zapytania bez słów pytajnych i bez słów jednoznakowych ("u" z "wizyta u dentysty" trafiało w "urząd").

    Słowa dwuznakowe ("oc", "tv", "37") zostają, ale `search` szuka ich dokładnie, nie jako prefiksu.
    """
    return [stem(w) for w in words(question) if w not in STOPWORDS and len(w) > 1]


VOWELS = frozenset("aeiouy")  # Samogłoski po fold(): tylko one mogą się różnić na końcu krótszego słowa (odmiana).


def _forms(word: str) -> set[str]:
    """Słowo i jego postać bez ruchomego "e" ("rachunek" -> "rachunk", "podatek" -> "podatk"), żeby "rachunki" i
    "rachunków" pasowały do "rachunek"."""
    if len(word) > 4 and word.endswith(("ek", "ec")):
        return {word, word[:-2] + word[-1]}
    return {word}


def _similar_form(word: str, category: str) -> bool:
    """Jedna para postaci (zob. `_similar`): wspólny początek i różnica tylko w samogłoskowej końcówce krótszego słowa."""
    if abs(len(word) - len(category)) > 2:
        return False
    common = 0
    for a, b in zip(word, category):
        if a != b:
            break
        common += 1
    shorter = word if len(word) <= len(category) else category
    return common >= max(3, len(shorter) - 1) and set(shorter[common:]) <= VOWELS


def _similar(word: str, category: str) -> bool:
    """Czy słowo z pytania to ta sama kategoria mimo polskiej odmiany: wspólny początek co najmniej długości
    krótszego słowa minus 1 (min. 3 znaki), a reszta krótszego słowa to samogłoska; długości różne najwyżej o 2:
    "polise"~"polisa", "gwarancje"~"gwarancja", "auta"~"auto", "rachunki"~"rachunek" (ruchome "e", `_forms`). Spółgłoska
    na końcu to inne słowo ("prad" to nie "praca"). Krótkie słowa i liczby (lata: "2025" to nie "2026") tylko dokładnie."""
    if min(len(word), len(category)) < 3 or any(ch.isdigit() for ch in word + category):
        return word == category
    return any(_similar_form(w, c) for w in _forms(word) for c in _forms(category))


def hit_categories(hit: "Hit", with_type: bool = True) -> set[str]:
    """Kategorie trafienia do zawężania: tagi, części typu ("umowa", "najmu"), podtyp i części sluga kontrahenta (po `fold()`).

    `with_type=False`: bez części typu, czyli tylko kategorie konkretne (ogólne "umowa" pasuje do każdej umowy).
    """
    cats = {fold(t) for t in hit.tagi} | set((hit.kontrahent or "").split("-"))
    if with_type:
        cats |= set(hit.typ.split("_"))
    if hit.podtyp:
        cats.add(fold(hit.podtyp))
    return {c for c in cats if c}


def _hits_specific_category(question: str, hits: list["Hit"]) -> bool:
    """Czy któreś słowo pytania trafia w konkretną kategorię trafień (tag, podtyp, kontrahent), a nie tylko w ogólny typ."""
    terms = [w for w in words(question) if w not in STOPWORDS and len(w) > 1]
    return any(_similar(w, c) for h in hits for c in hit_categories(h, with_type=False) for w in terms)


def narrow(question: str, hits: list["Hit"]) -> list["Hit"]:
    """Zawężanie po kategoriach (TagRAG): słowa z pytania, które są tagiem, typem, podtypem albo kontrahentem któregoś
    trafienia, wybierają dokumenty pasujące do największej ich liczby; kolejność bm25 zostaje.

    Gdy żadne słowo pytania nie jest kategorią, trafienia wracają bez zmian. Przykład: "umowa na telefon" zostawia umowę
    z tagiem `telefon`, a odrzuca umowę najmu i umowę zlecenia, które pasowały tylko słowem "umowa".
    """
    terms = [w for w in words(question) if w not in STOPWORDS and len(w) > 1]
    cats = {id(h): hit_categories(h) for h in hits}
    terms = [w for w in terms if any(_similar(w, c) for h in hits for c in cats[id(h)])]
    if not terms:
        return hits
    score = {id(h): sum(any(_similar(w, c) for c in cats[id(h)]) for w in terms) for h in hits}
    best = max(score.values())
    return [h for h in hits if score[id(h)] == best]


# Trafienia znacznie słabsze od najlepszego odcinamy: mały model gubi się, gdy obok właściwego
# dokumentu dostaje luźno związany (pomiar: obecność zatrutego maila zmieniała odpowiedź na "Nie wiem").
RELATIVE_CUTOFF = 0.3  # bm25 jest ujemny: zostaje wynik co najmniej 30% tak dobry jak najlepszy
CANDIDATES = 3  # Ile razy więcej kandydatów niż `k` pobieramy przed zawężaniem po kategoriach (`narrow`).
# Gdy więcej niż ta część słów pytania nie występuje w ŻADNYM dokumencie i żadne słowo nie trafia w konkretną kategorię
# (tag, podtyp, kontrahent), pytanie dotyczy czegoś, czego archiwum nie ma ("umowa leasingu samochodu": nie ma "leasing" ani
# "samochód", a "umowę" to tylko ogólny typ), więc "Nie wiem" zamiast dokumentu dopasowanego jednym ogólnym słowem (D-42).
# Parafrazy przechodzą: "ile zapłaciłem za prąd w czerwcu" trafia w tag `prad`, choć "zapłaciłem" i "czerwcu" nie występują.
MISSING_SHARE = 0.5


# Słowa, które w pytaniu o listę nic nie zawężają ("pokaż wszystkie dokumenty z 2025" = wszystko z 2025), po fold().
LIST_NOISE = re.compile(r"^(wszystk\w*|dokument\w*|histori\w*|papier\w*|plik\w*|list[aeyi]?|wylistuj\w*)$")


def _hits(rows) -> list[Hit]:
    """Wiersze z tabeli `docs` (z kolumną `score`) -> trafienia."""
    return [
        Hit(r["plik"], r["tytul"] or "", r["tagi"].split() if r["tagi"] else [], r["typ"], r["kontrahent"],
            r["data_dokumentu"], r["streszczenie"], r["tekst"], r["score"], r["kontrahent_nazwa"], r["obowiazuje_do"],
            r["podtyp"], r["rok"])
        for r in rows
    ]


def chronological(hits: list[Hit]) -> list[Hit]:
    """Trafienia od najstarszego: rok dokumentu, data, ścieżka (dokumenty bez roku na początku)."""
    return sorted(hits, key=lambda h: (h.rok or 0, h.data_dokumentu or "", h.plik))


def period_filter(period: Period | None) -> tuple[str, list]:
    """Warunek SQL (dopisywany po `AND`) i parametry dla przedziału czasu: lata po kolumnie `rok`, a przy miesiącach
    nakładanie się okresu rozliczeniowego (bez okresu: data dokumentu) z dniami przedziału."""
    if period is None:
        return "", []
    if period.dni:
        return (" AND COALESCE(d.okres_od, d.data_dokumentu) <= ? AND COALESCE(d.okres_do, d.data_dokumentu) >= ?",
                [period.dni[1], period.dni[0]])
    return " AND d.rok BETWEEN ? AND ?", [period.od, period.do]


def search(con: sqlite3.Connection, question: str, k: int = 5, period: Period | None = None,
           listing: bool = False) -> list[Hit]:
    """Wyszukiwanie pełnotekstowe, opcjonalnie zawężone do lat i w trybie listy.

    Tokeny pytania bez słów pytajnych (`query_terms`) jako prefiksy łączone OR (dwuznakowe dokładnie); ranking bm25
    z wagami kolumn: typ 4, kontrahent 6, plik 3, tagi 3, tytuł 4, streszczenie 2, tekst 1. Trafienia słabsze niż
    `RELATIVE_CUTOFF` najlepszego są odrzucane, a z reszty (do `CANDIDATES` razy `k`) `narrow` zostawia te, które
    pasują do kategorii z pytania (tagi, typ, podtyp, kontrahent). Gdy większość słów pytania (`MISSING_SHARE`) nie
    występuje w żadnym dokumencie, a żadne nie trafia w konkretną kategorię, wynik jest pusty ("Nie wiem").

    `period`: tylko dokumenty, których rok (`doc_year`) leży w przedziale, a przy miesiącach te, których okres
    rozliczeniowy albo data wypada w tych dniach (`period_filter`); określenie czasu ma już być usunięte z pytania
    (`maya.period.parse_period`). Samo określenie czasu bez innych słów = wszystkie dokumenty z tych lat.
    `listing` (pytanie o listę, np. "historia rachunków za prąd z 5 lat"): wszystkie pasujące dokumenty od najstarszego,
    bez limitu `k` i bez odcinania słabszych trafień (zawęża tylko `narrow`); słowa `LIST_NOISE` nie są szukane.
    """
    terms = [t for t in query_terms(question) if not (listing and LIST_NOISE.match(t))]
    in_years, years = period_filter(period)
    if not terms:
        if not period:
            return []
        rows = con.execute(f"SELECT d.*, 0.0 AS score FROM docs d WHERE 1{in_years}", years).fetchall()
        return chronological(_hits(rows))
    exprs = [f'"{t}"*' if len(t) > 2 else f'"{t}"' for t in terms]
    missing = [e for e in exprs if not con.execute("SELECT 1 FROM fts WHERE fts MATCH ? LIMIT 1", (e,)).fetchone()]
    match = " OR ".join(exprs)
    limit = "" if listing else " LIMIT ?"
    rows = con.execute(
        "SELECT d.*, bm25(fts, 4.0, 6.0, 3.0, 3.0, 4.0, 2.0, 1.0) AS score FROM fts "
        f"JOIN docs d ON d.id = fts.rowid WHERE fts MATCH ?{in_years} ORDER BY score{limit}",
        [match, *years] + ([] if listing else [k * CANDIDATES]),
    ).fetchall()
    if rows and not listing:
        best = rows[0]["score"]
        rows = [r for r in rows if best >= 0 or r["score"] <= best * RELATIVE_CUTOFF]
    hits = _hits(rows)
    if len(missing) > len(exprs) * MISSING_SHARE and not _hits_specific_category(question, hits):
        return []
    hits = narrow(question, hits)
    return chronological(hits) if listing else hits[:k]


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.index rebuild [--root] [--db]`."""
    import argparse
    import sys

    from maya.archive import ArchiveUnavailable, find_archive_root

    ap = argparse.ArgumentParser(description="Przebudowa indeksu z kart.")
    ap.add_argument("command", choices=["rebuild"], help="rebuild: zbuduj indeks od zera z kart")
    ap.add_argument("--root", type=Path, help="korzeń archiwum (domyślnie find_archive_root())")
    ap.add_argument("--db", type=Path, help="plik indeksu (domyślnie MAYA_INDEX_DB / lokalny)")
    args = ap.parse_args(argv)
    try:
        root = args.root or find_archive_root()
    except ArchiveUnavailable as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 2
    con = connect(args.db)
    rep = rebuild(root, con)
    print(f"Zaindeksowano: {rep.indexed}")
    for label, items in (("Uszkodzone karty", rep.broken_cards), ("Karty bez pliku", rep.orphans)):
        if items:
            print(f"{label}: " + ", ".join(items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
