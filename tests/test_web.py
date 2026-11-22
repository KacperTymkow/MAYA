"""Strona Mayi (`web/`, publikowana przez Vercel z Root Directory = `web`): prywatność, spójność poleceń instalacji,
roadmapa i changelog zgodne z plikami w repo (`scripts/site.py`)."""

import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]  # Korzeń repozytorium.
WEB = ROOT / "web"  # Folder strony (jedyny, który widzi Vercel).


@pytest.fixture(scope="module")
def page():
    """Treść `web/index.html`."""
    return (WEB / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["index.html", "terms.html"])
def test_pages_load_nothing_from_outside(name):
    """Strony obiecują prywatność, więc nie ładują niczego z zewnątrz: żadnych skryptów, stylów, czcionek ani obrazków
    z innych domen (zwykłe linki `<a href>` są dozwolone, bo nic nie pobierają same z siebie)."""
    html = (WEB / name).read_text(encoding="utf-8")
    external = re.findall(r"""(?:\bsrc=|<link[^>]*\bhref=|url\(|@import\s)["']?\s*(?:https?:)?//""", html, re.I)
    assert external == []


def test_local_assets_exist(page):
    """Pliki, do których odwołuje się strona (np. favicon), leżą w `web/` (Vercel nie widzi nic spoza tego folderu)."""
    for ref in re.findall(r"""<link[^>]*\bhref=["']([^"']+)["']""", page):
        assert (WEB / ref).is_file(), ref


def test_install_commands_cover_three_systems_and_are_marked_until_ready(page):
    """Trzy systemy: Linux i macOS przez `install.sh`, Windows przez `install.ps1`; flaga READY dla każdego. Dopóki
    skrypt nie leży w `web/`, jego system nie może być oznaczony jako gotowy (martwe polecenie na stronie)."""
    ready = dict(re.findall(r"(linux|macos|windows):\s*(true|false)", page.split("const READY", 1)[1].split(";", 1)[0]))
    assert set(ready) == {"linux", "macos", "windows"}
    assert "/install.sh | sh" in page and "/install.ps1 | iex" in page
    scripts = {"linux": "install.sh", "macos": "install.sh", "windows": "install.ps1"}
    for os_name, flag in ready.items():
        if flag == "true":
            assert (WEB / scripts[os_name]).is_file(), f"{os_name} oznaczony jako gotowy, a brak web/{scripts[os_name]}"


def test_page_is_english_with_title_and_viewport(page):
    """Strona po angielsku (D-48), z tytułem i viewportem (działanie na telefonie)."""
    assert '<html lang="en"' in page and "<title>" in page and 'name="viewport"' in page


