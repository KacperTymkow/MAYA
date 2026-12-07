"""Warstwa usług: wszystko, co robi Maya, bez kodu interfejsu. Korzysta z niej CLI (i kiedyś GUI).

Zasady (CLAUDE.md): zapisy tylko przez `commit()` po tym, jak interfejs pokazał plan i dostał
zgodę; plan (`plan()`) jest wyłącznie do odczytu; brak archiwum nie wyłącza pytań z lokalnego indeksu.
"""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from maya import index, okf
from maya.archive import ArchiveUnavailable, archive_configured, find_archive_root
from maya.ask import Answer, answer, answer_full, answer_with_usage
from maya.config import load_llm_config
from maya.ingest import (
    INBOX, Item, apply_item, in_inbox, park_item, plan_files, plan_ingest, plan_manual, record_okf,
)
from maya.llm import ChatResult, LLMClient, LLMError
from maya.prompts import build_system_prompt

# Publiczne API warstwy usług.
__all__ = ["Maya", "Conversation", "Status", "CommitReport", "expand_paths", "resolve_targets", "list_folder", "normalize_path_input", "file_refs", "resolve_file_ref",
           "match_existing", "ArchiveUnavailable", "LLMError"]


def match_existing(args: list[str], start: int = 0) -> tuple[Path | None, int]:
    """Najdłuższa ścieżka (plik albo katalog) powstała ze sklejenia kolejnych argumentów od `start`.

    Ścieżki ze spacjami wklejone bez cudzysłowów (np. `rachunek (2) (1).pdf` skopiowane z menedżera plików)
    rozpadają się na kilka argumentów; sklejamy je spacjami i bierzemy najdłuższe istniejące dopasowanie.
    Zwraca (ścieżka, indeks za ostatnim zużytym argumentem) albo (None, start).
    """
    for end in range(len(args), start, -1):
        candidate = Path(" ".join(args[start:end])).expanduser()
        if candidate.exists():
            return candidate, end
    return None, start


def normalize_path_input(text: str) -> str:
    """Wpis użytkownika w polu "wskaż plik" -> czysta ścieżka (bez rozwijania `~`).

    Usuwa spacje z brzegów, wiodące `@`, otaczające cudzysłowy (tak przeciąga plik część terminali) i znaki
    ucieczki przed spacją i nawiasem (`\\ `, tak wkleja menedżer plików). Cała linia jest jedną ścieżką, więc
    spacje i nawiasy w nazwie nie wymagają niczego.
    """
    text = text.strip()
    if text.startswith("@"):
        text = text[1:].strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    return re.sub(r"\\([ ()\[\]&;'\"])", r"\1", text)


def file_refs(args: list[str]) -> list[str] | None:
    """Odwołania do plików wskazane przez `@`: `@plik.pdf`, `@"ścieżka ze spacjami.pdf"`, `@/a/b (1).pdf`.

    Każdy argument zaczynający się od `@` otwiera nowe odwołanie, a kolejne argumenty bez `@` należą do niego
    (spacje w nazwie pliku nie wymagają cudzysłowów). Zwraca teksty ścieżek bez `@`, albo None, gdy w ogóle nie
    użyto `@` (wtedy obowiązuje dawny zapis zwykłych ścieżek).
    """
    if not any(a.startswith("@") for a in args):
        return None
    groups: list[str] = []
    for arg in args:
        if arg.startswith("@"):
            groups.append(arg[1:])
        elif groups:
            groups[-1] += " " + arg
        else:
            groups.append(arg)  # tekst przed pierwszym `@`: traktowany jak zwykła ścieżka
    return groups


def resolve_file_ref(ref: str) -> tuple[Path | None, str]:
    """Odwołanie z `@` -> (istniejąca ścieżka, nadmiarowy tekst po niej).

    Bierze najdłuższy istniejący początek odwołania; to, co zostało po ścieżce, zwraca jako drugi element.
    """
    words = ref.split(" ")
    path, end = match_existing(words)
    return (path, " ".join(words[end:])) if path is not None else (None, "")


