---
schema_version: 1
id: K-24d05172
type: knowledge
title: "Night torches: rules in sim/torches.rs, picture in view/torches.gd"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-28T16:02:04.525114+02:00"
updated: "2026-12-28T16:02:04.525114+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: tests and night pictures on branch r13/torches, 2026-12-28
last_verified: null
supersedes: []
---

## Description
One plain footman in 12 (kinds 0 and 4, by seed) carries a torch when dark > 0.5; squads standing about 6 s stick up to 3 into the ground; 180 s life, 60 s in rain/snow/storm, cap 80. No ambush order exists in the AI: scouts, riders going round and flank-wing squads are the ones that put torches out.

## Log
- 2026-12-28T16:02:04.525176+02:00 [created] Night torches: rules in sim/torches.rs, picture in view/torches.gd
