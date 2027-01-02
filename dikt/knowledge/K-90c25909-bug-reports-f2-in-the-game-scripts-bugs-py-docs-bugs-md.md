---
schema_version: 1
id: K-90c25909
type: knowledge
title: "Bug reports: F2 in the game, scripts/bugs.py, docs/BUGS.md"
author: Nazar Pasichnyk
tags:
- maps
created: "2027-01-02T03:52:34.339959+02:00"
updated: "2027-01-02T03:52:34.339959+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: Player's order of 2 January 2027, built and tested
last_verified: null
supersedes: []
---

## Description
F2 writes analytics.local/bugs/BUG-nnnn: picture, words, trace of 13 s, and the whole battle every 3 s back to 12 s (Sim::recall in spare.rs). scripts/bugs.py lists, shows, closes. tests/report_test.gd with state=FILE gives a picture of a saved moment, with slow the long pictures. The skill bug-reports tells the procedure. Player is stopped at a tower by towers_push and rock in wild.rs, whose numbers follow _tower in wild_view.gd.

## Log
- 2027-01-02T03:52:34.340029+02:00 [created] Bug reports: F2 in the game, scripts/bugs.py, docs/BUGS.md
