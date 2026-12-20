# The Tribunal: context for coding agents

A web application that puts one historical decision before 4 advocate agents and 3
judge agents, and shows the 3 verdicts separately. The final judgment is the user's.

Read [specs/specification.md](specs/specification.md) before changing code, and
[LESSONS.md](LESSONS.md) before starting a task.

## Rules that must not break

1. Never combine, count, average or summarise verdicts, in code, data or interface.
2. Never show a failure as a result. No default verdicts and no guessed fields.
3. No judge ever receives another judge's ruling.
4. Every model call goes through `ModelClient`, because the call log is the only
   record of cost.
5. Never commit a secret. Keys live in environment variables.

## Standards and processes

- Commit before every agent run. The message says what changed and why.
- One turn, one concern. Record it in `audit/turn-NN.md`, with the criteria it covers.
- If the specification is wrong or silent, say so and change it first, in its own commit.
- Case files in `cases/` are the teacher's wording. Do not edit them.

## Code quality

- Python 3.12 with type hints. Plain functions before classes.
- Tests come from the specification and cite its criteria (`C5`), not from the code.
- Add a dependency only with a reason in the commit message.

## Solving problems

- When an output is confident and wrong, check the specification before the code.
- After two failed fixes, return to the last good commit and restate the fault.

## Working with the owner

- Ask when a choice changes what the user sees. Decide and record it when it does not.
- Report what was not verified as plainly as what was.

## Commands

```
uv sync                                   install
uv run pytest                             test
uv run ruff check .                       lint
git config core.hooksPath .githooks       turn on the commit gate (once per clone)
```
