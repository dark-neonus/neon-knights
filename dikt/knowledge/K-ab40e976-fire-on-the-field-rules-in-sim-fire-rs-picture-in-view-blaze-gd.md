---
schema_version: 1
id: K-ab40e976
type: knowledge
title: "Fire on the field: rules in sim/fire.rs, picture in view/blaze.gd"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-28T16:15:46.486016+02:00"
updated: "2026-12-28T16:15:46.486016+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: branch r13/fire, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Burning patches cap 60 (oldest out), trees 8. Scorch is a global char_map texture read by terrain, grass and foliage shaders. Arrow.flame = burning arrow, Arrow.fire = fireball. Test picture: -- fire <folder> <hour>. At night many fire arrows filled the cap, so ONE_IN and GRASS_FROM_ARROW limit them.

## Log
- 2026-12-28T16:15:46.486066+02:00 [created] Fire on the field: rules in sim/fire.rs, picture in view/blaze.gd
