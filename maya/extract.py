"""Ekstrakcja tekstu z plików wpływu (txt, md, eml, PDF). Pracuje na bajtach w pamięci, oryginału nie zmienia.

PDF czytamy biblioteką pypdf (tylko warstwa tekstowa; skany wymagają OCR, M-029). Pliki z zewnątrz są
traktowane jak niezaufane: limity stron, rozmiaru strumienia strony i długości tekstu chronią pamięć
(dokumentacja pypdf ostrzega, że jedna strona potrafi zająć wiele GB RAM-u).
"""

import io
import re
import unicodedata
from dataclasses import dataclass
from email import policy
from email.parser import BytesParser
from pathlib import Path

SUPPORTED = {".txt", ".md", ".eml", ".pdf"}  # Formaty, z których umiemy czytać tekst.
MAX_PDF_PAGES = 30  # Ile pierwszych stron PDF czytamy (PIT, polisa, umowa mieszczą się w kilku).
MAX_PAGE_STREAM = 5 * 1024 * 1024  # Strona z większym strumieniem treści jest pomijana (ochrona pamięci).
MAX_PDF_CHARS = 200_000  # Tekst z PDF dłuższy niż to jest ucinany.
_CID = re.compile(r"\(cid:\d+\)")  # Znak bez mapowania Unicode w PDF: "(cid:123)" zamiast litery.


class UnsupportedFormat(ValueError):
    """Format albo plik, z którego nie umiemy czytać tekstu (np. uszkodzony PDF, PDF zaszyfrowany hasłem)."""


def _decode(raw: bytes) -> str:
    """Bajty -> tekst: UTF-8, potem cp1250 (polskie eksporty), w ostateczności UTF-8 z zamianą."""
    for enc in ("utf-8", "cp1250"):  # polskie skany/eksporty bywają w cp1250
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _strip_html(html: str) -> str:
    """Bardzo prosty HTML -> tekst (usuwa znaczniki, zwija białe znaki). Tylko do ekstrakcji."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def _extract_eml(raw: bytes) -> str:
    """Mail .eml -> nagłówki From/To/Date/Subject, treść (preferowany text/plain) i nazwy załączników."""
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    head = [f"{h}: {msg[h]}" for h in ("From", "To", "Date", "Subject") if msg[h]]
    body = msg.get_body(preferencelist=("plain", "html"))
    text = body.get_content() if body else ""
    if body is not None and body.get_content_type() == "text/html":
        text = _strip_html(text)
    names = [a.get_filename() for a in msg.iter_attachments() if a.get_filename()]
    if names:
        head.append("Załączniki: " + ", ".join(names))
    return "\n".join(head) + "\n\n" + text.strip()


@dataclass(frozen=True)
class PdfText:
    """Wynik czytania PDF: tekst i dane do diagnostyki (strony, pominięcia, szyfrowanie)."""

    text: str  # tekst ze stron (po NFC, bez znaków NUL), ucięty do MAX_PDF_CHARS
    pages: int  # liczba stron w pliku
    pages_read: int  # ile stron faktycznie przeczytano (limit MAX_PDF_PAGES)
    pages_skipped: int  # strony pominięte (za duży strumień treści albo błąd odczytu)
    encrypted: bool  # plik był zaszyfrowany (otwarty pustym hasłem użytkownika)


def looks_garbled(text: str) -> bool:
    """Czy tekst z PDF wygląda na nieczytelny (brak mapowania znaków: `(cid:123)`, krzaki, znaki zastępcze).

    Dotyczy tekstów dłuższych niż 100 znaków; krótkie uznajemy za czytelne.
    """
    if len(text) < 100:
        return False
    if len(_CID.findall(text)) > 3 or text.count("\ufffd") > len(text) * 0.02:
        return True
    ok = sum(1 for ch in text if ch.isalnum() or ch.isspace() or ch in ".,;:-/()%+!?\"'")
    return ok / len(text) < 0.7


def read_pdf(raw: bytes) -> PdfText:
    """Tekst z bajtów PDF z limitami; `UnsupportedFormat` dla uszkodzonego pliku i szyfrowania hasłem.

    PDF zaszyfrowany tylko hasłem właściciela (częste w dokumentach z banków i urzędów) otwiera się
    pustym hasłem użytkownika. Zbyt ciężkie strony (strumień > MAX_PAGE_STREAM) i strony, których nie da się
    odczytać, są pomijane i liczone w `pages_skipped`. Skan bez warstwy tekstowej daje pusty `text`.
    """
    from pypdf import PdfReader
    from pypdf.errors import DependencyError, FileNotDecryptedError, PdfReadError, PyPdfError, WrongPasswordError

    try:
        reader = PdfReader(io.BytesIO(raw))
        encrypted = bool(reader.is_encrypted)
        if encrypted and not reader.decrypt(""):
            raise UnsupportedFormat("PDF zaszyfrowany hasłem")
        total = len(reader.pages)
    except UnsupportedFormat:
        raise
    except (WrongPasswordError, FileNotDecryptedError):
        raise UnsupportedFormat("PDF zaszyfrowany hasłem") from None
    except DependencyError as e:
        raise UnsupportedFormat(f"PDF wymaga biblioteki szyfrowania: {e}") from e
    except (PdfReadError, PyPdfError, OSError, ValueError, KeyError, RecursionError) as e:
        raise UnsupportedFormat(f"uszkodzony PDF: {type(e).__name__}") from e
    parts, skipped, read = [], 0, 0
    for index in range(min(total, MAX_PDF_PAGES)):
        read += 1
        try:
            page = reader.pages[index]
            contents = page.get_contents()
            if contents is not None and len(contents.get_data()) > MAX_PAGE_STREAM:
                skipped += 1
                continue
            parts.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001  (biblioteka potrafi rzucić dowolny wyjątek na zepsutej stronie)
            skipped += 1
    text = unicodedata.normalize("NFC", "\n\n".join(parts).replace("\x00", ""))
    return PdfText(text[:MAX_PDF_CHARS], total, read, skipped, encrypted)


def extract_text(path: Path) -> str:
    """Tekst pliku w formacie z SUPPORTED. Rzuca `UnsupportedFormat`. Pliku nie modyfikuje.

    PDF z nieczytelnym tekstem (zob. `looks_garbled`) jest odrzucany z czytelnym powodem, żeby nie
    klasyfikować krzaków; skan bez warstwy tekstowej daje pusty tekst.
    """
    ext = path.suffix.lower()
    if ext not in SUPPORTED:
        raise UnsupportedFormat(f"nieobsługiwany format: {ext or '(brak)'}")
    raw = path.read_bytes()
    if ext == ".pdf":
        text = read_pdf(raw).text
        if looks_garbled(text):
            raise UnsupportedFormat("PDF z nieczytelnym tekstem (brak mapowania znaków): potrzebny OCR")
        return text
    return _extract_eml(raw) if ext == ".eml" else _decode(raw)
