---
schema_version: 1
id: K-ca15d06b
type: knowledge
title: Look at triangles, small lights and whole-map rebuilds first when a battle is slow
author: Nazar Pasichnyk
tags:
- performance
created: "2027-01-01T00:35:43.659121+02:00"
updated: "2027-01-01T00:35:43.659121+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: speed_bench, NK_TICKS and rule tests, 2027-01-01
last_verified: null
supersedes: []
---

## Description
The card, not the processor, limits big battles at 1080p (render CPU 1.7 ms, GPU 10 to 13). Found by listing triangles per mesh: 350 men within 25 m took 3 of 5.7 million. Each small light without shadow costs 0.16 ms over the whole picture. Hitches in the rules came from two things: Terrain was one block copied whole when changed while a background search read it (now shared layers, land/shared.rs), and a fallen span or tower recomputed all cells (up to 250 ms on L04, now rebuild_within, about 1 ms). Tools: speed_bench.sh with deep=1, NK_TICKS=12 for slow steps. Steps before the end of skip= are longer because searches block there.

## Log
- 2027-01-01T00:35:43.659203+02:00 [created] Look at triangles, small lights and whole-map rebuilds first when a battle is slow