def resolve_targets(raw: list[str]) -> tuple[list[Path], list[str]]:
    """Argumenty od użytkownika -> wskazane ścieżki (pliki i foldery, jeszcze nierozwinięte) i problemy.

    Pliki wskazuje się przez `@` (zob. `file_refs`); zwykłe ścieżki bez `@` też działają, a ich kolejne kawałki są
    sklejane w ścieżki ze spacjami (zob. `match_existing`), więc cudzysłowy nie są wymagane. Brakujący plik i tekst
    po ścieżce trafiają do problemów z nazwą. Powtórzenia są zwijane.
    """
    named: list[Path] = []
    problems: list[str] = []
    refs = file_refs(raw)
    if refs is not None:
        for ref in refs:
            p, leftover = resolve_file_ref(ref)
            if p is None:
                problems.append(f"{Path(ref).expanduser()}: nie ma takiego pliku")
                continue
            if leftover:
                problems.append(f"{leftover}: nieznany tekst po ścieżce @{p} (kolejny plik wskaż przez @)")
            named.append(p)
    else:
        i = 0
        while i < len(raw):
            p, end = match_existing(raw, i)
            if p is None:
                problems.append(f"{Path(raw[i]).expanduser()}: nie ma takiego pliku")
                i += 1
                continue
            named.append(p)
            i = end
    seen, unique = set(), []
    for p in named:
        if p.resolve() not in seen:
            seen.add(p.resolve())
            unique.append(p)
    return unique, problems


