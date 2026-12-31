---
schema_version: 1
id: K-210a2b5a
type: knowledge
title: "Setup page previews: three pictures a weather, rendered by scripts/previews.sh"
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-31T21:04:50.383597+02:00"
updated: "2026-12-31T21:04:50.383597+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r15/menu2, 2026-12-31
last_verified: null
supersedes: []
---

## Description
game/ui/art/previews/MAP_WEATHER_day|low|night[_race].webp (12:00, 18:42, 00:00); preview.gd blends the two nearest hours, low serves dawn and dusk. The script sets .import compress/mode=1 (lossless ctex was about ten times larger). Run it again after map, weather or look changes; needs the built library; several minutes on two graphics lanes.

## Log
- 2026-12-31T21:04:50.383711+02:00 [created] Setup page previews: three pictures a weather, rendered by scripts/previews.sh
