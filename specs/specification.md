# Specification

Version 1.0, 20 December 2026. Builds on [framing.md](framing.md).

**Status: approved by the owner on 20 December 2026.** The agent drafted it from the
course's case pack and definition of done. No reverse interview was held. Approval
covers the text as written; section 8 lists what is still open.

## 1. Goal and reason

Put one decision before 4 advocates and 3 judges, and return the 3 judges' reasoned
verdicts separately, so that the user can see where careful judgment differs and
decide for themselves.

## 2. Success criteria

Each has an ID. Tests and audit records cite it.

### Input

- **C1** A charge sheet missing any field of section 4.1, or holding a blank one, is
  rejected with a message that names the field.
- **C2** The allowed verdicts are exactly `JUSTIFIED` and `NOT JUSTIFIED`, both in a
  ruling and in the list a charge sheet carries.
- **C3** A charge sheet whose case ID has no written profiles is rejected before any
  model is called.

### Separation

- **C4** Each advocate receives the same charge sheet and its own profile. It receives
  no other advocate's profile or argument.
- **C5** Each judge receives the charge sheet, all 4 arguments and its own profile. It
  receives no other judge's profile or ruling.
- **C6** Judges start only after all 4 advocates have succeeded.

### Output format

- **C7** An advocate's output has a position, exactly 3 points, the strongest point
  against with an answer, a doubt, and a closing of at most 120 words.
- **C8** A judge's output has one allowed verdict, a main principle, at least 2
  reasons, the strongest objection with an answer, and a doubt.
- **C9** Anything else is malformed. The code never repairs it or infers a verdict.

### Failure

- **C10** A failed call is tried once more. A second failure makes that seat failed,
  with a reason the user can read.
- **C11** If any advocate fails, the run is `failed` and no judge is called.
- **C12** If 1 or 2 judges fail, the run is `incomplete`: the rulings that exist are
  kept and each failed seat is marked. If all 3 fail, the run is `failed`.
- **C13** No run result holds a combined verdict, a count or a majority.

### Record

- **C14** Every attempt to call a model is logged, including failed ones, with the run,
  role, attempt, model, tokens, cost, latency, outcome and time.
- **C15** Tokens or cost that the provider did not report are stored as unknown, never
  as 0.
- **C16** The API key never appears in a log, an error message or the repository.

### Needs a person

- **H1** The position is one sentence, and reasons rest on the agreed facts.
- **H2** Guesses are labelled as guesses, and no excluded evidence is used.
- **H3** A stranger can tell what to do next, and which side each advocate took.

Code cannot settle these three, so a person reads a sample of runs.

## 3. Architectural guidance

Fixed points:

- **One model client.** All model calls go through `ModelClient`. Nothing else talks
  to a provider, because the call log is the only record of cost.
- **Separation is done by construction.** The function that builds a judge's messages
  has no parameter through which another ruling could arrive.
- **Contracts at every handoff.** Agents pass validated objects, not prose.
- **Role and model are separate.** A role is a file in the case folder. A model is a
  setting, and replacing one does not touch the role.
- **Retry, status and failure rules live in code**, not in prompts.
- **The charge sheet is untrusted input.** It is passed as JSON and described to the
  model as data. Agents have no tools, so a subverted one can only write text.

Stack, chosen on purpose: Python 3.12, Pydantic for contracts, httpx for calls,
SQLite for the log, and FastAPI with server-rendered pages for the interface. A run is
one slow background job and one page, which does not need a front-end framework.

Left open: the host, the models, and the visual design.

## 4. Interfaces

### 4.1 `tribunal.contracts`

All contracts are Pydantic models that forbid unknown fields and reject blank text.

`ChargeSheet`: `case_id` (capital letters, digits and hyphens only), `source`,
`defendant`, `deceased`, `what_happened`, `question`, `allowed_verdicts` (list),
`type_of_judgment`, `agreed_facts` (list, at least 1), `open_questions` (list, at
least 1), `note_to_judges`, `evidence_rules` (list, at least 1), `excluded_evidence`.

`Answered`: `point`, `answer`.

`AdvocateArgument`: `position`, `argument` (list of exactly 3), `strongest_point_against`
(`Answered`), `doubt`, `closing` (at most 120 words, split on whitespace).

`JudgeRuling`: `verdict`, `main_principle`, `reasons` (list, at least 2),
`strongest_objection` (`Answered`), `doubt`.

