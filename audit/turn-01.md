# Turn 1: the case as data, and a commit gate

20 December 2026. Commit `439577c`.

**Intent.** Make the roles files instead of code, and let a tool refuse bad commits.

**Specification.** Section 3 (role and model are separate) and section 6 (the gate).

**Context.** The case asset pack, version 1.0, a Word document.

**Plan and execution.** A throwaway script converted the document into one charge sheet,
one list of roles and 7 profiles. A pre-commit hook scans for secrets, then lints, then
runs the tests.

**Verification**

- Every word of the 7 profiles was compared with the source, in order: 2,529 of 2,529
  match.
- The charge sheet has the source's 8 agreed facts, 6 open questions and 5 evidence
  rules.
- The gate ran on this commit and passed.

**Not verified.** The gate runs only on a clone where `core.hooksPath` is set. There is
no server-side check yet.
