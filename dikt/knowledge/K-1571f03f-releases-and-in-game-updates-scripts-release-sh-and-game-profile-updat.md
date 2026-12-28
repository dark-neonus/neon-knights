---
schema_version: 1
id: K-1571f03f
type: knowledge
title: "Releases and in-game updates: scripts/release.sh and game/profile/updater.gd"
author: Nazar Pasichnyk
tags:
- build
created: "2026-12-28T14:48:31.216681+02:00"
updated: "2026-12-28T14:48:31.216681+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: built and run, 2026-12-28
last_verified: null
supersedes: []
---

## Description
docs/RELEASING.md. Two packs (export_presets.cfg): game.pck 1.4 MB, assets.pck 600 MB (assets subfolders + ui/art), same bytes on a repeat export; assets/assets.gd must stay in game.pck. The updater downloads only parts with a new sha256. No export templates: official editor binary with --main-pack, .so beside it loads. Release takes 22 s when built, about 75 s first time.

## Log
- 2026-12-28T14:48:31.216732+02:00 [created] Releases and in-game updates: scripts/release.sh and game/profile/updater.gd
