---
schema_version: 1
id: K-610d7d9a
type: knowledge
title: "Trap: battles are only reproducible per build and the men crew is shared"
author: Nazar Pasichnyk
tags:
- simulation
created: "2026-12-28T14:11:06.291894+02:00"
updated: "2026-12-28T14:11:06.291894+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: code read and compared runs, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Way and breach searches block until ready, so same seed and build give byte-identical results without sleeping. Running many battles in one process must call sim::dials::set_solo(), else they all queue for the global rayon crew. json! macro rejects [a,b].map(..) without parentheses.

## Log
- 2026-12-28T14:11:06.292946+02:00 [created] Trap: battles are only reproducible per build and the men crew is shared
