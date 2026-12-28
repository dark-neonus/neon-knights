---
schema_version: 1
id: K-6049d843
type: knowledge
title: "The simulation is deterministic at 30 ticks a second; new fields need serde default"
author: Nazar Pasichnyk
tags:
- simulation
- architecture
created: "2026-12-28T13:31:23.883800+02:00"
updated: "2026-12-28T13:31:23.883800+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: native/src/sim, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Men think in parallel over a snapshot and deeds apply as Acts in a fixed order; test same_seed_same_battle. Saved battles stay loadable only if new fields are #[serde(default)]. The GDScript event enum in battle.gd must keep the order of the Rust What enum.

## Log
- 2026-12-28T13:31:23.883838+02:00 [created] The simulation is deterministic at 30 ticks a second; new fields need serde default
