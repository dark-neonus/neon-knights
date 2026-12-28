---
schema_version: 1
id: K-62260207
type: knowledge
title: Sight never drops below about 28 m from fog or storm
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:52:05.645771+02:00"
updated: "2026-12-28T13:52:05.645771+02:00"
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
A low sight share (.12-.2) alone gave only 16-20 m; sight.rs THICKEST floors reach of sight and of aim at 28 m. The air's share is read from the day version of a night weather (WeatherPresets.BY_DAY), so a night weather's own sight number is ignored.

## Log
- 2026-12-28T13:52:05.645884+02:00 [created] Sight never drops below about 28 m from fog or storm
