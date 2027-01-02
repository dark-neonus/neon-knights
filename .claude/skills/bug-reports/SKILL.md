---
name: bug-reports
description: "Work through the bug reports the player made in the game with F2. Use when the user asks to check, read, look at or fix bug reports (\"check the bug reports\", \"look at BUG-0007\")."
---

# Bug reports

Read and follow [docs/BUGS.md](../../../docs/BUGS.md), section "Working through the reports". In short:

1. `scripts/bugs.py` lists the open reports. None: say so and stop.
2. For each: `scripts/bugs.py N`, then **look at its `screenshot.png`** (Read). The words are the player's; the picture shows what they mean.
3. Search `dikt` for the subject, find the cause in the code, reproduce it from the saved battle where it helps.
4. Say what each report is and what you will do. If the player only asked to check, stop there; if they asked to fix, fix, test, and close with `scripts/bugs.py N --close "what was done"`.
5. Answer with a numbered list, one plain sentence for each report. Never delete a report, and never commit one: they lie outside git.
