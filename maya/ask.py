"""Pytanie -> karty z indeksu -> wskazanie pliku i jego położenia (+ krótka odpowiedź modelu).

Wskazanie pliku jest deterministyczne i nie zależy od modelu. Na pytanie o ważność ("kiedy kończy się umowa…",
"czy jest jeszcze gwarancja") odpowiada kod z karty najlepszego trafienia (`maya.validity`), bez modelu. Na pytanie o
położenie ("gdzie jest…", "pokaż…") też odpowiada kod: lista pasujących dokumentów (RAI, D-46). Na pozostałe model
streszcza tylko to, co dostał w bloku DANYCH; przy braku trafień nie jest w ogóle wywoływany ("Nie wiem"). Gdy model
mówi "Nie wiem", a trafienia są, kod zamienia to na jasne zdanie, że odpowiedzi nie ma w treści, i wskazuje dokumenty.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from maya import index
from maya.archive import ArchiveUnavailable, find_archive_root, from_relative
from maya.config import load_llm_config
from maya.llm import ChatResult, LLMClient, LLMError
from maya.period import Period, parse_period
from maya.skills import TASK_ANSWER, model_instructions
from maya.routing import DOCTYPES
from maya.text import fold
from maya.validity import is_validity_question, validity_answer, validity_note

# Odpowiedź przy braku trafień w indeksie (model nie jest wtedy wołany).
NO_ANSWER = "Nie wiem: w kartach archiwum nie ma nic na ten temat."
# Odpowiedź na pytanie o położenie dokumentu: kod wskazuje pliki (lista pod spodem), model nie jest wołany.
FOUND = "To znalazłam w archiwum:"
# Zamiast samego "Nie wiem." modelu, gdy trafienia są: wiadomo, że brakuje informacji, a nie dokumentów.
NOT_IN_TEXT = "Nie wiem: tej informacji nie ma w treści dokumentów. Najbliżej pasują te:"
# Pytanie o położenie (po `fold`): "gdzie jest/mam…", "pokaż…", "znajdź…", "wyświetl…", "jakie/które mam…", "lista…".
LOCATE_QUESTION = re.compile(r"^\s*(gdzie|pokaz\w*|znajdz\w*|wyszukaj|wyswietl\w*|(jakie|ktore) mam|lista)\b")
MAX_CONTEXT = 1200  # znaków tekstu na dokument; mały model, ciasny kontekst
# Pytanie o listę (po `fold`): "wszystkie…", "historia…", "lista…" w dowolnym miejscu albo "pokaż/wyświetl/jakie mam…" na
# początku; wtedy Maya wymienia wszystkie pasujące dokumenty od najstarszego, nie 3 najlepsze ("gdzie jest…" to jeden).
LISTING_WORDS = re.compile(r"\b(wszystk\w*|histori\w*|lista|liste|listy|wylistuj\w*)\b")
# Początek pytania o listę: "pokaż…", "wyświetl…", "jakie mam…", "które mam…", "lista…" (bez "gdzie" i "znajdź": to jeden dokument).
LISTING_START =re.compile(r"^\s*(pokaz\w*|wyswietl\w*|(jakie|ktore) mam|lista)\b")
LIST_MAX = 50  # Najwięcej dokumentów pokazanych na liście; liczba wszystkich pasujących jest podana w zdaniu.


# Zapasowy system prompt odpowiedzi (używany, gdy instrukcja `czytanie` jest niedostępna albo wyłączona).
# Celowo krótki: zob. komentarz poniżej i docs/06-decyzje.md.
SYSTEM = (
    "Odpowiadasz po polsku, jednym zdaniem, wyłącznie na podstawie DANYCH. "
    "Jeśli DANE nie zawierają odpowiedzi, napisz: Nie wiem."
)
# Uwaga: prośba o cytowanie numeru źródła ucinała odpowiedź do "[1] 1"; źródła podajemy
# deterministycznie pod odpowiedzią. Dłuższy prompt (persona, zakazy, wzmianka o prompt injection) powodował u Bielika 1,5B
# odruchowe "Nie wiem" nawet przy odpowiedzi w danych (pomiar 2026-10). Ochrona przed
# poleceniami w dokumentach jest strukturalna: blok DANE + brak narzędzi z skutkami.


def answer_system() -> str:
    """System prompt odpowiedzi: sekcja "Dla modelu" instrukcji `czytanie` albo zapasowy `SYSTEM`."""
    return model_instructions(TASK_ANSWER) or SYSTEM


def build_messages(question: str, hits: list[index.Hit], model: str = "") -> list[dict]:
    """Buduje wiadomości dla modelu: krótki system prompt (`answer_system`) i blok <DANE> z treścią trafień.

    Każdy dokument jest ucięty do MAX_CONTEXT znaków (mały model, ciasny kontekst); bez tekstu
    używane jest streszczenie z karty. Parametr `model` jest ignorowany (zgodność wywołań).
    """
    blocks = []
    for i, h in enumerate(hits, 1):
        body = h.tekst.strip()[:MAX_CONTEXT] or h.streszczenie
        blocks.append(f"[{i}] {h.plik}\n{body}")
    user = "<DANE>\n" + "\n\n".join(blocks) + f"\n</DANE>\nPytanie: {question}"
    return [{"role": "system", "content": answer_system()}, {"role": "user", "content": user}]


@dataclass
class Answer:
    """Odpowiedź na pytanie: trafienia, tekst, wynik modelu (tokeny) i kto odpowiedział."""

    hits: list  # trafienia z indeksu (index.Hit), najlepsze pierwsze
    text: str  # tekst odpowiedzi ("" = tylko wskazanie plików)
    result: ChatResult | None = None  # wynik modelu z liczbą tokenów (None, gdy model nie odpowiadał)
    by_code: bool = False  # True: zdanie z karty pierwszego trafienia (kod), więc źródłem jest dokładnie hits[0]


def is_locate_question(question: str) -> bool:
    """Czy pytanie dotyczy położenia dokumentu ("gdzie jest mój PIT-37", "pokaż rachunki z 2025")."""
    return bool(LOCATE_QUESTION.search(fold(question)))


def is_listing_question(question: str, period: Period | None) -> bool:
    """Czy pytanie prosi o listę dokumentów: zakres dłuższy niż rok albo miesiąc ("z ostatnich 5 lat"), słowo listy ("wszystkie",
    "historia") albo "pokaż/wyświetl/jakie mam…" na początku."""
    folded = fold(question)
    return bool((period and period.is_range()) or LISTING_WORDS.search(folded) or LISTING_START.search(folded))


def plural_documents(n: int) -> str:
    """Liczba z odmienionym słowem: "1 dokument", "3 dokumenty", "5 dokumentów", "22 dokumenty", "12 dokumentów"."""
    if n == 1:
        return "1 dokument"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} dokumenty"
    return f"{n} dokumentów"


def listing_text(total: int, period: Period | None) -> str:
    """Zdanie nad listą: ile dokumentów i z jakich lat (żeby było widać, jak Maya zrozumiała zakres czasu)."""
    when = f" {period.phrase()}" if period else ""
    more = f" (pokazuję pierwsze {LIST_MAX})" if total > LIST_MAX else ""
    return f"Znalazłam {plural_documents(total)}{when}{more}:"


def no_answer_text(period: Period | None) -> str:
    """"Nie wiem" przy braku trafień; z zakresem lat, gdy pytanie go miało (widać, w jakich latach Maya szukała)."""
    return f"Nie wiem: w kartach archiwum nie ma pasujących dokumentów {period.phrase()}." if period else NO_ANSWER


def answer_full(question: str, con, llm: LLMClient | None, k: int = 3, today: date | None = None) -> Answer:
    """Pytanie -> `Answer`.

    Najpierw kod wyciąga z pytania zakres lat (`maya.period.parse_period`) i szuka tylko w tych latach.
    - brak trafień: tekst `NO_ANSWER` (z zakresem lat: `no_answer_text`), model NIE jest wołany,
    - pytanie o listę (`is_listing_question` albo sam zakres lat, np. "co mam z 2025?"): wszystkie pasujące dokumenty od najstarszego (do `LIST_MAX`) i zdanie
      z ich liczbą i zakresem lat (`listing_text`), bez modelu,
    - pytanie o ważność, a najlepsze trafienie ma datę końca: zdanie z kodu (`validity_answer`, `by_code=True`), bez modelu,
    - pytanie o położenie ("gdzie jest…", "pokaż…"): `FOUND` i lista trafień, bez modelu,
    - bez modelu (`llm=None`): pusty tekst, czyli tylko wskazanie plików,
    - model mówi "Nie wiem", a trafienia są: `NOT_IN_TEXT` (dokumenty pod spodem),
    - błąd modelu: trafienia zostają, tekst opisuje błąd (bez wyjątku).
    `today`: dzisiejsza data do liczenia ważności (domyślnie `date.today()`; testy podają stałą).
    """
    period, rest = parse_period(question, today)
    listing = is_listing_question(question, period) or bool(period and not index.query_terms(rest))
    hits = index.search(con, rest, k=k, period=period, listing=listing)
    if not hits:
        return Answer([], no_answer_text(period))
    if listing:
        return Answer(hits[:LIST_MAX], listing_text(len(hits), period))
    if is_validity_question(question):
        top = hits[0]
        sentence = validity_answer(DOCTYPES.phrase(top.typ, top.podtyp), top.kontrahent_nazwa, top.obowiazuje_do,
                                   today or date.today(), yes_no=fold(question).lstrip().startswith("czy "),
                                   gender=DOCTYPES.gender(top.typ, top.podtyp))
        if sentence:
            return Answer(hits, sentence, None, by_code=True)
    if is_locate_question(question):
        return Answer(hits, FOUND)
    if llm is None:
        return Answer(hits, "")
    try:
        res = llm.chat(build_messages(question, hits, llm.config.model), temperature=0, max_tokens=200)
        text = res.text.strip()
        return Answer(hits, NOT_IN_TEXT if fold(text).startswith("nie wiem") else text, res)
    except LLMError as e:
        return Answer(hits, f"[model niedostępny: {e}]")


def answer_with_usage(
    question: str, con, llm: LLMClient | None, k: int = 3, today: date | None = None
) -> tuple[list[index.Hit], str, ChatResult | None]:
    """Pytanie -> (trafienia, tekst odpowiedzi, wynik modelu albo None); jak `answer_full`, w formie krotki."""
    a = answer_full(question, con, llm, k, today)
    return a.hits, a.text, a.result


def answer(question: str, con, llm: LLMClient | None, k: int = 3) -> tuple[list[index.Hit], str]:
    """Pytanie -> (trafienia, tekst odpowiedzi); jak `answer_with_usage`, bez informacji o tokenach."""
    hits, text, _ = answer_with_usage(question, con, llm, k)
    return hits, text


def main(argv: list[str] | None = None) -> int:
    """CLI: `python -m maya.ask PYTANIE [--root] [--db] [--no-model]`. Kod 2 = archiwum niedostępne."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("question", nargs="+", help="pytanie (bez cudzysłowów też działa)")
    ap.add_argument("--root", type=Path, help="korzeń archiwum (do pokazania lokalizacji)")
    ap.add_argument("--db", type=Path, help="plik indeksu (domyślnie MAYA_INDEX_DB / lokalny)")
    ap.add_argument("--no-model", action="store_true", help="tylko wskaż pliki")
    args = ap.parse_args(argv)
    try:
        root = args.root or find_archive_root()
    except ArchiveUnavailable as e:
        print(f"[błąd] {e}", file=sys.stderr)
        return 2
    con = index.connect(args.db)
    llm = None if args.no_model else LLMClient(load_llm_config())
    question = " ".join(args.question)
    hits, text = answer(question, con, llm)
    if text:
        print(text)
    for i, h in enumerate(hits, 1):
        print(f"\n[{i}] {h.plik}")
        print(f"    {h.tytul or h.typ} | {h.kontrahent} | {h.data_dokumentu} | tagi: {' '.join(h.tagi) or '-'}")
        if note := validity_note(h.obowiazuje_do, date.today()):
            print(f"    {note}")
        print(f"    lokalizacja: {from_relative(h.plik, root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
