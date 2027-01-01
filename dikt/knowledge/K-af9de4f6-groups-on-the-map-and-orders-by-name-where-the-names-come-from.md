---
schema_version: 1
id: K-af9de4f6
type: knowledge
title: "Groups on the map and orders by name: where the names come from"
author: Nazar Pasichnyk
tags:
- hud
- tactics
created: "2027-01-01T22:02:09.542313+02:00"
updated: "2027-01-01T22:02:09.542313+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: native/src/sim/bands.rs, game/ui/hud/bands.gd
last_verified: null
supersedes: []
---

## Description
bands.rs names every squad (letter by kind + running number in the team, never reused) and outlines those that hold together. Sim::called(team, order) reads which of them have the task of an order; it is asked when the order is shown, after the tasks of that tick are handed out, so orders and map agree. Outlines are merged and names shortened (A1-8) in game/ui/hud/bands.gd; order texts are CALLS in game/battle/battle.gd. Scattered groups are neither outlined nor called.

## Log
- 2027-01-01T22:02:09.542371+02:00 [created] Groups on the map and orders by name: where the names come from
