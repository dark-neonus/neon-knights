---
schema_version: 1
id: T-f2e3f6f1
type: task
title: Find the cause of rare 88 to 230 ms frames in big battles
author: Nazar Pasichnyk
tags:
- performance
- testing
created: "2026-12-28T13:31:59.087281+02:00"
updated: "2027-01-01T17:16:09.121412+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: todo
priority: 3
due: null
checklist: []
---

## Description
Also first two frames of a battle, and about 40 ms on a new beast or unit kind. Use NK_SPIKES=40 on an idle computer. Open on 2026-12-28; round 12 runs now, check git log first.

## Outcome

## Log
- 2026-12-28T13:31:59.087331+02:00 [created] Find the cause of rare 88 to 230 ms frames in big battles
- 2027-01-01T11:38:31.510423+02:00 [note] Next: NK_SPIKES=28 bot battles on L04, 1500 a side by day and 1000 by night, seed 3, skip 60, full screen 1920x1080. Stopped on 2027-01-01 by a power cut. Measure only on mains power and an idle computer.
- 2027-01-01T17:16:09.125389+02:00 [note] 2027-01-01, quiet computer: freeze at the start of a battle on L04 3.1 to 0.75 s (small map painted in GDScript, now Rust and a thread); distant trees in wide groups, 1% low by day 30-37 to 43-48. Worst frames in the fight 24 to 31 ms. Details in docs/SPEED.md. Left: drawing on the main thread, 11 of 16 ms in slow frames; first two pictures of a battle 190 and 50 ms.
