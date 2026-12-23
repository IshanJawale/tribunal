# Turn 3: the web interface, ready for Vercel

23 December 2026. Commits from `09d4cfb` to `86fe2d3`.

**Intent.** Let a person run a hearing in a browser and read the 3 rulings side by side,
on a host the owner chose: Vercel, free plan.

**Specification.** Version 1.1 added C17 to C24 and interfaces 4.5 and 4.6. The owner
chose the host. The agent derived the rest from Vercel's documented limits, which were
read on 23 December:

- 5 minutes per request, so a call waits at most 60 seconds (C22)
- no lasting disk, so a run streams in one response and history is not kept
- the app is loaded from `app.py` at the root

**Context.** The specification, Vercel's FastAPI and Python runtime documentation, and
the screenshots described below.

**Plan**

1. Specify first, and commit.
2. A separate test writer receives only the specification and the existing test
   fixtures, and writes tests for the budget, settings, page and stream.
3. At the same time, the main agent writes the code.
4. Look at the page in a real browser before committing it.

**Execution and decisions**

| Decision | Reason |
|---|---|
| One page, plain JavaScript, no front-end framework | One form and one stream do not need one |
| The run streams as one line of JSON per event | Vercel keeps nothing between requests, so the page cannot ask later |
| Model text is set only with `textContent` | A model's text is untrusted (C17) |
| The run limit is checked before connecting | A refused run should open nothing |
| Profiles say "Defense", so the column heading does too | One spelling on one screen |

**Verification**

| Check | Result |
|---|---|
| First run of the test writer's 36 tests | All passed |
| Gaps the test writer reported | 2: the key's variable name, and where the web app finds a run's calls. Both settled in the specification, in their own commit |
| The main agent's own C24 test | The gate refused its first version, which was itself faulty. Fixed before commit |
| Deliberate faults | 8 faults, such as markup from a model, a partial cost shown as a total, and seats dropped from the stream. The tests caught all 8 |
| Headless Edge with a fake client | Checked a complete run, a failed judge, a failed advocate and phone width. Screenshots were read, not kept |
| Real entry point with no settings | `GET /` works; a run is refused with 503 and the names of the missing settings |
| Python 3.12, which Vercel runs | 313 tests pass |

**Not verified**

- **The app has not been deployed.** Whether Vercel builds it exactly as its
  documentation says is untested.
- **No real model has been called yet**, so the quality, cost and speed of a run are
  still unknown.
- The page's script has no automated tests. It was checked by eye in one browser
  engine, Edge, at two widths.
- H1 to H3 still need real runs and a human reader.
