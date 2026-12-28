---
schema_version: 1
id: D-14644d5c
type: decision
title: The great beasts are fifteen men tall on the field
author: Nazar Pasichnyk
tags:
- units
- player-wish
created: "2026-12-28T13:36:40.842979+02:00"
updated: "2026-12-28T13:36:41.114947+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: accepted
decided: "2026-12-28"
revisit: null
revisit_when: ""
based_on: []
supersedes:
- D-8eff5630
superseded_by: null
---

## Description


## Context
They were seven times a man for a while (player, 2026-12-27) and were made bigger later. The player confirmed on 2026-12-28 that seven is an old version.

## Options
7 times; 15 times

## Decision
Models are built seven men tall, the field shows them at fifteen (native/src/sim/mod.rs, BEAST size).

## Consequences
Seats, decks, lookouts, hit volume and reach follow the size on the field.

## Log
- 2026-12-28T13:36:40.843081+02:00 [created] The great beasts are fifteen men tall on the field
- 2026-12-28T13:36:40.987885+02:00 [updated] {"fields": {"status": "accepted"}}
- 2026-12-28T13:36:41.114961+02:00 [supersedes] Replaces D-8eff5630
