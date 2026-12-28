---
schema_version: 1
id: K-b4cdb351
type: knowledge
title: Negative alpha and unclamped pow made garbled black patches in effects
author: Nazar Pasichnyk
tags:
- effects
- rendering
- godot
created: "2026-12-28T13:31:24.188240+02:00"
updated: "2026-12-28T13:31:24.188240+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: work sessions 2026-12-26
last_verified: null
supersedes: []
---

## Description
Clamp ALPHA in fireball.gd and flame shader and use a clamped pow (pw()) in magic_view. Jelly-like flames were replaced by a new flame shader.

## Log
- 2026-12-28T13:31:24.188278+02:00 [created] Negative alpha and unclamped pow made garbled black patches in effects
