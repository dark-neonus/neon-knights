---
schema_version: 1
id: K-6c15520c
type: knowledge
title: Where light and sight rules live
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:52:05.217737+02:00"
updated: "2026-12-28T13:52:05.217737+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: rule tests and code, branch r12/light, 2026-12-28
last_verified: null
supersedes: []
---

## Description
native/src/sim/sight.rs: lit(x,z), brightness(unit), shows(unit) = how far he is made out; eyes.rs applies the same per plot, so commanders know no more. Dark comes from set_dark (battle.gd _weather_sight), not from the weather's sight share, which is now only the air. Daylight: nothing changes. Unlit at night 15-18 m, beside a fire or lamp as by day.

## Log
- 2026-12-28T13:52:05.217852+02:00 [created] Where light and sight rules live
