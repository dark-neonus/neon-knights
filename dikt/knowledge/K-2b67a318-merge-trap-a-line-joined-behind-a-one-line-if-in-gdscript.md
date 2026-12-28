---
schema_version: 1
id: K-2b67a318
type: knowledge
title: "Merge trap: a line joined behind a one-line if in GDScript"
author: Nazar Pasichnyk
tags:
- build
created: "2026-12-28T15:00:50.363635+02:00"
updated: "2026-12-28T15:00:50.363635+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: found 2026-12-28 by the flow test
last_verified: null
supersedes: []
---

## Description
world_view.gd read the map size only when no hour was chosen, because a merge put '; _size = ...' behind 'if hour < 0:'. Every land but 512 m ones got wrong ground from the menu. Run the flow test after every merge and look for ERROR lines, not only FAILED.

## Log
- 2026-12-28T15:00:50.363751+02:00 [created] Merge trap: a line joined behind a one-line if in GDScript
