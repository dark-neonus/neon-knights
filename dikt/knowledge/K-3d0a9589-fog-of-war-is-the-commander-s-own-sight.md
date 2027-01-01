---
schema_version: 1
id: K-3d0a9589
type: knowledge
title: Fog of war is the commander's own sight
author: Nazar Pasichnyk
tags:
- hud
- tactics
created: "2027-01-01T22:02:09.412339+02:00"
updated: "2027-01-01T22:07:11.019866+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: native/src/sim/eyes.rs, game/ui/hud/mist.gd
last_verified: null
supersedes: []
---

## Description
Sim::clear(team) gives the plots (48 m) that Eyes.looked marks as seen within 45 ticks; the map's fog and the commander use the same data, never separate rules. Since 2027-01-01 look() also sees everything within 60 m of the own castle's wall and 110 m of the base. Country people still tell of the last men after a minute, which also lifts the fog there. The setting map_fog changes only the player's map, not what commanders know. Commanders remember what they saw for 15 to 70 s by level.

## Log
- 2027-01-01T22:02:09.412426+02:00 [created] Fog of war is the commander's own sight
- 2027-01-01T22:07:11.019957+02:00 [note] Correction: a plot counts as clear for 120 ticks (4 s), not 45; with 45 single plots at the edge of sight flickered (52 times in 40 s on L01, now 12).
