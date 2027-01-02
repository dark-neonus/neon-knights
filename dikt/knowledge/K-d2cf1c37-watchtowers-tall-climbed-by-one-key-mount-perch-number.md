---
schema_version: 1
id: K-d2cf1c37
type: knowledge
title: "Watchtowers: tall, climbed by one key, mount = PERCH + number"
author: Nazar Pasichnyk
tags:
- maps
created: "2027-01-02T02:42:56.918772+02:00"
updated: "2027-01-02T02:42:56.918772+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: sim/perch.rs, work of 2027-01-02
last_verified: null
supersedes: []
---

## Description
Men on a lone watchtower have u.mount = PERCH (1<<24) + tower number, so every 'mount != 0' exclusion (groups, fronts, engines) holds for them too; use u.beast() and u.perch(), never units[mount-1]. Platform at 44 m because a castle wall tower ends at 49 m. Terrain::height gives the platform inside the tower's cell. Lights and banner are drawn in sites_view.gd, stone and wood in wild_view.gd. Sim::camera_room keeps the third-person camera out of land, caves, tower roofs and buildings. Check in the game: tests/tower_test.gd.

## Log
- 2027-01-02T02:42:56.918815+02:00 [created] Watchtowers: tall, climbed by one key, mount = PERCH + number
