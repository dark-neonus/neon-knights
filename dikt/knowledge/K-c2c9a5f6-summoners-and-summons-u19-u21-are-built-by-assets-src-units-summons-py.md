---
schema_version: 1
id: K-c2c9a5f6
type: knowledge
title: Summoners and summons U19-U21 are built by assets_src/units/summons.py
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-28T16:13:44.177501+02:00"
updated: "2026-12-28T16:13:44.177501+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: built and seen in tests/lineup.tscn, 2026-12-28
last_verified: null
supersedes: []
---

## Description
scripts/summon_units.sh [ids], then scripts/unit_maps.sh <race> U19 U20 U21. No cell on kit_shade.png, so other units' cells stay. Wolf and spider use the 23 bone slots as their own skeleton with own clips (class Animal); crowd needs no change. Own clips are stored as skin matrices, not bone transforms: the wrong one tears the mesh apart.

## Log
- 2026-12-28T16:13:44.177560+02:00 [created] Summoners and summons U19-U21 are built by assets_src/units/summons.py
