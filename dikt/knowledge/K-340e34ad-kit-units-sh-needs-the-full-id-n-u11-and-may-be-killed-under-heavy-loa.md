---
schema_version: 1
id: K-340e34ad
type: knowledge
title: kit_units.sh needs the full id N-U11 and may be killed under heavy load
author: Nazar Pasichnyk
tags:
- units
created: "2026-12-28T14:01:28.173926+02:00"
updated: "2026-12-28T14:01:28.173926+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: runs on 2026-12-28
last_verified: null
supersedes: []
---

## Description
'U11' alone fails with StopIteration; use N-U11. The spider build took 137 s; at load ~30 it was Terminated by the 170 s limit of turn.sh, run it again. Maps pass (beast_maps.py -- necropolis) took 104 s.

## Log
- 2026-12-28T14:01:28.174022+02:00 [created] kit_units.sh needs the full id N-U11 and may be killed under heavy load
