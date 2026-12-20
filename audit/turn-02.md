# Turn 2: the engine

20 December 2026. Commits `8bf531c`, `7ba0f5e`, `a6ceea3`, `9a6ef6e`.

**Intent.** Make one complete run possible in code, with failures that look like
failures, before any interface is built on top of it.

**Specification.** Criteria C1 to C16 and the interfaces in section 4.

**Context.** The specification and the case files. OpenRouter's public documentation was
read to confirm the response format and that cost is always reported.

**Plan.** Two agents worked at the same time from commit `439577c`:

1. The main agent wrote `contracts`, `case`, `model_client` and `workflow`.
2. A test writer received the specification and the case files, and was told not to
   read `src/`. Tests drawn from the code would only confirm the code.

**Execution.** As planned. The test writer's report listed the assumptions it had made.

**Verification**

| Check | Result |
|---|---|
| First run of the independent tests | 263 of 264 passed |
| The one failure | A fault in the test: its "all models missing" case removed none. The specification was clear, so the test was corrected and the code was not |
| Gaps found by the test writer | An invalid case file, and the sheet's own list of verdicts in C2. The specification was clarified and 11 cases were added |
| Deliberate faults | 10 faults were put into a copy of the code, such as a majority field, an unknown cost stored as 0, and a hidden judge failure. The tests caught all 10 |
| End to end | The real case through every layer, with only the network replaced |
| Final state | 276 tests and the linter pass |

| Criterion | Tests |
|---|---|
| C1, C2, C7, C8, C9 | `tests/test_contracts.py` |
| C3 | `tests/test_case.py` |
| C4, C5, C6, C10 to C13 | `tests/test_workflow.py` |
| C14, C15, C16, and C9 at the client | `tests/test_model_client.py` |

**Not verified**

- **No real model has been called.** Nothing is known yet about the quality, cost or
  speed of a run, or how often models break the required form.
- H1 to H3 need real runs and a human reader.
- The owner has not reviewed this code.
