---
schema_version: 1
id: K-e1960d43
type: knowledge
title: "A panic in the tick thread aborted the whole game; sim/spare.rs now goes back to a copy"
author: Nazar Pasichnyk
tags:
- performance
created: "2027-01-01T17:37:15.851606+02:00"
updated: "2027-01-01T17:37:15.851606+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: "native/src/sim/spare.rs, apport log of 2026-12-31 02:58 (signal 6)"
last_verified: null
supersedes: []
---

## Description
rayon aborts the process when a spawned job panics, so one index fault in the rules killed the game without a trace. careful_step catches it, restores the copy of at most 90 ticks ago and notes the fault; battle.gd writes it to user://faults.log. Four faults in 900 ticks: time stands still and the menu opens.

## Log
- 2027-01-01T17:37:15.851683+02:00 [created] A panic in the tick thread aborted the whole game; sim/spare.rs now goes back to a copy
