---
schema_version: 1
id: T-5d3b1038
type: task
title: Jams at bridges and Follow or Charge orders that walk straight through water
author: Nazar Pasichnyk
tags:
- tactics
- ai
- simulation
created: "2026-12-28T13:31:58.738055+02:00"
updated: "2027-01-01T20:14:36.018344+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: done
priority: 3
due: null
checklist: []
---

## Description
No rule yet for jams; hero orders do not use the go-round-water logic. Open on 2026-12-28; round 12 runs now, check git log first.

## Outcome
Orders go round water, and no jams are left at bridges (0 to 1 % stand still); both kept by rule tests.

## Log
- 2026-12-28T13:31:58.738113+02:00 [created] Jams at bridges and Follow or Charge orders that walk straight through water
- 2027-01-01T18:46:03.745958+02:00 [note] 2027-01-01: follow and charge orders go round water (290 -> 0 ticks of wading in the test). Jams at bridges still open.
- 2027-01-01T20:13:53.981142+02:00 [note] 2027-01-01: measured in four battles, 300 a side: 0 to 1 % of men at bridges stand still, 2 to 5 % elsewhere. No jam left; rule test nobody_jams_at_bridges keeps it so.
- 2027-01-01T20:14:36.018401+02:00 [closed] Orders go round water, and no jams are left at bridges (0 to 1 % stand still); both kept by rule tests.
