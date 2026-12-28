---
schema_version: 1
id: K-9a5459b9
type: knowledge
title: Waiting, not the processor, was the bottleneck with several agents
author: Nazar Pasichnyk
tags:
- agents
- performance
- tooling
created: "2026-12-28T13:30:43.549019+02:00"
updated: "2026-12-28T13:30:43.549019+02:00"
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
With four agents, 25 to 28 of 30 minutes went by waiting while load was 2 of 12. Fixes: unit builds got three lanes, wait for a log line every 2 s instead of long sleeps. Measure with scripts/agent_time.py.

## Log
- 2026-12-28T13:30:43.549058+02:00 [created] Waiting, not the processor, was the bottleneck with several agents