@pytest.fixture(scope="module")
def site():
    """Moduł `scripts/site.py` (wstawianie roadmapy, changelogu i kontrybutorów)."""
    spec = importlib.util.spec_from_file_location("site_gen", ROOT / "scripts" / "site.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_roadmap_and_changelog_on_page_match_sources(page, site):
    """Roadmapa i changelog na stronie są takie jak w ROADMAP.md i CHANGELOG.md (inaczej: scripts/site.py --apply)."""
    for name, body in site.build(with_people=False).items():
        assert site.current(page, name) == body.strip(), f"nieaktualna sekcja '{name}': uv run python scripts/site.py --apply"


def test_changelog_rejects_unknown_kind_and_escapes_html(site):
    """Literówka w rodzaju zmiany to błąd, a tekst z changelogu nie wstrzyknie HTML do strony."""
    with pytest.raises(ValueError, match="nieznany rodzaj"):
        site.render_changelog("## 2026-01-01\n### Fixd\n- x\n")
    out = site.render_changelog("## 2026-01-01\n### Added\n- <script>alert(1)</script> and **bold**\n")
    assert "<script>" not in out and "&lt;script&gt;" in out and "<strong>bold</strong>" in out


def test_contributors_show_names_without_emails(site):
    """Kontrybutorzy: nazwa, inicjały i liczba commitów, nigdy adres e-mail; znany login GitHub daje link."""
    out = site.render_contributors([("Kacper Tymków", 3), ("Ala Nowak", 1)])
    assert "KT" in out and "3 commits" in out and "1 commit<" in out and "github.com/KacperTymkow" in out
    assert "@" not in out


def test_page_contains_no_email_address(page):
    """Na stronie nie ma żadnego adresu e-mail (prywatny adres nie może trafić do sieci przez przypadek)."""
    assert re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", page) == []


def test_logo_animation_plays_once_and_respects_reduced_motion(page):
    """Logo w nagłówku strony: animacja gra raz (`1 both`), a przy systemowym "ogranicz ruch" jest wyłączona (D-49)."""
    assert 'class="hero-mark"' in page and " 1 both" in page
    reduced = page.split("@media (prefers-reduced-motion: reduce) {\n  .hero-mark", 1)
    assert len(reduced) == 2 and "animation: none" in reduced[1].split("}", 1)[0]


def test_favicon_is_logo_b():
    """Favicon to logo B: cztery zaokrąglone romby w gradiencie zieleni Mayi, bez niczego z zewnątrz."""
    svg = (WEB / "favicon.svg").read_text(encoding="utf-8")
    assert svg.count("<rect") == 4 and "#B4EDCB" in svg and "#1F6B52" in svg and "http" not in svg.replace("http://www.w3.org/2000/svg", "")


def test_demo_conversation_is_in_html_and_animation_respects_reduced_motion(page):
    """Rozmowa na stronie jest w HTML (widać ją bez JavaScriptu), a animacja jej nie rusza przy "ogranicz ruch"."""
    assert page.count('class="bubble') == 4 and "I don't know: nothing in your archive covers that." in page
    demo = page.split("// --- hero demo", 1)[1].split("})();", 1)[0]
    assert 'matchMedia("(prefers-reduced-motion: reduce)").matches) return;' in demo
    assert "translated from Polish" not in page


def test_share_section_without_sponsoring_and_with_four_networks(page):
    """Maya na tym nie zarabia: bez sponsoringu; gwiazdka na GitHubie i cztery serwisy z gotowym postem (Kacper, 2026-11-06)."""
    assert "sponsor" not in page.lower() and "★ Star on GitHub" in page
    assert [n for n in ("linkedin", "facebook", "instagram", "x") if f'data-net="{n}"' in page] == ["linkedin", "facebook", "instagram", "x"]
    assert "I really like it, so I'm sharing it with you" in page and "x.com/intent/tweet" in page


def test_terms_page_linked_from_footer_and_covers_key_points():
    """Stopka prowadzi do "Terms & Privacy" (zamiast "Security"); strona zawiera ustalone punkty: użytek niekomercyjny, kod
    pisany z pomocą AI, kontrybucje, prywatność (wszystko lokalnie), komponenty zewnętrzne, zawodność i weryfikacja."""
    page = (WEB / "index.html").read_text(encoding="utf-8")
    footer = page.split("<footer>", 1)[1]
    assert 'href="terms.html">Terms &amp; Privacy</a>' in footer and ">Security<" not in footer
    terms = (WEB / "terms.html").read_text(encoding="utf-8")
    for anchor in ("services", "use", "ai", "contributions", "privacy", "third-party", "reliability", "liability", "complaints", "law"):
        assert f'id="{anchor}"' in terms and f'href="#{anchor}"' in terms
    assert "non-commercial" in terms and "AI coding tools" in terms and "Always verify" in terms
    assert re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", terms) == []


GH_FUNCTION = WEB / "api" / "github.mjs"  # Funkcja Vercela z liczbą gwiazdek i forków (D-61).


def test_page_fetches_only_its_own_address(page):
    """Skrypty strony pytają tylko własny adres (np. `/api/github`), nigdy obcej domeny: przeglądarka odwiedzającego nie
    łączy się z GitHubem ani nikim innym (D-47, D-61)."""
    calls = re.findall(r"""fetch\(\s*["'`]([^"'`]+)""", page)
    assert calls and all(c.startswith("/") and not c.startswith("//") for c in calls), calls


def test_github_function_asks_only_github_and_caches_for_a_day():
    """Funkcja pyta wyłącznie API GitHuba o publiczne repo Mayi, bez tokenu, i trzyma wynik w CDN przez dobę; jedyny inny
    adres to link do profilu w wyniku."""
    src = GH_FUNCTION.read_text(encoding="utf-8")
    assert sorted(set(re.findall(r"https?://[\w.-]+", src))) == ["https://api.github.com", "https://github.com"]
    assert 'const REPO = "KacperTymkow/MAYA"' in src and "const DAY = 86400" in src and "const TOP = 10" in src
    assert "Vercel-CDN-Cache-Control" in src and "process.env" not in src


def _node(script: str) -> str:
    """Uruchamia skrypt Node (ES module) i zwraca jego wyjście; test jest pomijany, gdy Node nie jest zainstalowany."""
    node = shutil.which("node")
    if not node:
        pytest.skip("brak Node.js")
    out = subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30, check=True)
    return out.stdout.strip()


