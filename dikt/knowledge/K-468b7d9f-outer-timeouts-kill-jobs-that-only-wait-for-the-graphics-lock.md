---
schema_version: 1
id: K-468b7d9f
type: knowledge
title: Outer timeouts kill jobs that only wait for the graphics lock
author: Nazar Pasichnyk
tags:
- testing
- agents
created: "2026-12-28T13:28:25.687760+02:00"
updated: "2026-12-28T13:28:25.687760+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: Seen 2026-12-28
last_verified: null
supersedes: []
---

## Description
scripts/turn.sh lets one graphics job run at a time (170 s each). Time in the queue counts against a timeout around it: allow ten minutes or run in the background.

## Log
- 2026-12-28T13:28:25.687797+02:00 [created] Outer timeouts kill jobs that only wait for the graphics lock
