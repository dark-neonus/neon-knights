---
schema_version: 1
id: K-8d99675d
type: knowledge
title: "Speed bench: separate runs give different scenes, compare only within one run"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T22:19:32.196347+02:00"
updated: "2026-12-31T22:19:32.196347+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: two parallel runs compared, 2026-12-31
last_verified: null
supersedes: []
---

## Description
scripts/speed_bench.sh freezes a fight, but two runs differ in alive men and in what is in view (camera can end up beside a giant). Compare by switching a part inside one run (game/tests/speed_bench.gd _parts). Under processor load 60 a run exceeds the 170 s of turn.sh: set LIMIT=330 and ticks=200.

## Log
- 2026-12-31T22:19:32.196446+02:00 [created] Speed bench: separate runs give different scenes, compare only within one run
