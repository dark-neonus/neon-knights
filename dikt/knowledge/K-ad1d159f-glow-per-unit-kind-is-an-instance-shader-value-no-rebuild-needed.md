---
schema_version: 1
id: K-ad1d159f
type: knowledge
title: Glow per unit kind is an instance shader value, no rebuild needed
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T14:17:49.655513+02:00"
updated: "2026-12-28T14:17:49.655513+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r12/glow code and night lineup, 2026-12-28
last_verified: null
supersedes: []
---

## Description
army.gd GLOW / GLOW_OF set 'instance uniform shine' on each MultiMesh (soldier and ghost shaders); kinds not listed rest at .12. Glow-tile parts are always 1.0 in the mesh, lit() cannot dim them. lamps.gd gives 8 pooled lights via BattleSim.glowers.

## Log
- 2026-12-28T14:17:49.655608+02:00 [created] Glow per unit kind is an instance shader value, no rebuild needed
