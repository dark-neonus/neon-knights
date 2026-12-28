---
schema_version: 1
id: K-91f5d072
type: knowledge
title: "Test runs must be silent: Godot only through turn.sh or with the Dummy audio driver"
author: Nazar Pasichnyk
tags:
- testing
- sound
- godot
- player-wish
created: "2026-12-28T13:30:43.440935+02:00"
updated: "2026-12-28T13:30:43.440935+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: player 2026-12-27
last_verified: null
supersedes: []
---

## Description
scripts/turn.sh adds --audio-driver Dummy unless SOUND=1. Music from a test once played during the player's meeting. Also isolate settings: a picture test once overwrote the player's setup.cfg.

## Log
- 2026-12-28T13:30:43.440975+02:00 [created] Test runs must be silent: Godot only through turn.sh or with the Dummy audio driver
