---
schema_version: 1
id: K-39bab209
type: knowledge
title: Contact spots, moss on walls, litter and dust cost about 0.25 ms together
author: Nazar Pasichnyk
tags:
- performance
- rendering
created: "2027-01-01T23:28:43.067945+02:00"
updated: "2027-01-01T23:28:43.067945+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: speed_bench A/B/A, 2027-01-01
last_verified: null
supersedes: []
---

## Description
GTX 1070, 1080p, 4000 men: spots under men (crowd.rs spot, spot.gdshader) .03-.13 ms, litter round boulders (world_view _litter, look only, no obstacles) about .1, dust (WeatherPresets.DUST in W01, W16, W17) up to .09, earth and moss on walls (building.gdshader grime, CastleView.stand_on) within noise. Not worth adding: bevels on armies and castles (triangles), ACES instead of our own film curve.

## Log
- 2027-01-01T23:28:43.067985+02:00 [created] Contact spots, moss on walls, litter and dust cost about 0.25 ms together
