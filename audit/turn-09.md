# Turn 9: two versions, one model or seven

24 December 2026. Commits from `1d0b320` to `d4dc896`. Live at
https://tribunal-weld.vercel.app/.

**Intent.** The teacher added a requirement on 24 December: build the Tribunal in 2
versions, in one repository and one deployed app. In version 1 the same model plays all 7
seats. In version 2 each seat has a different model. Everything else is the same.

**Specification.** Changed before the code: C25 to C27 are new, C23 is shorter, C7 now
gives the length asked for, and [framing.md](../specs/framing.md) has a 7th line in its
definition of done.

**Context.** The teacher's message, and the updated case pack. Its text was compared with
the old pack: the paragraph on the 2 versions is the only change.

**Decisions**

| Decision | Made by | Reason |
|---|---|---|
| The models are in `models.json`, not in environment settings | Agent | The app can check the rule and refuse to start if it is broken, and the choice is part of the history |
| The user picks a version on the page, for each run | Agent | One app holds both, and the page shows which one ran |
| Version 1 uses `mistralai/mistral-5-flash` | Agent | It already played the 4 advocates |
| Version 2 uses models from 7 makers | Agent | Chosen by test. Candidates played 3 advocate seats once each. Models that timed out or broke the form were left out |

**A fault found by real runs.** Mistral wrote closings over 120 words, or otherwise broke
the form, in 4 of 13 advocate calls. In one hearing it did so twice in one seat, so the
whole hearing failed ([saved](runs/2026-12-24-failed-closing-too-long.ndjson)). The message
now asks for about 90 words, and the limit stays at 120. In 16 further calls none was too
long, and 1 was malformed for another reason.

**Verification**

| Check | Result |
|---|---|
| Tests | 334 pass. 4 faults were planted, such as always running version 1, and the tests caught all 4 |
| First local hearings, 2 of each version | All 4 failed in 5 seconds: the network of the developer's computer had dropped. No verdict was shown |
| The same again | Both of version 1 and one of version 2 completed. The other failed, as above |
| Live, version 1 ([saved](runs/2026-12-24-live-version-1.ndjson)) | Complete in 50 s for $0.008, one model in all 7 seats |
| Live, version 2 ([saved](runs/2026-12-24-live-version-2.ndjson)) | Complete in 60 s for $0.015, 7 different models |
| Live, version 2 through the page in Chrome | Complete for $0.013. The run kept its label when the other version was then selected |
| Live, no version given | Refused with 422 |

**Not verified**

- Too few hearings have run to say how often one fails.
- H1 to H3 still need a human reader, now for both versions.
