---
schema_version: 1
id: K-f3a8aec3
type: knowledge
title: "Unit builds: name the units, or a shared code change rebuilds the whole race"
author: Nazar Pasichnyk
tags:
- blender
- build
- units
created: "2026-12-28T13:30:43.521401+02:00"
updated: "2026-12-28T13:30:43.521401+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: docs/FASTER.md, 2026-12-27
last_verified: null
supersedes: []
---

## Description
scripts/kit_units.sh <race> <ids> through turn.sh, up to three ids at once. A change in assets_src/units/kit/*.py or common.py rebuilds all without names. One unit takes about 40 s (bake 19 s, movements 9.5 s, loading 9 s).

## Log
- 2026-12-28T13:30:43.521442+02:00 [created] Unit builds: name the units, or a shared code change rebuilds the whole race
