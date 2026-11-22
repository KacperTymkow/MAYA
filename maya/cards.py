"""Karty dokumentów w formacie OKF v0.2 (Open Knowledge Format, Google Cloud).

Karta to plik Markdown obok dokumentu: nagłówek YAML (metadane) + treść. Pola OKF: `type` (jedyne
obowiązkowe), `title`, `description`, `resource`, `tags`, `generated`, `verified`, `status`, `stale_after`.
Pola własne Mayi (kontrahent, data_dokumentu, sha256, …) są dozwolone przez specyfikację, nieznane pola
są zachowywane przy odczycie i zapisie. Powiązania to zwykłe linki markdown w treści (sekcja
"Powiązania"). Specyfikacja i różnice względem starych kart: docs/03-formaty-danych.md, decyzja D-23.
"""

import getpass
import os
from dataclasses import dataclass, field
from datetime import date, datetime, time
from importlib import metadata
from pathlib import Path

import yaml

FRONT = "---"  # Separator nagłówka YAML w karcie.
OKF_VERSION = "0.2"  # Wersja specyfikacji OKF, według której zapisujemy karty.
OKF_STATUSES = ("draft", "stable", "deprecated")  # Dozwolone wartości pola `status` w OKF v0.2.
ENUM_PEWNOSC = ("reczna", "regula", "model", "niepewna")  # Dozwolone wartości pola `pewnosc_ekstrakcji`.
LINKS_HEADING = "## Powiązania"  # Sekcja z linkami generowana z pól karty (przy odczycie pomijana).
KONTRAHENCI_DIR = "_kontrahenci"  # Katalog kart kontrahentów w archiwum.
# Klucze nagłówka, które mają własne pole w `Card` (reszta trafia do `Card.extra` i jest zachowywana).
_OKF_KEYS = ("type", "title", "description", "resource", "tags", "generated", "verified", "status", "stale_after")
# Własne klucze Mayi (rozszerzenia OKF), każdy ma pole w `Card`.
_OWN_KEYS = ("sha256", "zrodlo", "pewnosc_ekstrakcji", "kontrahent", "kontrahent_nazwa", "kategoria",
             "data_dokumentu", "obowiazuje_do", "okres_od", "okres_do", "aktywnosc", "podpis_cyfrowy", "pewnosc_tagowania")


class CardError(ValueError):
    """Karty nie da się odczytać: brak nagłówka YAML, błędny YAML albo brak pól wymaganych."""


def producer() -> str:
    """Aktor "producent" wg konwencji OKF (`<producent>/<wersja>`), np. `maya/0.1.0`."""
    try:
        return f"maya/{metadata.version('maya')}"
    except metadata.PackageNotFoundError:
        return "maya/0.1.0"


def human_actor() -> str:
    """Aktor "człowiek" wg OKF (`human:<id>`): `MAYA_USER` albo nazwa użytkownika systemu."""
    return "human:" + (os.environ.get("MAYA_USER") or getpass.getuser())


