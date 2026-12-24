# Turn 8: a faster model for Judge C

23 December 2026. Commits from `15b7e2c` to `7903326`, and the one that adds this record.

**Intent.** Stop Judge C's seat from timing out, the fault found in turn 7.

**Specification.** Section 8 records that the owner moved Judge C to another model. No
criterion changed.

**Context.** Turn 7's saved live hearing, and a test of Judge C's seat on 5 cheap models,
2 calls each, with the arguments from an earlier hearing.

| Model | Call 1 | Call 2 |
|---|---|---|
| `z-ai/glm-5.3-flash` (before) | 87 s | timed out at 120 s |
| `google/gemini-3.1-flash-lite` | 3 s | 3 s |
| `minimax/minimax-m3.1-flash` | 84 s | 6 s |
| `qwen/qwen4-35b-a3b` | 19 s | 57 s |
| `deepseek/deepseek-v4.1-flash-1214` | 50 s | 26 s |

Every answer that arrived had the required form.

**Decision.** The owner chose `google/gemini-3.1-flash-lite`: the only model that was fast
both times, and from a maker no other seat uses. Its rulings are shorter than the other
judges': about 250 words against 420 to 550 in the 2 saved hearings that use it.

**Verification.** One real hearing, run locally ([saved](runs/2026-12-23-judge-c-gemini.ndjson)):
complete in 36 seconds for $0.0087, every seat at the first attempt, Judge C in 3 seconds.

**After redeployment.** The owner changed `TRIBUNAL_MODEL_JUDGE_C` on Vercel and
redeployed. Two live hearings, one from the command line
([saved](runs/2026-12-23-live-vercel-gemini.ndjson)) and one through the page in Chrome,
both completed for $0.009, every seat at the first attempt. The first took 32 seconds. The
second was not timed, but had finished when checked after 40. The cost
table named the new model, and the total was known.

**Not verified**

- Whether the shorter rulings are good enough is for the human reading of H1 to H3.

*Corrected on 24 December: the lengths were token counts given as words, and the second
live hearing had been given a time that was not measured.*
