# Turn 4: several models, and the first real runs

23 December 2026. Commits from `55996a2` to `f1abfb7`.

**Intent.** Use several language models, as the course asks, and find out before
deployment whether a hearing with real models works.

**Specification.** C21 now shows each seat's model. C22 was rewritten after the first
real runs, because the old rule was not enforced and could not have been kept.

**Context.** The specification, OpenRouter's model list, and the call log of each run.
The main agent wrote the code and the tests. No separate test writer was used.

**Real runs**, all on free models, from the owner's machine

| Run | Models | Result |
|---|---|---|
| 1 | Gemma for the advocates, a different maker's model per judge | Failed in 3 seconds: every advocate was refused with HTTP 429 |
| 2 | Nemotron 3.5 Super in all 7 seats | [Complete](runs/2026-12-23-one-model.ndjson) in 155 seconds, every answer in the right form at the first attempt |
| 3 | Nemotron 3.5 Super for the advocates; Nemotron 3 Ultra, Flint and Nemotron 3.5 Lightning for the judges | Failed: all 3 judges had network errors at the same moment |
| 4 | As run 3, with Nemotron 3.5 Super in place of Flint, and the new limits | [Incomplete](runs/2026-12-23-three-judge-models.ndjson): stopped at 270 seconds, 2 judges timed out and are shown as failed |

**The fault the runs exposed.** A call was meant to wait at most 60 seconds. OpenRouter
answers 200 at once and then sends a byte about every 3 seconds, and httpx measures the
wait between bytes, so the limit never applied. One replayed judge call took 755
seconds. The old test checked only that the setting was 60, not that a call stopped.

**Decisions**

| Decision | Reason |
|---|---|
| The run has a deadline, 270 seconds | The host limits the whole request, not a call |
| A call may take 120 seconds in all | Good answers took up to 86 seconds |
| No setting for less reasoning | Tried on 5 calls; 4 still passed 60 seconds |

**Verification**

- The 7 time-limit tests failed before the code was written and passed after it.
- 4 deliberate faults: the tests caught 3. The fourth, the client ignoring its own
  limit, was caught after an eighth test was added.
- Run 4 confirmed the deadline with real models. All 322 tests pass.

**Not verified**

- **No hearing with several models has completed yet.** The free models refused calls or
  were too slow. At the end of this turn, `.env.example`
  still named the refused ones from run 1.
- The cause of run 3's network errors is unknown. A replay of the same calls succeeded.
- The app has not been deployed.
- H1 to H3 still need a human reader. The saved runs can be used for that.
