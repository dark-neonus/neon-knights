---
schema_version: 1
id: K-b71731a8
type: knowledge
title: "Army drawing: MultiMesh with baked bone textures, detail levels at 25, 80 and 150 m"
author: Nazar Pasichnyk
tags:
- rendering
- performance
- units
created: "2026-12-28T13:31:24.048639+02:00"
updated: "2026-12-28T13:31:24.048639+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: crowd.rs, docs/DEVELOPMENT.md, 2026-12-28
last_verified: null
supersedes: []
---

## Description
native/src/crowd.rs LOD_DIST [25,80,150]; game/battle/view/army.gd. Only the finest mesh is modelled by hand; a script makes coarser ones (common.auto_level). Budgets about 9000 near, 2000 farther, 400 far triangles. Few worker threads for small armies.

## Log
- 2026-12-28T13:31:24.048680+02:00 [created] Army drawing: MultiMesh with baked bone textures, detail levels at 25, 80 and 150 m
