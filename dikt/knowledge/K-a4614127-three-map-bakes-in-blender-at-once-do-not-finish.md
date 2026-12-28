---
schema_version: 1
id: K-a4614127
type: knowledge
title: Three map bakes in Blender at once do not finish
author: Nazar Pasichnyk
tags:
- blender
- textures
created: "2026-12-28T13:28:25.708714+02:00"
updated: "2026-12-28T13:28:25.708714+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: Measured 2026-12-28
last_verified: null
supersedes: []
---

## Description
Baking the giants' maps (assets_src/units/kit/beast_maps.py) for all peoples together exceeded 170 s. 8 samples, one after another, takes 50 s to 3 min each. Must be run again after every U11 rebuild.

## Log
- 2026-12-28T13:28:25.708757+02:00 [created] Three map bakes in Blender at once do not finish
