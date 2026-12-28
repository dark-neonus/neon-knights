---
schema_version: 1
id: K-bf43422d
type: knowledge
title: Beasts drawn in Rust cost 1.3 ms instead of 8.1 ms for 144 of them
author: Nazar Pasichnyk
tags:
- performance
- rendering
created: "2026-12-28T13:31:24.082629+02:00"
updated: "2026-12-28T13:31:24.082629+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: commit 14b1838, 2026-12-26
last_verified: null
supersedes: []
---

## Description
Moving beast drawing from GDScript into the Rust library cut a frame cost from 8.1 to 1.3 ms. Do per-entity work in Rust, not GDScript.

## Log
- 2026-12-28T13:31:24.082675+02:00 [created] Beasts drawn in Rust cost 1.3 ms instead of 8.1 ms for 144 of them
