# The Tribunal

A web application that examines one hard decision from several sides. Four language
model agents argue about it, three more judge it alone, and you see all three rulings
with their reasons. They are never merged, because the final judgment is yours.

The first case is TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?

## Status

December 2026. The engine and the web page are built and tested: a run streams seat by
seat into the page, and failures are shown as failures. Real hearings with paid
models from 5 makers have completed, and the app is live at
https://tribunal-weld.vercel.app/, where a hearing takes about 30 seconds and costs
under 1 US cent. See [audit/turn-08.md](audit/turn-08.md).

## How a run works

1. Each advocate receives the same charge sheet and argues alone.
2. Each judge receives the charge sheet and all 4 arguments, and rules alone.
3. The page shows the 3 rulings side by side. They are never combined. A seat that
   failed says why, and has no verdict.
4. The page shows what the run cost, read from the log of every model call.

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and Git.

```
uv sync
cp .env.example .env          then fill in the key and a model
uv run --env-file .env uvicorn app:app --reload
```

Open http://127.0.0.1:8000. Without a key, the page loads but refuses to run, and says
which setting is missing.

## Deploy on Vercel

1. On vercel.com, add a new project and import this repository. Vercel detects FastAPI
   from `pyproject.toml` and loads `app.py`.
2. Add the environment variables `OPENROUTER_API_KEY` and `TRIBUNAL_MODEL`. To give
   one role its own model, add `TRIBUNAL_MODEL_<ROLE>`, for example
   `TRIBUNAL_MODEL_JUDGE_A`. Vercel can import them all from a filled-in `.env`.
3. Set a credit limit on the OpenRouter key. The page is public, and the limit of
   2 runs at once (`TRIBUNAL_MAX_RUNS`) holds only within one server instance.

A run must finish within Vercel's 5-minute limit, so it stops at 270 seconds, and each
model call at 120. A seat that runs out of time is shown as failed. Free models are often
refused or too slow for this. Vercel keeps no files, so past runs are not stored.

## Work on it

```
uv run pytest
uv run ruff check .
git config core.hooksPath .githooks
```

The last command turns on the commit gate: a secret scan, the linter and the tests.

## Where things are

| Path | What it holds |
|---|---|
| [specs/](specs/) | Framing and specification |
| [AGENTS.md](AGENTS.md) | Context file for the coding agent |
| [LESSONS.md](LESSONS.md) | Rules learned from corrections |
| [audit/](audit/) | One record per turn: intent, decisions, checks, what is unverified |
| [cases/](cases/) | The case and the 7 role profiles |
| [src/tribunal/](src/tribunal/) | The engine, and the web app in `web.py` and `static/` |
| [tests/](tests/) | Tests, written from the specification |
