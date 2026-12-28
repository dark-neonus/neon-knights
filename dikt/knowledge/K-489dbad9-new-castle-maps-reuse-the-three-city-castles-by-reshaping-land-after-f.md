---
schema_version: 1
id: K-489dbad9
type: knowledge
title: New castle maps reuse the three city castles by reshaping land after founding
author: Nazar Pasichnyk
tags:
- maps
- castles
created: "2026-12-28T14:03:33.431470+02:00"
updated: "2026-12-28T14:03:33.431470+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: branch r12/maps, 2026-12-28
last_verified: null
supersedes: []
---

## Description
native/src/land/world/more.rs. Castles are about 660 m across (walls reach 382 m from the middle), so a smaller fortress needs new plans. Nature.shape rewrites heights after castle::found (rock, ramp, lake); Nature.tunnels adds a cave through existing rock; level places are levelled again after shape, else flags end up uneven.

## Log
- 2026-12-28T14:03:33.431562+02:00 [created] New castle maps reuse the three city castles by reshaping land after founding
