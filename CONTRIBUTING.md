# Contributing to Maya

Thank you for helping. Maya is a personal, non-commercial project; contributions of any size are welcome: code, new document
types, translations, documentation, bug reports and ideas.

## Before you open a pull request

- Run the quality gate: `uv run python scripts/check.py --audit` (dependencies, tests, docstrings, security, personal data, documentation).
- Use only made-up data in tests and fixtures: e-mail addresses in reserved domains (`example.com`, `*.example`), no real
  PESEL or account numbers. The gate rejects a PESEL or an account number with a valid checksum and any other e-mail domain.
- Never include real personal documents, passwords, keys or tokens.
- Keep changes small and describe what problem they solve.

## Terms for contributions

Contributions are voluntary and unpaid. By submitting a contribution (for example a pull request), you confirm that it is
your own work or that you have the right to submit it, and you grant the maintainer, Kacper Tymków, a free, non-exclusive,
worldwide, perpetual and irrevocable licence to use, copy, modify, distribute, sublicense and relicense the contribution, in
whole or in part, as part of Maya or any related project, in all fields of use. You keep the copyright in your contribution.

Contributors remain credited in the repository history, and the most active contributors are listed on the website. The full
terms of use and privacy policy are on the website (`web/terms.html`).

## Security issues

Please report vulnerabilities privately through GitHub's private vulnerability reporting, not in a public issue.
