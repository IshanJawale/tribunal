# Audit trail

One record per turn. Each links what was wanted, what the agent did and how it was
checked, so that a reader can reconstruct a decision months later.

| Turn | Intent | Criteria | Commits |
|---|---|---|---|
| [0](turn-00.md) | Frame and specify the project | none, it defines them | `6bb56f6` |
| [1](turn-01.md) | Turn the case into data, and set up the commit gate | none yet | `439577c` |
| [2](turn-02.md) | Build the engine: contracts, model client, run workflow | C1 to C16 | `8bf531c` to `9a6ef6e` |
| [3](turn-03.md) | The web interface, ready for Vercel | C17 to C24 | `09d4cfb` to `86fe2d3` |
| [4](turn-04.md) | Several models, and the first real runs | C21, C22 | `55996a2` to `f1abfb7` |
| [5](turn-05.md) | Paid models chosen, and the page checked with real text | C21 | `add8b0b` to `07a5a76` |
| [6](turn-06.md) | The first hearings with the paid models | C10, C21, C22, C24 | `2dd86ca` |
| [7](turn-07.md) | The deployed app tested | C18, C19, C21, C24 | none, no code changed |
| [8](turn-08.md) | A faster model for Judge C | C22 | `15b7e2c` to `7903326` |
| [9](turn-09.md) | Two versions, one model or seven | C7, C23, C25 to C27 | `1d0b320` to `d4dc896` |
| [10](turn-10.md) | Review before submission | C8, C16 | `b578cb0` |
| [11](turn-11.md) | The throne-hall design | C28 to C30 | from `8a53b8b` |

Each record covers the 7 parts of a turn: intent, specification, context, plan,
execution, verification and the trail of commits. It also says what was **not**
verified.

The course rules name OpenCode as the coding agent. These turns were run with Claude
Code instead: Claude Opus 5.5 planned, wrote the code and reviewed it, and a separate
Claude Sonnet agent wrote the tests. In turn 11, Claude Opus 5.6 did all of it.
