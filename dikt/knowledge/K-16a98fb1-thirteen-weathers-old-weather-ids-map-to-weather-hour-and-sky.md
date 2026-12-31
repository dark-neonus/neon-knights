---
schema_version: 1
id: K-16a98fb1
type: knowledge
title: "Thirteen weathers; old weather ids map to weather, hour and sky"
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-31T21:04:50.092991+02:00"
updated: "2026-12-31T21:04:50.092991+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r15/menu2 code, 2026-12-31
last_verified: null
supersedes: []
---

## Description
WeatherPresets.LIST is what the player chooses. NIGHT and EVENING_LOOK give a weather's own night and dusk looks from the old presets, SKIES the two special nights (option 'sky'), MERGED turns old ids into weather+hour (modern(), called by battle.gd and muster load). The old WEATHER entries stay: they are those looks.

## Log
- 2026-12-31T21:04:50.093095+02:00 [created] Thirteen weathers; old weather ids map to weather, hour and sky
