# Specification

Version 1.3, 25 December 2026. Builds on [framing.md](framing.md).

**Status: approved by the owner on 20 December 2026.** The agent drafted it from the
course's case pack and definition of done. No reverse interview was held. Approval
covers the text as written; section 8 lists what is still open. Version 1.1 adds the
interface and deployment criteria (C17 to C23), after the owner chose Vercel on 23
December. Version 1.2 adds the 2 versions the teacher asked for on 24 December (C25 to
C27), and moves the choice of models from the environment to `models.json` (C23). Version 1.3
adds the throne-hall design the owner asked for on 25 December (C28 to C30).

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
  against with an answer, a doubt, and a closing of at most 120 words. Models count
  words badly, so the message asks for about 90.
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

### Interface and deployment

- **C17** Every text a model wrote reaches the page as text, never as markup.
- **C18** A submitted sheet that fails C1 or C3 gets an error that names the problem,
  and no model is called.
- **C19** The page shows each seat as waiting, working, done or failed, and each
  seat appears as soon as it is final.
- **C20** The 3 rulings appear side by side with equal weight. The page shows nothing
  that counts, ranks or combines them.
- **C21** Each run shows its budget: the model, calls and tokens per role, and the
  total cost. If any call's cost is unknown, the total is shown as unknown, not as a
  partial sum.
- **C22** A run fits Vercel's 5-minute limit. The whole run has 270 seconds. A call
  waits at most 120 seconds in all, including time in which the provider keeps the
  connection open without an answer, and never longer than the run has left. A call cut
  short fails as `timeout`. No attempt starts with less than 10 seconds left, and a seat
  that ran out of time fails and says so.
- **C23** Without an API key, the app says it is not configured, and no run starts.
- **C24** One server instance runs at most `TRIBUNAL_MAX_RUNS` runs at a time (2 by
  default). A run beyond that is refused with `429` and `{"error": ...}`, and no model
  is called. The real limit on spending is the credit limit set on the key itself.

### Two versions

- **C25** The user chooses a version before each run. In version 1 the same model plays
  all 7 seats. In version 2 each seat is played by a different model. The case, the
  profiles, the messages, the output formats and the limits are the same in both.
- **C26** `models.json` is the only place that names models. If it leaves a seat without a
  model, or version 2 uses one model twice, the app does not start.
- **C27** The page names both versions and their models before a run. A run states its
  version and names the model in each seat, and keeps saying so if the user then selects
  the other version.

### The throne hall

- **C28** The 3D scene is decoration. Without WebGL, or if the scene fails to load, every
  text, control and result on the page still works and can be read.
- **C29** No colour, size, light or motion depends on which verdict a judge gave, and the 3
  judges look the same apart from their emblem. The scene shows only whether a seat is
  waiting, working, done or failed.
- **C30** A reader who asks their system for reduced motion gets a still scene and no
  moving elements. The scene stops drawing when the page is hidden. A machine too slow to
  animate it gets the still scene as well.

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

Left open: the host and the models.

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

`ModelClient(api_key, log, http=None, timeout_s=120)`, where `http` is an
`httpx.AsyncClient`. Its one method makes one attempt and writes one log row:

```python
await client.call(run_id=, role_id=, attempt=, model=, messages=, contract=, timeout_s=None)
```

The call waits at most the smaller of the two `timeout_s` values, in all (C22).

It returns a validated contract or raises `ModelCallError`, whose `outcome` is one of
`timeout`, `network_error`, `http_error`, `provider_error`, `empty`, `malformed`. A
success is logged as `ok`. `provider_error` is a 200 response with no usable answer.

### 4.4 `tribunal.workflow`

`advocate_messages(role, sheet)` and `judge_messages(role, sheet, arguments)` return
chat messages. `arguments` is a list of `(Role, AdvocateArgument)`.

`await run_tribunal(case, client, models, run_id=None, on_seat=None, time_limit_s=270)`
returns a `RunResult`. Each call receives the time the run has left as `timeout_s`. If `on_seat` is given, it is awaited once with each `Seat` as soon as that
seat is final, including seats that end as `not_run`. `models`
maps every role ID to a model name; a missing one raises `ValueError` before any call.

