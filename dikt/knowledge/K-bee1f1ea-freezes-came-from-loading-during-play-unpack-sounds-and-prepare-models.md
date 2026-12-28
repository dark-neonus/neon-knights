---
schema_version: 1
id: K-bee1f1ea
type: knowledge
title: "Freezes came from loading during play: unpack sounds and prepare models before the battle"
author: Nazar Pasichnyk
tags:
- performance
- sound
created: "2026-12-28T13:31:24.152507+02:00"
updated: "2026-12-28T13:31:24.152507+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: docs/BACKLOG.md, commit 8a15a23, 2026-12-27
last_verified: null
supersedes: []
---

## Description
Fallen page 370 ms to under 33, first wall fall 155 to about 50, sounds 59 to 9. Left: start of battle up to 0.6 s, a new beast or unit kind about 40 ms, rare 88 to 230 ms frames of unknown cause. NK_SPIKES=40 prints slow frames.

## Log
- 2026-12-28T13:31:24.152546+02:00 [created] Freezes came from loading during play: unpack sounds and prepare models before the battle
