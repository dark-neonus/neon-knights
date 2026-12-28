---
schema_version: 1
id: K-ca8820be
type: knowledge
title: "Damage in the air: touching hurts, a dash triples it and doubles what the dasher takes"
author: Nazar Pasichnyk
tags:
- flight
- combat
- balance
created: "2026-12-28T13:31:23.916346+02:00"
updated: "2026-12-28T13:31:23.916346+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: magic.rs, CHANGELOG 0.8.0, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Flyers hurt by contact every 10 ticks, .35 of normal damage a second times overlap; dash x3, dasher takes x2; two flyers hurt each other only if one dashes; flyers 1.35x larger to hit; AIR_WARD .75 of harm reaches a winged hero. DASH: 0.55 s, 34 m/s, 90 harm, 1.1 s wait (round 12 may change it).

## Log
- 2026-12-28T13:31:23.916382+02:00 [created] Damage in the air: touching hurts, a dash triples it and doubles what the dasher takes
