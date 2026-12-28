---
schema_version: 1
id: K-c105031a
type: knowledge
title: "Unit builds time out under load; the join step alone rescues them"
author: Nazar Pasichnyk
tags:
- units
created: "2026-12-28T14:17:49.877181+02:00"
updated: "2026-12-28T14:17:49.877181+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r12/glow builds, 2026-12-28
last_verified: null
supersedes: []
---

## Description
At load 30-50, scripts/turn.sh (170 s) kills kit builds, even of one unit. If assets_src/units/kit_cache/<race>/<id>.key exists, the unit was made: run blender on kit_<race>.py with '-- <out> <cache> join <id>' (about 50 s) to finish it.

## Log
- 2026-12-28T14:17:49.877287+02:00 [created] Unit builds time out under load; the join step alone rescues them
