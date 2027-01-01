---
schema_version: 1
id: K-9adb3a9a
type: knowledge
title: After rebuilding a great beast (U11) bake it with beast_maps, not unit_maps
author: Nazar Pasichnyk
tags:
- rendering
created: "2027-01-01T23:33:24.836380+02:00"
updated: "2027-01-01T23:33:24.836380+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: elephant looked flat, 2027-01-01
last_verified: null
supersedes: []
---

## Description
unit_maps.py on U11 writes a soldier's map over <X>-U11-maps.png and the rig has no third UV set, so the near giant is flat. scripts/unit_maps.sh now sends U11 to kit/beast_maps.py by itself. Check: maps.png is 5 to 6 MB and the rig has TEXCOORD_2.

## Log
- 2027-01-01T23:33:24.836419+02:00 [created] After rebuilding a great beast (U11) bake it with beast_maps, not unit_maps
