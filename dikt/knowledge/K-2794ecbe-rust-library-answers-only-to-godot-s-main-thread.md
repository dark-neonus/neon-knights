---
schema_version: 1
id: K-2794ecbe
type: knowledge
title: Rust library answers only to Godot's main thread
author: Nazar Pasichnyk
tags:
- performance
created: "2027-01-01T17:16:14.099959+02:00"
updated: "2027-01-01T17:16:14.099959+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: game/ui/hud/map.gd, measured 2027-01-01
last_verified: null
supersedes: []
---

## Description
Calling a #[func] of the nk_native library from WorkerThreadPool fails (godot-rust without experimental-threads): empty result and an error. Call it on the main thread, then hand the Image or arrays to the thread. Example: game/ui/hud/map.gd.

## Log
- 2027-01-01T17:16:14.100026+02:00 [created] Rust library answers only to Godot's main thread
