---
schema_version: 1
id: K-cb554dd9
type: knowledge
title: Where the time goes with 10000 men on the Great Steppe
author: Nazar Pasichnyk
tags:
- performance
created: "2026-12-28T15:00:35.339172+02:00"
updated: "2026-12-28T15:00:35.339172+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: army_bench 10000 L09, all kinds alike, GTX 1070, 1080p, 2026-12-28
last_verified: null
supersedes: []
---

## Description
scripts/army_bench.sh 10000 <folder> map=L09 mode=M04 enemy_race=elf all=1 nohud=1 plus perf record (needs kernel.perf_event_paranoid=1, lost on reboot). Arrows took 11 of 22 ms a tick: each asked every giant for its distance three times and looked up trees in a slow hash map. Giants are now sorted by 32 m cells: arrows 1.5 ms, tick 10.9 ms, 29 to 43 FPS in the fight, 46 to 58 from above. Largest parts left: GPU 12 ms, giants 3.6 ms a tick, men 3 ms. Single frames up to 130 ms remain (T-f2e3f6f1). In perf, look for hypotf and fmodf: those are slow library calls on this CPU target.

## Log
- 2026-12-28T15:00:35.339260+02:00 [created] Where the time goes with 10000 men on the Great Steppe
