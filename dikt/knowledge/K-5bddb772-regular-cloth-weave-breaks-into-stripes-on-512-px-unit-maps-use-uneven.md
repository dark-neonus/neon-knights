---
schema_version: 1
id: K-5bddb772
type: knowledge
title: "Regular cloth weave breaks into stripes on 512 px unit maps; use uneven wool noise"
author: Nazar Pasichnyk
tags:
- textures
- units
created: "2026-12-28T16:41:31.161020+02:00"
updated: "2026-12-28T16:41:31.161020+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: assets_src/units/kit/unit_maps.py, round 13
last_verified: null
supersedes: []
---

## Description
A weave finer than about two pixels shows as stripes and squares on slanting cloth. Cloth is now nap and slub noise. unit_maps.py must keep kinds as an object array: a numpy string array cut leather to leath and the spider silently kept its old map; after a bake grep the log for Traceback.

## Log
- 2026-12-28T16:41:31.161072+02:00 [created] Regular cloth weave breaks into stripes on 512 px unit maps; use uneven wool noise