def list_folder(folder: Path, limit: int = 500) -> tuple[list[Path], bool]:
    """Wszystkie pliki w folderze (rekurencyjnie, bez ukrytych i dowiązań do katalogów) w porządku drzewa.

    Najpierw pliki samego folderu, potem podfoldery, wszystko alfabetycznie.

    Zatrzymuje się po `limit` plikach (ochrona przed ogromnym folderem, np. katalogiem domowym); drugi element
    to informacja, że lista została ucięta.
    """
    found: list[Path] = []
    for dirpath, dirnames, names in os.walk(folder, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(names):
            if name.startswith("."):
                continue
            if len(found) >= limit:
                return found, True
            found.append(Path(dirpath, name))
    return found, False


def expand_paths(raw: list[str]) -> tuple[list[Path], list[str]]:
    """Argumenty od użytkownika -> lista wszystkich plików (foldery rekurencyjnie, bez ukrytych) i problemy.

    Wersja bez wyboru plików (całe foldery); interfejs używa `resolve_targets` i `list_folder` z listą wyboru.
    """
    named, problems = resolve_targets(raw)
    files: list[Path] = []
    for p in named:
        if p.is_dir():
            inside, _ = list_folder(p, limit=10**9)
            if not inside:
                problems.append(f"{p}: katalog bez plików")
            files += inside
        elif p.is_file():
            files.append(p)
        else:
            problems.append(f"{p}: to nie jest plik ani katalog")
    seen, unique = set(), []
    for f in files:
        key = f.resolve()
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique, problems


@dataclass
class Status:
    """Stan do wyświetlenia: archiwum (albo błąd), dokumenty w indeksie, pliki we wpływie, model."""
    root: Path | None  # korzeń archiwum albo None
    root_error: str | None  # powód niedostępności archiwum
    docs: int  # dokumenty w indeksie
    inbox: int  # pliki w _wplyw/
    model: str  # nazwa modelu
    model_up: bool  # czy model odpowiada
    setup: bool = False  # nic nie wskazuje archiwum (pierwsze uruchomienie): Maya prowadzi przez jego założenie


@dataclass
class CommitReport:
    """Wynik zapisu: co trafiło do archiwum, co skopiowano do przeglądu i błędy.

    Błąd jednego pliku nie przerywa zapisu pozostałych.
    """
    written: list[str] = field(default_factory=list)  # ścieżki względne zapisane w archiwum
    parked: list[Path] = field(default_factory=list)  # skopiowane do _wplyw/ (do przeglądu)
    errors: list[tuple[Path, str]] = field(default_factory=list)  # (plik, opis błędu)


class Maya:
    """Fasada nad archiwum, indeksem i modelem.

    Każda część może być niedostępna: brak archiwum blokuje tylko zapis i przegląd, brak modelu tylko
    odpowiedzi i rozmowę. Pytania działają z lokalnego indeksu także bez dysku.
    """

    def __init__(self, root: Path | None, con, llm: LLMClient | None, root_error: str | None = None):
        """`root=None` oznacza archiwum niedostępne (powód w `root_error`)."""
        self.root, self.con, self.llm, self.root_error = root, con, llm, root_error

    @classmethod
    def open(cls, root: Path | None = None, db: Path | None = None, no_model: bool = False, threads: bool = False) -> "Maya":
        """Fabryka: wykrywa archiwum, otwiera indeks, tworzy klienta modelu. Nie rzuca, gdy archiwum
        niedostępne (zapamiętuje powód). Po zmianie schematu indeksu przebudowuje go z kart.
        `threads=True`: indeks dostępny z wątku roboczego (zob. `index.connect`), dla interfejsu pełnoekranowego.
        """
        error = None
        try:
            root = root or find_archive_root()
            if not root.is_dir():  # jawnie podany `--root`, który nie istnieje (np. literówka)
                raise ArchiveUnavailable(f"archiwum niedostępne: {root} nie istnieje albo nie jest katalogiem")
        except ArchiveUnavailable as e:
            root, error = None, str(e)
        llm = None if no_model else LLMClient(load_llm_config())
        con = index.connect(db, threads=threads)
        if root and index.needs_rebuild(con):  # schemat indeksu się zmienił: odtwarzamy go z kart (szybkie, lokalne)
            index.rebuild(root, con)
        return cls(root, con, llm, error)

    def require_root(self) -> Path:
        """Korzeń archiwum albo `ArchiveUnavailable` z czytelnym powodem i podpowiedzią `/path`."""
        if self.root is None:
            raise ArchiveUnavailable(f"{self.root_error or 'archiwum niedostępne'}. Sprawdź, gdzie wskazuje /path.")
        return self.root

    def use_archive(self, root: Path) -> int:
        """Przełącza Mayę na archiwum w `root` (`/path`) i przebudowuje indeks z jego kart; zwraca liczbę dokumentów.

        Indeks jest lokalny i odtwarzalny z kart, więc przebudowa niczego w archiwum nie zmienia.
        """
        if not root.is_dir():
            raise ArchiveUnavailable(f"archiwum niedostępne: {root} nie istnieje albo nie jest katalogiem")
        self.root, self.root_error = root, None
        return index.rebuild(root, self.con).indexed

    # --- odczyt ---
    def status(self) -> Status:
        """Zbiera `Status`. Sprawdza model z limitem 3 s."""
        inbox = 0
        if self.root and (self.root / INBOX).is_dir():
            inbox = sum(1 for p in (self.root / INBOX).iterdir() if p.is_file() and not p.name.startswith("."))
        docs = self.con.execute("SELECT count(*) FROM docs").fetchone()[0]
        return Status(self.root, self.root_error, docs, inbox,
                      self.llm.config.model if self.llm else "(bez modelu)", self.model_up(),
                      setup=self.root is None and not archive_configured())

    def model_up(self) -> bool:
        """Czy endpoint `/models` modelu odpowiada w ciągu 3 s."""
        if not self.llm:
            return False
        try:
            return self.llm._http.get("/models", timeout=3).status_code == 200
        except Exception:
            return False

    def ask(self, question: str) -> tuple[list[index.Hit], str]:
        """Pytanie do archiwum (zob. `maya.ask.answer`)."""
        return answer(question, self.con, self.llm)

    def ask_full(self, question: str) -> Answer:
        """Pytanie do archiwum z pełną informacją, kto odpowiedział (zob. `maya.ask.answer_full`)."""
        return answer_full(question, self.con, self.llm)

    def ask_with_usage(self, question: str) -> tuple[list[index.Hit], str, ChatResult | None]:
        """Jak `ask`, ale z wynikiem modelu (tokeny); None, gdy model nie był wołany."""
        return answer_with_usage(question, self.con, self.llm)

    def plan(self, paths: list[Path] | None = None) -> tuple[list[Item], list[str]]:
        """Plan wgrania (tylko odczyt). `None` = to, co leży w `_wplyw/`."""
        root = self.require_root()
        if paths is None:
            return plan_ingest(root, self.con, self.llm), []
        ok, problems = [], []
        for p in paths:
            if p.resolve().is_relative_to(root.resolve()) and not in_inbox(root, p):
                problems.append(f"{p}: już leży w archiwum")
            else:
                ok.append(p)
        return plan_files(root, self.con, self.llm, ok), problems

    def review_items(self) -> list[Item]:
        """Pliki z `_wplyw/`, które wymagają decyzji. Bez modelu: szybko i deterministycznie."""
        root = self.require_root()
        return [i for i in plan_ingest(root, self.con, None) if i.status == "do_przegladu"]

    def manual(self, item: Item, typ: str, podtyp: str | None, name: str, data: str, note: str = "",
               year: int | None = None) -> Item:
        """Plan dla ręcznie opisanego pliku (przegląd albo poprawka przed wgraniem; zob. `ingest.plan_manual`)."""
        return plan_manual(self.require_root(), item, typ, podtyp, name, data, note, year)

    # --- zapis (wołać dopiero po zgodzie użytkownika) ---
    def commit(self, items: list[Item]) -> CommitReport:
        """Wykonuje plan: `nowy` -> zapis w archiwum, `do_przegladu` spoza archiwum -> kopia do
        `_wplyw/`, duplikaty pomijane. Wołać dopiero po zgodzie użytkownika.
        """
        root = self.require_root()
        rep = CommitReport()
        for it in items:
            try:
                if it.status == "nowy":
                    apply_item(root, it, self.con)
                    rep.written.append(it.target_rel)
                elif it.status == "do_przegladu" and it.copy_only:
                    rep.parked.append(park_item(root, it))
            except (OSError, FileExistsError) as e:
                rep.errors.append((it.src, str(e)))
        self._record_okf(root, items, rep)
        return rep

    def _record_okf(self, root: Path, items: list[Item], rep: "CommitReport") -> None:
        """Po udanym zapisie odświeża `index.md` zmienionych katalogów i dopisuje `log.md` (OKF §8, §9).

        Błąd tych plików pomocniczych nie cofa zapisu dokumentów: trafia do raportu jako uwaga.
        """
        saved = [it for it in items if it.status == "nowy" and it.target_rel in rep.written]
        try:
            record_okf(root, saved)
        except OSError as e:
            rep.errors.append((root / "log.md", f"index.md / log.md: {e}"))

    def validate_okf(self) -> list[okf.Issue]:
        """Walidacja zgodności archiwum z OKF v0.2 (tylko odczyt)."""
        return okf.validate_bundle(self.require_root())

    def rebuild_index(self) -> index.RebuildReport:
        """Przebudowa indeksu z kart (wymaga archiwum)."""
        return index.rebuild(self.require_root(), self.con)


class Conversation:
    """Swobodna rozmowa z modelem (bez archiwum). Historia przycinana do ostatnich tur."""

    MAX_MESSAGES = 16  # Ile ostatnich wiadomości (user+assistant) trafia do modelu (kontekst 4096 tokenów).

    def __init__(self, llm: LLMClient):
        """Pusta historia; system prompt z nazwą modelu."""
        self.llm = llm
        self.system = {"role": "system", "content": build_system_prompt(llm.config.model)}
        self.messages: list[dict] = []

    def send(self, text: str, on_text=None) -> ChatResult:
        """Wysyła wiadomość z historią (ostatnie MAX_MESSAGES). Przy błędzie lub Ctrl-C pytanie
        jest wycofywane z historii.
        """
        self.messages.append({"role": "user", "content": text})
        try:
            result = self.llm.chat([self.system, *self.messages[-self.MAX_MESSAGES:]], on_text=on_text)
        except BaseException:  # także Ctrl-C: nie zostawiamy pytania bez odpowiedzi
            self.messages.pop()
            raise
        self.messages.append({"role": "assistant", "content": result.text})
        return result

    def reset(self) -> None:
        """Czyści historię rozmowy."""
        self.messages.clear()
