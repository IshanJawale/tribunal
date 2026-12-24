# Framing

First draft, 20 December 2026. Each turn may revise it.

## Problem

A person facing a hard moral or political judgment usually hears one side, or one
tidy answer. They cannot see where careful judges would disagree, or why.

## Primary usefulness

Help the user weigh the decision themselves. Every choice in this project is tested
against that purpose. It is why the verdicts are never combined: a combined verdict
hands the user an answer to accept.

## Who it involves

| Party | Interest |
|---|---|
| The user | Wants to see a judgment weighed from several sides, then decide |
| The people written about | Want their actions stated fairly, from the record |
| The course teacher | Sets the case and the rules, and assesses the audit trail |
| The engineer | Answers for what is delivered, whatever tool wrote it |
| The model provider | The app depends on it, and it can be slow, wrong or absent |

## User model

A curious adult with no legal or philosophical training, who may not have seen the
series. They will read three rulings if the screen makes the differences easy to
find. They believe what the screen shows, so the screen must admit failures.

## Definition of done

1. The user submits a charge sheet in the agreed format.
2. 4 advocates and 3 judges run separately, and no judge sees another judge's ruling.
3. Each output follows the required format.
4. The protocol shows the 3 verdicts side by side, never combined.
5. A failed run is shown as a failure, never as a verdict.
6. The app is deployed, and the repository is public with its audit trail.
7. The app runs in 2 versions: the same model in all 7 seats, or a different model in
   each. Everything else is the same. (Added by the teacher on 24 December 2026.)

## Out of scope

- Combining, counting, averaging or summarising the verdicts.
- Recommending a verdict to the user.
- Real-world criminal law.
- Generating advocates or judges for a case that has no written profiles.
- User accounts.
