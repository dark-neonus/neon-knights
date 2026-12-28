---
schema_version: 1
id: K-5ee17b39
type: knowledge
title: "Summoner (kinds 18-20): where its rules live and its traps"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-28T16:10:59.753864+02:00"
updated: "2026-12-28T16:10:59.753864+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: implementation and tests, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Rules in native/src/sim/summon.rs: 4 every 12 s, 20 per summoner, 400 per side; summons have no squad and are excluded by soldier() from scores, flags and alive. Trap: Unit.pass, spell and other rider/captain timers count down for every man, so new timers need their own field. A new kind also needs: unit_library SLOTS/names, unit_groups, muster SLOTS/MIX, battle.gd KINDS/MIX/armies() resize, army.gd KINDS, sounds.gd UNIT, menu.gd UNITS.

## Log
- 2026-12-28T16:10:59.753953+02:00 [created] Summoner (kinds 18-20): where its rules live and its traps
