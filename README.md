# The Tribunal

A web application that examines one hard decision from several sides. Four language
model agents argue about it, three more judge it alone, and you see all three rulings
with their reasons. They are never merged, because the final judgment is yours.

The first case is TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?

## Status

Checkpoint, December 2026. The engine is built and tested: it loads a case, runs the 7
agents, checks their answers and logs every call. It has not yet been run with real
models. The web interface and the deployment come next.

## How a run works

1. Each advocate receives the same charge sheet and argues alone.
2. Each judge receives the charge sheet and all 4 arguments, and rules alone.
3. The result holds 3 separate rulings. A seat that failed says so and has no verdict.

## Work on it

You need [uv](https://docs.astral.sh/uv/) and Git.

```
uv sync
uv run pytest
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
| [src/tribunal/](src/tribunal/) | The engine |
| [tests/](tests/) | Tests, written from the specification |
