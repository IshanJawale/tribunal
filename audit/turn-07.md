# Turn 7: the deployed app tested

23 December 2026. Live at https://tribunal-weld.vercel.app/. No code changed.

**Intent.** Check that the app works on Vercel as it does locally.

**Execution.** One hearing through the page in Chrome, and at the same time two
requests from the command line, with every streamed line timed.

**Verification**

| Check | Result |
|---|---|
| Page, stylesheet and script | 200 |
| Malformed body, missing fields, an oversized sheet | 422 with a message that names the problem (C18) |
| A sheet broken in the page's editor | Refused on the page, earlier rulings cleared, no model called |
| Hearing through the page | Complete, $0.013, all 3 rulings side by side, the cost table with models |
| Hearing from the command line ([saved](runs/2026-12-23-live-vercel.ndjson)) | Complete in 258 s. Seats arrived one by one: advocates at 27 to 39 s, judges A and B at 47 and 51 s, judge C at 258 s (C19) |
| A third hearing while two ran | Refused with 429 at once (C24). Vercel sent all three to the same instance |
| Phone width, 375 px | The start page is readable, nothing cut off. No finished hearing was looked at |

**Fault found.** In the saved hearing, Judge C (`z-ai/glm-5.3-flash`) needed 2 calls and
207 seconds. The call log on Vercel cannot be read, but the timing and the missing token
counts fit a first call cut off at the 120-second limit. The second attempt answered, so the hearing
completed with 12 seconds to spare. Because the cut-off call has no known cost, the total
is shown as unknown, as C21 requires. The behaviour is correct, but the model makes it
common: in a separate test, 1 of 2 calls for this seat timed out.

**Not verified**

- The replacement model for Judge C has not been chosen.
- H1 to H3 still need a human reader.

*Corrected on 24 December: the phone check and the evidence for the timeout were overstated.*
