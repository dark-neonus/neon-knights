---
schema_version: 1
id: K-0d170231
type: knowledge
title: Fire light comes from one pool of ten lights
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:47:10.299812+02:00"
updated: "2026-12-28T13:47:10.299812+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r12/fx work, tests/fire_shot.gd and a battle smoke run, 2026-12-28
last_verified: null
supersedes: []
---

## Description
battle/view/fx/fire_lights.gd: add() every frame for steady fires, flash() for bursts, glow cards under unlit fireballs. Do not give effects their own OmniLight3D. Torch and camp fire flicker already exists in world_view.gd.

## Log
- 2026-12-28T13:47:10.299907+02:00 [created] Fire light comes from one pool of ten lights
