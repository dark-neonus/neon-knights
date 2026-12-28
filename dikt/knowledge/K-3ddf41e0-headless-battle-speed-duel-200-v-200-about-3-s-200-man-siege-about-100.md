---
schema_version: 1
id: K-3ddf41e0
type: knowledge
title: "Headless battle speed: duel 200 v 200 about 3 s, 200-man siege about 100 s on a loaded machine"
author: Nazar Pasichnyk
tags:
- balance
- performance
created: "2026-12-28T14:11:06.042726+02:00"
updated: "2026-12-28T14:11:06.042726+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: measured, 2026-12-28
last_verified: null
supersedes: []
---

## Description
arena, one thread per battle, 12 cores at load 34 (other agents): duel 2.9 game min in 2.8 s; L03 siege 12.7 game min in 97 s; 40-60 man sieges about 5 a minute with 10 side by side. A real tune run needs hours on a quiet machine.

## Log
- 2026-12-28T14:11:06.042834+02:00 [created] Headless battle speed: duel 200 v 200 about 3 s, 200-man siege about 100 s on a loaded machine
