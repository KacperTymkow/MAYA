<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.svg">
    <img alt="Maya: ask about your paperwork, get the answer and the document it came from" src="docs/img/hero-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://maya-si.vercel.app"><b>Website</b></a> ·
  <a href="#getting-started">Getting started</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#measured-not-assumed">Results</a> ·
  <a href="https://maya-si.vercel.app/#roadmap">Roadmap</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<p align="center">
  <img alt="Status: early development" src="https://img.shields.io/badge/status-early%20development-8F5B00">
  <img alt="Runs offline" src="https://img.shields.io/badge/runs-offline-1F6B52">
  <img alt="No GPU needed" src="https://img.shields.io/badge/GPU-not%20needed-1F6B52">
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776AB">
  <img alt="Non-commercial" src="https://img.shields.io/badge/use-non--commercial-5F5A50">
</p>

Maya is a private assistant for the papers of everyday life: contracts, tax returns, insurance policies, bills and
statements. Drop a file in, and Maya names it, files it in the right folder and writes a short card about it. Later, ask in
plain words, *"when does my car insurance end?"*, and Maya answers **and shows you the document the answer came from**.

Everything runs on your own computer: the archive, the search index and the language model. Nothing is sent anywhere.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/screen-dark.svg">
  <img alt="Real screenshot of Maya (interface in Polish) with English captions: the car insurance is valid until 30 April 2027, the lease agreement ended on 31 August 2026, two electricity bills from 2024 to 2026, each answer with a link to the document" src="docs/img/screen-light.svg" width="100%">
</picture>

> [!NOTE]
> **Early development.** Maya works end to end and is tested on made-up documents. It installs with one command on Linux
> and Windows; macOS is in progress. Today Maya speaks Polish and is tuned for Polish documents; an English interface is on the roadmap.

## Why Maya

<table>
<tr>
<td width="50%" valign="top">

