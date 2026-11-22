// Dane z GitHuba dla strony Mayi (D-61): gwiazdki i forki przy przycisku "GitHub" oraz 10 kontrybutorów z największą
// liczbą commitów (nick, liczba commitów, link do profilu) w sekcji "Top contributors".
// GitHuba pyta serwer Vercela, nie przeglądarka odwiedzającego: strona dalej niczego nie ładuje z zewnątrz (D-47),
// a GitHub nie dostaje adresów IP odwiedzających. Wynik leży w cache CDN Vercela przez dobę, więc GitHub dostaje
// najwyżej kilka zapytań dziennie. Bez tokenu: publiczne dane repo nie wymagają logowania.

const REPO = "KacperTymkow/MAYA"; // Repozytorium, którego dane pokazuje strona.
const API = `https://api.github.com/repos/${REPO}`; // Adres repo w API GitHuba.
const TOP = 10; // Ilu kontrybutorów pokazuje strona.
const DAY = 86400; // Doba w sekundach: tyle CDN Vercela trzyma dane, zanim zapyta GitHuba ponownie.
const RETRY = 600; // Po błędzie (repo prywatne, limit API GitHuba) następna próba po 10 minutach, a nie po dobie.
const TIMEOUT_MS = 5000; // Najdłuższe czekanie na GitHuba; dłużej strona zostaje przy danych z HTML.
const LOGIN = /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$/; // Poprawny login GitHuba (z niego budujemy link do profilu).
const EMPTY = { stars: null, forks: null, contributors: null }; // Odpowiedź bez danych: strona zostaje przy swoim HTML.

/** Odpowiedź JSON z czasem życia w cache CDN (`seconds`) i krótkim cache przeglądarki. */
function reply(body, seconds) {
  return Response.json(body, {
    headers: {
      "Vercel-CDN-Cache-Control": `max-age=${seconds}, stale-while-revalidate=${DAY}`,
      "Cache-Control": "public, max-age=600",
    },
  });
}

/** JSON z API GitHuba albo null (błąd HTTP, pusta odpowiedź 204 pustego repo). */
async function github(path) {
  const res = await fetch(API + path, {
    headers: { Accept: "application/vnd.github+json", "User-Agent": "maya-site" },
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  return res.status === 200 ? res.json() : null;
}

/** Ludzie (bez botów) z poprawnym loginem i liczbą commitów: `{login, commits, url}`, najwyżej TOP, od największej liczby. */
function people(list) {
  return list
    .filter(p => p && p.type === "User" && typeof p.login === "string" && LOGIN.test(p.login) && Number.isInteger(p.contributions))
    .sort((a, b) => b.contributions - a.contributions)
    .slice(0, TOP)
    .map(p => ({ login: p.login, commits: p.contributions, url: `https://github.com/${p.login}` }));
}

export default {
  /** `{stars, forks, contributors}` z API GitHuba; gdy GitHub nie odpowie, same null (strona zostaje przy swoim HTML). */
  async fetch() {
    try {
      const [repo, list] = await Promise.all([github(""), github(`/contributors?per_page=${TOP + 5}`)]);
      if (repo && Number.isInteger(repo.stargazers_count) && Number.isInteger(repo.forks_count) && Array.isArray(list)) {
        return reply({ stars: repo.stargazers_count, forks: repo.forks_count, contributors: people(list) }, DAY);
      }
    } catch {
      // Brak sieci albo przekroczony czas: niżej odpowiedź bez danych.
    }
    return reply(EMPTY, RETRY);
  },
};