`RunResult`: `run_id`, `case_id`, `status` (`complete`, `incomplete`, `failed`),
`advocates`, `judges`. The last two are lists of `Seat`: `role_id`, `name`, `side`,
`status` (`ok`, `failed`, `not_run`), `output` (or `None`), `failure` (or `None`).

### 4.5 `tribunal.budget` and `tribunal.config`

`budget(records)` takes the `CallRecord`s of one run and returns a `Budget`: `roles`
(a list of `RoleBudget`: `role_id`, `models`, `calls`, `prompt_tokens`,
`completion_tokens`, `cost_usd`) and `total_cost_usd`. `models` lists each model the
role's calls used, once, in the order first used. A token or cost figure is `None` when any call that
makes it up did not report it (C15, C21).

`api_key_from_env(env)` returns `OPENROUTER_API_KEY`, or raises `NotConfigured`, naming
it, when it is absent or blank (C23).

`load_versions(path, role_ids)` reads `models.json` and returns `{1: {role: model}, 2:
{role: model}}`. The file has `version_1`, one model name, and `version_2`, a model name
for each role ID. It raises `ValueError`, naming the problem, when a name is blank, when
version 2 misses a role or has an unknown one, or when version 2 repeats a model (C26). A
variant such as `:free` is still the same model.

### 4.6 `tribunal.web`

`create_app(cases_dir, connect, versions)` returns the FastAPI app. `connect()` returns a
client or raises `NotConfigured`. Tests pass a fake. `versions` comes from
`load_versions`. The budget comes from
`client.calls_for_run(run_id)`, which `ModelClient` reads from its call log. A client
without that method gives an empty budget. The app closes the client after each run
if it has `aclose()`.

- `GET /` is the page. It holds the default case's charge sheet.
- `POST /api/runs?version=1` or `?version=2` takes a charge sheet as JSON.
  - It answers `422` with `{"error": ...}` for an invalid sheet, a case with no
    profiles (C18), or a version that is missing or unknown (C25), `503` with `{"error": ...}` when not configured (C23), and `429`
    with `{"error": ...}` when too many runs are under way (C24).
  - Otherwise it answers `200` and streams one JSON object per line:
    1. `{"event": "started", "run_id", "version", "seats": [{"role_id", "name", "side",
       "kind", "model"}]}`
    2. `{"event": "seat", "seat": Seat}`, once for each of the 7 seats
    3. `{"event": "finished", "result": RunResult, "budget": Budget}`
    4. or, if the run itself breaks, `{"event": "error", "error": ...}` in place of 3.

## 5. Interface design

- **User flow.** Read or edit the charge sheet, choose a version, start the run, watch the seats fill,
  read the rulings, then open the arguments. Paths that go wrong: an invalid sheet, a
  failed advocate, a failed judge, a page reopened during a run.
- **Hierarchy.** First the question, then the 3 verdicts side by side with equal weight
  and their reasons, then the 4 arguments grouped by side, then the cost of the run.
- **Interaction.** One choice, the version, and one action: start a run. The page shows
  one run at a time.
- **Feedback.** Each seat shows waiting, working, done or failed. A failed seat states
  why in the place where its verdict would be, and looks unlike a verdict.
- **Look.** A ruined throne hall in 3D, with ash falling through the broken roof. Seven
  fires stand for the 7 seats: the defence on the left of the aisle, the prosecution on
  the right, the judges before the throne. A fire lights when its seat is done, so the
  wait shows real progress. Arguments and rulings are sealed scrolls that open when they
  arrive. The scene is an original drawing in code. It uses no image, logo or music from
  the series.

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
| Which models? | Those in `models.json`. Version 1 uses one paid model throughout. Version 2 uses 7 paid models from 7 makers, so that no 2 seats share one maker's blind spots. Free models refused calls or were too slow (audit/turn-04.md) | Teacher: 1 model and 7 models. Agent: which ones, by test (audit/turn-09.md) |
| Which host? | Vercel, free plan | Owner: chosen 23 December |
| Keep a history of runs? | No. Vercel's disk is temporary, so the call log lasts as long as the server instance | Owner |
