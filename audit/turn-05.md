# Turn 5: paid models chosen, and the page checked with real text

23 December 2026. Commits from `add8b0b` to `07a5a76`.

**Intent.** Finish everything that does not need the key with credit, which the teacher
is providing.

**Specification.** Section 8 now names paid models from 4 makers, instead of free ones.
C21 is unchanged: its table is now readable on a phone.

**Context.** The two saved hearings in [runs/](runs/), OpenRouter's price list, and
Vercel's pages on function duration and the Python runtime.

**Decisions**

| Decision | Reason |
|---|---|
| Mistral for the advocates; Anthropic, OpenAI and Z.ai for the judges | A different maker for each judge, at about 1 cent a hearing by list price |
| No `vercel.json` | Vercel's default limit is already 300 seconds, the most the free plan allows |

**Verification**

| Check | Result |
|---|---|
| Real hearings replayed in the page, headless Edge | Long text and failed judges read well. On a phone the cost column was cut off: fixed and looked at again |
| The commit gate | Refused a commit once, for a test that failed on a rounding error. The cause was reproduced, and the test then passed 18 times in a row |
| Fresh clone of the repository | Installs, passes all 322 tests, serves the page, and refuses to run without a key |
| Every commit searched for an OpenRouter key | None found |

**Not verified**

- **The chosen paid models have not been called.** Their cost is an estimate.
- The app has not been deployed.
- H1 to H3 still need a human reader.
