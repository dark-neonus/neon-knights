---
schema_version: 1
id: K-6d8233d4
type: knowledge
title: Never build the library while a Godot test runs in the same tree
author: Nazar Pasichnyk
tags:
- build
- godot
created: "2026-12-28T13:28:25.668692+02:00"
updated: "2026-12-28T13:28:25.668692+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: Seen 2026-12-28
last_verified: null
supersedes: []
---

## Description
The running game maps libnk_native.so; replacing it ends in a bus error that looks like a bug of the game.

## Log
- 2026-12-28T13:28:25.668731+02:00 [created] Never build the library while a Godot test runs in the same tree
