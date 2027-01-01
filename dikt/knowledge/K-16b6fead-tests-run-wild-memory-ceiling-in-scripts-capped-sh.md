---
schema_version: 1
id: K-16b6fead
type: knowledge
title: "Tests run wild: memory ceiling in scripts/capped.sh"
author: Nazar Pasichnyk
tags:
- testing
created: "2027-01-01T20:13:53.778330+02:00"
updated: "2027-01-01T20:13:53.778330+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: kernel log and a test with a greedy program, 2027-01-01
last_verified: null
supersedes: []
---

## Description
On 2027-01-01 speed_bench.sh got a folder where the number of men belongs; int() takes the digits out of a path, godot grew to 28 GB and the editor died with it. turn.sh and cargo.sh now start everything through scripts/capped.sh (12 GB, MEM= changes it, own systemd scope), and speed_bench refuses a wrong number. Scripts that call godot directly (walk_test, climb_test, previews, sound_probe) are not capped.

## Log
- 2027-01-01T20:13:53.779067+02:00 [created] Tests run wild: memory ceiling in scripts/capped.sh
