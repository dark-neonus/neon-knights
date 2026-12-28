---
schema_version: 1
id: K-93734ab4
type: knowledge
title: Unit cards are Blender renders of the real models, not paintings or game screenshots
author: Nazar Pasichnyk
tags:
- menu
- blender
- units
- player-wish
created: "2026-12-28T13:30:43.363600+02:00"
updated: "2026-12-28T13:30:43.363600+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: player 2026-12-27, commit 0e4edcf
last_verified: null
supersedes: []
---

## Description
scripts/unit_cards.sh [race] [ids|all] renders cards older than their model and finds new races by itself. Call it plainly, not through turn.sh (it waits for itself). AI paintings and plain Godot screenshots as cards were both rejected.

## Log
- 2026-12-28T13:30:43.363636+02:00 [created] Unit cards are Blender renders of the real models, not paintings or game screenshots