def now_iso() -> str:
    """Bieżąca chwila w ISO 8601 z przesunięciem strefy, jak wymaga OKF (np. 2026-10-17T20:10:00+02:00)."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def end_of_day(day: str | None) -> str | None:
    """Data `RRRR-MM-DD` -> koniec tego dnia (23:59:59, strefa lokalna) w ISO 8601; None dla braku lub błędu."""
    if not day:
        return None
    try:
        return datetime.combine(date.fromisoformat(str(day)[:10]), time(23, 59, 59)).astimezone().isoformat(
            timespec="seconds")
    except ValueError:
        return None


def _iso(value):
    """Wartość YAML-a na tekst ISO (YAML zamienia niezacytowane daty na obiekty date/datetime)."""
    return value.isoformat() if isinstance(value, (date, datetime)) else value


def _actor_entry(entry) -> dict:
    """Wpis `generated`/`verified` ({by, at}) ze znormalizowanymi datami."""
    return {k: _iso(v) for k, v in dict(entry).items()}


@dataclass
class Card:
    """Karta dokumentu: metadane (nagłówek YAML OKF) i streszczenie (treść pod nagłówkiem).

    Wymagane: `type`, `plik` (ścieżka WZGLĘDNA, w YAML jako `resource: /plik`), `sha256`, `zrodlo`,
    `pewnosc_ekstrakcji`. Pozostałe pola są opcjonalne. `streszczenie` nie bierze udziału w porównaniach.
    """

    type: str  # typ dokumentu = etykieta z routing.LABELS (np. polisa, pit); w OKF pole `type`
    plik: str  # ścieżka WZGLĘDNA względem korzenia archiwum, bez wiodącego `/` (w OKF: `resource`)
    sha256: str  # SHA-256 pliku dokumentu (wykrywanie duplikatów, kontrola integralności)
    zrodlo: str  # skąd przyszedł dokument, np. 'wpływ: scan_0012.txt' albo 'plik: polisa.pdf'
    pewnosc_ekstrakcji: str  # kto ustalił metadane: reczna | regula | model | niepewna
    title: str = ""  # OKF: nazwa do wyświetlania, np. "Polisa auto, PZU S.A., 2026-04-20"
    description: str = ""  # OKF: jednolinijkowy opis
    tags: list[str] = field(default_factory=list)  # OKF: tagi ze słownika zamkniętego (maya/tags.py)
    generated: dict | None = None  # OKF: {by: aktor, at: czas} ostatniej istotnej zmiany treści karty
    verified: list[dict] | None = None  # OKF: lista {by, at} zdarzeń weryfikacji (human: = człowiek)
    status: str | None = None  # OKF: draft | stable | deprecated; brak = stable (karta automatu = draft)
    stale_after: str | None = None  # OKF: chwila (ISO z offsetem), po której treść uznajemy za nieaktualną
    kontrahent: str | None = None  # slug kontrahenta (np. pzu); link do karty w sekcji Powiązania
    kontrahent_nazwa: str | None = None  # nazwa kontrahenta z dokumentu (np. "PZU S.A.")
    kategoria: str | None = None  # podtyp, np. PIT-37, auto, prad
    data_dokumentu: str | None = None  # data dokumentu (ISO), z treści albo nagłówka maila
    obowiazuje_do: str | None = None  # koniec obowiązywania (ISO), jeśli znaleziony w treści
    okres_od: str | None = None  # początek okresu rozliczeniowego (ISO), np. rachunek za czerwiec: 2026-06-01
    okres_do: str | None = None  # koniec okresu rozliczeniowego (ISO), np. 2026-06-30
    aktywnosc: str = "aktywna"  # aktywna | nieaktywna (nieaktywne trafiają do 99_Archiwum_nieaktywne/)
    podpis_cyfrowy: str = "nieznane"  # tak (zweryfikowany) | nie | nieznane; na razie zawsze nieznane
    pewnosc_tagowania: float | None = None  # pewność klasyfikacji 0..1 (reguła i ręczna = 1.0)
    extra: dict = field(default_factory=dict)  # nieznane klucze nagłówka, zachowywane przy zapisie
    # treść pod nagłówkiem: początek tekstu dokumentu albo opis z przeglądu
    streszczenie: str = field(default="", compare=False)

    def trust_tier(self) -> str:
        """Poziom zaufania wg OKF §5.3: `unverified`, `machine-confirmed` albo `human-reviewed`."""
        actors = [str(v.get("by", "")) for v in (self.verified or [])]
        if not actors:
            return "unverified"
        return "human-reviewed" if any(a.startswith("human:") for a in actors) else "machine-confirmed"

    def links_section(self) -> str:
        """Sekcja "Powiązania": zwykłe linki markdown (ścieżki względem korzenia archiwum, z `/`)."""
        lines = []
        if self.kontrahent:
            lines.append(f"- Kontrahent: [{self.kontrahent_nazwa or self.kontrahent}]"
                         f"(/{KONTRAHENCI_DIR}/{self.kontrahent}.md)")
        lines.append(f"- Dokument: [{Path(self.plik).name}](/{self.plik})")
        return LINKS_HEADING + "\n" + "\n".join(lines)

    def to_markdown(self) -> str:
        """Serializuje kartę: nagłówek OKF (kolejność stała, puste pola pomijane), streszczenie, Powiązania."""
        meta = {
            "type": self.type,
            "title": self.title,
            "description": self.description,
            "resource": "/" + self.plik,
            "tags": [str(t) for t in self.tags],
            "generated": self.generated,
            "verified": self.verified,
            "status": self.status,
            "stale_after": self.stale_after,
            "sha256": self.sha256,
            "zrodlo": self.zrodlo,
            "pewnosc_ekstrakcji": self.pewnosc_ekstrakcji,
            "kontrahent": self.kontrahent,
            "kontrahent_nazwa": self.kontrahent_nazwa,
            "kategoria": self.kategoria,
            "data_dokumentu": self.data_dokumentu,
            "obowiazuje_do": self.obowiazuje_do,
            "okres_od": self.okres_od,
            "okres_do": self.okres_do,
            "aktywnosc": self.aktywnosc,
            "podpis_cyfrowy": self.podpis_cyfrowy,
            "pewnosc_tagowania": self.pewnosc_tagowania,
            **self.extra,
        }
        meta = {k: v for k, v in meta.items() if v not in (None, "", [], {})}
        head = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False).strip()
        body = self.streszczenie.strip()
        return f"{FRONT}\n{head}\n{FRONT}\n{body}\n\n{self.links_section()}\n"

    @classmethod
    def from_markdown(cls, text: str) -> "Card":
        """Parsuje kartę. Przyjmuje też stary format (`plik:`, `kontrahent: "[[slug]]"`, `status: aktywna`).

        Nieznane klucze trafiają do `extra`; sekcja "Powiązania" jest pomijana (generowana z pól).
        Rzuca `CardError` (brak nagłówka, zły YAML, brak `type`, ścieżki albo `sha256`).
        """
        if not text.startswith(FRONT):
            raise CardError("brak nagłówka YAML")
        try:
            _, head, body = text.split(FRONT, 2)
            meta = yaml.safe_load(head) or {}
        except (ValueError, yaml.YAMLError) as e:
            raise CardError(f"niepoprawny nagłówek: {e}") from e
        if not isinstance(meta, dict):
            raise CardError("nagłówek YAML nie jest mapą")
        meta = dict(meta)
        legacy_status = meta.get("status") in ("aktywna", "nieaktywna")  # stary sens pola `status`
        if legacy_status:
            meta["aktywnosc"] = meta.pop("status")
        plik = meta.pop("resource", None) or meta.pop("plik", None)
        meta.pop("plik", None)
        if not meta.get("type") or not plik or not meta.get("sha256"):
            raise CardError("brak wymaganych pól: type, resource (albo plik), sha256")
        known = {k: _iso(meta.pop(k)) for k in (*_OKF_KEYS[1:], *_OWN_KEYS) if k in meta and k != "resource"}
        known["plik"] = str(plik).lstrip("/")
        known["type"] = str(meta.pop("type"))
        known.setdefault("zrodlo", "(nieznane)")
        known.setdefault("pewnosc_ekstrakcji", "niepewna")
        for key in ("kontrahent",):
            if known.get(key):
                known[key] = str(known[key]).strip("[]")  # stary zapis "[[slug]]"
        for key in ("data_dokumentu", "obowiazuje_do", "okres_od", "okres_do"):
            if known.get(key) is not None:
                known[key] = str(known[key])
        if isinstance(known.get("generated"), dict):
            known["generated"] = _actor_entry(known["generated"])
        if known.get("verified"):
            raw = known["verified"]
            known["verified"] = [_actor_entry(v) for v in (raw if isinstance(raw, list) else [raw])]
        known["tags"] = [str(t) for t in (known.get("tags") or [])]
        summary = body.split("\n" + LINKS_HEADING, 1)[0].strip()
        try:
            return cls(**known, extra={k: _iso(v) for k, v in meta.items()}, streszczenie=summary)
        except TypeError as e:
            raise CardError(f"niepoprawne pola karty: {e}") from e


def read_card(path: Path) -> Card:
    """Czyta kartę z pliku (UTF-8). Rzuca `CardError` albo `OSError`."""
    return Card.from_markdown(path.read_text(encoding="utf-8"))