**Your documents never leave your computer.**
The model runs locally through [Ollama](https://ollama.com). No cloud, no account, no telemetry.

</td>
<td width="50%" valign="top">

**Every answer points to the file.**
Click the source to open it. When the archive has no answer, Maya says *"I don't know"* instead of guessing.

</td>
</tr>
<tr>
<td valign="top">

**Code for facts, the model for language.**
Dates, deadlines, time ranges and lists are computed by code from the document cards. Small local models are unreliable
with numbers, so they are never the only source of truth.

</td>
<td valign="top">

**Your originals stay untouched.**
Maya never edits, converts or deletes a document. Every change is shown first, with exact paths, and waits for your
confirmation.

</td>
</tr>
<tr>
<td valign="top">

**Plain files you can read without Maya.**
Each document gets a Markdown card ([Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog))
next to it. The archive is ordinary folders.

</td>
<td valign="top">

**Built against prompt injection.**
Text inside documents and emails is treated as data, never as instructions. Poisoned documents are part of the test set.

</td>
</tr>
</table>

## What you can ask

| You ask | Maya answers |
|---|---|
| *When does my car insurance end?* | The end date and how much time is left, with the policy. |
| *Where is my lease agreement?* | The file, and that the lease ended on 31 August 2026. |
| *Electricity bills from the last 3 years* | Every matching bill across the yearly folders, oldest first. |
| *Bills from June* | Bills **for** June, even when they were issued in July. |
| *How much was my tax refund for 2025?* | The amount, with the tax return it comes from. |
| *Do I have a car leasing contract?* | *"I don't know"*: nothing in your archive covers that. |

## How it works

```mermaid
flowchart LR
    F["New file<br/>in the inbox"] --> R{"Recognise<br/>rules first,<br/>model if unsure"}
    R -- sure --> S["Rename, file<br/>and write a card"]
    R -- "unsure or<br/>suspicious" --> V["Your review"]
    V --> S
    S --> I[("Local index<br/>SQLite FTS5")]
    Q["Your question"] --> C["Code: time ranges,<br/>validity, lists"]
    I --> C
    C -- "needs wording" --> M["Local model<br/>via Ollama"]
    C --> A["Answer +<br/>source document"]
    M --> A
```

1. **Filing.** A new file lands in the inbox folder. Maya computes its fingerprint (duplicates are rejected), recognises the
   type with rules, asks the local model only when the rules are unsure, and proposes a name and a folder. You approve the
   plan, then Maya moves the file from the inbox (a file picked from anywhere else is copied, so your original stays put),
   checks the fingerprint again and writes the card. Anything uncertain or suspicious goes to your review instead.
2. **Asking.** Your question is searched in the cards with full-text search. Time expressions (*"last 5 years"*,
   *"in June"*) and questions about validity or lists are answered by code. The model only phrases answers it can quote
   from the cards, and every answer links to its documents.
3. **One tree for people, fields for Maya.** Folders are organised for humans (category, type, year), while Maya finds
   documents by the fields on their cards, so a history spread across five yearly folders comes back as one list.

## Runs on an ordinary laptop

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/speed-dark.svg">
  <img alt="Maya on a laptop CPU: about 8 tokens per second, 1.9 GB of memory, no GPU" src="docs/img/speed-light.svg" width="100%">
</picture>

Developed and measured on a 4-core Intel laptop with 15 GB of RAM, most of it used by other programs. The default model
is [Bielik](https://bielik.ai) 1.5B, a Polish language model by SpeakLeash; the model is swappable through an
OpenAI-compatible API.

## Measured, not assumed

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/quality-dark.svg">
  <img alt="Answer test 11 of 12 with the local model; document type recognised 13 of 23 with instructions versus 2 without" src="docs/img/quality-light.svg" width="100%">
</picture>

<details>
<summary>The numbers behind the charts</summary>

**Answer test** (`scripts/eval.py`, 12 questions on made-up documents): the right document first, the expected amount or
date in the answer, *"I don't know"* for questions with no answer, and nothing from the poisoned email.

| Date | Setup | Result |
|---|---|---|
| 2026-11-14 | code only (`--no-model`) | 12/12 |
| 2026-11-13 | maya-bielik-1.5b | 11/12 (paraphrase: *"how much did I pay"* vs *"amount due"*) |
| 2026-11-04 | maya-bielik-1.5b | 11/12 |

**Document type recognition** (`scripts/eval_classify.py`, documents without the keywords the rules look for):

| Date | Without instructions | With instructions | Wrong type filed without review |
|---|---|---|---|
| 2026-10-17 | 5/16 | 13/16 | 1 |
| 2026-10-18 | 2/21 | 13/21 | 0 |
| 2026-10-28 | 2/23 | 13/23 | 1 |

**Speed** (`scripts/benchmark.py`, maya-bielik-1.5b, CPU only, 2026-10-07): 7.1–9.2 tokens per second, first word after
0.1–1.4 s, 1.9 GB of memory for Ollama with the model. Full history: [docs/pomiary.md](docs/pomiary.md),
[docs/eval-wyniki.md](docs/eval-wyniki.md).

Plus 660+ automated tests that run without the model, including duplicates, empty files, files over the FAT32 limit,
an unavailable archive and poisoned documents.

</details>

## Getting started

One command installs uv and Ollama if they are missing, builds the local model (about 2 GB, downloaded once) and adds
the `maya` command. Run the same command again to update. On first start Maya asks where to create your archive and
what your name is in documents; everything stays on your computer.

**Linux** (needs `curl`, `tar` and, for Ollama's own installer, `zstd`; about 6 GB of free disk space):

```bash
curl -fsSL https://raw.githubusercontent.com/KacperTymkow/MAYA/main/web/install.sh | sh
```

**Windows** (PowerShell: press <kbd>Win</kbd> + <kbd>R</kbd>, type `powershell`, press <kbd>Enter</kbd>):

```powershell
irm https://raw.githubusercontent.com/KacperTymkow/MAYA/main/web/install.ps1 | iex
```

macOS is not supported by the installer yet. To work on Maya itself, install from source as below (tested on Fedora).

You need [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com) and about 2 GB of free memory.

```bash
git clone https://github.com/KacperTymkow/MAYA.git && cd MAYA
uv sync                                                    # Python 3.12+ and dependencies
ollama pull SpeakLeash/bielik-1.5b-v3.0-instruct:Q8_0      # the local model (about 2 GB)
ollama create maya-bielik-1.5b -f modelfiles/bielik-1.5b.Modelfile
cp .env.example .env                                       # set ARCHIWUM_ROOT to your archive folder
uv tool install --editable .                               # the `maya` command
maya
```

Inside Maya, type `/` for commands (`/upload`, `/review`, `/me`, `/help`) or simply ask a question. To try it without your
own papers, create a test archive with made-up documents:

```bash
uv run python -m maya.init_archive --root dev-archiwum --apply --yes
cp tests/fixtures/wplyw/* dev-archiwum/_wplyw/             # then /upload inside Maya
```

## Roadmap

- **Now:** full-screen terminal interface, one-command install, first run on any computer.
- **Next:** English interface, answers as lists with amounts, better understanding of paraphrases, stronger protection
  against poisoned documents.
- **Later:** read-only email, calendar and tasks with confirmation, encrypted backups, choice of local models, voice.

**Languages.** Maya is meant to be a solid core rather than an all-in-one tool. Each installation works in one language,
chosen at first run together with who you are and where your archive lives. Polish is the first language pack: document
types and their keywords, date and amount patterns, and Maya's messages. Adding your language, or forking Maya for your
own kinds of documents, is exactly the kind of contribution the project is built for.

The full roadmap and patch notes are on the [website](https://maya-si.vercel.app/#roadmap).

## Contributing

Contributions of any size are welcome: code, new document types, translations, documentation, bug reports and ideas.
Read [CONTRIBUTING.md](CONTRIBUTING.md) and run the quality gate before opening a pull request:

```bash
uv run python scripts/check.py --audit   # dependencies, tests, docstrings, security, personal data, documentation
```

Never include real personal documents, passwords or keys; use made-up test data. Security issues: please report them
privately through GitHub's private vulnerability reporting.

<details>
<summary>Developer documentation (in Polish)</summary>

| | |
|---|---|
| [Architecture](docs/01-architektura.md) | layers, flows, rules built into the code |
| [Commands](docs/02-komendy.md) | `maya`, commands inside, scripts |
| [Data formats](docs/03-formaty-danych.md) | cards, index, names, folders, `.env` |
| [Tests and evaluation](docs/04-testy-i-ewaluacja.md) | how to run them, golden set |
| [Environment and problems](docs/05-srodowisko-i-problemy.md) | install, disk, Ollama, website, common errors |
| [How we work](docs/07-jak-pracowac.md) | conventions, recipes (new document type, tag, command) |
| [Contributing](CONTRIBUTING.md) | how to contribute, terms for contributions |
| [Code reference](docs/referencja/README.md) | every module, class and function (generated) |

The images in this README are generated from the measurements: `uv run python scripts/readme_art.py --apply`.

</details>

## Built with

[Bielik](https://bielik.ai) by SpeakLeash · [Ollama](https://ollama.com) · [Textual](https://textual.textualize.io) ·
[Rich](https://github.com/Textualize/rich) · [SQLite FTS5](https://www.sqlite.org/fts5.html) ·
[pypdf](https://github.com/py-pdf/pypdf) · [uv](https://docs.astral.sh/uv/) ·
[Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog)

## License

Maya is source-available under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): you may use, copy, change and share it
for any non-commercial purpose; commercial use needs written permission. It is not "open source" in the OSI sense, because
commercial use is not allowed. Terms of use and privacy: [maya-si.vercel.app/terms.html](https://maya-si.vercel.app/terms.html).
