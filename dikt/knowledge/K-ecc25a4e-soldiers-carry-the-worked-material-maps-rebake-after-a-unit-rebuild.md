---
schema_version: 1
id: K-ecc25a4e
type: knowledge
title: "Soldiers carry the worked-material maps; rebake after a unit rebuild"
author: Nazar Pasichnyk
tags:
- textures
- units
created: "2026-12-28T14:32:01.377588+02:00"
updated: "2026-12-28T14:32:01.377588+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: scripts/unit_maps.sh run 2026-12-28
last_verified: null
supersedes: []
---

## Description
Player chose variant B (2026-12-28). scripts/unit_maps.sh [race] [ids] rewrites the unit GLB (TEXCOORD_3) and writes <id>-maps.png (BC7 import); UnitLibrary.look gives a material per unit; a rebuilt unit shows plain until baked again. Branch r12/skin. 53 units, about 28 MB of PNG; a full bake on a loaded machine takes over 8 minutes.

## Log
- 2026-12-28T14:32:01.377687+02:00 [created] Soldiers carry the worked-material maps; rebake after a unit rebuild
