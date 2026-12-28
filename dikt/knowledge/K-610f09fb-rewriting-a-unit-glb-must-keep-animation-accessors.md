---
schema_version: 1
id: K-610f09fb
type: knowledge
title: Rewriting a unit GLB must keep animation accessors
author: Nazar Pasichnyk
tags:
- units
created: "2026-12-28T13:51:49.078315+02:00"
updated: "2026-12-28T13:51:49.078315+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: unit_maps.py failure 2026-12-28
last_verified: null
supersedes: []
---

## Description
Unit GLBs have animations; a script that renumbers accessors (as beast_maps does) must remap animation samplers or Godot reports accessor out of bounds.

## Log
- 2026-12-28T13:51:49.078407+02:00 [created] Rewriting a unit GLB must keep animation accessors
