---
schema_version: 1
id: K-23f55399
type: knowledge
title: A kit change that skips UVs crashed the baked shade step
author: Nazar Pasichnyk
tags:
- blender
- models
- build
created: "2026-12-28T13:30:43.493951+02:00"
updated: "2026-12-28T13:30:43.493951+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: commit 5fcedc5 and 7d14107, 2026-12-27
last_verified: null
supersedes: []
---

## Description
The kit shade bake passes no picture; face shade is lifted only where there is one (check "uv" in out in common.py). Single-unit rebuilds must keep pike clips.

## Log
- 2026-12-28T13:30:43.493987+02:00 [created] A kit change that skips UVs crashed the baked shade step
