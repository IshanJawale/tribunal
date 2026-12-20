# Turn 0: frame and specify

20 December 2026. Commit `6bb56f6`.

**Intent.** Decide what the Tribunal is for and what would show that it works, before
any code exists.

**Specification.** This turn produced it: [framing](../specs/framing.md) and
[specification](../specs/specification.md).

**Context.** The teacher's case asset pack, the slides of Sessions 1 to 4, the project
rules and the study pages. The slides are not in this repository, because they are not
ours to publish. [AGENTS.md](../AGENTS.md) was written for later sessions.

**Plan.** Framing first, then numbered criteria taken from the course's definition of
done, then the interfaces, so that tests could be written without seeing code.

**Decisions**

| Decision | Reason |
|---|---|
| Criteria have IDs | Tests, commits and these records can point at them |
| If an advocate fails, no judge is called | A judge must weigh all 4 arguments, so a ruling on 3 would look sound and not be |
| If one judge fails, the other rulings are still shown | They stand alone, and hiding them loses work the user can use. The failed seat is marked |
| A submitted sheet needs a case ID that has profiles | Jon Snow's advocates cannot argue another case |
| Python, SQLite and server-rendered pages | One slow job and one page do not need a front-end framework |

**Verification.** Read against the course's definition of done: each of its 6 lines is
covered by a criterion, except deployment, which comes later.

**Not verified.** The owner has not approved the specification, and no reverse interview
was held. Its open decisions are in section 8.

**Later, 20 December 2026.** After turn 2, the owner approved the specification as
written, as version 1.0. The case scope, the models and the host stay open.
