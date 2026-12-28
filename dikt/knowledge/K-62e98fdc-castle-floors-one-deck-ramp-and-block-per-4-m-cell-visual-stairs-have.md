---
schema_version: 1
id: K-62e98fdc
type: knowledge
title: "Castle floors: one deck, ramp and block per 4 m cell; visual stairs have no collision in Rust"
author: Nazar Pasichnyk
tags:
- castles
- simulation
- architecture
created: "2026-12-28T13:31:24.014473+02:00"
updated: "2026-12-28T13:31:24.014473+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: work sessions 2026-12-25/26
last_verified: null
supersedes: []
---

## Description
Multi-floor places are limited by this graph. The player and player arrows use real triangles (land/solid.rs); bots stay on the graph. Stairs drawn in assets_src/buildings that have no floors in Rust cannot be walked by bots.

## Log
- 2026-12-28T13:31:24.014513+02:00 [created] Castle floors: one deck, ramp and block per 4 m cell; visual stairs have no collision in Rust
