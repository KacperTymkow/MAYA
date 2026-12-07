# Changelog

Notable changes to Maya, newest first. Each entry is one of: Added, Changed, Fixed, Security, Removed.
This file is the source of the patch notes on the website (`uv run python scripts/site.py --apply`).
Maya has no numbered release yet; until the first one, entries are grouped by date.


## 2026-12-07

### Added
- First start guides a new user: Maya offers to create the archive in the Documents folder (or another folder of your choice), sets up its folders, and then asks for your name as it appears in documents, so it knows which party of a contract or bill is you. It says plainly that everything stays on your computer.
- A test guards the privacy promise: only the language-model client may use the network, and the default model runs on your own computer.

### Changed
- Maya installs with one command on Linux and Windows: the repository is public, and the website and README show working install commands. macOS is still in progress.

### Fixed
- Dialogs (file review, folder picker, upload plan, file selection) keep their buttons visible in any terminal size. In a terminal shorter than about 35 lines the buttons used to fall off the screen, so a file in review could not be confirmed. The content now scrolls and the buttons stay pinned at the bottom.

### Security
- The quality gate (`scripts/check.py`, also run on every pull request) rejects personal data in the repository: a PESEL or a bank account number with a valid checksum and any e-mail address outside the reserved example domains. Made-up test values are listed explicitly. A maintainer can add a local, untracked list of real values (address, counterparties, document numbers) that must never appear in the code.

## 2026-11-22

### Added
- One-command installer for Linux (`install.sh`, served by the website): installs uv and Ollama if they are missing, builds the local model, installs the `maya` command and checks that it starts. Running it again updates Maya. It will be switched on on the website once the repository is public, because it downloads Maya from there. It stops with a clear message when `curl`, `tar` or `zstd` is missing, or when the disk is too small.

### Fixed
- The Linux installer adds the `maya` command to the PATH of new terminals also when uv was installed earlier by the system's package manager.
- `maya --help` no longer crashes on Windows when its output is redirected (Polish letters outside the cp1252 code page).
- The installer uses the dependency versions from `uv.lock`, the ones that are tested and audited, instead of the newest available.
- A regular (not editable) installation now includes the document-type map and tag vocabulary (`skille/`); before, `maya` failed to start unless it was installed from a clone of the repository.

## 2026-11-19

### Changed
- Maya is now licensed under the [PolyForm Noncommercial License 1.0.0](https://github.com/KacperTymkow/MAYA/blob/main/LICENSE.md): free to use, change and share for any non-commercial purpose. The website and README call it source-available, not open source, because commercial use is not allowed.
- Maya no longer has any archive location built in: it uses the folder chosen with `/path`, or a list of places to try in order (`ARCHIWUM_KANDYDACI`, for example the same drive over the network or USB). Without either, it asks you to point it to your archive with `/path`.

### Fixed
- Refreshing the archive's `index.md` files (`python -m maya.okf refresh`) now also updates folders that only hold other folders, so after documents are removed they no longer list empty folders or show wrong counts.

## 2026-11-06

### Added
- Commands and their descriptions are now in English (`/upload`, `/check`, `/review`, `/me`, `/mode`, `/path`, `/status`, `/help`, `/theme`, `/clear`, `/index`, `/okf`, `/exit`); the earlier Polish names still work.
- Website with install commands for Linux, macOS and Windows (the installers themselves are in progress), roadmap, patch notes, a feedback form and the list of contributors.
- Questions like "where is my tax return?" or "show my electricity bills" are answered by code with a list of matching documents, without waiting for the model.

### Changed
- New look: "Maya green" (mint on a graphite interface, deep archive green on the light website) and a new logo of four diamonds forming one.
- Typing `/` opens a list of commands with an explanation, an example and the current setting for each; you can search by what you want to do, not only by command name.
- After checking a file, "Fix and upload" opens its recognised fields (type, other party, date, tax year) for correction before anything is saved.
- `/path` shows where your archive is and lets you point Maya to it (for example a USB drive); Maya remembers the choice and can set up a new archive in an empty folder.
- `/theme` opens a list of colour themes with a live preview: moving through the list recolours Maya immediately.
- The terminal interface has five colour themes (Ctrl+T) and shows the logo instead of the large MAYA lettering; while searching, a light moves across four tiles.
- When the model cannot find the answer inside the documents, Maya says so and still points to the closest documents.
- Review of uncertain documents explains the reason in plain words and starts on Maya's best guess for the document type.

### Fixed
- Review no longer accepts the archive owner as the other party of a document.

### Removed
- The separate demo archive and its generated PDFs: demos now run on the regular test archive.

## 2026-11-05

### Added
- Full-screen terminal interface (`maya --tui`): chat bubbles, colour themes, command palette, clickable sources.
- Command menu after `/` and file navigation after `@`, upload with a folder picker, a plan to approve and an explicit "Save".

## 2026-11-04

### Added
- Questions about validity ("when does my internet contract end?") are answered by code from the document card, in natural language: date, time left, yes or no.
- Search narrows results by the categories named in the question, so an unrelated document is no longer offered as an answer.

### Fixed
- Two documents with the same date and party no longer overwrite each other: the second gets a `-2` suffix.

## 2026-10-28

### Added
- One map of document types (contracts, tax forms, policies, bills, purchases, subscriptions): folders, names, tags and recognition rules in a single file.
- Quality gate before every commit: dependencies, tests, docstrings, security scan, documentation and a vulnerability audit.

### Security
- Updated the PDF reader and certificate bundle to versions without known vulnerabilities.

## 2026-10-18

### Added
- Reading PDF files, with memory limits and masking of identifiers in previews.
- Owner profile: Maya knows which party of a document is you, so the other party becomes the counterparty.
- Document cards in the Open Knowledge Format, with tags from a closed vocabulary.
- Detection of instructions hidden in document content: such documents go to manual review instead of being filed.

## 2026-10-17

### Added
- First end-to-end version: incoming file, card, full-text index, question with the source file.
- Interactive command line with upload, review and conversation modes.

## 2026-10-08

### Added
- Project skeleton: local language model client, conversation loop and performance benchmark on a laptop CPU.
