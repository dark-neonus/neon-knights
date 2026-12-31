---
schema_version: 1
id: K-d3649fbb
type: knowledge
title: Roads exist only in the ground picture and reach the sim through set_roads
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T21:11:17.622114+02:00"
updated: "2026-12-31T21:11:17.622114+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: code, 2026-12-31
last_verified: null
supersedes: []
---

## Description
world_view.gd passes its path mask to NKSim.set_roads; land/roads.rs keeps one bit a cell: 1.5x speed in slide() and cheaper flow costs. Battles without the view have no roads.

## Log
- 2026-12-31T21:11:17.622213+02:00 [created] Roads exist only in the ground picture and reach the sim through set_roads
