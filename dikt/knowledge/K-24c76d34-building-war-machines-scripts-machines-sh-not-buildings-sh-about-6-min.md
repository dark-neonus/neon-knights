---
schema_version: 1
id: K-24c76d34
type: knowledge
title: "Building war machines: scripts/machines.sh, not buildings.sh, about 6 minutes for two races"
author: Nazar Pasichnyk
tags:
- siege
- blender
created: "2026-12-28T14:12:28.425842+02:00"
updated: "2026-12-28T14:12:36.659084+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: measured 2026-12-28
last_verified: null
supersedes: []
---

## Description
scripts/buildings.sh builds only castle pieces and X- engines. Machines: scripts/machines.sh <workdir> "N E" (no ids, so textures are rebuilt too); Blender single thread, about 6 min for N and E. It installs into game/assets/<people>/machines, updates shared/machines.json and runs the import.

## Log
- 2026-12-28T14:12:28.425946+02:00 [created] Building war machines: scripts/machines.sh, not buildings.sh, about 6 minutes for two races
- 2026-12-28T14:12:36.659486+02:00 [updated] {"add_tags": ["siege", "blender"], "remove_tags": ["light-and-dark"]}