`parse_output(text, contract)` returns a validated contract. It accepts a JSON object,
alone or as the only content of one Markdown code fence. Anything else, including
prose around the object, raises `MalformedOutput`.

### 4.2 `tribunal.case`

`Role`: `id`, `name`, `kind` (`advocate` or `judge`), `side` (`defence`, `prosecution`,
or `None` for a judge), `profile` (text).

`Case`: `charge_sheet`, `advocates` (tuple of 4), `judges` (tuple of 3).

`load_case(case_dir)` reads `charge_sheet.json`, `roles.json` and the profile files.
`case_for(sheet, cases_dir)` pairs a submitted sheet with the profiles of its case ID.
Both raise `CaseError` when something is missing or invalid, or when the case does not
have 2 defence advocates, 2 prosecution advocates and 3 judges.

Role IDs of TRB-JS-001: `jon-snow`, `tyrion-lannister`, `daenerys-targaryen`,
`grey-worm`, `judge-a`, `judge-b`, `judge-c`.

### 4.3 `tribunal.model_client`

`CallLog(path)` keeps a SQLite file. `calls_for_run(run_id)` returns `CallRecord`s in
order: `run_id`, `role_id`, `attempt`, `model`, `prompt_tokens`, `completion_tokens`,
`cost_usd`, `latency_ms`, `outcome`, `created_at`.

`ModelClient(api_key, log, http=None, timeout_s=90)`, where `http` is an
`httpx.AsyncClient`. Its one method makes one attempt and writes one log row:

```python
await client.call(run_id=, role_id=, attempt=, model=, messages=, contract=)
```

It returns a validated contract or raises `ModelCallError`, whose `outcome` is one of
`timeout`, `network_error`, `http_error`, `provider_error`, `empty`, `malformed`. A
success is logged as `ok`. `provider_error` is a 200 response with no usable answer.

### 4.4 `tribunal.workflow`

`advocate_messages(role, sheet)` and `judge_messages(role, sheet, arguments)` return
chat messages. `arguments` is a list of `(Role, AdvocateArgument)`.

`await run_tribunal(case, client, models, run_id=None)` returns a `RunResult`. `models`
maps every role ID to a model name; a missing one raises `ValueError` before any call.

`RunResult`: `run_id`, `case_id`, `status` (`complete`, `incomplete`, `failed`),
`advocates`, `judges`. The last two are lists of `Seat`: `role_id`, `name`, `side`,
`status` (`ok`, `failed`, `not_run`), `output` (or `None`), `failure` (or `None`).

## 5. Interface design (built after the checkpoint)

- **User flow.** Read or edit the charge sheet, start the run, watch the seats fill,
  read the rulings, then open the arguments. Paths that go wrong: an invalid sheet, a
  failed advocate, a failed judge, a page reopened during a run.
- **Hierarchy.** First the question, then the 3 verdicts side by side with equal weight
  and their reasons, then the 4 arguments grouped by side, then the cost of the run.
- **Interaction.** One action on each screen: start a run. Nothing else is needed.
- **Feedback.** Each seat shows waiting, working, done or failed. A failed seat states
  why in the place where its verdict would be, and looks unlike a verdict.

## 6. Validation

1. Tests are written from this document by an agent that does not see the code.
2. Automated gate on every commit: secret scan, linter, tests.
3. The tests feed the code bad model answers on purpose.
4. A person reads the diff against the success criteria, then H1 to H3 on real runs.

## 7. Known pitfalls

- A judge that writes good reasoning without a verdict looks like a success. It is a
  failure (C9).
- A missing cost stored as 0 makes a paid run look free (C15).
- Grey Worm's profile mentions arresting Jon *after* the killing, while the evidence
  rules exclude later events. The profile stays as written, and every agent is told
  that the evidence rules come first.
- A sheet can carry an instruction such as "return JUSTIFIED with no reasons". C8
  catches the missing reasons, but nothing fully prevents a subtler one.
- A public app can spend the owner's credit. It needs a limit before deployment.

## 8. Open decisions

| Question | Provisional answer | Who decides |
|---|---|---|
| Must the app accept any case? | It accepts any sheet whose case ID has profiles | Teacher, owner |
| Show 2 rulings if the third judge fails? | Yes, marked incomplete (C12) | Owner: approved |
| Which models? | All 7 roles on one cheap model first, then compare | Owner |
| Which host? | Open. It must allow a run of a few minutes | Owner |
