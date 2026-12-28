---
schema_version: 1
id: K-c8514158
type: knowledge
title: Trees stop arrows through Woods shapes measured from the drawn meshes
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:52:06.060728+02:00"
updated: "2026-12-28T13:52:06.060728+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: rule tests and code, branch r12/light, 2026-12-28
last_verified: null
supersedes: []
---

## Description
world_view.gd _shape_of cuts trunk triangles at three heights and boxes the leaves; land/world/woods.rs holds upright rounds and ellipsoids. Trunk stops all, each crown or bush entered lets 25 percent through. Median cut radius was fattened by low branches (pine .43 in model units), so it is capped at .32/.22. Separate from Terrain.trunks, which only pushes men.

## Log
- 2026-12-28T13:52:06.060831+02:00 [created] Trees stop arrows through Woods shapes measured from the drawn meshes