def _call_function(repo: str, contributors: str) -> dict:
    """Wywołuje funkcję z podstawionym `fetch` (bez sieci): `repo` i `contributors` to odpowiedzi GitHuba w JS
    (`{status, body}`) albo "offline". Zwraca treść odpowiedzi i nagłówek cache CDN."""
    script = f"""
const fakes = {{repo: {repo}, contributors: {contributors}}};
globalThis.fetch = async (url) => {{
  const base = "https://api.github.com/repos/KacperTymkow/MAYA";
  if (!url.startsWith(base)) throw new Error("obcy adres " + url);
  const fake = url.startsWith(base + "/contributors?") ? fakes.contributors : fakes.repo;
  if (fake === "offline") throw new TypeError("fetch failed");
  return new Response(fake.status === 204 ? null : JSON.stringify(fake.body), {{status: fake.status}});
}};
const fn = (await import({json.dumps(GH_FUNCTION.as_uri())})).default;
const res = await fn.fetch(new Request("https://example.test/api/github"));
console.log(JSON.stringify({{body: await res.json(), cache: res.headers.get("vercel-cdn-cache-control")}}));
"""
    return json.loads(_node(script))


REPO_OK = "{status: 200, body: {stargazers_count: 12, forks_count: 3}}"  # Odpowiedź GitHuba o repo (do testów funkcji).
NONE = {"stars": None, "forks": None, "contributors": None}  # Odpowiedź funkcji bez danych.


@pytest.mark.parametrize("repo, contributors, expected, cache", [
    (REPO_OK, "{status: 200, body: [{login: 'KacperTymkow', type: 'User', contributions: 92}]}",
     {"stars": 12, "forks": 3, "contributors": [{"login": "KacperTymkow", "commits": 92,
                                                  "url": "https://github.com/KacperTymkow"}]}, "max-age=86400"),
    (REPO_OK, "{status: 204}", NONE, "max-age=600"),
    ("{status: 404, body: {message: 'Not Found'}}", "{status: 404, body: {message: 'Not Found'}}", NONE, "max-age=600"),
    ("{status: 200, body: {message: 'dziwna odpowiedź'}}", "{status: 200, body: []}", NONE, "max-age=600"),
    ('"offline"', '"offline"', NONE, "max-age=600"),
])
def test_github_function_answers(repo, contributors, expected, cache):
    """Dane z GitHuba na dobę; prywatne lub puste repo, dziwna odpowiedź albo brak sieci = brak danych i ponowna próba po
    10 minutach (strona zostaje wtedy przy swoim HTML)."""
    out = _call_function(repo, contributors)
    assert out["body"] == expected and out["cache"].startswith(cache)


def test_github_function_lists_top_ten_people_without_bots():
    """Top 10 ludzi od największej liczby commitów: bez botów i bez loginów, z których nie da się zbudować bezpiecznego linku."""
    people = [f"{{login: 'user{i}', type: 'User', contributions: {i}}}" for i in range(1, 13)]
    people += ["{login: 'dependabot[bot]', type: 'Bot', contributions: 99}",
               "{login: '<img src=x>', type: 'User', contributions: 98}"]
    out = _call_function(REPO_OK, "{status: 200, body: [" + ", ".join(people) + "]}")
    got = out["body"]["contributors"]
    assert [p["login"] for p in got] == [f"user{i}" for i in range(12, 2, -1)]
    assert all(p["url"] == f"https://github.com/{p['login']}" for p in got)


def test_contributor_list_on_page_uses_text_not_html(page):
    """Lista z GitHuba jest budowana przez `textContent`, więc nick nie wstrzyknie HTML; zapasem jest lista z gita w HTML."""
    shown = page.split("function showContributors", 1)[1].split("\n}\n", 1)[0]
    assert "textContent" in shown and "innerHTML" not in shown
    assert "<!-- site:contributors -->" in page


def test_contributor_initials_from_login(page):
    """Inicjały w kółku z loginu GitHuba (bez obrazków z GitHuba, D-61)."""
    fn = "function initials" + page.split("function initials", 1)[1].split("\n}\n", 1)[0] + "\n}\n"
    script = fn + "console.log(['KacperTymkow', 'ala-nowak', 'octocat', 'x'].map(initials).join(' '));"
    assert _node(script) == "KT AN OC X"


def test_star_count_is_compact_like_github_buttons(page):
    """Liczby w nagłówku w skrócie jak na innych stronach z przyciskiem GitHuba: 950, 1.2K, 201.6K, 2.5M (bez zaokrąglania
    w górę, żeby nie pokazywać więcej, niż jest)."""
    compact = "function compact" + page.split("function compact", 1)[1].split("\n}\n", 1)[0] + "\n}\n"
    script = compact + "console.log([950, 1000, 1234, 1999, 201600, 2500000].map(compact).join(' '));"
    assert _node(script) == "950 1K 1.2K 1.9K 201.6K 2.5M"
