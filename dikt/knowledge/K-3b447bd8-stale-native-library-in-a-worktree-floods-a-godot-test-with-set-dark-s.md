---
schema_version: 1
id: K-3b447bd8
type: knowledge
title: Stale native library in a worktree floods a Godot test with 'set_dark' script errors
author: Nazar Pasichnyk
tags:
- testing
- build
created: "2026-12-28T14:27:58.886415+02:00"
updated: "2026-12-28T14:27:58.886415+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: engine_test on r12/machines, 2026-12-28
last_verified: null
supersedes: []
---

## Description
If BattleSim has no set_dark in a test log, game/bin/libnk_native.so is older than the scripts: run ./build.sh in that worktree. engine_test still prints ENGINE ok with these errors, so grep the log.

## Log
- 2026-12-28T14:27:58.886518+02:00 [created] Stale native library in a worktree floods a Godot test with 'set_dark' script errors
