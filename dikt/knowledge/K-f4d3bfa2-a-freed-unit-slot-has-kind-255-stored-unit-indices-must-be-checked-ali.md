---
schema_version: 1
id: K-f4d3bfa2
type: knowledge
title: "A freed unit slot has kind 255: stored unit indices must be checked alive"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T21:11:17.383689+02:00"
updated: "2026-12-31T21:11:17.383689+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: reproduced by rule test, 2026-12-31
last_verified: null
supersedes: []
---

## Description
Slots of old corpses get kind u8::MAX until reused. An index kept across ticks (squad.foe, mark) must be filtered by alive before DEFS[kind]; this crashed the game in men.rs. Test sim/crash_test.rs.

## Log
- 2026-12-31T21:11:17.383813+02:00 [created] A freed unit slot has kind 255: stored unit indices must be checked alive
