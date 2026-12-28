---
schema_version: 1
id: K-66317cf2
type: knowledge
title: Besiegers on water maps need Terrain.stand and dry engine spots
author: Nazar Pasichnyk
tags:
- siege
- maps
created: "2026-12-28T14:03:33.578398+02:00"
updated: "2026-12-28T14:03:33.578398+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: branch r12/maps, 2026-12-28, test new_castles_can_be_stormed
last_verified: null
supersedes: []
---

## Description
Terrain.stand keeps camps (sim/siege.rs) and catapults and trebuchets (sim/engines.rs) that far from the castle middle. Water deeper than land::world::DEEP (-2.2 m) is closed to all who walk. A 24 m causeway is walkable only about 18 m wide because of slope cells, so the ram needs side offsets.

## Log
- 2026-12-28T14:03:33.578467+02:00 [created] Besiegers on water maps need Terrain.stand and dry engine spots
