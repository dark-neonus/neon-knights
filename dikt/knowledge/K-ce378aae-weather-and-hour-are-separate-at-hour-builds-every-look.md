---
schema_version: 1
id: K-ce378aae
type: knowledge
title: "Weather and hour are separate; at_hour builds every look"
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:54:56.377774+02:00"
updated: "2026-12-28T13:54:56.377774+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r12/sky work, 2026-12-28
last_verified: null
supersedes: []
---

## Description
weather_presets.gd: by_day(id) is the noon look, out.own keeps a night or evening preset; at_hour(w, hour) does sun, moon, sky. Sun up 05:30-19:30, DAY 720 s. New weathers: one dictionary, HOURS, menu WEATHERS, classic fallback.

## Log
- 2026-12-28T13:54:56.377889+02:00 [created] Weather and hour are separate; at_hour builds every look
