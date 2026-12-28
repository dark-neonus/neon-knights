---
schema_version: 1
id: K-f9c2f19a
type: knowledge
title: XDG_DATA_HOME breaks the Rust build and must point to a real folder for Godot
author: Nazar Pasichnyk
tags:
- build
- godot
- testing
created: "2026-12-28T13:30:43.389488+02:00"
updated: "2026-12-28T13:30:43.389488+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: work sessions 2026-12-27
last_verified: null
supersedes: []
---

## Description
Set XDG_DATA_HOME to a fresh scratch folder for Godot runs only, so the player saves stay untouched. With it set, ./build.sh fails (mise); pointing it at a file broke Godot.

## Log
- 2026-12-28T13:30:43.389525+02:00 [created] XDG_DATA_HOME breaks the Rust build and must point to a real folder for Godot
