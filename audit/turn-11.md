# Turn 11: the throne hall

25 December 2026. Commits `8a53b8b` to the one that adds this record.

**Intent.** The owner asked for a Game of Thrones design with 3D animation, "very
beautiful" and smooth, checked in the browser, with a commit for each finished piece.

**Specification.** Changed first (version 1.3). C28 keeps the page usable without the 3D
scene. C29 stops the design from favouring a verdict or a judge. C30 respects a reader's
wish for reduced motion.

**Execution.** Claude Opus 5.6 wrote the specification, the code and the tests.

| Decision | Reason |
|---|---|
| Seven fires, one for each seat, lit when the seat is done | The motion shows real progress, not decoration alone |
| A failed seat has no fire and a burnt scroll | It cannot be taken for a verdict (rule 2) |
| The scene is told only a seat's name and state | It cannot show or hint at a verdict (C29) |
| Three.js and the fonts are served by the app | No visitor data goes to another site |
| Drawn in code, with no image, logo or music from the series | The repository is public |

**Verification**

| Check | Result |
|---|---|
| Tests | 344 pass, 10 of them new. They read the source for C28 to C30, so the runs below are the real evidence |
| Chrome, 2560 by 1417 | A full hearing, replayed from a saved run, at 165 frames a second, with no console message |
| Live site, after the owner approved the release | One real hearing of version 2 in Chrome. All 7 seats completed for $0.016, at 153 frames a second on average |
| Phone size, 390 by 844 | Every section readable, no sideways scrolling |
| No WebGL | A plain background and a list of seats. The hearing completes |
| No graphics card | 7 frames a second at first. It now settles on a sharp still picture |
| Reduced motion | A still scene |
| A run with a failed advocate | The seat is marked, the judges show "Not run", and the link leads to the failure |

![The question under the throne](images/hall-gate.jpg)
![A hearing with all seven fires lit](images/hall-hearing.jpg)
![The rulings as open scrolls](images/hall-rulings.jpg)

**Not verified**

- Version 1 has not run with real models since the redesign. The code that runs hearings
  did not change.
- During the live hearing, one frame took about a second. The cause was not looked into.
- No real phone was used, only a phone-sized window on a computer with a strong graphics
  card.
- Two of the scripted test runs stopped drawing partway. It did not happen in Chrome, and
  repeating the same steps with tracing did not bring it back. The cause is unknown.
