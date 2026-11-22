"""Minimalny kreator PDF-ów do testów: tekst z wbudowaną czcionką Helvetica (WinAnsi), bez zależności i plików."""

import io


def _esc(line: str) -> str:
    """Znaki specjalne PDF w literale tekstowym."""
    return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(pages: list[list[str]]) -> bytes:
    """PDF z podanymi stronami (lista linii na stronę); pusta strona = brak warstwy tekstowej (jak skan).

    Znaki spoza cp1252 (np. ą, ł) nie są dostępne w tej czcionce: w testach używamy ASCII i `ó`.
    """
    n = len(pages)
    font_id = 3 + 2 * n
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(n))
    objs: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode(),
        font_id: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    }
    for i, lines in enumerate(pages):
        page_id, content_id = 3 + 2 * i, 4 + 2 * i
        body = ("BT /F1 12 Tf 14 TL 50 780 Td " + " ".join(f"({_esc(l)}) Tj T*" for l in lines) + " ET") if lines else ""
        stream = body.encode("cp1252")
        objs[page_id] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {content_id} 0 R "
                         f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>").encode()
        objs[content_id] = f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream"
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = {}
    for obj_id in sorted(objs):
        offsets[obj_id] = out.tell()
        out.write(f"{obj_id} 0 obj\n".encode() + objs[obj_id] + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for obj_id in sorted(objs):
        out.write(f"{offsets[obj_id]:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def encrypt(pdf: bytes, user_password: str = "", owner_password: str = "wlasciciel") -> bytes:
    """Ten sam PDF zaszyfrowany AES-256 (pusty `user_password` = otwiera się bez hasła, jak wiele PDF-ów z banków)."""
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf)))
    writer.encrypt(user_password=user_password, owner_password=owner_password, algorithm="AES-256")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


POLISA_LINES = [
    "POLISA UBEZPIECZENIA KOMUNIKACYJNEGO OC/AC nr 4402/2026",
    "Ubezpieczyciel:",
    "PZU S.A.",
    "Data wystawienia: 2026-04-20",
    "Okres ubezpieczenia: od 2026-05-01 do 2027-04-30",
    "Pojazd: Skoda Octavia, rok produkcji 2019",
    "Skladka roczna: 1 850 zl, platna w dwoch ratach. Do zaplaty do 2026-05-15",
]
