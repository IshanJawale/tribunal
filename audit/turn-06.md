# Turn 6: the first hearings with the paid models

23 December 2026. Commit `2dd86ca`, and the one that adds this record.

**Intent.** Find out whether the 4 paid models chosen in turn 5 can complete a hearing
within the time limits, now that the teacher has provided a key with $5 of credit.

**Specification.** Section 8 no longer says the models have not been run. No code and no
criterion changed.

**Execution.** One hearing alone, then two at the same time through one local server,
with a third request sent while both were running.

**Verification**

| Hearing | Result | Time | Cost | Slowest call | Second attempts |
|---|---|---|---|---|---|
| 1, alone ([saved](runs/2026-12-23-paid-models.ndjson)) | Complete | 160 s | $0.0123 | Judge C, 99 s | 0 |
| 2, beside hearing 3 | Complete | 131 s | $0.0165 | Judge C, 79 s | 1 |
| 3, beside hearing 2 | Complete | 78 s | $0.0115 | Judge C, 51 s | 0 |

- The third request was refused with `429`, and no model was called for it (C24).
- In hearing 2 the first answer for Daenerys was malformed. The second attempt was
  valid, and both calls are counted in the cost (C21).
- The agent read hearing 1 in full. The reasons rest on the agreed facts and guesses are
  labelled. This does not replace the human reading that H1 to H3 ask for.

**Known risk.** Judge C (`z-ai/glm-5.3-flash`) is by far the slowest seat, and once came
within 21 seconds of the 120-second limit on a call. If it passes the limit, it is
retried only in the time the run has left, and may be shown as failed. Three hearings are
too few to say how often that will happen.

**Not verified**

- The app has not been deployed.
- H1 to H3 still need a human reader.
