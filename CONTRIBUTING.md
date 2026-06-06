# Contributing to LLM Conductor

Thanks for your interest in LLM Conductor!

## ⚠️ Contribution policy — please read first

LLM Conductor is **dual-licensed**: AGPL-3.0-or-later plus a separate commercial license
(see [`LICENSING.md`](./LICENSING.md)). For that model to work, the project must be able to
relicense all contributed code — including under the commercial license.

**External contributions cannot be merged until a Contributor License Agreement (CLA) is in
place.** The CLA process is not set up yet, so for now:

- Please **open an issue to discuss** before writing code.
- Unsolicited pull requests **cannot be merged** until the CLA exists and you've signed it.

This protects both you and the project. (CLA setup is tracked as an open issue.)

## Development setup

```bash
uv sync                # install dependencies (incl. dev tools)
uv run task hooks      # install the git pre-commit hooks
uv run task up-build   # start the dev stack (Docker)
```

## Before you push

```bash
uv run task check      # ruff lint + format check + ty type check + tests
```

- **Lint/format:** Ruff — `uv run task fix` auto-fixes.
- **Types:** ty — `uv run task typecheck`.
- **Tests:** pytest. Mirror the `src/` layout under `tests/`: a module at
  `src/<pkg>/<name>.py` is tested by `tests/<category>/<pkg>/test_<name>.py`
  (categories: `unit`, `functional`, `integration`, `performance`).
- **Docstrings:** Google style.

CI (GitHub Actions) runs the same checks plus a Docker image build on every push and PR.
