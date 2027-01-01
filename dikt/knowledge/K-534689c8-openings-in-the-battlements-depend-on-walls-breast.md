---
schema_version: 1
id: K-534689c8
type: knowledge
title: Openings in the battlements depend on walls.BREAST
author: Nazar Pasichnyk
tags:
- maps
created: "2027-01-01T21:10:19.003051+02:00"
updated: "2027-01-01T21:10:19.003051+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: climb and bridges tests, 2027-01-01
last_verified: null
supersedes: []
---

## Description
town.wall_open (B30) cuts its opening by looking for the top of the breastwork. It held the old number 16.05 after the battlements were lowered, so every wall tower and some bridges were shut off until 2027-01-01. Run scripts/climb_test.sh and the bridges test after any change of walls.py: the Rust suite does not see it.

## Log
- 2027-01-01T21:10:19.003099+02:00 [created] Openings in the battlements depend on walls.BREAST
