---
schema_version: 1
id: K-52bdfb0d
type: knowledge
title: "Why 4000 men cannot run 5 times faster on the GTX 1070; shadow mesh level saving"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T22:19:32.355297+02:00"
updated: "2026-12-31T22:19:32.355297+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: speed_bench A/B/A runs, 2026-12-31
last_verified: null
supersedes: []
---

## Description
At 1920x1080 the card needs about 6.7 ms without any soldier and render CPU is about 7 ms, so 3.6 ms a frame (275 FPS) is out of reach. Casting soldier shadows with one level coarser meshes (army.gd) saved 1.65 Mtris and 0.7 ms GPU. Details in docs/SPEED.md.

## Log
- 2026-12-31T22:19:32.355393+02:00 [created] Why 4000 men cannot run 5 times faster on the GTX 1070; shadow mesh level saving
