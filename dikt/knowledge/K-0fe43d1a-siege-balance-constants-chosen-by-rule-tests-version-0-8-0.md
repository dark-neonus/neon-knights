---
schema_version: 1
id: K-0fe43d1a
type: knowledge
title: Siege balance constants chosen by rule tests (version 0.8.0)
author: Nazar Pasichnyk
tags:
- siege
- balance
created: "2026-12-28T13:31:23.636548+02:00"
updated: "2026-12-28T13:31:23.636548+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: rules.rs and siege.rs, 2026-12-28
last_verified: null
supersedes: []
---

## Description
native/src/sim/siege.rs: WALL_HP 16000/6400/16000 (human, elf, necropolis), WALL_HARM .5, FIRE_HARM 3.2, FIRE_GATE 1.6, HOUSE 700. rules.rs: share of harm reaching defenders at home HOME .33/.27/.30 (elf castle is open and hard to hold), within 70 m of the walls; besiegers return after 1200 ticks (40 s); LIFTED .12, ROUT .05.

## Log
- 2026-12-28T13:31:23.636586+02:00 [created] Siege balance constants chosen by rule tests (version 0.8.0)
